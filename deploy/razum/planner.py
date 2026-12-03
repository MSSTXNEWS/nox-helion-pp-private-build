# -*- coding: utf-8 -*-
"""V10E-09-01: пакет по поручению и граф зависимостей. Один заказ -> один package_id (idempotency_key); циклы отклоняются ДО исполнения;
обязательная зависимость проверяется по статусу; падение после постановки не дублирует запуск; статус порта привязан к хосту и версии контракта.
Состояние — JSON-файл (атомарная запись). Только stdlib. Чтение живой очереди state/tasks/UNIFIED_TASKS.json на узле — HOLD(сервер)."""
import hashlib, json, os

def _h(x): return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]

def find_cycle(nodes):
    """nodes {id:{deps:[...]}} -> путь цикла или None."""
    st = {}
    def dfs(n, path):
        st[n] = 1
        for d in nodes.get(n, {}).get("deps", []):
            if st.get(d) == 1: return path + [n, d]
            if st.get(d) is None and d in nodes:
                r = dfs(d, path + [n])
                if r: return r
        st[n] = 2
    for n in nodes:
        if st.get(n) is None:
            r = dfs(n, [])
            if r: return r
    return None

class PortStatus:
    """Статус порта действителен только для (хост, порт, версия контракта) и не старше ttl."""
    def __init__(self): self.s = {}
    def record(self, host, port, contract, ok, ts): self.s[(host, port)] = {"contract": contract, "ok": ok, "ts": ts}
    def usable(self, host, port, contract, now, ttl=300):
        r = self.s.get((host, port)); return bool(r and r["ok"] and r["contract"] == contract and now - r["ts"] <= ttl)

class Planner:
    def __init__(self, path=None, ports=None): self.path = path; self.ports = ports or PortStatus(); self.pk = {}; self.launched = []; self._load()
    def _load(self):
        if self.path and os.path.exists(self.path): self.pk = json.load(open(self.path, encoding="utf-8"))
    def _save(self):
        if self.path:
            json.dump(self.pk, open(self.path + ".tmp", "w", encoding="utf-8"), ensure_ascii=False); os.replace(self.path + ".tmp", self.path)
    def submit(self, order):
        """order {idempotency_key, owner, parent, port, host, contract, tasks:{TaskID:{deps,inputs,artifact}}}."""
        k = order["idempotency_key"]
        if k in self.pk: return dict(self.pk[k], replay=True)
        tasks = order["tasks"]
        cyc = find_cycle(tasks)
        if cyc: return {"status": "REJECTED", "why": "циклическая зависимость: " + " -> ".join(cyc), "launched": 0}
        for t, v in tasks.items():
            miss = [d for d in v.get("deps", []) if d not in tasks and d not in order.get("done", ())]
            if miss: return {"status": "REJECTED", "why": f"{t}: зависимость вне пакета не закрыта: {miss}", "launched": 0}
        pid = "PK-" + _h(k)
        nodes = {t: {"task_id": t, "parent": order.get("parent"), "owner": order.get("owner"), "inputs": v.get("inputs", []), "artifact": v.get("artifact"),
                     "deps": v.get("deps", []), "state": "queued", "idem": _h([k, t])} for t, v in tasks.items()}
        self.pk[k] = {"package_id": pid, "status": "QUEUED", "nodes": nodes, "port": {"host": order.get("host"), "port": order.get("port"), "contract": order.get("contract")}, "done": list(order.get("done", ()))}
        self._save(); return dict(self.pk[k], replay=False)
    def ready(self, key):
        p = self.pk[key]; fin = set(p["done"]) | {t for t, n in p["nodes"].items() if n["state"] == "done"}
        return [t for t, n in p["nodes"].items() if n["state"] == "queued" and all(d in fin for d in n["deps"])]
    def launch(self, key, task, now=0, executor=None):
        """Запуск узла: порт должен быть подтверждён для этого хоста+версии; повтор уже запущенного узла не исполняет второй раз."""
        p = self.pk[key]; n = p["nodes"][task]; pt = p["port"]
        if n["state"] != "queued": return {"task": task, "state": n["state"], "replay": True}
        if task not in self.ready(key): return {"task": task, "state": "blocked", "why": "обязательная зависимость не завершена"}
        if not self.ports.usable(pt["host"], pt["port"], pt["contract"], now): return {"task": task, "state": "blocked", "why": "статус порта не подтверждён для хоста/версии"}
        n["state"] = "launched"; self._save()                       # метка ДО эффекта: после падения повтор не запустит второй раз
        self.launched.append(task)
        if executor: executor(task)
        return {"task": task, "state": "launched", "replay": False}
    def finish(self, key, task, ok=True):
        self.pk[key]["nodes"][task]["state"] = "done" if ok else "failed"; self._save()
    def status(self, key):
        n = self.pk[key]["nodes"]; closed = all(v["state"] == "done" for v in n.values())
        return {"package_id": self.pk[key]["package_id"], "closed": closed, "states": {t: v["state"] for t, v in n.items()}}
