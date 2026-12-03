# -*- coding: utf-8 -*-
"""device_map: распределение моделей NOX по УСТРОЙСТВАМ (карта/процессор/оперативка).
Железо: Q RTX 8000 = 48ГБ VRAM (карта), ~128ГБ RAM (оперативка), CPU (процессор).
Политика (архитектура Создателя):
 - КАРТА резидентно (gpu_resident): ТЕЛО (ядро) + СУПЕРКОНТЕКСТ (ctx-14b-1m) — всегда в VRAM.
 - КАРТА по очереди (gpu_swap): крупный СОВЕТ — советники грузятся в VRAM по одному, llama-swap чередует.
 - КАРТА по требованию (gpu_fn): средние функции 3-8B (зрение, OCR, сильный код/матан, сильный STT/TTS) — в VRAM когда зовут.
 - ПРОЦЕССОР всегда (cpu): МИКРОЯДРА — мелкие функции <=2B и энкодеры (классиф., NER, NLI, эмоция, guard, роутер, VAD,
   реранк-лёгкий, эмбеддер-лёгкий, draft, факт-чек, суммаризатор, мелкий перевод/STT CPU). Быстрые на CPU, не занимают VRAM,
   работают параллельно карте -> рефлексы/сенсоры мгновенны и не конкурируют с советом за видеопамять.
 - ОПЕРАТИВКА (ram_cache): веса swap-советников кэшируются в RAM -> своп в VRAM мгновенный (без чтения с диска).
Выдаёт state/device_map.json и печатает человекочитаемую таблицу. Только stdlib."""
import json, os, re, sys

ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
MAP = os.environ.get("NOX_MODEL_MAP") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "model_map.json")
OUT = os.environ.get("NOX_DEVICE_MAP") or (ROOT + "/state/device_map.json")

CORE_RESIDENT = {"ctx-14b-1m"}          # суперконтекст держим в ядре (карта), рядом с телом
CPU_TINY_GB = float(os.environ.get("NOX_CPU_TINY_GB", "2.0"))   # <= этого размера -> процессор

def size_b(name, role=""):
    """Оценка размера в млрд параметров из имени (…-7b, 1.5b, 600m, 0.6b). Нет числа (энкодеры) -> крошечный (0)."""
    low = name.lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*b\b", low)
    if m: return float(m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\s*m\b", low)
    if m: return float(m.group(1)) / 1000.0
    return 0.0  # энкодер/onnx/крошечный

def device_of(m):
    fn = m.get("fn_role", "")
    name = m.get("name", "")
    if fn == "body" or fn == "body_mtp":
        return "gpu_resident", "ядро/тело всегда в VRAM"
    if name in CORE_RESIDENT:
        return "gpu_resident", "суперконтекст в ядре (длинная память рядом с телом)"
    if fn == "advisor":
        return "gpu_swap", "совет: по очереди в VRAM, веса в оперативке"
    sz = size_b(name)
    if sz <= CPU_TINY_GB:
        return "cpu", f"микроядро {sz or '<1'}B — быстро на процессоре, не занимает VRAM"
    return "gpu_fn", f"функция {sz}B — в VRAM по требованию"

def build():
    data = json.load(open(MAP, encoding="utf-8"))
    rows = []
    for m in data:
        dev, why = device_of(m)
        rows.append({"name": m.get("name"), "fn_role": m.get("fn_role"), "role": m.get("role", ""),
                     "size_b": size_b(m.get("name", "")), "priority": m.get("priority", 9),
                     "device": dev, "why": why, "path": m.get("path"), "stream_ok": bool(m.get("stream_ok"))})
    order = {"gpu_resident": 0, "gpu_swap": 1, "gpu_fn": 2, "cpu": 3, "ram_cache": 4}
    rows.sort(key=lambda r: (order.get(r["device"], 9), r["priority"], r["name"]))
    # веса swap-советников кэшируем в оперативку
    ram_cache = [r["name"] for r in rows if r["device"] == "gpu_swap"]
    out = {"hardware": {"gpu": "Q RTX 8000 48GB", "ram_gb": 128, "cpu": True},
           "policy_cpu_tiny_gb": CPU_TINY_GB, "ram_cache_for_swap": ram_cache,
           "models": rows,
           "summary": {d: [r["name"] for r in rows if r["device"] == d] for d in ("gpu_resident", "gpu_swap", "gpu_fn", "cpu")}}
    return out

def main():
    out = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    s = out["summary"]
    LAB = {"gpu_resident": "КАРТА·резидент (всегда в VRAM)", "gpu_swap": "КАРТА·своп (совет по очереди)",
           "gpu_fn": "КАРТА·по требованию (функции 3-8B)", "cpu": "ПРОЦЕССОР·всегда (микроядра)"}
    print("РАСПРЕДЕЛЕНИЕ МОДЕЛЕЙ NOX ПО УСТРОЙСТВАМ")
    print("железо: карта Q RTX 8000 48ГБ · оперативка 128ГБ · процессор\n")
    for d in ("gpu_resident", "gpu_swap", "gpu_fn", "cpu"):
        names = s[d]
        print(f"== {LAB[d]} — {len(names)} шт ==")
        for r in out["models"]:
            if r["device"] == d:
                print(f"   {r['name']:26} {('%.1fB'%r['size_b']) if r['size_b'] else 'энкодер':>8}  · {r['role'][:46]}")
        print()
    print(f"ОПЕРАТИВКА (кэш весов для мгновенного свопа): {len(out['ram_cache_for_swap'])} советников")
    print(f"ИТОГ: карта-резидент {len(s['gpu_resident'])} | совет-своп {len(s['gpu_swap'])} | карта-функции {len(s['gpu_fn'])} | ПРОЦЕССОР {len(s['cpu'])}")
    print("карта:", OUT)

if __name__ == "__main__":
    main()
