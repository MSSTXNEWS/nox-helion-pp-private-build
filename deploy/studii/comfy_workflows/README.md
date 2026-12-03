Шаблон photo.json: flux1-dev-fp8 (checkpoint с CLIP+VAE в одном файле, models/checkpoints), txt2img, batch_size=3 (3 варианта), upscale x1.5 lanczos (без доп. моделей).
Плейсхолдеры подставляет studio._wf: "{{PROMPT}}" (в кавычках), {{SEED}} {{W}} {{H}} (без кавычек, числа). До подстановки файл не валидный JSON — так задумано.
Нет чекпойнта на сервере -> ComfyUI вернёт ошибку -> HOLD. Для апскейла моделью (4x-UltraSharp) заменить узел 8 на UpscaleModelLoader+ImageUpscaleWithModel.
Копируется install.sh в state/comfy_workflows/.
