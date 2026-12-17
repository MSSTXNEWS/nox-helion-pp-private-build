# Исполнительный лист: комплектация — статус 17.12.2026 23:30 UTC (факт с K1)

Источник факта: логи и ответы канала K1 (res_s004/s005/s006), не оценка.

| Шаг | Статус | Доказательство |
|---|---|---|
| Остановка программ nox_* кроме связи | ВЫПОЛНЕНО 21:45 | recomplect_20261217T214501.log; BODY :8104 не трогали |
| Удаление старого (15 папок, ≈46,5 ГиБ: warm, spec, stewards, big, gpu, staging, mx, draft, agents, body, body_ab, context, g5, subcores, body_inkling2_iq4) | ВЫПОЛНЕНО 21:45 | лог «УДАЛЕНО окончательно»; карантина нет; уникальных данных в списке не было |
| Загрузка S0/S1/S2 T-pro-it-2.1 Q5_K_M (21.62 ГиБ) | ВЫПОЛНЕНО, sha256 5c93325a18de… | receipts + размер файла |
| Загрузка A1 Nemotron-Cascade-2-30B-A3B Q4_K_M (23.03 ГиБ) | ВЫПОЛНЕНО, sha256 916a371ed63e… | receipts |
| Загрузка A2 Nemotron-3.5-Bolt-E4B Q4_K_M (4.81 ГиБ) | ВЫПОЛНЕНО, sha256 5f0f982d11bc… | receipts |
| T-Search Q5_K_M (23.6 ГиБ) | ЕСТЬ: файл найден в synergy37/retrieval_quality, перенесён (rename) в cascade17/SEARCH, sha256 57e9bbd4… | s009, s013 |
| Flint v1.1 Q4_K_M (21.8 ГиБ) | ЕСТЬ: перенесён из synergy37/code_quality в cascade17/EXTRA, sha256 fc382a81… | s009, s013 |
| Hy-MT3-7B Q8_0 (8.1 ГиБ) | ЗАГРУЖЕНО 23:26 UTC (78 с, 100 потоков), cascade17/TRANSLATOR | recomplect_translator.log |
| Удаление холодных весов synergy37 (слово владельца 18.12 «все кроме горячих и тёплых») | ВЫПОЛНЕНО 23:25: improver_quality (копия T-pro, sha совпал), deep_advisor_quality, fact_research_advisor, deep_advisor_dense (Qwen3.8-27B), math_chimera + пустые оболочки; ≈69 ГиБ; опись synergy37_deleted_manifest.json на K1 | purge_cold.log |
| Тёплые органы synergy37 оставлены (≈30 ГиБ): bge_m3, embed4, reranker4/06, ASR/OCR, охрана, PII, arch_router, reward17, decision4 и др. | ОСТАВЛЕНО; удалить по слову владельца | — |
| Связи ROLES.json, model_map_cascade_v17.json, optimize | ЗАПИСАНО | s006 |
| Загрузка в память: S0 T-pro Q5 в GPU :8110 (23.1 ГиБ VRAM); A1 :8111 и A2 :8112 на CPU/RAM; Translator :8115 CPU; SEARCH/EXTRA прогреты в RAM (серверы по требованию); BODY :8104 не тронут | ВЫПОЛНЕНО 23:08–23:26 (health ok для 8104/8110/8111/8112; 8115 проверяется) | s012, s015 |

Диск: свободно 84 ГиБ при резерве 22 ГиБ. VRAM занято ≈43 ГиБ из 49 (резерв 3 ГиБ соблюдён). RAM доступно ≈113 ГиБ из 125.
Не подтверждено: маршрутизация чата и субагентов на новые порты :8110–:8115 (это работа nox_model_manager/гейтвея, отдельный шаг).

Резервы сохранены: 3 ГБ VRAM / 10 ГБ RAM / 22 ГиБ SSD. Новых тестов и бенчмарков нет.
