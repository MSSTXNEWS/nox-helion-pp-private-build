# -*- coding: utf-8 -*-
"""depth-router (§4.2): Arch-Router-1.5B (роль router) выбирает глубину по политикам router_policies.json.
Модели нет/не ответила/ответ не из списка маршрутов -> None (вызывающий берёт эвристику). Ничего не выдумываем."""
import os, json, re
from common import ask, url

POL = os.environ.get("NOX_ROUTER_POLICIES") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "router_policies.json")
_pol = {}
def policies():
    if not _pol:
        try: _pol.update(json.load(open(POL, encoding="utf-8")))
        except Exception: _pol["routes"] = []
    return _pol

def available():
    return bool(policies().get("routes")) and bool(url("router"))

def route(q):
    """-> {'depth': int, 'route': str, 'by': 'arch-router'} или None (нет модели/ответ непригоден)."""
    p = policies()
    if not p.get("routes") or not url("router"):
        return None
    routes = json.dumps([{"name": r["name"], "description": r["description"]} for r in p["routes"]], ensure_ascii=False)
    prompt = ("You are a helpful assistant designed to find the best suited route.\n"
              "You are provided with route description within <routes></routes> XML tags:\n<routes>\n" + routes + "\n</routes>\n\n"
              "<conversation>\n[{\"role\": \"user\", \"content\": " + json.dumps(q[:2000], ensure_ascii=False) + "}]\n</conversation>\n\n"
              "Your task is to decide which route is best suit with user intent on the conversation in <conversation></conversation> XML tags. "
              "Follow the instruction:\n1. If the latest intent from user is irrelevant or user intent is full filled, response with other route {\"route\": \"other\"}.\n"
              "2. You must analyze the route descriptions and find the best match route for user latest intent.\n"
              "3. You only response the name of the route that best matches the user's request, use the exact name in the <routes></routes>.\n\n"
              "Based on your analysis, provide your response in the following JSON formats if you decide to match any route:\n{\"route\": \"route_name\"}")
    out = ask("router", [{"role": "user", "content": prompt}], max_tokens=32, temp=0.0, timeout=float(os.environ.get("NOX_ROUTER_TIMEOUT", 15)))
    if not out:
        return None
    m = re.search(r'"route"\s*:\s*"([^"]+)"', out)
    name = m.group(1).strip() if m else out.strip()
    d = p.get("depths", {})
    if name not in d:
        name = p.get("fallback_route") if name.lower() == "other" and p.get("fallback_route") in d else None
    return {"depth": d[name], "route": name, "by": "arch-router"} if name else None
