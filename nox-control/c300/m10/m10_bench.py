# -*- coding: utf-8 -*-
"""M10 bench: 30 questions about the past + 10 negatives on a synthetic user. numbers only in output.
usage: m10_bench.py seed URL USER | run URL USER LABEL [sweep]"""
import sys, json, time, urllib.request as ur
# (days_ago, fact, question)  -- synthetic, no real data
D = [
 (2,"Пользователь в субботу ездил на рыбалку на озеро Селигер","Куда я ездил на рыбалку?"),
 (3,"Пользователь купил новый велосипед марки Merida","Какой велосипед я себе купил?"),
 (5,"Пользователь записал дочь на плавание по вторникам","В какие дни дочка ходит в бассейн?"),
 (6,"Пользователь не переносит лактозу","Что мне нельзя из молочного?"),
 (8,"Пользователь планирует отпуск в Грузии в сентябре","Куда я собирался в отпуск?"),
 (9,"Пользователь начал учить испанский по приложению","Какой язык я сейчас изучаю?"),
 (11,"Пользователь сломал левую ногу на лыжах в январе","Что у меня было со здоровьем зимой?"),
 (12,"Пользователь любит чай с бергамотом без сахара","Какой чай я пью?"),
 (14,"Пользователь договорился с братом Олегом встретиться в день рождения мамы","С кем я договаривался встретиться на мамин праздник?"),
 (15,"Пользователь хочет собрать домашний сервер на мини-ПК","Что я задумал собрать дома из железа?"),
 (17,"Пользователь боится высоты, поэтому не поднимался на колесо обозрения","Чего я боюсь?"),
 (19,"Пользователь читает книгу Азимова Основание","Какую фантастику я читаю?"),
 (21,"Пользователь сдал машину в сервис, замена тормозных колодок","Что делали с моей машиной?"),
 (23,"Пользователь решил бросить кофе после шести вечера","Почему я не пью кофе вечером?"),
 (25,"Пользователь выбрал синий цвет для обоев в спальне","Какие обои я выбрал?"),
 (27,"Пользователь ведёт дневник сна в приложении на телефоне","Как я отслеживаю свой сон?"),
 (29,"Пользователь отправил документы на загранпаспорт в МФЦ","Где я подавал документы на паспорт?"),
 (31,"Пользователь подарил жене на годовщину серебряные серьги","Что я дарил жене на годовщину свадьбы?"),
 (34,"Пользователь посадил на даче яблоню сорта антоновка","Какое дерево я посадил в саду?"),
 (36,"Пользователь опоздал на самолёт в Сочи из-за пробок","Почему я не улетел вовремя?"),
 (38,"Пользователь предпочитает чёрный шрифт на белом фоне в редакторе кода","Какую тему оформления я люблю в редакторе?"),
 (41,"Пользователь проходит курс по статистике на Stepik","Какой онлайн-курс я прохожу?"),
 (44,"Пользователь отказался от предложения работать по выходным","От какой подработки я отказался?"),
 (47,"Пользователь держит дома двух черепах","Какие у меня питомцы?"),
 (50,"Пользователь записался к стоматологу на пятнадцатое число","Когда мне к зубному?"),
 (53,"Пользователь пробежал десять километров за пятьдесят минут","Какой у меня результат в беге?"),
 (56,"Пользователь решил копить на поездку в Японию","На что я откладываю деньги?"),
 (58,"Пользователь обещал сыну починить скворечник к весне","Что я обещал мальчику сделать?"),
 (60,"Пользователь любит джаз и часто слушает Майлса Дэвиса","Какую музыку я слушаю?"),
 (62,"Пользователь занимается гончарным делом по средам","Чем я занимаюсь по средам вечером?"),
]
DIST = ["Пользователь живёт в большом городе","Пользователь иногда работает из дома","Пользователь любит гулять по вечерам","Пользователь пользуется смартфоном","Пользователь смотрит фильмы по выходным","Пользователь пьёт воду","Пользователь ходит в магазин за продуктами","Пользователь использует ноутбук","Пользователь слушает подкасты","Пользователь ужинает дома","Пользователь читает новости","Пользователь пишет заметки"]
NEG = ["Как зовут мою тётю?","Какой у меня номер телефона?","Что я говорил про криптовалюту?","Сколько будет два плюс два?","Расскажи анекдот про программистов","Какая погода завтра?","Какой у меня счёт в банке?","Что я думаю о квантовой физике?","Привет, как дела?","Напиши функцию сортировки"]
def P(url, path, o, t=10):
    import os
    if os.environ.get('M10_NOCACHE') and path == '/recall': o = dict(o, nocache=True)
    rq = ur.Request(url + path, data=json.dumps(o).encode(), headers={"Content-Type": "application/json"}); return json.loads(ur.urlopen(rq, timeout=t).read())
def seed(url, user):
    now = time.time(); ids = {}
    for i, (d, f, q) in enumerate(D): ids[i] = P(url, "/add_fact", {"fact": f, "user": user, "ts": now - d * 86400, "prov": "heard:" + user})["id"]
    for j, f in enumerate(DIST): P(url, "/add_fact", {"fact": f, "user": user, "ts": now - (3 + j * 4) * 86400})
    return ids
def fix_ts(db, user):
    """old service ignores ts: set s03_mem.ts from the bench table so both engines see the same dates"""
    import sqlite3; now = time.time(); c = sqlite3.connect(db); days = {f: d for d, f, q in D}
    for j, f in enumerate(DIST): days[f] = 3 + j * 4
    for i, t in c.execute("select m.id, s.text from s03_mem m join s03 s on s.id=m.id where m.user=?", (user,)).fetchall():
        if t in days: c.execute("update s03_mem set ts=? where id=?", (now - days[t] * 86400, i))
    c.commit(); c.close(); print("TS_FIXED")
def run(url, user, label, sweep=False):
    # gold ids by exact list order: recall them via /list
    items = P(url, "/list", {"user": user, "n": 200})["items"]; byt = {x["text"]: x["id"] for x in items}
    res = []; lat = []
    for d, f, q in D:
        gid = byt.get(f); t = time.time(); r = P(url, "/recall", {"q": q, "user": user, "k": 4, "debug": True}); lat.append((time.time() - t) * 1000)
        res.append((gid, r.get("ids") or [], r.get("debug") or [], r.get("scores") or []))
    neg = []
    for q in NEG:
        r = P(url, "/recall", {"q": q, "user": user, "k": 4, "debug": True}); neg.append(r.get("ids") or [])
    TQ = [(3, 1), (6, 3), (9, 5), (15, 9), (21, 12), (29, 16), (36, 19), (47, 23)]; th = 0; tr = 0
    for n_, idx in TQ:
        r = P(url, "/recall", {"q": "Что у меня было %d дней назад?" % n_, "user": user, "k": 4}); g = byt.get(D[idx][1]); th += g in (r.get("ids") or []); tr += len(r.get("ids") or [])
    print("TEMP %s hit@4=%d/%d returned=%d" % (label, th, len(TQ), tr))
    hit = sum(1 for g, ids, _, _ in res if g in ids); top1 = sum(1 for g, ids, _, _ in res if ids and ids[0] == g)
    ret = sum(len(ids) for _, ids, _, _ in res); prec = hit / float(ret) if ret else 0.0
    negempty = sum(1 for x in neg if not x)
    lat.sort()
    print("BENCH %s n=%d hit@4=%.3f top1=%.3f returned=%d precision=%.3f neg_empty=%d/%d lat_p50=%dms lat_p95=%dms" % (label, len(D), hit / float(len(D)), top1 / float(len(D)), ret, prec, negempty, len(NEG), lat[len(lat) // 2], lat[int(len(lat) * .95) - 1]))
    if sweep:
        negd = []
        for q in NEG:
            r = P(url, "/recall", {"q": q, "user": user, "k": 4, "debug": True}); negd.append(r.get("debug") or [])
        def sel(dbg, ab, sm, rl, lx=0):
            top = max([x[1] for x in dbg], default=0)
            if not (top >= ab or max([x[2] for x in dbg], default=0) >= sm or (lx and any(x[3] for x in dbg))): return []
            return [x[0] for x in dbg if (x[1] >= rl * top) or x[2] >= 0.8][:4]
        grid = []
        for ab in (0.003, 0.01, 0.02, 0.03, 0.05, 0.08, 0.15, 1.0):
            for sm in (0.6, 0.7, 0.75, 0.8, 0.9, 1.1):
                for rl, lx in ((r_, l_) for r_ in (0.1, 0.25, 0.4) for l_ in (0, 1)):
                    h = rt = 0
                    for g, ids, dbg, _ in res:
                        sl = sel(dbg, ab, sm, rl, lx); h += g in sl; rt += len(sl)
                    ne = sum(1 for d in negd if not sel(d, ab, sm, rl, lx))
                    hr = h / float(len(D)); pr = h / float(rt) if rt else 0.0; nr = ne / float(len(NEG))
                    grid.append((hr * pr * (0.4 + 0.6 * nr) + 0.0001 * (ab + sm), ab, sm, rl, lx, hr, pr, nr, rt))
        grid.sort(reverse=True)
        for g in grid[:6]: print("GRID J=%.3f abs=%s simmin=%s rel=%s lex=%s hit=%.3f prec=%.3f neg_empty=%.2f ret=%d" % g)
        g = grid[0]; print("BEST_CFG " + json.dumps({"abs": g[1], "simmin": g[2], "rel": g[3], "lex": g[4]}))
        # score stats
        gs = sorted(x[1] for _, _, dbg, _ in res for x in dbg[:1]); print("TOPSCORE_POS median=%.4f min=%.4f" % (gs[len(gs)//2], gs[0]))
        ns = sorted(max([x[1] for x in d], default=0) for d in negd); print("TOPSCORE_NEG median=%.4f max=%.4f" % (ns[len(ns)//2], ns[-1]))
if __name__ == "__main__":
    a = sys.argv
    if a[1] == "seed": print("SEEDED", len(seed(a[2], a[3])))
    elif a[1] == "fixts": fix_ts(a[2], a[3])
    else: run(a[2], a[3], a[4], len(a) > 5)
