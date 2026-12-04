# control/approved — ПРИПАРКОВАННЫЕ команды (ждут Создателя)
Поллер читает только `control/slot*.cmd` (glob НЕ рекурсивный) — файлы здесь НИКОГДА не исполняются сами.
Одобрить = переименовать в свободный слот и запушить в ops-activate (или сказать ассистенту «одобряю A#»):
`git mv control/approved/A1_web_live_redesign.cmd control/slot21.cmd && git commit -m "approve A1" && git push origin ops-activate`
(A1->slot21, A2->slot22, A3->slot23, A4->slot24, A5->slot25). Каждая команда сама проверяет свои предпосылки и при их отсутствии пишет HOLD.

Добавлено: A7b -> slot27, A9 -> slot26, A10 -> slot28 (свободные слоты). Активация — одна строка в шапке каждого файла.

Ревизия 04.12 (независимый аудит): A10 переименован -> `A10_full_enable_rerun_redesign_round3.cmd` (пин 6387bd7; slot28). Добавлено: A11 (`A11_reload_models_integrity.cmd`) -> slot29 — перезапуск загрузчика на версии с независимой сверкой sha;
A12 (`A12_live_verify.cmd`) -> slot30 — read-only снимок фактов для docs/NOX_REMAINING_CHECKLIST.md раздел C (строки `VERIFY ...` на /status.html).
