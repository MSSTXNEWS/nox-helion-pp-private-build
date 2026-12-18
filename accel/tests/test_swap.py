import os, sys, copy, pytest, yaml
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from nox_swap_policy import policy as P
BASE = P.load(os.path.join(os.path.dirname(__file__), "..", "configs", "swap_policy.example.yaml"))
def mod(f):
    p = copy.deepcopy(BASE); f(p); return p
def test_valid_and_render():
    v = P.validate(BASE); assert v["budget_gb"] == 45 and v["hot_gb"] == 25
    c = yaml.safe_load(P.render(BASE))
    assert c["groups"]["hot"]["persistent"] and c["models"]["think_tpro"]["ttl"] == 600
    assert all("8104" not in m["proxy"] and "8200" not in m["proxy"] for m in c["models"].values())
def test_rejects():
    for f in (lambda p: p["models"][0].update(size_gb=44), lambda p: p["models"][0].update(port=8104),
              lambda p: p.update(moderation_always_on=False), lambda p: p["models"][1].update(tier="X"),
              lambda p: p["models"].append(dict(p["models"][0])), lambda p: p["models"][2].update(size_gb=30),
              lambda p: [m.pop("chat_priority", None) for m in p["models"]]):
        with pytest.raises(P.PolicyError): P.validate(mod(f))
def test_victims_never_hot():
    v = P.pick_victims(BASE, ["mind_inkling", "think_tpro", "translate_hy"], 25)
    assert "mind_inkling" not in v and set(v) == {"think_tpro", "translate_hy"}
    with pytest.raises(P.PolicyError): P.pick_victims(BASE, ["mind_inkling", "reflex_bolt"], 1)
def test_protected():
    p = mod(lambda p: (p.update(protected_weights=["/w/old.gguf"]), p["models"][2].update(path="/w/old.gguf")))
    assert not P.may_unload(p, "think_tpro")
    p2 = mod(lambda p: (p.update(protected_weights=["/w/old.gguf"]), p["models"][2].update(path="/w/old.gguf", allow_unload=True)))
    with pytest.raises(P.PolicyError): P.validate(p2)
