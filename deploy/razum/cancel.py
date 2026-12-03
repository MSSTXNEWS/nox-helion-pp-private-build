# -*- coding: utf-8 -*-
"""NX10-B12-01/02/03 (канон v10): отмена запроса достигает ВСЕХ исполнителей (очередь, советники, аренды), а не только экрана.
Каждая дочерняя операция и аренда привязаны к request_id; общий ресурс (кэш/вес) хранит список потребителей и освобождается
последним потребителем. Терминальная квитанция фиксируется один раз; позднее событие (опоздавший токен) отбрасывается и логируется.
Один наблюдатель времени (монотонные часы этого процесса); бюджет отмены задаётся ДО прогона. Только stdlib."""
import threading, time

PHASES = ("queue", "prefill", "generation")

class Coordinator:
    def __init__(self, budget_s=0.5, clock=time.monotonic):
        self.budget_s = budget_s; self.clock = clock; self.lock = threading.RLock()
        self.req = {}; self.leases = {}; self.late_log = []
    # --- запросы ---------------------------------------------------------------------------------------------------
    def submit(self, rid):
        with self.lock:
            self.req[rid] = {"rid": rid, "state": "ACTIVE", "phase": "queue", "children": {}, "text": [], "final": None, "receipt": None}
            return self.req[rid]
    def set_phase(self, rid, phase):
        assert phase in PHASES; self.req[rid]["phase"] = phase
    def lease(self, rid, name, shared=False):
        """Аренда ресурса name запросом rid. Все потребители хранятся: аренда не освобождается, пока есть действующий потребитель."""
        with self.lock:
            L = self.leases.setdefault(name, {"shared": shared, "consumers": set(), "released": False})
            if self.req[rid]["state"] != "ACTIVE": return False
            L["consumers"].add(rid); L["released"] = False; return True
    def child(self, rid, name, on_cancel=None):
        """Дочерняя операция запроса. Отменённому запросу новых дочерних задач не выдаётся."""
        with self.lock:
            r = self.req[rid]
            if r["state"] != "ACTIVE": self.late_log.append({"rid": rid, "event": "child_refused", "child": name}); return False
            r["children"][name] = {"state": "RUNNING", "on_cancel": on_cancel}; return True
    def finish_child(self, rid, name):
        with self.lock:
            c = self.req[rid]["children"].get(name)
            if c and c["state"] == "RUNNING": c["state"] = "DONE"
    def deliver_token(self, rid, who, tok):
        """Токен советника. После терминальной квитанции — отбрасывается (текст ответа не меняется)."""
        with self.lock:
            r = self.req[rid]
            if r["state"] != "ACTIVE" or r["children"].get(who, {}).get("state") != "RUNNING":
                self.late_log.append({"rid": rid, "event": "late_token_dropped", "who": who}); return False
            r["text"].append(tok); return True
    def complete(self, rid):
        with self.lock:
            r = self.req[rid]
            if r["state"] != "ACTIVE": return None            # второго финала после отмены не бывает
            r["final"] = "".join(r["text"]); r["state"] = "COMPLETED"
            self._release(rid); return r["final"]
    # --- отмена -------------------------------------------------------------------------------------------------
    def cancel(self, rid):
        t0 = self.clock()
        with self.lock:
            r = self.req[rid]
            if r["receipt"]: return r["receipt"]              # повтор/реконнект: та же квитанция
            if r["state"] != "ACTIVE": return None
            r["state"] = "CANCELLING"; phase = r["phase"]; killed = []
            for n, c in r["children"].items():
                if c["state"] == "RUNNING":
                    if c["on_cancel"]:
                        try: c["on_cancel"]()
                        except Exception: pass
                    c["state"] = "CANCELLED"; killed.append(n)
            rel, kept = self._release(rid)
            r["state"] = "CANCELLED"; r["final"] = None
            dt = self.clock() - t0
            r["receipt"] = {"rid": rid, "phase": phase, "children_cancelled": killed, "leases_released": rel, "leases_shared_kept": kept,
                            "elapsed_s": dt, "budget_s": self.budget_s, "within_budget": dt <= self.budget_s, "terminal": True}
            return r["receipt"]
    def _release(self, rid):
        rel, kept = [], {}
        for name, L in self.leases.items():
            if rid in L["consumers"]:
                L["consumers"].discard(rid)
                if L["consumers"]: kept[name] = sorted(L["consumers"])            # общий ресурс: у действующего потребителя
                else: L["released"] = True; rel.append(name)
        return rel, kept
    def reattach(self, rid):
        """Переподключение клиента: читает состояние, ничего не запускает и не создаёт второго финала."""
        r = self.req[rid]; return {"state": r["state"], "receipt": r["receipt"], "final": r["final"]}
    def audit(self, rid):
        """Таблица задач: ноль RUNNING у отменённого запроса; аренды, где он ещё потребитель."""
        r = self.req[rid]
        return {"running": [n for n, c in r["children"].items() if c["state"] == "RUNNING"],
                "still_consumer_of": [n for n, L in self.leases.items() if rid in L["consumers"]]}

# ---- B12 (родитель), офлайн-доводка: отсоединение клиента != отмена; разрыв экран/исполнители; таблица задач --------------------------
def _disconnect(self, rid):
    """Клиент просто отсоединился: это НЕ отмена. Дочерние операции и аренды остаются; в отчёте — NOT_CANCELLED (ложного успеха нет)."""
    with self.lock:
        r = self.req[rid]; r["client_attached"] = False
        return {"rid": rid, "state": r["state"], "cancelled": False, "running": [n for n, c in r["children"].items() if c["state"] == "RUNNING"], "note": "отсоединение клиента не освобождает исполнителей"}

def _table(self):
    """Таблица задач для проверки «после квитанции — ноль новых дочерних и изменений ответа»."""
    return [{"rid": rid, "state": r["state"], "children": {n: c["state"] for n, c in r["children"].items()}, "final": r["final"]} for rid, r in self.req.items()]

def _gap(self, rid, ui_cancel_t):
    """Разрыв между отменой на экране (ui_cancel_t, тот же монотонный наблюдатель) и фактической остановкой всех исполнителей запроса."""
    r = self.req[rid]; rc = r["receipt"]
    if not rc: return {"rid": rid, "gap_s": None, "status": "NOT_CANCELLED"}
    done_t = ui_cancel_t + rc["elapsed_s"]
    return {"rid": rid, "gap_s": rc["elapsed_s"], "within_budget": rc["within_budget"], "still_running": self.audit(rid)["running"], "status": "CANCELLED"}

Coordinator.disconnect = _disconnect; Coordinator.table = _table; Coordinator.gap = _gap
