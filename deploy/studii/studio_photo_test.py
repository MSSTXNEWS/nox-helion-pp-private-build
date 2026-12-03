# -*- coding: utf-8 -*-
"""#17 Проверка фото-студии: flux на диске + ComfyUI (автозапуск если есть main.py) -> photo.json (3 варианта + upscale); иначе честный HOLD. Обучение не трогает."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common, studio
def main(prompt="тест: красный кирпичный дом на холме, закат, 35мм"):
    st = studio.photo_status()
    if st["flux"] is None or st["flux"]["missing"] or not (st["comfy_up"] or st["comfy_dir"]):
        return common.hold(st["hold"] or "поднять ComfyUI :%d" % common.port("comfy"), status_detail=st)
    r = studio.photo(prompt, 1024, 1024)
    if isinstance(r, dict) and r.get("status") == "HOLD": return r
    imgs = [i for o in (r or {}).values() for i in o.get("images", [])] if isinstance(r, dict) else []
    return dict(status="OK" if imgs else "FAIL", images=len(imgs), expected=3)
if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:2]), ensure_ascii=False))
