#!/usr/bin/env python3
"""Как участнику экосистемы подключиться к K1. Без ключей: нужен свой уже выданный доступ к Диску или репозиторию.
Команды sh K1 принимает только от действующего лидера, остальным отвечает SH_REJECTED_SINGLE_LEADER. Это не обходить.
  python3 k1_connect.py gem <тег> <файл-команды>              блок для своего слота GEM_BRIDGE_IN (Gemini)
  python3 k1_connect.py git <тег> <сек> <файл-команды> <клон>  запись в nox-control/k1ch/inbox.json, ветка claude/k1-inbox
"""
import json, subprocess, sys, time
RESULTS = "Диск, папка 1uocEL27qSheNOS5KXT_-z0HlYDE4TrHQ: res_<id>.json (ответ), hub_hb.json и hb.json (пульс)"
BUS = "Диск: 03_BUS 1qIc7A6T-dcU2Gvo_dGPQEkg6_3CQLRnH, INBOX 1LUncMbHw7jA9uJGx3VX5M1y3ZagvnQZe (K1 их, по анализу, пока не читает)"

def gem_block(tag, cmd, timeout=120):
    i = "%s-%d" % (tag, time.time())
    return i, "=== GEM_CMD_START ===\nID: %s\nTIMEOUT: %d\nCMD: %s\n=== GEM_CMD_END ===" % (i, timeout, cmd.strip())

def git_send(tag, timeout, cmd, clone):
    g = lambda *a: subprocess.run(["git", "-C", clone, *a], check=True, capture_output=True, text=True)
    g("fetch", "-q", "--depth=1", "origin", "claude/k1-inbox"); g("checkout", "-q", "--detach", "FETCH_HEAD")
    p = clone + "/nox-control/k1ch/inbox.json"
    d = json.load(open(p)); l = d if isinstance(d, list) else d["cmds"]
    i = "k1w-%s-%d" % (tag, time.time())
    l.append({"id": i, "type": "sh", "timeout": timeout, "ts": int(time.time()), "cmd": cmd})
    json.dump(d, open(p, "w"), ensure_ascii=False, indent=1)
    g("commit", "-qam", "cmd-" + tag); g("push", "-q", "origin", "HEAD:claude/k1-inbox")
    return i

if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "gem": print(gem_block(a[1], open(a[2]).read())[1])
    elif len(a) == 5 and a[0] == "git": print(git_send(a[1], int(a[2]), open(a[3]).read(), a[4]))
    else: sys.exit(__doc__ + "\nОтветы: " + RESULTS + "\nШина: " + BUS)
