"""Иллюстрации к ответам NOX: (A) диаграмма Mermaid, (B) фото из Wikipedia. stdlib only.
UI (web-live nox-chat.js: marked+DOMPurify, chat-extras.js: ```mermaid) рисует ![alt](https-url) и ```mermaid.
Любая ошибка -> "" (ответ не ломаем). Включается NOX_ILLUSTRATE (по умолчанию 1)."""
import json, os, re, urllib.parse, urllib.request

UA = {"User-Agent": "NOX-HELION/1.0 (illustrate; stdlib)"}
ENABLED = lambda: os.environ.get("NOX_ILLUSTRATE", "1") == "1"

_EXPLICIT_CHART = re.compile(r"(?i)диаграмм|схем[уаы]|график|нарису[йи]|визуализ|в виде (круг|диаграмм)|состав|доля|долей|процент")
_NATURE = re.compile(r"(?i)животн|птиц|рыб[аыу]|насеком|растен|дерев|цвет(ок|ы)|гриб|\bгор[аыу]\b|остров|озер|\bрек[аиу]\b|\bмор[еяю]\b|планет|звезд|галактик|туманност|вулкан|замок|собор|храм|мост\b|башн|динозавр|минерал|водопад|пустын|ледник|коралл|порода|кошк|собак|лошад|волк|медвед|кит\b|акул")
_EXPLICIT_PHOTO = re.compile(r"(?i)как выглядит|покажи|фото|картинк|изображени")
_SKIP = re.compile(r"(?i)```|def |import |sql|код\b|функци|реши|уравнен|переведи|напиши (письмо|текст|стих)|кто так(ой|ая)|биограф")
_PERSON = re.compile(r"(?i)\bborn\b|\(\d{3,4}\s*[–-]|\d{4}\s*[–-]\s*\d{4}|родил|актёр|актер|актрис|политик|певец|певиц|писател|футболист|\bperson\b|actor|actress|politician|singer|footballer|writer|musician|businessman|scientist|painter")

def _pct_count(a):
    return len(re.findall(r"\d+(?:[.,]\d+)?\s*%", a or ""))

def want_illustration(q, answer):
    """-> 'chart' | 'photo' | None. Консервативно: лучше без картинки, чем лишняя."""
    q, a = q or "", answer or ""
    if len(a) < 200 or "```mermaid" in a or "```echarts" in a or "![" in a: return None   # NOX_STYLE_P1
    if _SKIP.search(q): return None
    if _pct_count(a) >= 3 or (_EXPLICIT_CHART.search(q) and re.search(r"\d", a) and len(re.findall(r"(?m)^\s*(?:[-*•]|\d+[.)])\s", a)) >= 3):
        return "chart"
    if _EXPLICIT_PHOTO.search(q) or (_NATURE.search(q) and len(q) < 200):
        return "photo"
    return None

_OK_HEAD = re.compile(r"^(pie|flowchart|graph|mindmap|timeline|xychart-beta)\b")
def make_chart(answer, ask=None, timeout=60):
    """Просит тело выдать mermaid по ответу. -> markdown-блок или ''."""
    try:
        if ask is None:
            from common import ask as ask
        pct = _pct_count(answer) >= 3
        kind = "круговую диаграмму `pie` (подписи и числа из ответа)" if pct else "простую схему `flowchart TD` (до 8 узлов, короткие подписи)"
        msg = [{"role": "system", "content": "Ты рисуешь диаграммы Mermaid. Отвечай ТОЛЬКО блоком ```mermaid ... ``` без пояснений. Используй только факты из текста."},
               {"role": "user", "content": f"Построй {kind} по этому ответу:\n\n{answer[:2500]}"}]
        r = ask("body", msg, max_tokens=500, temp=0.2, timeout=timeout)
        if not r: return ""
        m = re.search(r"```mermaid\s*\n(.*?)```", r, re.S)
        src = (m.group(1) if m else r).strip()
        if not _OK_HEAD.match(src) or len(src) > 1500 or re.search(r"(?i)<|click\s|javascript|%%\{|href", src): return ""
        if src.startswith("pie") and len(re.findall(r'"[^"]+"\s*:\s*\d', src)) < 2: return ""
        return "```mermaid\n" + src + "\n```"
    except Exception:
        return ""

def _get(url, timeout):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return json.load(r)

def _subject(q, ask, timeout=20):
    """Короткое название предмета для поиска (1-4 слова) или '' если человек/неясно."""
    try:
        if ask is None:
            from common import ask as ask
        r = ask("body", [{"role": "system", "content": "Из вопроса выдели ОДИН предмет для поиска фото: название объекта, животного, места или явления (1-4 слова, именительный падеж). Если речь о конкретном человеке, абстракции или фото не нужно — ответь NONE. Только ответ, без пояснений."},
                         {"role": "user", "content": q[:300]}], max_tokens=20, temp=0.1, timeout=timeout)
        r = (r or "").strip().strip('."\'`')
        return "" if (not r or r.upper().startswith("NONE") or len(r) > 60 or "\n" in r) else r
    except Exception:
        return ""

def web_image(query, timeout=6):
    """Лид-картинка статьи Wikipedia (ru, затем en). -> (url, title) или None. Люди отсекаются."""
    q = (query or "").strip()
    if not q or len(q) > 80: return None
    toks = [t[:5].lower() for t in re.findall(r"\w{4,}", q)]
    for lang in ("ru", "en"):
        try:
            u = (f"https://{lang}.wikipedia.org/w/api.php?action=query&format=json&generator=search&gsrlimit=3"
                 f"&gsrsearch={urllib.parse.quote(q)}&prop=pageimages%7Cdescription&piprop=thumbnail&pithumbsize=800&pilimit=3")
            pages = sorted((_get(u, timeout).get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 9))
            for p in pages:
                th = (p.get("thumbnail") or {}).get("source", "")
                title, desc = p.get("title", ""), p.get("description", "") or ""
                if not th.startswith("https://") or not re.search(r"\.(jpe?g|png|webp)(\?|$)", th, re.I): continue
                if _PERSON.search(desc) or _PERSON.search(title): continue
                if toks and not any(t in (title + " " + desc).lower() for t in toks): continue
                return th, title
        except Exception:
            continue
    return None

def make_photo(q, ask=None):
    try:
        s = _subject(q, ask)
        if not s: return ""
        r = web_image(s)
        if not r: return ""
        url, title = r
        alt = re.sub(r"[\[\]()\n]", " ", title)[:80]
        return f"![{alt}]({url})\n\n*{alt} — Wikipedia*"
    except Exception:
        return ""

def illustrate(q, answer, ask=None):
    """-> фрагмент markdown для дописывания к ответу или ''."""
    try:
        if not ENABLED(): return ""
        k = want_illustration(q, answer)
        if k == "chart": return make_chart(answer, ask)
        if k == "photo": return make_photo(q, ask)
    except Exception:
        pass
    return ""
