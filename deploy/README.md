# NOX deploy bundle (через GitHub)

На сервере (/workspace/nox):

1) Фикс каскада (крупный совет в swap, с proxy) — ПРИОРИТЕТ:
   bash /tmp/noxops/deploy/fix_cascade.sh

2) Полный запуск 24/7 (8 шагов: чистка→нано→каскад→службы→Я→веб→чат→самодописание):
   bash /tmp/noxops/deploy/full.sh

3) Веб: deploy/web/nox_web_dist.zip (dist + Caddyfile + DEPLOY.md)

Канон-апдейт: deploy/CANON_UPDATE_03_12_vecher.md
