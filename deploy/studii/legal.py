# -*- coding: utf-8 -*-
"""#18 Юр-студия РФ + Испания. ИНСТРУМЕНТ ПОДГОТОВКИ для адвоката — не юридическая консультация, решение за адвокатом.
Guard честности: нормы цитируются ТОЛЬКО из корпуса (state/legal_corpus/{ru,es}/*.txt|*.md); непроверенная ссылка помечается и снимается.
Модули: Corpus (BM25-поиск), guard(), oar_dossier() (подготовка к Oficina de Asilo y Refugio), critic(), asylum_check()."""
import glob, math, os, re, json
from common import ROOT, STATE, ask, sys_msg, hold, trace
CORPUS = STATE + "/legal_corpus"
DISCLAIMER = ("Материал подготовлен инструментом NOX как черновик для адвоката. Не является юридической консультацией; "
              "нормы приведены только из загруженного корпуса; решение и позиция — за адвокатом.")
STUB = "[НУЖЕН ОФИЦИАЛЬНЫЙ ТЕКСТ]"
_tok = lambda t: re.findall(r"[\wёÀ-ÿ]+", t.lower())

class Corpus:
    def __init__(s, jur):
        s.jur = jur; s.docs = []   # (src, chunk)
        try: s.man = json.load(open(f"{CORPUS}/{jur}/_sources.json", encoding="utf-8"))
        except Exception: s.man = {}
        for f in glob.glob(f"{CORPUS}/{jur}/**/*", recursive=True):
            if os.path.isfile(f) and f.lower().endswith((".txt", ".md")):
                t = open(f, encoding="utf-8", errors="ignore").read()
                if STUB in t: continue   # заглушка без официального текста не индексируется (не подтверждает норм)
                for ch in re.split(r"\n\s*\n", t):
                    if len(ch.strip()) > 40: s.docs.append((os.path.basename(f), ch.strip()))
        s.toks = [_tok(c) for _, c in s.docs]; s.N = len(s.docs)
        s.avg = sum(map(len, s.toks)) / s.N if s.N else 1
        s.df = {}
        for t in s.toks:
            for w in set(t): s.df[w] = s.df.get(w, 0) + 1
    def search(s, q, k=5):
        qs = _tok(q); sc = []
        for i, t in enumerate(s.toks):
            tf = {}
            for w in t: tf[w] = tf.get(w, 0) + 1
            v = 0
            for w in qs:
                if w in tf:
                    idf = math.log(1 + (s.N - s.df[w] + .5) / (s.df[w] + .5))
                    v += idf * tf[w] * 2.2 / (tf[w] + 1.2 * (.25 + .75 * len(t) / s.avg))
            if v > 0: sc.append((v, i))
        sc.sort(reverse=True)
        return [dict(src=s.docs[i][0], source=s.man.get(s.docs[i][0], {}).get("source"), text=s.docs[i][1], score=round(v, 3)) for v, i in sc[:k]]
    def has_text(s, frag): return any(frag.lower() in c.lower() for _, c in s.docs)

CITE = re.compile(r"(?:ст\.?|статья|статьи)\s*(\d+(?:\.\d+)?)|(?:art(?:ículo|\.)?)\s*(\d+(?:\.\d+)?)", re.I)
def guard(text, corpus):
    """Проверяет каждую цитату статьи в тексте по корпусу. Нет в корпусе -> помечается [НЕ ПОДТВЕРЖДЕНО КОРПУСОМ]."""
    if corpus.N == 0: return dict(status="HOLD", reason="корпус %s пуст: загрузить нормы в state/legal_corpus/%s/" % (corpus.jur, corpus.jur), text=text, unverified=[m.group(0) for m in CITE.finditer(text)])
    bad = []
    def sub(m):
        num = m.group(1) or m.group(2)
        ok = any(re.search(r"(?:ст\.?|статья|art[íi]?culo|art\.)\s*" + re.escape(num) + r"\b", c, re.I) for _, c in corpus.docs)
        if not ok: bad.append(m.group(0)); return m.group(0) + " [НЕ ПОДТВЕРЖДЕНО КОРПУСОМ]"
        return m.group(0)
    return dict(status="OK" if not bad else "FLAGGED", text=CITE.sub(sub, text), unverified=bad)

def critic(draft, jur, corpus):
    """Критик: структурные проверки (без модели) + LLM-критик (opus) если доступен."""
    g = guard(draft, corpus); issues = []
    if g.get("unverified"): issues.append("Нормы вне корпуса: " + ", ".join(g["unverified"]))
    if not re.search(r"\d{4}|\d{1,2}[./]\d{1,2}[./]\d{2,4}", draft): issues.append("Нет дат — хронология не восстановима.")
    llm = ask("opus", [sys_msg("Ты юридический критик. Не выдумывай норм."), {"role": "user", "content": f"Юрисдикция {jur}. Найди слабые места, противоречия, пробелы в доказательствах (без новых ссылок на нормы):\n{draft}"}], 600)
    return dict(issues=issues, llm_critic=llm, guard=g["status"])

# каноническая копия — legal_corpus_seed/asylum_checklist.md
ASYLUM_CHECKLIST = [  # вопросы для сбора фактов (не нормы); привязка к нормам — только через корпус
    "Кто заявитель (гражданство, дата рождения, семья), когда и как въехал в Испанию?",
    "Хронология событий преследования: даты, места, участники.",
    "Кем (государство/негосударственные акторы) и по какому признаку преследовали (раса, религия, национальность, соц. группа, политические взгляды)?",
    "Обращался ли за защитой в стране происхождения; почему защита недоступна?",
    "Возможность внутренней перемещаемости; почему невозможна.",
    "Доказательства: документы, переписка, медиа, свидетели, справки; что утрачено и почему.",
    "Информация о стране (COI): источники, даты, соответствие личному случаю.",
    "Есть ли ранние заявления/отказы/сроки; какие процессуальные даты уже идут (сверить с адвокатом по корпусу).",
    "Противоречия в рассказе и их объяснение (стресс, травма, перевод).",
]
def asylum_check(facts, corpus_es=None, corpus_ru=None):
    """Проверка кейса на убежище: покрытие чек-листа, выявление пробелов, привязка к корпусу, досье для адвоката."""
    corpus_es = corpus_es or Corpus("es")
    low = facts.lower()
    cover = []
    kw = [["гражданств", "родил", "въех"], ["дата", "год", "числ"], ["преслед", "угроз", "насили"], ["полици", "суд", "обрат", "защит"],
          ["переех", "другой город", "регион"], ["документ", "справк", "свидетел", "фото", "переписк"], ["доклад", "отчёт", "unhcr", "amnesty", "hrw"],
          ["отказ", "заявлени", "срок", "oar", "cear"], ["противореч", "перевод", "травм"]]
    for q, ks in zip(ASYLUM_CHECKLIST, kw):
        cover.append(dict(question=q, covered=any(k in low for k in ks)))
    gaps = [c["question"] for c in cover if not c["covered"]]
    norms = corpus_es.search(facts[:500], 5) if corpus_es.N else []
    out = dict(status="OK", coverage=f"{sum(c['covered'] for c in cover)}/{len(cover)}", gaps=gaps, checklist=cover,
               corpus_hits=norms, corpus_status="ok" if corpus_es.N else "HOLD: корпус es пуст — нормы не подставляются",
               disclaimer=DISCLAIMER)
    trace("legal", dict(kind="asylum_check", coverage=out["coverage"], gaps=len(gaps)))
    return out

def oar_dossier(facts, lang="ru"):
    """Досье под OAR (Oficina de Asilo y Refugio): структурирует факты в разделы для адвоката; перевод RU->ES — через mt-ru-es (HOLD если нет)."""
    chk = asylum_check(facts)
    draft = ask("body", [sys_msg("Ты помощник адвоката по убежищу. Только факты из текста, без выдумок и без ссылок на нормы."),
                         {"role": "user", "content": "Структурируй в разделы: 1 Личные данные 2 Хронология 3 Причины и признак преследования 4 Попытки защиты 5 Доказательства 6 Страна происхождения 7 Пробелы. Факты:\n" + facts}], 1500)
    cr = critic(draft or facts, "es", Corpus("es"))
    return dict(status="OK" if draft else "HOLD", draft=draft, check=chk, critic=cr, disclaimer=DISCLAIMER,
                note=None if draft else "LLM недоступен: выдан только чек-лист пробелов")
