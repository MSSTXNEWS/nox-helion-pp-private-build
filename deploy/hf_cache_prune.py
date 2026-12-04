# -*- coding: utf-8 -*-
"""hf_cache_prune: безопасная чистка ТОЛЬКО кэша загрузок HF в tmpfs (NOX_HF_CACHE, по умолч. /dev/shm/nox_cache).
Заменяет прежний рекурсивный rm в load_all_models.sh. Правила:
 - корень кэша обязан быть под /dev/shm (иначе отказ), подкаталоги только hub/ xet/ assets/;
 - удаляются ТОЛЬКО обычные файлы (не симлинки) внутри них через os.unlink, затем пустые каталоги через os.rmdir (снизу вверх);
 - каждый удалённый файл -> строка в манифест state/cache_prune_manifest.tsv (ts, path, bytes); sha не считаем (RAM-кэш, пересоздаваемый, блобы большие);
 - файлы, открытые другим процессом, не трогаем (чтение /proc/*/fd).
Вес моделей (NOX_RAMDIR) не затрагивается."""
import os, sys, time
ROOT = os.path.realpath(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NOX_HF_CACHE", "/dev/shm/nox_cache"))
NOXR = os.environ.get("NOX_ROOT", "/workspace/nox"); MAN = NOXR + "/state/cache_prune_manifest.tsv"
SUB = ("hub", "xet", "assets")
def open_files():
    s = set()
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            for fd in os.listdir("/proc/%s/fd" % pid):
                try: s.add(os.path.realpath("/proc/%s/fd/%s" % (pid, fd)))
                except OSError: pass
        except OSError: pass
    return s
def main():
    if not (ROOT == "/dev/shm" or ROOT.startswith("/dev/shm/")) or ROOT == "/dev/shm": print("отказ: кэш вне /dev/shm или это сам /dev/shm:", ROOT); return 0
    busy = open_files(); n = tot = 0
    try: os.makedirs(os.path.dirname(MAN), exist_ok=True)
    except OSError: pass
    try: m = open(MAN, "a", encoding="utf-8")
    except OSError: m = None
    if m and m.tell() == 0: m.write("ts\tpath\tbytes\n")
    for sub in SUB:
        top = os.path.join(ROOT, sub)
        if os.path.islink(top) or not os.path.isdir(top): continue
        for dp, dn, fn in os.walk(top, topdown=False, followlinks=False):
            for f in fn:
                p = os.path.join(dp, f)
                if os.path.realpath(os.path.dirname(p)).startswith(ROOT + os.sep) is False or p in busy or os.path.realpath(p) in busy: continue
                try: sz = os.lstat(p).st_size; os.unlink(p)
                except OSError: continue
                n += 1; tot += sz
                if m: m.write("%s\t%s\t%d\n" % (time.strftime("%F %T"), p, sz))
            for d in dn:
                try: os.rmdir(os.path.join(dp, d))      # только пустые
                except OSError: pass
        try: os.rmdir(top)
        except OSError: pass
    if m: m.close()
    print("cache prune: %d файлов, %.2f ГБ (манифест %s)" % (n, tot / 1e9, MAN)); return 0
if __name__ == "__main__": sys.exit(main())
