#!/usr/bin/env python3
"""lexicon_core — lexicon.sqlite + препроцессор чисел «словами» RU/ES/EN (EL-17). stdlib only, без внешних num2words.
Таблица entries(term, lang, spoken, stress, gender, glossary_tgt, weight, source, ts), UNIQUE(term,lang):
  spoken — как произнести для TTS (замена слова целиком); stress — слово с ударением (U+0301); gender — m|f|n (нужен русскому
  «одна/один/одно», «две/два»); glossary_tgt — перевод для глоссария Hy-MT3 (:8115); weight — важность для Whisper-bias
  (подсказка <=223 токена; токены оцениваются консервативно: 1 токен ≈ 2.5 символа).
Числа: целые до 10^15 (RU: именительный падеж; род — по записи gender следующего слова, иначе мужской), десятичные, отрицательные,
проценты. Не обрабатываются (остаются как есть): даты/время/телефоны/числа слитно с буквами.
Запуск: lexicon_core.py pre <ru|es|en|auto> "текст" | stats | selftest ; БД: $NOX_ROOT/state/lexicon.sqlite (NOX_LEXICON_DB)
"""
import json, math, os, pathlib, re, sqlite3, sys, time

ROOT = pathlib.Path(os.environ.get("NOX_ROOT", "/workspace/nox"))
DB = pathlib.Path(os.environ.get("NOX_LEXICON_DB", str(ROOT / "state/lexicon.sqlite")))
BIAS_TOKENS = 223
CHARS_PER_TOKEN = 2.5

EN_U = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
EN_T = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
EN_S = ["", "thousand", "million", "billion", "trillion"]


def en_int(n):
    if n < 0: return "minus " + en_int(-n)
    if n < 20: return EN_U[n]
    if n < 100: return EN_T[n // 10] + ("-" + EN_U[n % 10] if n % 10 else "")
    if n < 1000: return EN_U[n // 100] + " hundred" + (" " + en_int(n % 100) if n % 100 else "")
    parts = []; i = 0
    while n:
        n, r = divmod(n, 1000)
        if i >= len(EN_S): raise ValueError("число слишком велико")
        if r: parts.append(en_int(r) + (" " + EN_S[i] if i else ""))
        i += 1
    return " ".join(reversed(parts))


ES_U = ("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte "
        "veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve").split()
ES_T = "_ _ _ treinta cuarenta cincuenta sesenta setenta ochenta noventa".split()
ES_H = "_ ciento doscientos trescientos cuatrocientos quinientos seiscientos setecientos ochocientos novecientos".split()


def _apo(s):
    return re.sub(r"veintiuno$", "veintiún", re.sub(r"\buno$", "un", s))


def _es_lt1000(n):
    if n == 100: return "cien"
    out = []
    if n >= 100: out.append(ES_H[n // 100]); n %= 100
    if n: out.append(ES_U[n] if n < 30 else ES_T[n // 10] + (" y " + ES_U[n % 10] if n % 10 else ""))
    return " ".join(out)


def es_int(n):
    if n == 0: return "cero"
    if n < 0: return "menos " + es_int(-n)
    if n < 1000: return _es_lt1000(n)
    if n < 10 ** 6:
        th, r = divmod(n, 1000)
        return ("mil" if th == 1 else _apo(_es_lt1000(th)) + " mil") + (" " + _es_lt1000(r) if r else "")
    for unit, one, many in ((10 ** 12, "un billón", "billones"), (10 ** 6, "un millón", "millones")):
        if n >= unit:
            m, r = divmod(n, unit)
            if m >= 10 ** 6 and unit == 10 ** 12: raise ValueError("число слишком велико")
            return (one if m == 1 else _apo(es_int(m)) + " " + many) + (" " + es_int(r) if r else "")


RU_U = "ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split()
RU_T = "_ _ двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто".split()
RU_H = "_ сто двести триста четыреста пятьсот шестьсот семьсот восемьсот девятьсот".split()
RU_SCALE = [None, ("тысяча", "тысячи", "тысяч", "f"), ("миллион", "миллиона", "миллионов", "m"), ("миллиард", "миллиарда", "миллиардов", "m"),
            ("триллион", "триллиона", "триллионов", "m")]


def ru_form(n, forms):
    n %= 100
    if 11 <= n <= 19: return forms[2]
    return forms[0] if n % 10 == 1 else forms[1] if 2 <= n % 10 <= 4 else forms[2]


def _ru_unit(n, g):
    if n == 1: return {"m": "один", "f": "одна", "n": "одно"}[g]
    if n == 2: return "две" if g == "f" else "два"
    return RU_U[n]


def _ru_lt1000(n, g="m"):
    out = []
    if n >= 100: out.append(RU_H[n // 100]); n %= 100
    if n >= 20:
        out.append(RU_T[n // 10]); n %= 10
    if n: out.append(_ru_unit(n, g))
    return " ".join(out)


def ru_int(n, g="m"):
    if n < 0: return "минус " + ru_int(-n, g)
    if n == 0: return "ноль"
    parts = []; i = 0
    while n:
        n, r = divmod(n, 1000)
        if i >= len(RU_SCALE): raise ValueError("число слишком велико")
        if r:
            parts.append(_ru_lt1000(r, g) if i == 0 else _ru_lt1000(r, RU_SCALE[i][3]) + " " + ru_form(r, RU_SCALE[i][:3]))
        i += 1
    return " ".join(reversed(parts))


def ru_frac(ip, frac, neg):
    pre = "минус " if neg else ""
    if len(frac) > 3:
        return pre + ru_int(ip) + " запятая " + " ".join(RU_U[int(c)] for c in frac)
    den = [("десятая", "десятых"), ("сотая", "сотых"), ("тысячная", "тысячных")][len(frac) - 1]
    fn = int(frac)
    whole = "целая" if ip % 10 == 1 and ip % 100 != 11 else "целых"
    dn = den[0] if fn % 10 == 1 and fn % 100 != 11 else den[1]
    return "%s%s %s %s %s" % (pre, ru_int(ip, "f"), whole, ru_int(fn, "f"), dn)


def to_words(s, lang, gender="m"):
    m = re.fullmatch(r"(-?)(\d+)(?:[.,](\d+))?", s.strip())
    if not m: raise ValueError("не число: %r" % s)
    neg, ip, fp = m.group(1) == "-", int(m.group(2)), m.group(3)
    if lang == "ru":
        return ru_int(-ip if neg else ip, gender) if fp is None else ru_frac(ip, fp, neg)
    base = ("minus " if lang == "en" else "menos ") * neg + (en_int if lang == "en" else es_int)(ip)
    if fp is None: return base
    if lang == "en": return base + " point " + " ".join(EN_U[int(c)] for c in fp)
    rest = fp.lstrip("0")
    return base + " coma " + " ".join(["cero"] * (len(fp) - len(rest)) + ([es_int(int(rest))] if rest else []))


PCT = {"ru": lambda n, frac: "процента" if frac else ru_form(n, ("процент", "процента", "процентов")), "en": lambda n, frac: "percent", "es": lambda n, frac: "por ciento"}
NUM_RE = re.compile(r"(?<![\w.,/:-])(-?\d{1,15}(?:[.,]\d{1,9})?)(\s?%)?(?![\w/:]|[.,]\d)")
EN_GROUP_RE = re.compile(r"(?<![\w.,])\d{1,3}(?:,\d{3})+(?![\w,]|\.\d)")


def detect_lang(t):
    cyr = len(re.findall(r"[а-яёА-ЯЁ]", t)); lat = len(re.findall(r"[a-zA-Z]", t))
    if cyr > lat: return "ru"
    return "es" if re.search(r"[ñ¿¡áéíóúÑ]", t) else "en"


SCHEMA = """CREATE TABLE IF NOT EXISTS entries(term TEXT NOT NULL, lang TEXT NOT NULL, spoken TEXT, stress TEXT, gender TEXT, glossary_tgt TEXT,
 weight REAL NOT NULL DEFAULT 1, source TEXT, ts INTEGER, UNIQUE(term, lang));
CREATE INDEX IF NOT EXISTS ix_lang_w ON entries(lang, weight DESC);"""


def connect(path=None):
    p = pathlib.Path(path or DB); p.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(p), timeout=10); c.row_factory = sqlite3.Row; c.executescript(SCHEMA); return c


def add(c, term, lang, spoken=None, stress=None, gender=None, glossary_tgt=None, weight=1.0, source="manual"):
    if lang not in ("ru", "es", "en"): raise ValueError("lang")
    if gender not in (None, "m", "f", "n"): raise ValueError("gender")
    if not str(term).strip(): raise ValueError("term")
    c.execute("INSERT INTO entries(term,lang,spoken,stress,gender,glossary_tgt,weight,source,ts) VALUES(?,?,?,?,?,?,?,?,?) "
              "ON CONFLICT(term,lang) DO UPDATE SET spoken=excluded.spoken, stress=excluded.stress, gender=excluded.gender, "
              "glossary_tgt=excluded.glossary_tgt, weight=excluded.weight, source=excluded.source, ts=excluded.ts",
              (str(term).strip(), lang, spoken, stress, gender, glossary_tgt, float(weight), source, int(time.time())))
    c.commit()


def lookup(c, term, lang):
    r = c.execute("SELECT * FROM entries WHERE lower(term)=lower(?) AND lang=?", (term, lang)).fetchone()
    return dict(r) if r else None


def stats(c):
    return {"total": c.execute("SELECT count(*) FROM entries").fetchone()[0],
            "by_lang": {r[0]: r[1] for r in c.execute("SELECT lang, count(*) FROM entries GROUP BY lang")}}


def bias_prompt(c, lang, max_tokens=BIAS_TOKENS):
    out, used = [], 0
    for r in c.execute("SELECT term FROM entries WHERE lang=? ORDER BY weight DESC, term", (lang,)):
        cost = math.ceil((len(r[0]) + 2) / CHARS_PER_TOKEN)
        if used + cost > max_tokens: break
        out.append(r[0]); used += cost
    return {"prompt": ", ".join(out), "terms": len(out), "est_tokens": used, "limit": max_tokens, "est": "chars/2.5"}


def glossary(c, lang, limit=5000):
    return [{"src": r[0], "tgt": r[1]} for r in c.execute(
        "SELECT term, glossary_tgt FROM entries WHERE lang=? AND glossary_tgt IS NOT NULL AND glossary_tgt<>'' ORDER BY weight DESC LIMIT ?", (lang, limit))]


def load_file(c, path, lang=None):
    """JSONL ({term,lang,...}) или TSV (term, spoken, stress, gender, glossary_tgt, weight через TAB). -> число записей."""
    n = 0
    for ln in open(path, encoding="utf-8"):
        ln = ln.rstrip("\n")
        if not ln.strip() or ln.startswith("#"): continue
        if ln.lstrip().startswith("{"):
            d = json.loads(ln); d.setdefault("lang", lang)
            add(c, **{k: v for k, v in d.items() if k in ("term", "lang", "spoken", "stress", "gender", "glossary_tgt", "weight", "source")})
        else:
            f = (ln.split("\t") + [None] * 6)[:6]
            add(c, f[0], lang, f[1] or None, f[2] or None, f[3] or None, f[4] or None, float(f[5] or 1), "file:" + os.path.basename(path))
        n += 1
    return n


def preprocess(text, lang="auto", c=None):
    lang = detect_lang(text) if lang == "auto" else lang
    if lang not in ("ru", "es", "en"): raise ValueError("lang")
    if c is not None:
        for t, sp in c.execute("SELECT term, spoken FROM entries WHERE lang=? AND spoken IS NOT NULL AND spoken<>'' ORDER BY length(term) DESC", (lang,)).fetchall():
            text = re.sub(r"(?<!\w)%s(?!\w)" % re.escape(t), lambda m, sp=sp: sp, text, flags=re.I)
    if lang == "en": text = EN_GROUP_RE.sub(lambda m: m.group(0).replace(",", ""), text)

    def nxt_gender(rest):
        w = re.match(r"\s*([A-Za-zА-Яа-яЁё]+)", rest)
        if not (w and c is not None): return "m"
        word = w.group(1); r = lookup(c, word, lang)
        if r is None and lang == "ru" and len(word) > 4:  # словоформа: ищем лемму по основе (минуты -> минута)
            r = c.execute("SELECT * FROM entries WHERE lang='ru' AND gender IS NOT NULL AND lower(term) LIKE ? ESCAPE '\\' ORDER BY length(term) LIMIT 1",
                          (word[:-1].lower().replace("%", "\\%").replace("_", "\\_") + "%",)).fetchone()
            r = dict(r) if r else None
        return (r or {}).get("gender") or "m"

    def rep(m):
        num, pct = m.group(1), m.group(2)
        try:
            frac = bool(re.search(r"[.,]", num))
            w = to_words(num, lang, nxt_gender(text[m.end():]) if lang == "ru" and not pct else "m")
            if pct: w += " " + PCT[lang](abs(int(re.match(r"-?(\d+)", num).group(1))), frac)
            return w
        except ValueError:
            return m.group(0)
    return NUM_RE.sub(rep, text)


def selftest():
    cases = [("ru", "0", "ноль"), ("ru", "21", "двадцать один"), ("ru", "2000", "две тысячи"), ("ru", "1001", "одна тысяча один"),
             ("ru", "1000000", "один миллион"), ("ru", "12345", "двенадцать тысяч триста сорок пять"), ("ru", "-5", "минус пять"),
             ("ru", "3,14", "три целых четырнадцать сотых"), ("ru", "1,5", "одна целая пять десятых"), ("ru", "0,01", "ноль целых одна сотая"),
             ("en", "0", "zero"), ("en", "115", "one hundred fifteen"), ("en", "1002003", "one million two thousand three"), ("en", "3.14", "three point one four"),
             ("es", "0", "cero"), ("es", "21", "veintiuno"), ("es", "31000", "treinta y un mil"), ("es", "100", "cien"), ("es", "101", "ciento uno"),
             ("es", "1000", "mil"), ("es", "2500000", "dos millones quinientos mil"), ("es", "3,05", "tres coma cero cinco"), ("es", "21000", "veintiún mil")]
    bad = [(l, n, to_words(n, l), w) for l, n, w in cases if to_words(n, l) != w]
    assert not bad, bad
    return {"selftest": "ok", "cases": len(cases)}


if __name__ == "__main__":
    a = sys.argv[1:] or ["stats"]
    if a[0] == "pre": print(preprocess(a[2], a[1], connect() if DB.exists() else None))
    elif a[0] == "stats": print(json.dumps(stats(connect()), ensure_ascii=False))
    elif a[0] == "selftest": print(json.dumps(selftest()))
    else: sys.exit("usage: pre <ru|es|en|auto> TEXT | stats | selftest")
