#!/usr/bin/env python3
# Каталог «страница → готовое»: правила по названию, первое совпадение. Поля: регулярка | пакеты | шаблон (репозиторий) | вау-приём
import re
CAT=r'''
пространство снов ¦ three, motion ¦ mrdoob/three.js ¦ парящие объёмные сцены, туман и свет
игры и мини|people:games ¦ phaser, canvas-confetti ¦ phaserjs/template-vite ¦ витрина обложек с рамкой фокуса, частицы
continuity|pc control|мобилка ¦ xstate ¦ novnc/noVNC ¦ живой экран устройства в рамке, перенос одним жестом
безопасност|киберзащ|^style|убежищ|^stop|permissions ¦ xstate, tweakpane ¦ Lissy93/dashy ¦ щит-подтверждение опасных действий
дашборды|диспетчер ¦ uplot, gridstack ¦ louislam/uptime-kuma ¦ кольца нагрузки, бегущие графики, ядро пульсирует
настройк ¦ xstate, tweakpane ¦ Lissy93/dashy ¦ переключатели с отдачей, живой предпросмотр темы
pptx studio|презентац|питч|pitch ¦ reveal.js, docxtemplater ¦ slidevjs/slidev ¦ кинопереходы между слайдами
^дизайн:|дизайнер ¦ fabric, konva ¦ scaleflex/filerobot-image-editor ¦ свободный холст, бренд-палитра
погод ¦ maplibre-gl, echarts ¦ vasturiano/globe.gl ¦ вращающийся глобус, слой осадков
обучающие карточки ¦ ts-fsrs, motion ¦ jupyterlite/jupyterlite ¦ переворот карточки, кольца прогресса
^главная|hud-оформл|семейства виджет|виджеты|самосборка|паспорт элем|избранное|atlas|атлас|fact-atlas|все студии|студии \(хаб|конструктор / атель|^spaces|^mini|пространства|инструменты \(кальк|реестр ролей|team/roles|сервисы release|experience learn|^style$ ¦ gridstack, embla-carousel, motion ¦ Lissy93/dashy ¦ живые плитки разных размеров с наклоном (vanilla-tilt) и шейдерным фоном (shaders)
резонанс|разговор|помощник|chat|messenger|social-inbox|инициативы|что у меня в голове ¦ deep-chat, @assistant-ui/react, marked ¦ assistant-ui/assistant-ui ¦ поток ответа по словам, волны голоса, раскрывашка хода мысли
консилиум|cross-check|verification|сравнение решений|holdout|baseline ¦ @assistant-ui/react, gridstack ¦ assistant-ui/assistant-ui ¦ колонки советников, статусы загораются по мере ответа
голос|calls|звонк|live-translate|присутств|орб ¦ @ricky0123/vad-web, wavesurfer.js ¦ livekit/components-js ¦ живой орб, реагирующий на голос (audioMotion-analyzer)
перевод|локализац|языки|languages|страны и языки|лингвист ¦ franc-min, maplibre-gl ¦ Helsinki-NLP/Opus-MT ¦ три колонки, перетекание текста, карта языков
персон|persona|личност|биограф|кто я|anima|помню|дневник|мастерская себя|любопытство|social-profile|я / устр|trait ¦ cytoscape, motion ¦ vasturiano/3d-force-graph ¦ объёмный портрет-граф черт, карточка с бликом
памят|мозг|разум|дворец|knowledge|вики|база знаний|\bграф\b|граф доказ|наука о граф|история|журнал|событ|^пульс|chat-history|provenance|sources|источник|confidence|отношения|contacts|relationship|replay ¦ 3d-force-graph, sigma, graphology, vis-timeline ¦ jacomyal/sigma.js ¦ 3D-граф связей с облётом камеры, лента времени
поиск|browser|палитра|research|исследован|разведка ¦ fuse.js, minisearch, @orama/orama ¦ langchain-ai/open_deep_research ¦ палитра Ctrl+K (ninja-keys), веер источников
читалк|книг|pdf|анализ документ|library|guides|reference|юридические док ¦ pdfjs-dist, pdf-lib, epubjs ¦ johnfactotum/foliate-js ¦ перелистывание страниц (page-flip)
редактор кода|код-студ|вайб|разработк|^веб$|приложения|мобильные прил|api-продукт|site-factory|сайты|конструктор сайт|saas ¦ monaco-editor, @webcontainer/api, @xterm/xterm ¦ stackblitz-labs/bolt.diy ¦ живой предпросмотр рядом с кодом, «бегущий» diff
редактор|писател|роман|литератур|комед|абсурд|пароди|издательств|заметк|документ|научные публ|символьное право|юр ¦ @tiptap/core, @blocknote/core ¦ steven-tey/novel ¦ чистый лист с плавающими панелями, подсказка по Tab
комикс|манг|вебтун|раскадров|фабрика мечт ¦ konva, fabric ¦ scaleflex/filerobot-image-editor ¦ разворот кадров, перетаскивание панелей
доска|холст|excalidraw|совместная|схем|диаграм ¦ @excalidraw/excalidraw, mermaid, yjs ¦ excalidraw/excalidraw ¦ курсоры участников, рисованные линии
канбан|task orch|цели|okr|управление|повестка|привычк|входящее|проект|закупк ¦ sortablejs, frappe-gantt ¦ riktar/jkanban ¦ карточки с физикой перетаскивания, конфетти при закрытии
календар ¦ @fullcalendar/core ¦ calcom/cal.com ¦ плавный переход месяц-неделя
таблиц|риск|финзамет|ценообраз|эконометр|анализ данных|данные|причинн|портфел|венчур|\bрост\b|гранты ¦ echarts, @tanstack/table-core, mathjs ¦ dream-num/univer ¦ числа перекручиваются (number-flow), тепловая матрица
презентац|pitch|питч|pptx ¦ reveal.js, docxtemplater ¦ slidevjs/slidev ¦ кинопереходы между слайдами
видео|монтаж|кинотеатр|кино|театр|film|movie|премьер|сцен|анимац ¦ video.js, hls.js, mediabunny, media-chrome ¦ meepcastana/KubeezCut ¦ таймлайн с WebGPU-эффектами, затемнение зала
музык|аудио|звук|подкаст|акустик ¦ tone, @tonejs/midi, wavesurfer.js ¦ Tonejs/Tone.js ¦ спектр на весь фон, крутящаяся пластинка
фото|image|\bатель|дизайн|\bарт|художник|графич|мода|интерьер|галере|воображар|коллекц|экспериментал|vector|эффект ¦ fabric, pixi.js, photoswipe ¦ scaleflex/filerobot-image-editor ¦ галерея с глубиной, шейдерные переходы
2048|игр|геймдиз|достижен|интерактивн|фэнтези|франшиз ¦ phaser, chess.js, canvas-confetti ¦ phaserjs/template-vite ¦ частицы, свечение достижений
3d|архитектур(а)?$|симуляц|робот|геометрия|изобретен|виртуальные миры|конструктор вселен|цивилиз|smart-home ¦ three, @dimforge/rapier3d-compat, urdf-loader ¦ mrdoob/three.js ¦ орбитальная камера, объёмный свет
астроном|земля|погод|карт|world:|туризм|гостеприим|social-connections ¦ globe.gl, maplibre-gl, astronomy-engine ¦ vasturiano/globe.gl ¦ вращающийся глобус, слой осадков
курс(ы)? валют|^курсы|крипто|бизнес|стартап|marketing|маркет|розничн|партн|медиасеть|social|mail|creative|connectors ¦ lightweight-charts, echarts ¦ tradingview/lightweight-charts ¦ живые свечи, спарклайны
новост|дайджест|сводк|feed ¦ embla-carousel, marked ¦ nkanaev/yarr ¦ лента-карусель с параллаксом обложек
обучен|академ|образован|edtech|навык|fsrs|повторен|лаборатор|математ|алгоритм|теорем|теория|когнитив|сжатие|эволюц|lora|day/night|rollback|evaluation|наука|научн|фронтир ¦ ts-fsrs, mathlive, echarts ¦ jupyterlite/jupyterlite ¦ кольца прогресса, переворот карточки
диспетч|cpu|gpu|статус|панели мозга|дашборд|сенсор|тело|самолеч|инцидент|сложные сист|resource|system|систем|rой|^рой|обсерват|предвиден|релиз|release truth|правда о сборке ¦ uplot, echarts-gl ¦ louislam/uptime-kuma ¦ кольца нагрузки, бегущие графики, ядро пульсирует
pc control|загрузк|установк|настройк|мобилка|pwa|android|continuity|безопасност|киберзащ|реестр|^stop|убежищ|permissions|boundaries|hold ¦ xstate, tweakpane ¦ novnc/noVNC ¦ переключатели с отдачей, подтверждение опасных действий щитом
юрист|дело ¦ @tiptap/core, pdfjs-dist, vis-timeline ¦ docling-project/docling ¦ лента дела, подсветка норм
автоматиз|агент|оркестр|скилл ¦ xstate, @maxgraph/core ¦ retejs/rete ¦ узлы с бегущими импульсами
сравнение двух ¦ diff, diff2html ¦ kpdecker/jsdiff ¦ две колонки, синхронная прокрутка, подсветка отличий
архитектор ¦ @maxgraph/core, cytoscape ¦ retejs/rete ¦ слоёная схема системы
инноваци ¦ d3, motion ¦ assistant-ui/assistant-ui ¦ пузыри идей, склеивающиеся в темы
'''
R=[tuple(x.strip() for x in l.split(' ¦ ')) for l in CAT.strip().split('\n')]
def pick(title):
    t=title.lower()
    for rx,pk,tp,wow in R:
        if re.search(rx.strip(),t): return pk.split(', '),tp,wow
    return None
if __name__=='__main__':
    import json,collections
    P=json.load(open('data/sitemap.json'));m=[p['title'] for p in P if not pick(p['title'])]
    print(len(P),'без правила',len(m),m)
