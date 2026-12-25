#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""H3 · локальная шина selfloop: статусы и квитанции в state/bus, письма в bus/inbox.

Только локальные файлы под NOX_ROOT: без сети, без push, без вызовов моделей,
без перезапусков служб. Каждая запись сначала проверяет STOP-маяки; при STOP
ничего не пишется. Повторный вызов с тем же содержимым не дублирует файлы.
Решения: PASS | SKIP | STOP | FAIL (как в selfloop-квитанциях).
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import time

VERSION = "h3-bus-1"
ID_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}$")
FIELD_RE = re.compile(r"^[a-z_][a-z0-9_]{0,31}$")
MAX_BODY = 64 * 1024


def root_of(env=None):
    e = os.environ if env is None else env
    return os.path.realpath(e.get("NOX_ROOT", "/workspace/nox"))


def stop_hits(root, env=None):
    """Маяки STOP: канонические из selfloop, плюс state/bus/OFF и NOX_STOP=1."""
    e = os.environ if env is None else env
    beacons = [os.path.join(root, "channel", "STOP"), os.path.join(root, "STOP"),
               os.path.join(root, "state", "STOP"), os.path.join(root, "state", "bus", "OFF"),
               e.get("SELFLOOP_RUN_STOP", "/run/nox/STOP")]
    hit = [b for b in beacons if os.path.exists(b)]
    if e.get("NOX_STOP", "") == "1":
        hit.append("ENV:NOX_STOP=1")
    return hit


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def _atomic(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp_")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.replace(tmp, path + ".failed_tmp")  # не удаляем, уводим в сторону
        raise


def _json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode("utf-8")


def _check_id(name, what="id"):
    if not isinstance(name, str) or not ID_RE.match(name):
        raise ValueError("недопустимый %s: %r" % (what, name))


def publish_status(root, name, fields, env=None):
    """Пишет state/bus/status/<name>.json. Возвращает (decision, detail)."""
    hits = stop_hits(root, env)
    if hits:
        return "STOP", hits
    _check_id(name, "имя статуса")
    doc = {"name": name, "version": VERSION, "ts": _now()}
    doc.update(fields)
    path = os.path.join(root, "state", "bus", "status", name + ".json")
    _atomic(path, _json_bytes(doc))
    return "PASS", path


def sync_receipts(root, env=None):
    """Копирует JSON-квитанции staging/receipts в state/bus/receipts (по имени, без перезаписи)."""
    hits = stop_hits(root, env)
    if hits:
        return "STOP", hits
    src = os.path.join(root, "staging", "receipts")
    dst = os.path.join(root, "state", "bus", "receipts")
    counts = {"copied": 0, "skipped": 0, "bad": 0}
    if not os.path.isdir(src):
        return "PASS", counts
    for fn in sorted(os.listdir(src)):
        if not fn.endswith(".json") or fn.startswith("."):
            continue
        with open(os.path.join(src, fn), "rb") as f:
            raw = f.read()
        try:
            json.loads(raw.decode("utf-8"))
        except ValueError:
            counts["bad"] += 1
            continue
        dp = os.path.join(dst, fn)
        if os.path.exists(dp):  # имя квитанции содержит sha тела: тот же файл
            counts["skipped"] += 1
            continue
        _atomic(dp, raw)
        counts["copied"] += 1
    return "PASS", counts


def write_letter(root, to, subject, body, env=None):
    """Кладёт письмо в bus/inbox/<to>/<id>.json. Тот же адресат+тема+текст → SKIP."""
    hits = stop_hits(root, env)
    if hits:
        return "STOP", hits
    _check_id(to, "адресат")
    if not isinstance(subject, str) or not subject or len(subject) > 200:
        raise ValueError("тема письма: 1..200 символов")
    if not isinstance(body, str) or len(body.encode("utf-8")) > MAX_BODY:
        raise ValueError("текст письма: пусто или больше 64 КиБ")
    lid = hashlib.sha256(("%s\n%s\n%s" % (to, subject, body)).encode("utf-8")).hexdigest()[:16]
    path = os.path.join(root, "bus", "inbox", to, lid + ".json")
    if os.path.exists(path):
        return "SKIP", path
    doc = {"id": lid, "to": to, "from": "h3-selfloop2", "subject": subject,
           "body": body, "ts": _now(), "delivered": False}
    _atomic(path, _json_bytes(doc))
    return "PASS", path


def main(argv=None):
    ap = argparse.ArgumentParser(description="H3 локальная шина selfloop (state/bus, bus/inbox)")
    ap.add_argument("--root", default=None, help="по умолчанию $NOX_ROOT или /workspace/nox")
    sub = ap.add_subparsers(dest="cmd", required=True)
    st = sub.add_parser("status", help="записать статус: status <имя> k=v ...")
    st.add_argument("name")
    st.add_argument("fields", nargs="*")
    sub.add_parser("sync", help="скопировать квитанции в state/bus/receipts")
    lt = sub.add_parser("letter", help="письмо в bus/inbox")
    lt.add_argument("--to", required=True)
    lt.add_argument("--subject", required=True)
    lt.add_argument("--body-file", required=True)
    a = ap.parse_args(argv)

    root = os.path.realpath(a.root) if a.root else root_of()
    if not os.path.isdir(root):
        print(json.dumps({"decision": "HOLD", "detail": "нет дерева " + root}, ensure_ascii=False))
        return 2
    try:
        if a.cmd == "status":
            fields = {}
            for kv in a.fields:
                if "=" not in kv:
                    raise ValueError("поле должно быть k=v: %r" % kv)
                k, v = kv.split("=", 1)
                if not FIELD_RE.match(k):
                    raise ValueError("недопустимое поле: %r" % k)
                fields[k] = v
            dec, det = publish_status(root, a.name, fields)
        elif a.cmd == "sync":
            dec, det = sync_receipts(root)
        else:
            with open(a.body_file, "r", encoding="utf-8") as f:
                body = f.read()
            dec, det = write_letter(root, a.to, a.subject, body)
    except (ValueError, OSError) as e:
        print(json.dumps({"decision": "FAIL", "detail": str(e)}, ensure_ascii=False))
        return 2
    print(json.dumps({"decision": dec, "detail": det}, ensure_ascii=False))
    return {"PASS": 0, "SKIP": 0, "STOP": 4}.get(dec, 2)


if __name__ == "__main__":
    sys.exit(main())
