/* x/bus-routes.js — маршруты части B. Владелец: часть B.
   Здесь только адреса, которые B_server.md (раздел 2.2) указывает по коду веб-моста (bridge/nox_webapi.py).
   Снимают hold по умолчанию из h01-bus.js. Живой ответ сервера ещё не проверен: если адреса нет, будет «Нет данных». */
NOXbus.route('training.status',{method:'GET',url:'/api/nox/training/status',kind:'json'});
NOXbus.route('activity.get',{method:'GET',url:'/api/nox/activity',kind:'json'});
NOXbus.route('notes.list',{method:'GET',url:'/api/nox/notes',kind:'json'});
NOXbus.route('notes.save',{method:'POST',url:'/api/nox/notes',kind:'json'});
NOXbus.route('voice.status',{method:'GET',url:'/api/voice/status',kind:'json'});
NOXbus.route('pc.metrics',{method:'GET',url:'/api/pc-metrics',kind:'json'});
