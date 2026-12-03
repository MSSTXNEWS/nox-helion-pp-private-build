"""One offline, owner-enabled HTML prototype per local night, with explicit review."""

import argparse
import contextlib
from datetime import datetime, timezone
import fcntl
import hashlib
import html
import json
import math
import os
from pathlib import Path
import sqlite3
import tempfile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

STYLES = {"overview": "Обзор", "focus": "Фокус", "timeline": "Хронология"}
MOOD = "ожидает просмотра"
LABELS = {
    "workload": "Нагрузка",
    "progress": "Доля закрытых задач",
    "event_density": "Активность за сутки",
}


def paths(root=None):
    base = Path(root or os.environ.get("NOX_ROOT", "/workspace/nox")) / "state"
    return base / "night_studio.sqlite3", base / "night_studio"


def local_time(now=None):
    zone = ZoneInfo(os.getenv("NOX_NIGHT_TZ") or "Europe/Moscow")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must include its time zone")
    return now.astimezone(zone)


def database(path):
    return sqlite3.connect(path, timeout=3)


def set_enabled(enabled, root=None):
    if type(enabled) is not bool:
        return {"status": "invalid_switch"}
    dbpath, _ = paths(root)
    dbpath.parent.mkdir(parents=True, exist_ok=True)
    with contextlib.closing(database(dbpath)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS preference (id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER NOT NULL)"
        )
        db.execute("""CREATE TABLE IF NOT EXISTS project (
            id TEXT PRIMARY KEY, night TEXT NOT NULL UNIQUE, created TEXT NOT NULL, style TEXT NOT NULL,
            features TEXT NOT NULL, prediction TEXT NOT NULL, brief TEXT NOT NULL, source TEXT NOT NULL,
            body BLOB NOT NULL, sha256 TEXT NOT NULL, reviewed INTEGER NOT NULL DEFAULT 0, rating INTEGER)""")
        db.execute(
            "CREATE TABLE IF NOT EXISTS deferred (night TEXT PRIMARY KEY, prediction TEXT NOT NULL)"
        )
        db.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS one_open_night ON project(reviewed) WHERE reviewed=0"
        )
        db.execute("INSERT OR REPLACE INTO preference VALUES(1,?)", (int(enabled),))
    return {"status": "enabled" if enabled else "disabled", "enabled": enabled}


def _enabled(db):
    row = db.execute("SELECT enabled FROM preference WHERE id=1").fetchone()
    return bool(row and row[0])


def _card(row):
    if not row:
        return None
    pid, night, style, data, digest, source, reviewed, rating = row
    brief = json.loads(data)
    return {
        "id": pid,
        "night": night,
        "style": style,
        "title": brief["title"],
        "sha256": digest,
        "source": source,
        "mood": "оценка получена" if reviewed else MOOD,
        "rating": rating,
    }


CARD = "SELECT id,night,style,brief,sha256,source,reviewed,rating FROM project"


def status(root=None):
    dbpath, _ = paths(root)
    if not dbpath.exists():
        return {"status": "disabled", "enabled": False, "open": None, "last": None}
    with contextlib.closing(database(dbpath)) as db:
        previous = None
        if db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='night_pass'"
        ).fetchone():
            row = db.execute(
                "SELECT report FROM night_pass WHERE report IS NOT NULL ORDER BY night DESC LIMIT 1"
            ).fetchone()
            previous = json.loads(row[0]) if row else None
        return {
            "last_night": previous,
            "status": "enabled" if _enabled(db) else "disabled",
            "enabled": _enabled(db),
            "open": _card(db.execute(CARD + " WHERE reviewed=0").fetchone()),
            "last": _card(db.execute(CARD + " ORDER BY night DESC LIMIT 1").fetchone()),
        }


def measured_features(state, stamp):
    features = {key: None for key in LABELS}
    try:
        values = json.loads((state / "nox_work.json").read_text(encoding="utf-8"))
        opened = values.get("open", values.get("zadachi_open"))
        done = values.get("done", values.get("zadachi_done"))
        if isinstance(opened, list) and isinstance(done, list):
            features["workload"] = min(len(opened) / 20, 1.0)
            if opened or done:
                features["progress"] = len(done) / (len(opened) + len(done))
    except (OSError, ValueError, AttributeError):
        pass
    history = state / "holder_episodes.db"
    if history.exists():
        try:
            with contextlib.closing(
                sqlite3.connect(
                    history.resolve().as_uri() + "?mode=ro", uri=True, timeout=1
                )
            ) as db:
                n = db.execute(
                    "SELECT count(*) FROM episode WHERE ts BETWEEN ? AND ?",
                    (stamp - 86400, stamp),
                ).fetchone()[0]
                features["event_density"] = min(n / 24, 1.0)
        except (OSError, sqlite3.Error):
            pass
    return features


def _brief(features, style, provider):
    fallback = {
        "title": "Панель ночных проектов",
        "summary": "Проверьте макет в трёх режимах и отметьте, что подходит для следующей версии.",
        "next_step": "Переключите режим, выберите задачу проверки и сохраните заметку.",
        "refs": [],
    }
    if provider is None:
        try:
            from supercontext import ask_holder

            provider = ask_holder
        except ImportError:
            return fallback, "local_template"
    facts = {"feature:" + k: v for k, v in features.items() if v is not None}
    if not facts:
        return fallback, "local_template"
    try:
        instructions = (
            "Подготовь по-русски краткий бриф интерфейса ночной студии. Верни один JSON "
            "с title, summary, next_step и refs из предоставленных ID. Только текст для владельца. "
            "Не придумывай показатели, сделанные действия и оценки пользователей."
        )
        raw, via = provider(
            [
                {"role": "system", "content": instructions},
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "prototype": "панель ночных проектов",
                            "layout": style,
                            "facts": facts,
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            max_tokens=240,
            timeout=6,
        )
        if via != "ctx-14b-1m":
            return fallback, "local_template"
        value = json.loads(raw)
        refs = value.get("refs")
        if (
            not isinstance(refs, list)
            or not 1 <= len(refs) <= len(facts)
            or any(not isinstance(x, str) or x not in facts for x in refs)
        ):
            return fallback, "local_template"
        for key, limit in {"title": 72, "summary": 280, "next_step": 220}.items():
            if (
                not isinstance(value.get(key), str)
                or not 2 <= len(value[key].strip()) <= limit
            ):
                return fallback, "local_template"
        return {k: value[k] for k in fallback}, "ctx-14b-1m"
    except (TypeError, ValueError, AttributeError, OSError, RuntimeError):
        return fallback, "local_template"


def _ratings(db):
    rows = db.execute(
        "SELECT id,style,features,rating FROM project WHERE rating IS NOT NULL ORDER BY night"
    )
    return [
        {"id": i, "style": s, "features": json.loads(f), "rating": r}
        for i, s, f, r in rows
    ]


def review(project_id, score, root=None):
    if score is not None and (type(score) is not int or not 1 <= score <= 5):
        return {"status": "invalid_rating"}
    dbpath, _ = paths(root)
    if not dbpath.exists() or not isinstance(project_id, str):
        return {"status": "unknown_project"}
    from night_preference import choose

    with contextlib.closing(database(dbpath)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT features,rating,reviewed,body,sha256 FROM project WHERE id=?",
            (project_id,),
        ).fetchone()
        if not row:
            return {"status": "unknown_project"}
        if score is not None and (
            not isinstance(row[3], bytes)
            or hashlib.sha256(row[3]).hexdigest() != row[4]
        ):
            return {"status": "artifact_unverified", "id": project_id}
        if score is None and row[1] is None:
            return {"status": "no_rating", "id": project_id}
        features = json.loads(row[0])
        before = choose(features, _ratings(db))
        db.execute(
            "UPDATE project SET rating=?, reviewed=1 WHERE id=?", (score, project_id)
        )
        after = choose(features, _ratings(db))
    return {
        "status": "rating_removed" if score is None else "rated",
        "id": project_id,
        "rating": score,
        "before": before,
        "after": after,
    }


def artifact(project_id, root=None):
    dbpath, directory = paths(root)
    if not dbpath.exists() or not isinstance(project_id, str):
        return None
    with contextlib.closing(database(dbpath)) as db:
        row = db.execute(
            "SELECT body,sha256 FROM project WHERE id=?", (project_id,)
        ).fetchone()
    if not row:
        return None
    body, digest = row
    if not isinstance(body, bytes) or hashlib.sha256(body).hexdigest() != digest:
        return None
    directory.mkdir(parents=True, exist_ok=True)
    # The path comes from the archived content hash, never from a user-supplied name.
    target = directory / (digest + ".html")
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
        return target
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    return target


def tick(root=None, now=None, *, features=None, brief_provider=None):
    dbpath, folder = paths(root)
    if not dbpath.exists():
        return {"status": "disabled"}
    try:
        when = local_time(now)
    except (ValueError, ZoneInfoNotFoundError):
        return {"status": "invalid_time_zone"}
    if not 1 <= when.hour < 6:
        return {"status": "outside_hours"}
    with contextlib.closing(database(dbpath)) as db:
        if not _enabled(db):
            return {"status": "disabled"}
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "generate.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return {"status": "busy"}
        with contextlib.closing(database(dbpath)) as db:
            open_card = _card(db.execute(CARD + " WHERE reviewed=0").fetchone())
            if open_card:
                path = artifact(open_card["id"], root)
                return {
                    "status": "awaiting_review",
                    "project": open_card,
                    "path": str(path) if path else None,
                }
            night = when.date().isoformat()
            deferred = db.execute(
                "SELECT prediction FROM deferred WHERE night=?", (night,)
            ).fetchone()
            if deferred:
                return {
                    "status": "deferred_low_reward",
                    "night": night,
                    "prediction": json.loads(deferred[0]),
                }
            if db.execute("SELECT 1 FROM project WHERE night=?", (night,)).fetchone():
                return {"status": "already_generated", "night": night}
            from night_preference import choose

            metrics = (
                measured_features(dbpath.parent, when.timestamp())
                if features is None
                else dict(features)
            )
            if set(metrics) - set(LABELS) or any(
                v is not None
                and (
                    isinstance(v, bool)
                    or not isinstance(v, (int, float))
                    or not math.isfinite(v)
                    or not 0 <= v <= 1
                )
                for v in metrics.values()
            ):
                return {"status": "invalid_features"}
            metrics = {k: metrics.get(k) for k in LABELS}
            decision = choose(metrics, _ratings(db))
            predictions = decision["predictions"]
            # In the model's scale one reward unit equals two rating points. This
            # conservative margin is an operating rule, not a calibrated confidence interval.
            weak = all(
                p["n"] >= 8
                and p["uncertainty"] <= 0.35
                and p["expected_rating"] + 4 * p["uncertainty"] < 2.5
                for p in predictions.values()
            )
            if weak and all(value is not None for value in metrics.values()):
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    if not _enabled(db):
                        return {"status": "disabled"}
                    db.execute(
                        "INSERT INTO deferred(night,prediction) VALUES(?,?)",
                        (night, json.dumps(decision)),
                    )
                return {
                    "status": "deferred_low_reward",
                    "night": night,
                    "prediction": decision,
                }
            style = decision["style"]
            brief, source = _brief(metrics, style, brief_provider)
            pid = "night-" + night
            body = render(pid, night, style, metrics, brief, source).encode()
            digest = hashlib.sha256(body).hexdigest()
            with db:
                db.execute("BEGIN IMMEDIATE")
                if not _enabled(db):
                    return {"status": "disabled"}
                db.execute(
                    "INSERT INTO project(id,night,created,style,features,prediction,brief,source,body,sha256) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (
                        pid,
                        night,
                        when.isoformat(),
                        style,
                        json.dumps(metrics),
                        json.dumps(decision),
                        json.dumps(brief, ensure_ascii=False),
                        source,
                        body,
                        digest,
                    ),
                )
    path = artifact(pid, root)
    return {
        "status": "created",
        "project": status(root)["last"],
        "path": str(path) if path else None,
        "prediction": decision,
        "features": metrics,
    }


def render(pid, night, style, features, brief, source):
    labels = {
        "overview": "Просмотр всех разделов",
        "focus": "Одна задача за раз",
        "timeline": "Порядок проверки",
    }
    metric_list = "".join(
        f"<li><span>{title}</span><strong>{round(features[k] * 100)}%</strong></li>"
        if features[k] is not None
        else f"<li><span>{title}</span><strong>нет замера</strong></li>"
        for k, title in LABELS.items()
    )
    buttons = "".join(
        f'<button data-mode="{k}" aria-pressed="{str(k == style).lower()}" title="{labels[k]}">{name}</button>'
        for k, name in STYLES.items()
    )
    vals = {
        "TITLE": html.escape(brief["title"]),
        "SUMMARY": html.escape(brief["summary"]),
        "NEXT": html.escape(brief["next_step"]),
        "NIGHT": html.escape(night),
        "SOURCE": "Бриф держателя" if source == "ctx-14b-1m" else "Локальный бриф",
        "STYLE": style,
        "TABS": buttons,
        "METRICS": metric_list,
        "ID": html.escape(pid),
    }
    import re

    return re.sub(r"@@([A-Z]+)@@", lambda m: vals[m[1]], PAGE)


PAGE = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<title>@@TITLE@@ · NOX</title>
<style>
*{box-sizing:border-box} :root{color-scheme:dark;--ink:#f0efdf;--muted:#b0b5ab;--line:#404940;--bg:#121913;--panel:#1b251c;--accent:#d1f783;--warm:#ebcc9b}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 'Inter','Arial',sans-serif}
main,header,footer{width:min(1080px,calc(100% - 64px));margin:auto}
header{display:flex;justify-content:space-between;align-items:center;padding:26px 0;border-bottom:1px solid var(--line);font-size:.91rem;color:var(--muted)}
header strong{color:var(--ink);font-weight:700;letter-spacing:.08em}header strong:before{content:'';display:inline-block;width:10px;height:10px;background:var(--accent);margin-right:11px}
.intro{padding:clamp(40px,8vw,90px) 0 35px;max-width:860px}
h1{font:500 clamp(2.9rem,7vw,5.8rem)/1.02 Georgia,'Times New Roman',serif;letter-spacing:-.05em;margin:12px 0 20px;overflow-wrap:anywhere}
h2{font:500 clamp(1.5rem,2.4vw,2.05rem)/1.18 Georgia,serif;margin:0 0 17px}
.intro p{color:var(--muted);font-size:1.1rem;max-width:62ch;margin:0}
.tag{color:var(--accent);font-weight:600;font-size:.85rem}
nav{display:flex;gap:4px;border-bottom:1px solid var(--line);padding-bottom:14px;flex-wrap:wrap}
button{color:var(--ink);border:1px solid var(--line);background:transparent;font:inherit;cursor:pointer;border-radius:6px;padding:.48em .88em}
button:hover{border-color:var(--accent)}button[aria-pressed=true],button.primary{color:#1d2b09;background:var(--accent);border-color:var(--accent)}
button:focus-visible,:is(input,textarea):focus-visible{outline:3px solid var(--warm);outline-offset:3px}
.grid{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(260px,1fr);gap:16px;margin:18px 0 30px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:13px;padding:clamp(18px,3vw,32px);min-width:0;overflow-wrap:anywhere}
.card p{color:var(--muted)}.tasks{grid-row:span 2}.tasks h2,.metrics h2,.notes h2{color:var(--ink)}
.filters{display:flex;flex-wrap:wrap;gap:6px;margin:1rem 0;font-size:.85rem}
.todo{display:flex;gap:12px;padding:14px 0;border-top:1px solid var(--line);align-items:start;cursor:pointer}
.todo[hidden]{display:none}.todo:has(input:checked) span{text-decoration:line-through;color:var(--muted)}
input[type=checkbox]{accent-color:var(--accent);width:18px;height:18px;flex:none;margin:4px 0}
ul{padding:0;margin:0;list-style:none}.metrics li{display:flex;justify-content:space-between;gap:12px;border-top:1px solid var(--line);padding:6px 0}.metrics li span{color:var(--muted)}
.progress{font-size:.88rem;color:var(--accent)}.notes textarea{resize:vertical;width:100%;min-height:75px;border-radius:5px;background:var(--bg);padding:10px;border:1px solid var(--line);color:var(--ink);font:inherit}
.notes button{margin-top:8px}.saved{display:block;margin-top:6px;color:var(--muted);min-height:1.4em;font-size:.82rem}
[data-layout=focus] .grid{grid-template-columns:minmax(0,1.8fr) minmax(220px,.9fr)}[data-layout=focus] .tasks{border-color:#afcf72}
[data-layout=focus] .todo:first-of-type{font-size:1.12em}[data-layout=timeline] .grid{display:flex;flex-direction:column;border-left:2px solid #92ad65;padding-left:clamp(12px,2vw,28px)}
[data-layout=timeline] .todo{border:0;border-left:2px solid var(--line);padding:9px 12px;margin:5px 0}
footer{display:flex;justify-content:space-between;color:var(--muted);font-size:.86rem;gap:12px;border-top:1px solid var(--line);padding:16px 0 40px}
@media(max-width:700px){main,header,footer{width:calc(100% - 32px)}.grid,[data-layout=focus] .grid{display:flex;flex-direction:column}.intro{padding-top:46px}header,footer{align-items:flex-start;flex-wrap:wrap}nav button{flex:1}.card{padding:18px}}
@media(prefers-reduced-motion:no-preference){button{transition:background .12s,border-color .12s}}
</style></head>
<body data-layout="@@STYLE@@" data-project="@@ID@@"><header><strong>NOX</strong><span>Ночная студия · <time>@@NIGHT@@</time></span></header><main>
<div class="intro"><span class="tag">Автономный черновик · Ожидает просмотра</span><h1>@@TITLE@@</h1><p>@@SUMMARY@@</p></div>
<nav aria-label="Режим панели">@@TABS@@</nav>
<section class="grid" aria-label="Рабочая панель">
<article class="card tasks"><h2>Проверка проекта</h2><p>@@NEXT@@</p>
<div class="progress" id="progress" aria-live="polite"></div>
<div class="filters" role="group" aria-label="Фильтр задач"><button data-filter="all" aria-pressed="true">Все</button><button data-filter="open" aria-pressed="false">Открытые</button><button data-filter="done" aria-pressed="false">Готовые</button></div>
<label class="todo"><input type="checkbox" data-task="layout"><span>Посмотреть макет в разных режимах</span></label>
<label class="todo"><input type="checkbox" data-task="focus"><span>Проверить, что главное видно сразу</span></label>
<label class="todo"><input type="checkbox" data-task="feedback"><span>Записать предложение к следующей версии</span></label>
<p id="empty" hidden>В этой группе пока нет задач.</p></article>
<article class="card metrics"><h2>Данные проекта</h2><ul>@@METRICS@@</ul></article>
<article class="card notes"><h2><label for="note">Заметка к просмотру</label></h2><textarea id="note" maxlength="1500" placeholder="Что стоит изменить?"></textarea>
<button class="primary" id="save">Сохранить заметку</button><span class="saved" role="status" id="saved"></span></article></section>
</main><footer><span>@@SOURCE@@</span><span>Заметка хранится в этом браузере. Оценку проекта примет NOX в чате.</span></footer>
<script>
(() => {
 const body=document.body,key='nox-night:'+body.dataset.project;
 let view={layout:body.dataset.layout,filter:'all',done:[],note:''};
 try{const old=JSON.parse(localStorage.getItem(key)||'null');if(old&&typeof old==='object'){Object.assign(view,old)}}catch(e){}
 if(!['overview','focus','timeline'].includes(view.layout))view.layout=body.dataset.layout;
 if(!['all','open','done'].includes(view.filter))view.filter='all';
 if(!Array.isArray(view.done))view.done=[];if(typeof view.note!=='string')view.note='';
 const boxes=[...document.querySelectorAll('[data-task]')], modes=[...document.querySelectorAll('[data-mode]')], filters=[...document.querySelectorAll('[data-filter]')];
 const note=document.querySelector('#note'),saved=document.querySelector('#saved'); note.value=view.note;
 function persist(){try{localStorage.setItem(key,JSON.stringify(view));return true}catch(e){return false}}
 function draw(){
  body.dataset.layout=view.layout;
  modes.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===view.layout)));
  filters.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter===view.filter)));
  let complete=0,visible=0;
  boxes.forEach(b=>{b.checked=view.done.includes(b.dataset.task);complete+=b.checked?1:0;
   const show=view.filter==='all'||(view.filter==='done')===b.checked;b.parentElement.hidden=!show;visible+=show?1:0});
  document.querySelector('#progress').textContent='Готово '+complete+' из '+boxes.length;
  document.querySelector('#empty').hidden=visible>0;
 }
 modes.forEach(b=>b.onclick=()=>{view.layout=b.dataset.mode;persist();draw()});
 filters.forEach(b=>b.onclick=()=>{view.filter=b.dataset.filter;persist();draw()});
 boxes.forEach(b=>b.onchange=()=>{view.done=boxes.filter(x=>x.checked).map(x=>x.dataset.task);persist();draw()});
 document.querySelector('#save').onclick=()=>{view.note=note.value;saved.textContent=persist()?'Заметка сохранена в этом браузере.':'Заметка доступна до закрытия страницы.'};
 draw();
})();
</script></body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root")
    subs = parser.add_subparsers(dest="action", required=True)
    for name in ("enable", "disable", "status", "tick"):
        subs.add_parser(name)
    rating = subs.add_parser("rate")
    rating.add_argument("project_id")
    rating.add_argument("score", type=int, choices=range(1, 6))
    withdraw = subs.add_parser("withdraw")
    withdraw.add_argument("project_id")
    show = subs.add_parser("artifact")
    show.add_argument("project_id")
    args = parser.parse_args()
    if args.action in ("enable", "disable"):
        out = set_enabled(args.action == "enable", args.root)
    elif args.action == "status":
        out = status(args.root)
    elif args.action == "tick":
        out = tick(args.root)
    elif args.action == "artifact":
        path = artifact(args.project_id, args.root)
        out = {
            "status": "ready" if path else "missing",
            "path": str(path) if path else None,
        }
    else:
        out = review(args.project_id, getattr(args, "score", None), args.root)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
