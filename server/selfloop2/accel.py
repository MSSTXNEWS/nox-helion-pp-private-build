#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NOX selfloop · accel — ускорение самодописания на УЖЕ запущенных моделях (S2).

Только stdlib. Ничего не запускает, не останавливает, портов не открывает, ходит только на loopback.
Канон: A04-00532 (слоты и кэш llama-server — готовое), A01-00208 / CAN-FGT-105 (чат первым, Slot 0,
FAIR-YIELD <=2 с), A04-03894 (резервы 3/10/22 ГиБ, STOP <=1 с), P01-003 (рой переменный от ресурсов).

Готовое, на чём стоит: llama-server --parallel/--cont-batching (сам батчит параллельные запросы),
cache_prompt + id_slot (KV-кэш префикса), /props total_slots, /slots is_processing;
http.client (keep-alive), concurrent.futures (пул).

Интерфейс:
    pool = accel.Pool(root=ctx.root, stop=ctx.stopped, env=ctx.env)
    text, meta = pool.call(system, user, role="body"|"review"|"fast"|"heavy", max_tokens=2000,
                           temperature=0.2, exclude_models=(), model=None, url=None)
    for item, result, error in pool.map(fn, items): ...   # параллельный рой; fn(item) зовёт pool.call
    pool.capacity()  -> int   # свободных мест сейчас (0 = HOLD)
    pool.status()    -> dict  # для квитанции
text is None → ответа нет; meta["hold"]=True означает «не сейчас» (STOP/чат/резервы/занято):
это НЕ провал задачи и не должно тратить бюджет попыток.
"""
import concurrent.futures as cf
import hashlib
import http.client
import json
import os
import shutil
import socket
import subprocess
import threading
import time
import urllib.parse

GIB = 1 << 30
MIN_VRAM_GIB, MIN_RAM_GIB, MIN_DISK_GIB = 3.0, 10.0, 22.0  # полы: окружением можно только поднять
DEFAULT_ENDPOINTS = ",".join("http://127.0.0.1:%d/v1" % p for p in (8104, 8122, 8126, 8127, 8128, 8190))
LOOPBACK = ("127.0.0.1", "localhost", "::1")


def vram_free_gib():
    """Минимум свободной VRAM по картам; None = «Нет данных»."""
    if not shutil.which("nvidia-smi"):
        return None
    try:
        p = subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=5)
        vals = [float(x) / 1024 for x in p.stdout.split()]
        return min(vals) if p.returncode == 0 and vals else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def ram_free_gib():
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / (1 << 20)
    except (OSError, ValueError):
        pass
    return None


class Endpoint:
    def __init__(self, url, is_body):
        u = urllib.parse.urlsplit(url)
        if u.scheme != "http" or u.hostname not in LOOPBACK:
            raise ValueError("endpoint должен быть http на loopback: %r" % url)
        self.url, self.host, self.port = url, u.hostname, u.port or 80
        self.base = u.path.rstrip("/")
        self.is_body = is_body
        self.alive = False
        self.model = None
        self.total_slots = None   # None = «Нет данных» (не llama-server или /props закрыт)
        self.busy = set()         # занятые нами слоты
        self.external = set()     # заняты кем-то ещё (/slots)
        self.inflight = 0
        self.tps = None           # EWMA токенов/с по реальным ответам
        self.lat = None           # EWMA секунд
        self.fails = 0
        self.retry_at = 0.0
        self.idle = []            # keep-alive соединения

    def connect(self, timeout):
        return http.client.HTTPConnection(self.host, self.port, timeout=timeout)

    def take_conn(self, timeout):
        """(соединение, было_ли_переиспользовано)."""
        try:
            c = self.idle.pop()
        except IndexError:
            return self.connect(timeout), False
        if c.sock is not None:
            c.sock.settimeout(timeout)
        return c, True

    def get_json(self, path, timeout=3.0):
        c = self.connect(timeout)
        try:
            c.request("GET", path)
            r = c.getresponse()
            body = r.read()
            return json.loads(body) if r.status == 200 else None
        except (OSError, ValueError, http.client.HTTPException):
            return None
        finally:
            c.close()


class Pool:
    def __init__(self, root=None, stop=None, env=None, endpoints=None):
        e = dict(os.environ if env is None else env)
        self.root = os.path.realpath(root or e.get("NOX_ROOT", "/workspace/nox"))
        self._stop = stop
        body_port = int(e.get("SELFLOOP_ACCEL_BODY_PORT", "8104"))
        urls = endpoints or [u.strip() for u in e.get("SELFLOOP_ACCEL_ENDPOINTS", DEFAULT_ENDPOINTS).split(",") if u.strip()]
        self.eps = [Endpoint(u, urllib.parse.urlsplit(u).port == body_port) for u in urls]
        self.max_workers = max(1, int(e.get("SELFLOOP_ACCEL_MAX_WORKERS", "8")))
        self.per_ep = max(1, int(e.get("SELFLOOP_ACCEL_PER_ENDPOINT", "4")))
        self.noslot = max(1, int(e.get("SELFLOOP_ACCEL_NOSLOT", "1")))  # запросов сразу, если сервер не сообщает слоты (vLLM батчит сам)
        self.min_vram = max(MIN_VRAM_GIB, float(e.get("SELFLOOP_ACCEL_MIN_VRAM_GIB", MIN_VRAM_GIB)))
        self.min_ram = max(MIN_RAM_GIB, float(e.get("SELFLOOP_ACCEL_MIN_RAM_GIB", MIN_RAM_GIB)))
        self.min_disk = max(MIN_DISK_GIB, float(e.get("SELFLOOP_MIN_FREE_GIB", MIN_DISK_GIB)))
        self.timeout = float(e.get("SELFLOOP_ACCEL_TIMEOUT", "170"))
        self.wait_s = float(e.get("SELFLOOP_ACCEL_WAIT", "300"))
        self.body_unknown_ok = e.get("SELFLOOP_ACCEL_BODY_UNKNOWN", "") == "1"
        self.heavy_port = int(e.get("SELFLOOP_ACCEL_HEAVY_PORT", "8190"))
        self.probes = {"vram": vram_free_gib, "ram": ram_free_gib,
                       "disk": lambda: shutil.disk_usage(self.root if os.path.exists(self.root) else "/").free / GIB}
        self._cv = threading.Condition()
        self._res = (0.0, {})
        self._refreshed = 0.0
        self.counters = {"ok": 0, "fail": 0, "hold": 0, "aborted": 0, "cached_tokens": 0}

    # ------------------------------------------------------------ запреты
    def stopped(self):
        if self._stop is not None and self._stop():
            return True
        if os.environ.get("NOX_STOP") == "1":
            return True
        return any(os.path.exists(p) for p in (
            os.path.join(self.root, "STOP"), os.path.join(self.root, "channel", "STOP"),
            os.path.join(self.root, "state", "STOP"), os.path.join(self.root, "state", "bus", "OFF"), os.path.join(self.root, "state", "bus", "STOP"),
            os.path.join(self.root, "staging", "STOP"), "/run/nox/STOP"))

    def chat_active(self):
        """Чат первым: замок чата, свежий chat_hold (<4 с), занятый Slot 0 тела."""
        if os.path.exists(os.path.join(self.root, "state", "chat_active.lock")):
            return True
        try:
            if time.time() - os.path.getmtime(os.path.join(self.root, "state", "chat_hold")) < 4:
                return True
        except OSError:
            pass
        return any(ep.is_body and 0 in ep.external for ep in self.eps)

    def resources(self, ttl=5.0):
        t, v = self._res
        if time.time() - t > ttl:
            v = {k: fn() for k, fn in self.probes.items()}
            self._res = (time.time(), v)
        return v

    def hold_reason(self):
        if self.stopped():
            return "stop"
        if self.chat_active():
            return "chat_first"
        r = self.resources()
        for k, low in (("vram", self.min_vram), ("ram", self.min_ram), ("disk", self.min_disk)):
            if r.get(k) is not None and r[k] < low:
                return "%s_below_reserve" % k
        return None

    # ------------------------------------------------------------ обнаружение
    def refresh(self, force=False, ttl=1.0):
        if not force and time.time() - self._refreshed < ttl:
            return
        self._refreshed = time.time()
        for ep in self.eps:
            if not force and not ep.alive and time.time() < ep.retry_at:
                continue
            if force or not ep.alive or ep.model is None:
                data = ep.get_json(ep.base + "/models")
                items = (data or {}).get("data") or []
                ep.alive = bool(items)
                if not ep.alive:
                    ep.retry_at = time.time() + 30
                    continue
                ep.model = items[0].get("id")
                props = ep.get_json("/props") or {}
                n = props.get("total_slots")
                ep.total_slots = n if isinstance(n, int) and n > 0 else None
            if ep.total_slots:
                slots = ep.get_json("/slots")
                if isinstance(slots, list):
                    # занятые нами не считаем внешними; слот 0 тела мы не берём никогда
                    ep.external = {s.get("id") for s in slots if s.get("is_processing")} - ep.busy

    def _free_slots(self, ep):
        """Свободные места: номера слотов, либо [None] если слоты неизвестны (не более 1 запроса)."""
        if not ep.alive:
            return []
        if ep.total_slots is None:
            if ep.is_body and not self.body_unknown_ok:
                return []  # нельзя гарантировать, что не займём Slot 0
            return [None] * max(0, self.noslot - ep.inflight)
        first = 1 if ep.is_body else 0
        cap = min(self.per_ep, ep.total_slots - first)
        if ep.inflight >= cap:
            return []
        return [i for i in range(first, ep.total_slots) if i not in ep.busy and i not in ep.external]

    def capacity(self):
        self.refresh()
        if self.hold_reason():
            return 0
        with self._cv:
            total = 0
            for ep in self.eps:
                free = self._free_slots(ep)
                if free:
                    cap = self.noslot if ep.total_slots is None else min(self.per_ep, ep.total_slots - int(ep.is_body))
                    total += min(len(free), cap - ep.inflight)
        # без данных о VRAM не разгоняемся
        if self.resources().get("vram") is None:
            total = min(total, 1)
        return min(total, self.max_workers)

    # ------------------------------------------------------------ выбор модели
    def candidates(self, role, exclude_models=(), model=None, url=None):
        eps = [e for e in self.eps if e.alive and e.model not in set(exclude_models)]
        if model and not url:
            eps = [e for e in eps if e.model == model]
        if url:
            eps = [e for e in eps if e.url.rstrip("/") == url.rstrip("/")]
        order = {e: i for i, e in enumerate(self.eps)}
        if role == "fast":   # измеренная скорость; неизмеренные пробуем первыми, чтобы узнать их
            return sorted(eps, key=lambda e: (e.port == self.heavy_port, -(e.tps if e.tps is not None else 1e9), order[e]))
        if role == "heavy":
            return sorted(eps, key=lambda e: (e.port != self.heavy_port, e.port != 8126, order[e]))
        if role == "review":  # проверяющий: кортекс/тяжёлая раньше; автора исключает exclude_models
            return sorted(eps, key=lambda e: (e.port not in (8126, self.heavy_port), e.inflight, order[e]))
        # body / автор: тело, затем самые свободные — так рой расходится по всем моделям
        return sorted(eps, key=lambda e: (e.port == self.heavy_port, e.inflight, not e.is_body, order[e]))

    def _acquire(self, role, exclude_models, model, key, deadline, url=None):
        while True:
            self.refresh()
            why = self.hold_reason()
            if why:
                return None, None, why
            cands = self.candidates(role, exclude_models, model, url)
            if not cands:
                return None, None, "no_model_available"
            with self._cv:
                busy_total = sum(e.inflight for e in self.eps)
                limit = 1 if self.resources().get("vram") is None else self.max_workers
                if busy_total < limit:
                    for ep in cands:
                        free = self._free_slots(ep)
                        if free:
                            # тот же системный промпт → тот же слот → кэш префикса
                            slot = free[key % len(free)]
                            ep.inflight += 1
                            if slot is not None:
                                ep.busy.add(slot)
                            return ep, slot, None
                if time.time() >= deadline:
                    return None, None, "slots_busy"
                self._cv.wait(0.25)

    def _release(self, ep, slot):
        with self._cv:
            ep.inflight -= 1
            ep.busy.discard(slot)
            self._cv.notify_all()

    # ------------------------------------------------------------ вызов
    def _post(self, ep, payload):
        """POST по keep-alive. STOP или приход чата → сокет рвётся, llama-server отменяет задачу."""
        body = json.dumps(payload).encode("utf-8")
        for attempt in (0, 1):
            conn, reused = ep.take_conn(self.timeout)
            if attempt:
                conn.close()
                conn, reused = ep.connect(self.timeout), False
            done, aborted = threading.Event(), []

            def watch():
                while not done.wait(0.3):
                    try:
                        if ep.total_slots and ep.is_body:
                            s = ep.get_json("/slots", timeout=1.0)
                            if isinstance(s, list):
                                ep.external = {x.get("id") for x in s if x.get("is_processing")} - ep.busy
                        why = "stop" if self.stopped() else ("chat_first" if self.chat_active() else None)
                    except Exception:  # noqa  сбой проверки = прерываем (fail-closed)
                        why = "watch_error"
                    if why and not done.is_set():
                        aborted.append(why)
                        try:
                            if conn.sock is not None:
                                conn.sock.shutdown(socket.SHUT_RDWR)
                        except OSError:
                            pass
                        return

            w = threading.Thread(target=watch, daemon=True)
            try:
                if conn.sock is None:
                    conn.connect()
                w.start()
                conn.request("POST", ep.base + "/chat/completions", body, {"Content-Type": "application/json"})
                r = conn.getresponse()
                data = r.read()
                if aborted:
                    raise ConnectionAbortedError(aborted[0])
                if r.will_close:
                    conn.close()
                else:
                    ep.idle.append(conn)
                return r.status, data, None
            except (OSError, http.client.HTTPException) as ex:
                conn.close()
                if aborted:
                    return None, None, aborted[0]
                stale = reused and isinstance(ex, (http.client.RemoteDisconnected, BrokenPipeError, ConnectionResetError))
                if not stale:
                    raise
            finally:
                done.set()
                if w.ident is not None:
                    w.join(2)
        raise ConnectionError("keep-alive: повтор не удался")

    def call(self, system, user, role="body", max_tokens=2000, temperature=0.2, exclude_models=(), model=None, url=None):
        key = int(hashlib.sha256(system.encode("utf-8")).hexdigest()[:8], 16)
        deadline = time.time() + self.wait_s
        tried, last = set(exclude_models), {"error": "no_model_available", "hold": True}
        while True:
            ep, slot, why = self._acquire(role, tried, model, key, deadline, url)
            if ep is None:
                if why == "no_model_available" and "model" in last:
                    return None, last  # все пробовали, вернуть настоящую ошибку
                self.counters["hold"] += 1
                return None, {"error": why, "hold": True}
            payload = {"model": model or ep.model, "max_tokens": int(max_tokens), "temperature": temperature,
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
            if ep.total_slots:
                payload.update(cache_prompt=True, id_slot=slot)
            t0 = time.time()
            try:
                status, data, aborted = self._post(ep, payload)
                if aborted:
                    self.counters["aborted"] += 1
                    return None, {"error": aborted, "hold": True, "model": ep.model}
                if status != 200:
                    raise ValueError("HTTP %s" % status)
                js = json.loads(data)
                choice = js["choices"][0]
                text = choice["message"]["content"]
                if not isinstance(text, str) or not text.strip():
                    raise ValueError("пустой ответ модели")
                if choice.get("finish_reason") == "length":
                    # обрезанный файл — не результат
                    self.counters["fail"] += 1
                    return None, {"error": "truncated_by_max_tokens", "model": ep.model}
            except (OSError, ValueError, KeyError, IndexError, TypeError, http.client.HTTPException) as ex:
                self.counters["fail"] += 1
                last = {"error": "%s: %s" % (type(ex).__name__, str(ex)[:200]), "model": ep.model}
                tried.add(ep.model)  # самолечение: следующая модель
                ep.fails += 1
                if isinstance(ex, OSError) and not isinstance(ex, socket.timeout):
                    ep.alive, ep.retry_at = False, time.time() + 30
                if model or url:
                    return None, last
                continue
            finally:
                self._release(ep, slot)
            lat = time.time() - t0
            tm = js.get("timings") or {}
            tps = tm.get("predicted_per_second")
            if not isinstance(tps, (int, float)):
                n = (js.get("usage") or {}).get("completion_tokens")
                tps = n / lat if isinstance(n, int) and lat > 0 else None
            if tps is not None:
                ep.tps = tps if ep.tps is None else 0.7 * ep.tps + 0.3 * tps
            ep.lat = lat if ep.lat is None else 0.7 * ep.lat + 0.3 * lat
            ep.fails = 0
            cached = js.get("tokens_cached", tm.get("cache_n", 0))
            self.counters["ok"] += 1
            self.counters["cached_tokens"] += cached if isinstance(cached, int) else 0
            return text, {"model": ep.model, "endpoint": ep.url, "slot": slot, "latency_s": round(lat, 3),
                          "resp_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}

    # ------------------------------------------------------------ рой
    def map(self, fn, items):
        """Параллельно выполняет fn(item). Отдаёт (item, result, error) по мере готовности.
        Новые задачи не стартуют при STOP/чате/резервах: такие items просто не выдаются (останутся в очереди)."""
        items = list(items)
        with cf.ThreadPoolExecutor(self.max_workers) as ex:
            running = {}
            i = 0
            while i < len(items) or running:
                n = self.capacity() if i < len(items) else 0
                # capacity() уже вычитает идущие запросы; задачи без запроса прямо сейчас тоже учитываем
                pending = len(running) - sum(e.inflight for e in self.eps)
                for _ in range(max(0, min(n - max(0, pending), self.max_workers - len(running)))):
                    if i >= len(items) or self.stopped():
                        break
                    running[ex.submit(fn, items[i])] = items[i]
                    i += 1
                if not running:
                    break  # HOLD: ничего не идёт и начать нельзя
                done, _ = cf.wait(running, timeout=0.5, return_when=cf.FIRST_COMPLETED)
                for f in done:
                    item = running.pop(f)
                    err = f.exception()
                    yield item, (None if err else f.result()), err

    def status(self):
        return {"hold": self.hold_reason(), "resources": self.resources(), "counters": dict(self.counters),
                "endpoints": [{"url": e.url, "alive": e.alive, "model": e.model, "slots": e.total_slots,
                               "inflight": e.inflight, "tok_s": e.tps, "lat_s": e.lat} for e in self.eps]}

    def close(self):
        for ep in self.eps:
            while ep.idle:
                ep.idle.pop().close()


if __name__ == "__main__":  # только чтение: что найдено и сколько мест
    p = Pool()
    p.refresh(force=True)
    print(json.dumps(dict(p.status(), capacity=p.capacity()), ensure_ascii=False, indent=1))
