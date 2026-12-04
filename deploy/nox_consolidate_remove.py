# -*- coding: utf-8 -*-
"""nox_consolidate_remove: снятие ТОЛЬКО одобренного списка резервных/дублирующих моделей — теперь по КОНТРАКТУ v4 (SRV-MODEL-005-V4-01).
Вся логика — deploy/nox_v4/removal_contract.py. Здесь остаётся одобренный список ITEMS (22 позиции; 23-я исключённая — gpt-oss-120b — отдельно, в NOX_LOAD_SKIP).

ЧТО ИЗМЕНЕНО против прежней процедуры (4 подтверждённых ложных допуска + сопутствующие дефекты):
  * допуск по «порт отвечает на TCP» заменён: UP только при HTTP 200 /health; 503 / пустой ответ / таймаут при открытом TCP — не покрытие;
  * покрытие = квитанция КОНКРЕТНОЙ функции+языков+версии (state/successor_receipts.json) + полный artifact set преемника; longctx.py/grep fallback — не доказательство;
  * tokenizer.model — не веса; неполные шарды/index.json/недокачанное = INCOMPLETE; ошибка SHA = БЛОК позиции (раньше ERR пропускал сверку);
  * реальный путь после symlink-родителей обязан лежать внутри models/ или /dev/shm; частично занятый набор блокирует ВСЮ позицию; /proc виден не полностью = UNKNOWN = блок;
  * st_dev/st_ino/size/mtime_ns/sha256 фиксируются в неизменяемом плане; один lease; stop-on-partial; роль отключается только для committed;
  * имена cov сверяются с действительной картой (были опечатки: qwen3-4b-thinking, shieldgemma -> реальные имена из model_map.json).
ПО УМОЛЧАНИЮ --dry. `--apply` НИЧЕГО не удаляет без state/owner_consent.json {"consolidate_remove": {"approved_by": "owner", "plan_sha": "<sha этого плана>"}} И флага
--i-understand-physical-removal (гейт 3). Только stdlib; запуск `python3 -I`. Отчёт control_reports/consolidate.txt, план state/consolidate_plan.<sha>.json.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _d in (os.environ.get("NOX_V4_DIR", ""), HERE + "/nox_v4", os.environ.get("NOX_ROOT", "/workspace/nox") + "/control_repo/deploy/nox_v4"):
    if _d and os.path.isfile(_d + "/removal_contract.py"):
        sys.path.insert(0, _d); break

# ===== ОДОБРЕННЫЙ СПИСОК (резолв пути из model_map.json по name, вне карты — по токенам) =====
# cov = {"names":[старшие/преемники в карте], "ports":[информативно, НЕ доказательство], "council":bool}; fn/langs = какую функцию и на каких языках обязан покрыть преемник.
ITEMS = [
    # --- Список A: эмбеддинг/реранк (покрыты qwen3-embed-4b :8301 + qwen3-reranker-4b :8302) ---
    dict(id="DL-017", fn="embedding", langs=["ru", "es"], name="bge-m3",             cov=dict(names=["qwen3-embed-4b"],    ports=[8301]), note="эмбеддинг резерв"),
    dict(id="DL-018", fn="rerank", langs=["ru", "es"], name="bge-reranker",       cov=dict(names=["qwen3-reranker-4b"], ports=[8302]), note="реранк резерв"),
    dict(id="DL-019", fn="rerank", langs=["ru", "es"], name="qwen3-reranker-0.6b",cov=dict(names=["qwen3-reranker-4b"], ports=[8302]), note="реранк резерв"),
    dict(id="DL-020", fn="embedding", langs=["ru", "es"], name="qwen3-embed-0.6b",   cov=dict(names=["qwen3-embed-4b"],    ports=[8301]), note="эмбеддинг резерв"),
    dict(id="DL-021", fn="embedding", langs=["ru", "es"], name="gte-multilingual",   cov=dict(names=["qwen3-embed-4b"],    ports=[8301]), note="эмбеддинг резерв"),
    dict(id="mmarco", fn="rerank", langs=["ru", "es"], name="mmarco-rerank", map=None, tokens=["mmarco-rerank", "mmarco", "mmarco_rerank"],
         cov=dict(names=["qwen3-reranker-4b"], ports=[8302]), note="реранк резерв (в /dev/shm)"),
    # --- математика (покрыты qwen3-4b-thinking :8303 + совет) ---
    dict(id="DL-027", fn="math", langs=["*"], name="math-1.5b", cov=dict(names=["qwen3-4b-thinking-2507"], ports=[8303], council=True), note="математика резерв"),
    dict(id="DL-028", fn="math", langs=["*"], name="math-7b",   cov=dict(names=["qwen3-4b-thinking-2507"], ports=[8303], council=True), note="математика резерв"),
    # --- vision (покрыт qwen3-vl-8b :8308) ---
    dict(id="DL-037", fn="vision", langs=["ru", "es"], name="qwen-vl-7b", cov=dict(names=["qwen3-vl-8b"], ports=[8308]), note="vision резерв"),
    # --- draft (покрыт draft-qwen3-0.6b) ---
    dict(id="DL-044", fn="draft", langs=["*"], name="draft-0.5b", cov=dict(names=["draft-qwen3-0.6b"], ports=[]), note="draft устар."),
    # --- guard (покрыт qwen3guard-4b + shieldgemma) ---
    dict(id="DL-052", fn="guard", langs=["ru", "es"], name="qwen3guard-0.6b", cov=dict(names=["qwen3guard-4b", "shieldgemma-2b"], ports=[]), note="guard резерв"),
    # --- NLI дубль ---
    dict(id="DL-082", fn="nli", langs=["ru", "es"], name="mdeberta-mnli-xnli", cov=dict(names=["mdeberta-xnli"], ports=[]), note="дубль mdeberta-xnli"),
    # --- перевод резерв (покрыт mt-* + hy-mt1.5-7b + razum) ---
    dict(id="DL-043", fn="translation", langs=["ru", "es", "en"], name="nllb-600m", cov=dict(names=["hy-mt1.5-7b", "mt-en-ru", "mt-ru-en", "razum"], ports=[], council=True), note="перевод резерв"),
    # --- STT резерв (покрыты gigaam-v3 + whisper-large-v3-turbo) ---
    dict(id="DL-045", fn="stt", langs=["ru", "es"], name="whisper-small",        cov=dict(names=["gigaam-v3", "whisper-large-v3-turbo"], ports=[]), note="STT резерв"),
    dict(id="DL-079", fn="stt", langs=["ru", "es"], name="faster-whisper-small", cov=dict(names=["gigaam-v3", "whisper-large-v3-turbo"], ports=[]), note="STT резерв"),
    dict(id="DL-070", fn="stt", langs=["ru", "es"], name="qwen3-asr-0.6b",       cov=dict(names=["gigaam-v3", "whisper-large-v3-turbo"], ports=[]), note="STT резерв"),
    # --- TTS резерв (покрыт qwen3-tts-1.7b) ---
    dict(id="DL-047", fn="tts", langs=["ru", "es"], name="kokoro-tts",     cov=dict(names=["qwen3-tts-1.7b"], ports=[]), note="TTS резерв"),
    dict(id="DL-074", fn="tts", langs=["ru", "es"], name="qwen3-tts-0.6b", cov=dict(names=["qwen3-tts-1.7b"], ports=[]), note="TTS резерв"),
    # --- Список B: супер-длинный контекст (контекст через память M0-M7 + RAG + совет) ---
    dict(id="DL-011", fn="long_context", langs=["ru", "es"], name="ctx-14b-1m", ctx=True, cov=dict(names=[], ports=[], council=True), note="супер-контекст избыточен (память/RAG/совет)"),
    dict(id="DL-012", fn="long_context", langs=["ru", "es"], name="ctx-7b-1m",  ctx=True, cov=dict(names=[], ports=[], council=True), note="супер-контекст избыточен (память/RAG/совет)"),
    # --- RAM вне карты: критик дублирует compassverifier-3b + совет ---
    dict(id="critic4b", fn="critic", langs=["ru", "es"], name="qwen35-4b-critic", map=None, tokens=["qwen35-4b-critic", "qwen3.5-4b-critic", "qwen35_4b_critic"],
         cov=dict(names=["compassverifier-3b"], ports=[], council=True), note="критик дубль (RAM вне карты)"),
    dict(id="critic08", fn="critic", langs=["ru", "es"], name="qwen35-0.8b", map=None, tokens=["qwen35-0.8b", "qwen3.5-0.8b", "qwen35_0.8b"],
         cov=dict(names=["compassverifier-3b"], ports=[], council=True), note="критик дубль (RAM вне карты)"),
]


def main():
    import removal_contract as RC
    return RC.main(ITEMS, sys.argv)


if __name__ == "__main__":
    sys.exit(main())
