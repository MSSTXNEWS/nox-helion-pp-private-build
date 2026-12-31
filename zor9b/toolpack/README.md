# Инструменты ЗОР на готовых библиотеках
`npm i && npm test`. Языки OCR: скопировать `*.gz` из `node_modules/@tesseract.js-data/{eng,rus}/4.0.0_best_int/` в `lang/`.

Подключение в расширение (не сделано): сборщиком положить библиотеки внутрь пакета (MV3 запрещает удалённый код),
python запускать в странице `sandbox` из манифеста с `connect-src 'self'` и в Worker с таймаутом (terminate),
веб-инструментам дать host_permissions, для MCP передать адреса серверов и окно подтверждения в `runWithTools({confirm})`.
