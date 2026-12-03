# -*- coding: utf-8 -*-
"""#17 Проверка фото-студии: ComfyUI :8188 поднят -> гоняет photo.json (3 варианта + upscale); иначе HOLD. Обучение не трогает."""
import json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common, studio
def main(prompt="тест: красный кирпичный дом на холме, закат, 35мм"):
    p = common.port("comfy")
    try: urllib.request.urlopen(f"http://127.0.0.1:{p}/system_stats", timeout=4)
    except Exception as e: return common.hold(f"ComfyUI не отвечает на :{p} ({str(e)[:60]}) — поднять ComfyUI + положить flux1-dev-fp8.safetensors")
    if not os.path.exists(common.STATE + "/comfy_workflows/photo.json"):
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "comfy_workflows", "photo.json")
        return common.hold("нет state/comfy_workflows/photo.json (скопировать из %s)" % src)
    r = studio.photo(prompt, 1024, 1024)
    if isinstance(r, dict) and r.get("status") == "HOLD": return r
    imgs = [i for o in (r or {}).values() for i in o.get("images", [])] if isinstance(r, dict) else []
    return dict(status="OK" if imgs else "FAIL", images=len(imgs), expected=3)
if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:2]), ensure_ascii=False))
