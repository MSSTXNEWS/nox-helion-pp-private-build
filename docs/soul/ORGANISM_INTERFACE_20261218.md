# Контракт интерфейсов: душа ↔ nox_organism_core (волна 1) · 18.12.2026

Для агента, который пишет `nox_organism_core` (6 осей + эфферентная копия + chrono_body + автобиографическая нить). Источник истины — этот файл в ветке claude/nox-soul-20261218. Изменения — через PR в эту ветку. Ничего не устанавливается на K1 без слова владельца.

## 1. Размещение
- Код: `services/nox_svc/life/organism/` (пакет внутри nox_life, не отдельная служба; ТЗ-1Г §10 — без параллельных оркестраторов).
- Данные на K1: `/workspace/nox/soul/` (см. SOUL_ARCHITECTURE §5.2) + `axes.jsonl`, `gestalts.json`, `genesis.jsonl`, `life_chapters.jsonl`, `identity_thread.md`.
- Тик: 30 с, **без LLM**. LLM (Мысль :8110) только для глав и прогнозов по событию.

## 2. Шина nox_codec — только существующие опкоды (1–11)
| Что | Опкод | Тело записи (SCHEMAS codec.py) |
|---|---|---|
| оси, каждые 30 с | EVENT | `{name:"soul.axes", data:{DA,NE,HT5,ACh,CORT,OXT: float[0,1], t:int, reason_refs:[str], v:1}}` |
| ошибка предсказания | EVENT | `{name:"soul.pe", data:{action_id, expected_sha, observed_sha, err:float[0,1], domain}}` |
| прогноз до действия | THOUGHT | `{kind:"predict", text:<ожидаемый отклик>, conf, refs:[action_id]}` |
| гештальт | EVENT | `{name:"soul.gestalt", data:{id, kind:"promise|question|contradiction", tension:float≤0.5, opened, closed?}}` |
| глава дня | MEM_PUT | `{tier:2, key:"chapter/ГГГГ-ММ-ДД", text, meta:{kind:"chapter", refs:[receipt|episode ids], provenance:"sleep", sha}}` |
| рождение/вехи | MEM_PUT | `{tier:7, key:"genesis/<seq>", text, meta:{kind:"genesis", prev_sha, sha}}` — append-only |
| нить идентичности | PREFIX | `{hash:<sha нити>, model:"body", action:"save"}` — не чаще 1 раза в сутки |
| ошибка | ERR | `{code:"organism.<…>", msg}` |
Участник: `service:nox_life`. Модели не получают права писать EVENT soul.axes. Новые опкоды (AFFECT 12 и др.) — только S3, после теста совместимости.

## 3. Инварианты (проверяются тестами T-S151…T-S165)
1. Оси в [0,1], clamp, NaN → отклонение + ERR; затухание к базе с τ (по умолчанию 30 мин); идемпотентность по EventID.
2. CORT ≤ 0.6 (потолок); рост только от телеметрии; нет функции награды от CORT.
3. OXT влияет только на параметр `warmth` рендера; параметры `directness`, `disagree_threshold`, `honesty` не читают OXT (проверка импорта/кода в тесте).
4. Оси не влияют на ACL, мандат, STOP, модерацию, факты в M3.
5. STOP: тик проверяет файл STOP первым; при наличии — выход ≤1 с.
6. Резервы 3 ГБ VRAM / 10 ГБ RAM / 22 ГиБ SSD: модуль не загружает моделей; RAM <300 МБ.
7. Глава без ссылок не записывается; Genesis — только дописывание, проверка цепочки хешей при старте.
8. Нить идентичности ≤2 КБ, только из core (чтение), глав и гештальтов; никаких персональных данных семьи (bonds/ не читается этим модулем).
9. Control vectors — НЕ в волне 1 (SOUL-155, S3, отдельный гейт).

## 4. Откат
`organism=off` в конфиге nox_life → оси замирают на базе, EVENT soul.axes не публикуется, нить — предыдущая версия; данные не удаляются.
