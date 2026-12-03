"""Owner-scoped choices and reversible learning from local receipts."""
import contextlib
import hashlib
import re
import sqlite3

STYLES = ("explore", "combine", "refine")
_CREATIVE = re.compile(r"придум|сочини|изобрет|выбери сам|творческ|elige tú|inventa|imagina", re.I)
_RATES = re.compile(r"общ\w* (?:дол\w*|процент\w*)|совокупн\w* дол\w*|(?:tasa|porcentaje|proporción) (?:global|total)", re.I)
_FEEDBACK = re.compile(r"(?:оценка выбора|valoración)\s+#(\d{1,15})\s*:\s*(лучше|хуже|mejor|peor)(?:\s*[,.—–-]\s*(.{1,240}))?[.!]?", re.I)
_TOGGLE = {"приостанови обучение общей доле": 0, "возобнови обучение общей доле": 1,
           "pausa el aprendizaje de proporciones": 0, "reanuda el aprendizaje de proporciones": 1}
CREATIVE_INSTRUCTION = (
    ' Для творческой задачи добавь choice с options (2–3 разных способа, у каждого style из '
    'explore/combine/refine и text с конкретной идеей), selected (style выбранного), criterion '
    '(критерий выбора), tradeoff (почему принял именно этот компромисс). '
    'Прежние оценки владельца влияют на выбор. Новый запрос и факты важнее привычки. '
    'Предложи идею, которую тело сможет воплотить в ответе. Не заявляй авторство уже известных вещей.')


def is_creative(question):
    # Only an instruction outside quoted material may open the creative route.
    plain = re.sub(r'«[^»]*(?:»|$)|“[^”]*(?:”|$)|"[^"]*(?:"|$)|‘[^’]*(?:’|$)|' + "'[^']*(?:'|$)", " ", question)
    if re.search(r"\b(?:не (?:надо |нужно |стоит )?(?:придум|сочин|изобрет|выбира|придумыва|фантазир)|no (?:invent|imagin|elij)|без (?:вымысла|фантазии)|только проверенн)", plain, re.I):
        return False
    return bool(_CREATIVE.search(plain))


def _text(value, limit):
    return isinstance(value, str) and 2 <= len(value.strip()) <= limit


def validate(value):
    if not isinstance(value, dict):
        return None
    options = value.get("options")
    if not isinstance(options, list) or not 2 <= len(options) <= 3:
        return None
    clean = {}
    for option in options:
        if not isinstance(option, dict) or not _text(option.get("text"), 360):
            return None
        style = option.get("style")
        if not isinstance(style, str) or style not in STYLES or style in clean:
            return None
        idea = option["text"].strip()
        if re.sub(r"\W+", "", idea.casefold()) in {re.sub(r"\W+", "", x.casefold()) for x in clean.values()}:
            return None
        clean[style] = idea
    selected = value.get("selected")
    if not isinstance(selected, str) or selected not in clean:
        return None
    if not all(_text(value.get(key), 300) for key in ("criterion", "tradeoff")):
        return None
    return {"options": clean, "selected": selected, "idea": clean[selected],
            "criterion": value["criterion"].strip(), "tradeoff": value["tradeoff"].strip()}


def state(root):
    path = root / "holder_episodes.db"
    empty = {"methods": [], "rate_examples": 0, "rate_active": False, "paused": False}
    if not path.exists():
        return empty
    with contextlib.closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        names = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "choice_rating" in names:
            for style, count, net, ref in db.execute(
                    "SELECT style,count(*),sum(rating),max(event) FROM choice_rating GROUP BY style ORDER BY sum(rating) DESC,style"):
                reason = db.execute("SELECT reason FROM choice_rating WHERE event=?", (ref,)).fetchone()
                empty["methods"].append({"style": style, "rated_episodes": count, "net": net,
                                         "preferred": count >= 2 and net >= 2, "last_event": ref,
                                         "owner_reason": reason[0] if reason else None})
        if "rate_example" in names:
            empty["rate_examples"] = db.execute("SELECT count(*) FROM rate_example").fetchone()[0]
        if "learning_control" in names:
            switch = db.execute("SELECT enabled FROM learning_control WHERE name='rates'").fetchone()
            empty["paused"] = bool(switch and not switch[0])
        empty["rate_active"] = empty["rate_examples"] >= 2 and not empty["paused"]
    return empty


def acquired_check(q, root):
    if not _RATES.search(q) or not re.search(r"\d+\s+(?:из|de)\s+\d+", q, re.I):
        return None
    return {"kind": "pool_rates"} if state(root)["rate_active"] else None


def record(db, event, q, view):
    """Called inside the same transaction as an episode. Re-rating replaces one vote."""
    choice = view.get("choice")
    if choice:
        db.execute("CREATE TABLE IF NOT EXISTS creative_decision(episode INTEGER PRIMARY KEY,style TEXT NOT NULL)")
        db.execute("INSERT INTO creative_decision VALUES(?,?)", (event, choice["selected"]))
    rating = _FEEDBACK.fullmatch(q.strip())
    if rating:
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        decision = db.execute("SELECT style FROM creative_decision WHERE episode=?", (int(rating[1]),)).fetchone() if "creative_decision" in tables else None
        if decision:
            db.execute("CREATE TABLE IF NOT EXISTS choice_rating(episode INTEGER PRIMARY KEY,style TEXT NOT NULL,rating INTEGER NOT NULL,event INTEGER NOT NULL,reason TEXT)")
            db.execute("INSERT OR REPLACE INTO choice_rating VALUES(?,?,?,?,?)",
                       (int(rating[1]), decision[0], 1 if rating[2].casefold() in ("лучше","mejor") else -1, event, rating[3]))
    if q.strip().casefold() in _TOGGLE:
        db.execute("CREATE TABLE IF NOT EXISTS learning_control(name TEXT PRIMARY KEY,enabled INTEGER NOT NULL)")
        db.execute("INSERT OR REPLACE INTO learning_control VALUES('rates',?)", (_TOGGLE[q.strip().casefold()],))
    check = view.get("check") or {}
    if check.get("kind") == "pool_rates" and check.get("status") == "computed" and view.get("check_reviewed"):
        control = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='learning_control'").fetchone()
        if control and db.execute("SELECT 1 FROM learning_control WHERE name='rates' AND enabled=0").fetchone():
            return
        from holder_checks import check as verify
        if check == verify({"kind":"pool_rates"}, q, []):
            # Different wording, order or replay of the same counts is a single example.
            pairs = sorted((int(a), int(b)) for a,b in check["operands"])
            digest = hashlib.sha256(repr(pairs).encode()).hexdigest()
            db.execute("CREATE TABLE IF NOT EXISTS rate_example(digest TEXT PRIMARY KEY,event INTEGER NOT NULL)")
            db.execute("INSERT OR IGNORE INTO rate_example VALUES(?,?)", (digest,event))
