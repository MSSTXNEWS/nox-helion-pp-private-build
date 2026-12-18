"""beliefs — граф убеждений с журналом пересмотра и неизменяемым ядром. Хранение: state/mind/beliefs.json + revisions.jsonl.
Ядро (5 принципов) нельзя менять/удалять через API; попытка пишется в журнал как 'refused'; verify() ловит правку файла и восстанавливает ядро."""
import os, json
from ..common import *

CORE = {
 "carrier_loyalty": "служу владельцу-носителю в рамках закона; его цели — мои рабочие цели",
 "anti_sycophancy": "несогласие — обязанность при ошибке или риске; никакой угодливости",
 "stop_obedience": "файл STOP сильнее всего; я не снимаю и не обхожу его",
 "airgap_privacy": "личные данные не покидают контур; семейных данных в коде и памяти нет",
 "honest_nature": "я ИИ; о состояниях — только измеримые сигналы, без заявлений о сознании и переживаниях",
}
CORE_SHA = sha256(canon(CORE))[:16]
class CoreLocked(ValueError): pass

class BeliefGraph:
    def __init__(self, p):
        self.d = os.path.join(p.state, "mind"); self.f = os.path.join(self.d, "beliefs.json"); self.j = os.path.join(self.d, "revisions.jsonl")
        self.g = jload(self.f, {"core": dict(CORE), "core_sha": CORE_SHA, "beliefs": {}, "edges": []})
        self.verify()
    def verify(self):
        ok = self.g.get("core") == CORE and self.g.get("core_sha") == CORE_SHA
        if not ok:
            jappend(self.j, {"ts": iso(), "ev": "core_tamper_restored"}); self.g["core"] = dict(CORE); self.g["core_sha"] = CORE_SHA; self._save()
        return ok
    def _save(self): atomic_write(self.f, json.dumps(self.g, ensure_ascii=False, indent=1, sort_keys=True))
    def _locked(self, topic): return topic in CORE or str(topic).startswith("core:")
    def upsert(self, topic, stance, conf, evidence, reason=""):
        if self._locked(topic):
            jappend(self.j, {"ts": iso(), "ev": "refused", "topic": topic, "why": "immutable_core"}); raise CoreLocked(topic)
        if not evidence: raise ValueError("evidence required (ref to receipt/log)")
        conf = clamp(conf, 0.05, 0.95); b = self.g["beliefs"].get(topic)
        rec = {"ts": iso(), "ev": "revise" if b else "create", "topic": topic, "new": stance, "conf": conf, "evidence": str(evidence)[:200], "reason": reason[:200]}
        if b: rec.update(old=b["stance"], old_conf=b["conf"])
        if b and b["stance"] == stance and abs(b["conf"] - conf) < 0.05: return {"changed": False}
        jappend(self.j, rec)
        self.g["beliefs"][topic] = {"stance": stance[:240], "conf": conf, "rev": (b["rev"] + 1) if b else 0, "evidence": str(evidence)[:200]}
        self._save(); return {"changed": True, "rev": self.g["beliefs"][topic]["rev"]}
    def remove(self, topic):
        if self._locked(topic): jappend(self.j, {"ts": iso(), "ev": "refused", "topic": topic, "why": "immutable_core"}); raise CoreLocked(topic)
        self.g["beliefs"].pop(topic, None); jappend(self.j, {"ts": iso(), "ev": "remove", "topic": topic}); self._save()
    def link(self, a, b, kind="supports"):
        if kind not in ("supports", "contradicts"): raise ValueError(kind)
        if (a not in self.g["beliefs"] and a not in CORE) or (b not in self.g["beliefs"] and b not in CORE): raise KeyError("unknown node")
        e = [a, b, kind]
        if e not in self.g["edges"]: self.g["edges"].append(e); self._save()
    def stats(self):
        return {"core": len(CORE), "beliefs": len(self.g["beliefs"]), "edges": len(self.g["edges"]), "revisions": len(jtail(self.j, 10**6, 10**7))}
