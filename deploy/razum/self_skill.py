# -*- coding: utf-8 -*-
"""Оценка успешности навыков (Beta-Bernoulli): «что я могу сейчас?». stdlib, CPU-light.
Ключ = (навык, контекст, версия исполнителя). Старт — Beta(1,1) (честная неопределённость).
Обновляется ТОЛЬКО по подтверждённым попыткам самого NOX (credit == 'self'); сомнительное авторство не засчитывается.
Смена версии/модели: уверенность из старой версии переносится ослабленной и помечается needs_reverify."""
import os, json, time, math
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
BELIEFS = ROOT + "/state/skill_beliefs.json"
CARRY_MAX = 2.0   # максимум псевдо-наблюдений, переносимых со старой версии

def key(skill, context, version):
    return "%s|%s|%s" % (skill, context or "-", version or "v0")

def _load(path=None):
    try: return json.load(open(path or BELIEFS, encoding="utf-8"))
    except Exception: return {}

def _save(d, path=None):
    try:
        p = path or BELIEFS; os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception: pass

def _stats(a, b):
    n = a + b; mean = a / n
    sd = math.sqrt(a * b / (n * n * (n + 1)))
    return mean, sd

def _carry(d, skill, context, version):
    """Prior для новой версии: ослабленные счётчики с последней известной версии (needs_reverify)."""
    olds = [v for k, v in d.items() if v.get("skill") == skill and v.get("context") == (context or "-") and v.get("version") != version]
    if not olds: return 1.0, 1.0, False, None
    o = max(olds, key=lambda v: v.get("updated", 0))
    a, b = o["alpha"] - 1.0, o["beta"] - 1.0; n = a + b
    s = min(1.0, CARRY_MAX / n) if n > 0 else 0.0
    return 1.0 + a * s, 1.0 + b * s, True, o.get("version")

def predict(skill, context, version, path=None):
    """ДО действия: прогноз P(успех) + на чём он стоит. Не пишет на диск."""
    d = _load(path); k = key(skill, context, version); r = d.get(k)
    if r:
        a, b, reverify, frm = r["alpha"], r["beta"], r.get("needs_reverify", False), r.get("carried_from")
        n_obs = r.get("n", 0)
    else:
        a, b, reverify, frm = _carry(d, skill, context, version); n_obs = 0
    mean, sd = _stats(a, b)
    return {"key": k, "p": round(mean, 3), "sd": round(sd, 3), "n_confirmed": n_obs,
            "needs_reverify": bool(reverify and n_obs < 3), "carried_from_version": frm,
            "evidence": ("нет подтверждённых попыток — неопределённость максимальна" if n_obs == 0 and not frm else
                         "%d подтверждённых попыток самого NOX%s" % (n_obs, "; опыт с версии %s ослаблен, нужна перепроверка" % frm if frm else ""))}

RECEIPT_KEEP = 500  # сколько последних receipt хранить на ключ

def update(skill, context, version, success, credit="self", path=None, receipt=None):
    """ПОСЛЕ: учитывает ТОЛЬКО свежий подтверждённый исход (credit=='self', success True/False) и ОДИН раз на receipt.
    receipt обязателен (id попытки: ts прогноза/действия или хэш). Повтор того же receipt, голый observe/rescan без
    исхода или без receipt — не меняют убеждение. Подтверждённый провал увеличивает beta (P падает)."""
    if credit != "self" or success is None:
        return {"updated": False, "reason": "авторство не подтверждено (credit=%s) или исход неизвестен — не учитываю" % credit}
    if receipt is None or str(receipt) == "":
        return {"updated": False, "reason": "нет receipt (id попытки) — исход не может быть засчитан ровно один раз"}
    receipt = str(receipt)
    d = _load(path); k = key(skill, context, version)
    if k not in d:
        a, b, rv, frm = _carry(d, skill, context, version)
        d[k] = {"skill": skill, "context": context or "-", "version": version or "v0", "alpha": a, "beta": b, "n": 0,
                "needs_reverify": rv, "carried_from": frm, "receipts": []}
    r = d[k]
    seen = r.setdefault("receipts", [])
    if receipt in seen:
        return {"updated": False, "duplicate": True, "reason": "receipt %s уже учтён — повтор не меняет убеждение" % receipt,
                "p": round(_stats(r["alpha"], r["beta"])[0], 3), "n": r["n"]}
    r["alpha" if success else "beta"] += 1.0; r["n"] += 1; r["updated"] = int(time.time())
    seen.append(receipt); del seen[:-RECEIPT_KEEP]
    if r["n"] >= 3: r["needs_reverify"] = False
    _save(d, path)
    return {"updated": True, "p": round(_stats(r["alpha"], r["beta"])[0], 3), "n": r["n"]}

if __name__ == "__main__":
    import tempfile
    pth = os.path.join(tempfile.mkdtemp(), "b.json")
    assert predict("s", "c", "v1", pth)["p"] == 0.5
    assert update("s", "c", "v1", True, "self", pth, receipt="t1")["updated"]
    assert update("s", "c", "v1", None, "self", pth, receipt="t0")["updated"] is False      # observe без исхода
    assert update("s", "c", "v1", True, "self_uncertain", pth, receipt="t9")["updated"] is False
    assert update("s", "c", "v1", True, "self", pth)["updated"] is False                      # без receipt
    assert predict("s", "c", "v1", pth)["p"] == 0.667
    assert update("s", "c", "v1", False, "self", pth, receipt="t2")["p"] == 0.5               # Beta(2,2)
    for rc, ok in (("t1", True), ("t2", False), ("t1", True)):                                # replay
        assert update("s", "c", "v1", ok, "self", pth, receipt=rc)["updated"] is False
    p = predict("s", "c", "v1", pth)
    assert p["p"] == 0.5 and p["n_confirmed"] == 2, p
    print("self_skill self-test OK: Beta(2,2) -> P=0.50, replay no-op")
