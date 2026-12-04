#!/usr/bin/env python3
"""Пересчитать revision (md5[:12]) в precache-манифесте sw.js для изменённых файлов и добавить новые.
Без этого сервис-воркер продолжит отдавать СТАРЫЕ закэшированные src/chat.css и т.п. после переключения на redesign.
Использование: python3 tools/update-sw-revisions.py src/cards.js src/cards.css src/chat.css ..."""
import hashlib, re, sys, os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); p = os.path.join(root, 'sw.js'); s = open(p, encoding='utf-8').read()
for f in sys.argv[1:]:
    h = hashlib.md5(open(os.path.join(root, f), 'rb').read()).hexdigest()[:12]
    pat = re.compile(r'(\{"url":"%s","revision":")[0-9a-f]+("\})' % re.escape(f))
    if pat.search(s): s = pat.sub(lambda m: m.group(1) + h + m.group(2), s, 1); print('upd', f, h)
    else:
        i = s.index('{"url":"src/chat.css"'); s = s[:i] + '{"url":"%s","revision":"%s"},' % (f, h) + s[i:]; print('add', f, h)
open(p, 'w', encoding='utf-8').write(s)
