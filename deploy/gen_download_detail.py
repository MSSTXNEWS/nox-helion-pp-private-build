# -*- coding: utf-8 -*-
"""gen_download_detail: собирает docs/NOX_DOWNLOAD_DETAIL.md из model_map.json + roles.py + load_all_models.py (константы) + статусов docs/NOX_MASTER_REGISTRY.md.
Ничего не выдумывает: роль/порт/тир берутся из конфигов репо. Запуск: python3 -I deploy/gen_download_detail.py [--compact]"""
import os, re, sys, json, ast
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE + "/razum"); import roles as RL
M = json.load(open(HERE + "/model_map.json", encoding="utf-8"))
K = {}
for n in ast.parse(open(HERE + "/load_all_models.py", encoding="utf-8").read()).body:
    if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ("GPU_TIER", "HEAVY", "KNOWN_GB", "GATED", "SERVE"):
        K[n.targets[0].id] = eval(compile(ast.Expression(n.value), "x", "eval"), {"__builtins__": {}, "dict": dict})
GPU, HEAVY, KGB, GATED, SERVE = (K[x] for x in ("GPU_TIER", "HEAVY", "KNOWN_GB", "GATED", "SERVE"))
reg = {}
for l in open(ROOT + "/docs/NOX_MASTER_REGISTRY.md", encoding="utf-8"):
    c = [x.strip() for x in l.strip().strip("|").split("|")]
    if len(c) >= 7 and re.match(r"DL-\d{3}$", c[0]): reg[c[1]] = c[6]
GROUPS = [
    ("Тело и ядро", {"body", "body_mtp"}), ("Советники совета (каскад, GPU-swap / CPU по вызову)", {"advisor"}), ("Код", {"code", "nextedit", "code_embed"}),
    ("Свод, ранжирование, критики, награда", {"fuser", "pairrank", "reward", "prm", "vision_reward", "critic"}), ("Память и поиск (эмбеддинги, реранк, запрос)", {"embed", "reranker", "query_expand", "prompt_compress"}),
    ("Проверка фактов, NLI, классификаторы, NER", {"nli", "classifier", "factcheck", "ner", "summarizer", "tabular"}), ("Безопасность (guard, анти-джейлбрейк)", {"guard", "jailbreak"}),
    ("Математика и рассуждение", {"math"}), ("Эмоция", {"emotion"}), ("Перевод", {"translation"}), ("Голос (STT, TTS, VAD)", {"stt", "tts", "vad"}),
    ("Зрение (VL, OCR, GUI, признаки, сегментация)", {"vision", "mmproj", "ocr", "segment", "visfeat", "gui"}), ("Диффузия и генерация звука (GPU по согласию)", {"image_gen", "audio_gen"}),
    ("Роутер и draft (ускорение)", {"router", "draft"})]
FORCE_GROUP = {"rubert-tiny2": "Эмоция"}
def grp(e):
    if e["name"] in FORCE_GROUP: return FORCE_GROUP[e["name"]]
    r = RL.classify(e)
    for g, s in GROUPS:
        if r in s: return g
    return "Прочее"
FB = RL.fallback_names(M)
def is_reserve(e):
    if e["name"] in ("body-mtp", "paddleocr-vl-1.6"): return False   # заметка карты упоминает fallback/откат чужой записи, сама запись не резерв
    low = (str(e.get("role", "")) + " " + str(e.get("note", ""))).lower()
    return e["name"].lower() in FB or "устар" in low or "откат" in low
def service(e):
    n = e["name"]; r = RL.classify(e)
    if n in SERVE:
        s = SERVE[n]; return "служба nox_cpu_%s :%d" % (s["role"], s["port"])
    if n == "body": return "тело :8104 (резидент GPU)"
    if r == "advisor": return "советник каскада (llama-swap)"
    if n in ("draft-qwen3-0.6b", "draft-0.5b"): return "файл-черновик для -md (службы нет)"
    return "роль %s (по вызову)" % r
def place(e):
    n = e["name"]
    if n == "body": return "GPU резидент :8104 (ДИСК = мастер)"
    if n == "silero-vad": return "ДИСК + RAM (горячее <=1 ГБ) + CPU :8309"
    if n in SERVE: return "ДИСК + CPU-служба :%d (mmap)" % SERVE[n]["port"]
    if n in HEAVY or n == "body-mtp": return "ДИСК (веса по согласию) + GPU on-demand по согласию"
    if n in GPU: return "ДИСК + GPU по запросу (llama-swap)"
    return "ДИСК + CPU по вызову (mmap/ONNX)"
def status(e):
    s = reg.get(e["name"], "?")
    if s.startswith("ЕСТЬ*"): return "ЕСТЬ*"
    if s == "ЕСТЬ": return "ЕСТЬ"
    if s == "ДОГРУЗИТЬ": return "ДОКАЧАТЬ" + (" (gated: доступ HF владельца)" if e["name"] in GATED else "")
    if s.startswith("ПРОПУСК"): return "ПО-СОГЛАСИЮ-тяжёлая" + (" (gated)" if e["name"] in GATED else "")
    if s == "НЕ-НУЖНО": return "НЕ-НУЖНО"
    return s
def gbs(e): return ("%.2f" % KGB[e["name"]]) if e["name"] in KGB else "n/v"
rows = []
for i, e in enumerate(M, 1):
    st = status(e); res = is_reserve(e)
    rows.append(dict(id="DL-%03d" % i, e=e, g=grp(e), st=st, res=res, note="; резерв/устар. (под вопросом, не удаляется)" if res else ""))
cnt = lambda p: [r for r in rows if p(r)]
est = cnt(lambda r: r["st"] in ("ЕСТЬ", "ЕСТЬ*")); dok = cnt(lambda r: r["st"].startswith("ДОКАЧАТЬ")); soglas = cnt(lambda r: r["st"].startswith("ПО-СОГЛ")); nn = cnt(lambda r: r["st"] == "НЕ-НУЖНО")
sg = lambda L: sum(KGB.get(r["e"]["name"], 0) for r in L)
dok_auto = [r for r in dok if r["e"]["name"] not in GATED]
need_roles = {RL.classify(e) for e in M}
rule_roles = {r for r, _ in RL.RULES} - {"other"}
# покрытие докачки цепочкой nox_sequence: авто-фаза 2a = tier CPU (не GPU_TIER, не HEAVY), не gated
def tier(n): return "GPU" if n in GPU else ("HEAVY" if n in HEAVY else "CPU")
cov_ok = [r for r in dok_auto if tier(r["e"]["name"]) == "CPU"]; cov_bad = [r for r in dok if r not in cov_ok]
if "--compact" in sys.argv:
    for r in rows:
        e = r["e"]; print("%s %s | %s | %s | %s | %s" % (r["id"], e["name"], (e.get("role") or "")[:48], place(e), gbs(e), r["st"] + ("*рез" if r["res"] else "")))
    sys.exit(0)
L = ["# NOX HELION — ДЕТАЛЬНЫЙ СПИСОК ЗАГРУЗКИ «модель → роль → размещение» (DL-001..DL-092)", "",
     "Дата: 2026-12-04 · ветка `ops-activate` · генератор `deploy/gen_download_detail.py` (роль, порт, тир берутся из `model_map.json`, `razum/roles.py`, `load_all_models.py`; статусы из `NOX_MASTER_REGISTRY.md`). Размещение по `NOX_COMPUTE_ARCHITECTURE.md`: ДИСК `/workspace/nox` = мастер всех весов; CPU = службы `nox_cpu_*` :8301-8309 и роли по вызову; RAM = только горячее <=1 ГБ; GPU = тело :8104 + GPU-тир по запросу и тяжёлые только по согласию. Источник загрузки: hf-mirror.com (запасной huggingface.co).", "",
     "## СВОДКА", "", "| Показатель | Записей | ГБ |", "|---|---|---|",
     "| Всего в каноне `model_map.json` | %d | %.1f (известный вес) |" % (len(rows), sg(rows)),
     "| ЕСТЬ (снимок реестра: 7 ЕСТЬ + 31 ЕСТЬ*, `*` = роль ACTIVE, запись на диске не проверена; замер сервера: ~21 на месте) | %d | n/v |" % len(est),
     "| ДОКАЧАТЬ (все) | %d | %.1f |" % (len(dok), sg(dok)),
     "| из них авто-докачка без согласий (цепочка `nox_sequence`, слот 44/45) | %d | %.1f |" % (len(dok_auto), sg(dok_auto)),
     "| из них gated (нужен доступ HF владельца): %s | %d | %.1f |" % (", ".join(r["e"]["name"] for r in dok if r["e"]["name"] in GATED), len(dok) - len(dok_auto), sg([r for r in dok if r["e"]["name"] in GATED])),
     "| ПО-СОГЛАСИЮ-тяжёлые (на диск только по слову владельца) | %d | %.1f |" % (len(soglas), sg(soglas)),
     "| НЕ-НУЖНО (gpt-oss-120b, не качать) | %d | %.1f |" % (len(nn), sg(nn)),
     "| УДАЛИТЬ: немапнутые веса на сервере (не относятся ни к одной роли) | по манифесту | ~7.1 (замер сервера; точный список = `state/cleanup_detail_manifest.tsv` после слота 45) |",
     "| Под вопросом (резерв/устарелое, в карте -> НЕ удаляется) | %d | n/v |" % len(cnt(lambda r: r["res"])), "",
     "Замер сервера: всего весов 350.7 ГБ; на месте ~21, догрузить ~45; 123 ГБ ранее одобренных уже вычищены.", "",
     "Проверка «всё необходимо, нет лишнего»: все %d ролей классификатора карты (`roles.classify`) имеют модель в карте; ролей в `RULES` без записи в карте: %s. Модели без роли в карте отсутствуют по построению (каждая запись имеет роль), «лишним» может быть только вес на диске ВНЕ карты (раздел 3)." % (len(need_roles), ", ".join(sorted(rule_roles - need_roles)) or "нет"), ""]
for g, _ in GROUPS + [("Прочее", set())]:
    rs = [r for r in rows if r["g"] == g]
    if not rs: continue
    L += ["### " + g, "", "| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |", "|---|---|---|---|---|---|---|"]
    for r in rs:
        e = r["e"]; L.append("| %s | %s | %s — %s | %s | %s | `%s` | %s%s |" % (r["id"], e["name"], (e.get("role") or "").replace("|", "/")[:70], service(e), gbs(e), place(e), e.get("repo"), r["st"], r["note"]))
    L.append("")
# дубли по ролям
L += ["## 2. Дубли и устаревшее по ролям (только из карты; НЕ удаляется автоматически)", "", "| Роль | Основная (по priority/PREF roles.py) | Резерв/устар. |", "|---|---|---|"]
byrole = {}
for e in M: byrole.setdefault(RL.classify(e), []).append(e)
for role, es in sorted(byrole.items()):
    if len(es) < 2: continue
    fbn = [e["name"] for e in es if is_reserve(e)]
    if not fbn: continue
    best = sorted([e for e in es if not is_reserve(e)] or es, key=lambda e: (RL.priority(role, e), -RL.size_b(e)))[0]["name"]
    L.append("| %s | %s | %s |" % (role, best, ", ".join(fbn)))
L += ["", "Резерв остаётся: роль без него теряет откат. Удаление резерва только по слову владельца.", "",
      "## 3. Чистка (слот 45, `deploy/nox_cleanup_detail.py`)", "",
      "- Кандидат на удаление = вес в `$R/models`, который НЕ принадлежит ни одной записи `model_map.json` (по папке `path`), НЕ упомянут в конфигах (`serve/*.yaml`, supervisor, `state/*.json`), НЕ открыт процессом, не моложе 2 ч, нет недокачки рядом, не обучение/чекпойнт, не CORE-имя (body, opus, glm, coder, qwen3*, qwq, gpt-oss, gemma3, mistral-small, stewards, nemotron, tlite, silero).",
      "- Сначала манифест `state/cleanup_detail_manifest.tsv` (путь, размер, sha256, класс DEL/QUESTION, причина, дубль-чего), затем удаление только строк DEL с повторной сверкой размер+mtime+sha256+не открыт. Лимит 25 ГБ: больше -> ничего не удаляется. Сомнение -> QUESTION (не удаляется).",
      "- Отчёт: `control_reports/cleanup_detail.txt`.", "",
      "## 4. Докачка по архитектуре (цепочка `deploy/nox_sequence.py`, этап 2)", "",
      "- Фаза 2a (CPU-роли) покрывает записей ДОКАЧАТЬ: %d из %d без gated (%.1f ГБ). Не покрыты авто-фазой: %s." % (len(cov_ok), len(dok), sg(cov_ok), ", ".join(r["e"]["name"] for r in cov_bad) or "нет"),
      "- Исправлено в слоте 45: прежняя цепочка в фазе 2b тянула body-mtp (22.7 ГБ), а в 2c — HEAVY, нужные мапнутым ролям (math-prm, skywork-vl-reward, flux2-klein-4b, ace-step-1.5), то есть тяжёлые без согласия. Теперь HEAVY + body-mtp + gated + gpt-oss-120b качаются ТОЛЬКО если владелец записал разрешение в `state/owner_consent.json` (`{\"heavy\": true, \"gated\": true, \"names\": [...]}`); без файла они в `NOX_LOAD_SKIP` и в GPU-реестр не попадают.",
      "- Пол диска `NOX_DL_FLOOR_GB=12`, сторож стоп при свободном < 10 ГБ; тело :8104 и обучение не затрагиваются.", ""]
open(ROOT + "/docs/NOX_DOWNLOAD_DETAIL.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print("OK rows=%d est=%d dok=%d(%.1f) auto=%d(%.1f) soglas=%d(%.1f) nn=%d reserve=%d" % (len(rows), len(est), len(dok), sg(dok), len(dok_auto), sg(dok_auto), len(soglas), sg(soglas), len(nn), len(cnt(lambda r: r["res"]))))
