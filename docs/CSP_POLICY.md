# CSP для веба NOX (рекомендация; применяется заголовком на K1, не meta)
Решение 19.12 (PL-004 / DSN-019): CSP задаётся HTTP-заголовком `Content-Security-Policy` на стороне K1, потому что `<meta>` не поддерживает report-only и без проверки в браузере может сломать inline-стили. В вебе нет iframe-раннера кода, нет `eval`.

Рекомендуемая стартовая политика (сначала в режиме `Content-Security-Policy-Report-Only`, затем enforce после браузерного прогона OD-16):

```
default-src 'self';
script-src 'self' 'wasm-unsafe-eval';
style-src 'self' 'unsafe-inline';
img-src 'self' data: blob:;
media-src 'self' blob:;
font-src 'self' data:;
connect-src 'self';
worker-src 'self' blob:;
frame-src 'self' blob:;
object-src 'none';
base-uri 'self';
form-action 'self'
```

Основания (по коду r5): inline-стилей в JS один (`lib/cssvars.js`, style-attr) и `style-src 'unsafe-inline'` нужен Web Awesome/Konva/Excalidraw, пока не проверено обратное; `wasm-unsafe-eval` — tesseract/vad-web; `blob:` — аудио/видео из `URL.createObjectURL` и workers; `connect-src 'self'` — API того же происхождения (`/v7/*`, `/api/*`). Если веб и K1 на разных origin — добавить origin K1 в `connect-src`/`media-src`/`img-src`.

**Не проверено в браузере:** политика не прогонялась (нужен OD-16). До прогона — только Report-Only.
