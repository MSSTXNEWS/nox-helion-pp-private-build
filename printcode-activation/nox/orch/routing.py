"""Маршрутизация ПАСПОРТНЫХ задач по направлениям строителей: server / web / studios / general. Готовность: TL2 (K1: прогон BUILD-C/D/E на живых моделях).

Закрывает TODO «BUILD-C/D/E по направлениям не включена». Направление определяется ДЕТЕРМИНИРОВАННО по карточке паспорта
(тип, пространство, путь цели, ключевые слова имени/потребности) — без модели. Автор артефакта выбирается по направлению:
 server -> ACT-ROLE-13 (builder-c) · web -> ACT-ROLE-14 (builder-d) · studios -> ACT-ROLE-15 (builder-e) · general -> ROLE-012 (forge).
Независимость сохраняется: автор направления != проверяющий (verifier) и != автор тестов (builder-b) — проверяется assert_independent.
Маршрут не повышает права и не меняет цель: target_path остаётся под validate_target/protected_core.
"""
from __future__ import annotations
import re
from ..common import Hold

AUTHOR_BY_DIRECTION = {"server": ("ACT-ROLE-13", "builder-c"), "web": ("ACT-ROLE-14", "builder-d"),
                       "studios": ("ACT-ROLE-15", "builder-e"), "general": ("ROLE-012", "forge")}
_STUDIOS = re.compile(r"(?i)студи|studio|видео|video|аудио|audio|музык|music|голос|voice|tts|asr|изображ|image|фото|photo|3d|flux|diffus|рендер|render")
_WEB = re.compile(r"(?i)\bweb\b|веб|\bui\b|\bux\b|интерфейс|frontend|front-end|\bhtml\b|\bcss\b|\bjs\b|виджет|widget|страниц|карточк|chat-ui|\bsse\b|дизайн")
_SERVER = re.compile(r"(?i)сервер|server|\bapi\b|supervisor|llama|vllm|\bgpu\b|vram|очеред|queue|sqlite|http|порт|health|daemon|служб|cascade|каскад|\bbrain\b|\bbody\b|runtime|latency|throughput|nginx|redis")
_SERVER_TYPES = ("SVC",)


def direction_of(card: dict) -> str:
    """card: поля паспорта/карточки (type, space, name, need, target_path, spec). Приоритет: studios > web > server > general."""
    explicit = card.get("direction")
    if explicit:
        if explicit not in AUTHOR_BY_DIRECTION:
            raise Hold("ROUTING_DIRECTION_UNKNOWN:" + str(explicit))
        return explicit
    text = " ".join(str(card.get(k, "")) for k in ("name", "need", "spec", "target_path", "space"))
    if _STUDIOS.search(text):
        return "studios"
    if _WEB.search(text):
        return "web"
    if card.get("type") in _SERVER_TYPES or _SERVER.search(text):
        return "server"
    return "general"


def author_for(card: dict) -> tuple:
    """-> (role_id, model_name, direction)."""
    d = direction_of(card)
    rid, model = AUTHOR_BY_DIRECTION[d]
    return rid, model, d


def plan(cards: list) -> dict:
    """Сводка для владельца: сколько задач на каждое направление (какие builder-модели реально нужны в model_map)."""
    out = {d: 0 for d in AUTHOR_BY_DIRECTION}
    for c in cards:
        out[direction_of(c)] += 1
    return out
