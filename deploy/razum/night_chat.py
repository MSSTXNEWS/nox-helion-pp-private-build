"""Owner controls for the private design studio."""
import re

_TOGGLES = {"включи ночную студию": True, "выключи ночную студию": False}
_STATUS = {"покажи ночную студию", "покажи ночной черновик", "что ты сделал ночью"}
_REVIEW = re.compile(r"оцени ночной черновик\s+([a-z0-9_-]{1,80})\s+на\s+([1-5])", re.I)


def command(question):
    text = question.strip().casefold().rstrip(".!?")
    remove = re.fullmatch(r"сними оценку ночного черновика (night-\d{4}-\d{2}-\d{2})", text)
    if not remove and text not in _TOGGLES and text not in _STATUS and not _REVIEW.fullmatch(text):
        return None
    import night_studio
    if remove:
        result = night_studio.review(remove[1], None)
        message = "Оценка снята." if result.get("status")=="rating_removed" else "Снять оценку не удалось."
    elif text in _TOGGLES:
        result = night_studio.set_enabled(_TOGGLES[text])
        message = "Ночная студия включена." if _TOGGLES[text] else "Ночная студия выключена."
    elif text in _STATUS:
        result = night_studio.status()
        card = result.get("open") or result.get("last")
        if card:
            result["preview"] = "/night-studio/"+card["id"]
            message = f'«{card["title"]}», {card["mood"]}. [Открыть черновик]({result["preview"]}). ID {card["id"]}.'
        else:
            message = "У ночной студии пока нет черновиков."
    else:
        vote = _REVIEW.fullmatch(text)
        if not vote:
            return None
        result = night_studio.review(vote[1], int(vote[2]))
        if result["status"] == "rated":
            message = f"Сохранил оценку {vote[2]} из 5 для {vote[1]}."
        else:
            message = "Оценка не принята. Статус проверки " + result["status"] + "."
    return {"final": message, "path": "night_studio", "studio": result, "stages": {}}
