import re,os,json,csv,glob,subprocess,collections
R=os.getcwd().rstrip('/')+'/'
def rd(p):
    try: return open(R+p,encoding='utf-8',errors='ignore').read()
    except: return None
def ln(p,rx,flags=0):
    t=rd(p)
    if t is None: return None
    for i,l in enumerate(t.split('\n'),1):
        if re.search(rx,l,flags): return f'{p}:{i}'
    return None
def A(p,rx,desc,miss,flags=0):
    h=ln(p,rx,flags); return (h is not None, f'{desc} → {h}' if h else '', miss)
CSS=[f for f in glob.glob(R+'src/**/*.css',recursive=True)]
JS=[f for f in glob.glob(R+'src/**/*.js',recursive=True)]
def rel(f): return f[len(R):]
# ---- сканы
def strip(c): return re.sub(r'/\*.*?\*/','',c,flags=re.S)
tap=[];fonts=[];media=collections.Counter();reduce_miss=[];fc=[];rm=[]
for f in CSS:
    c=strip(open(f,encoding='utf-8',errors='ignore').read()); r=rel(f)
    for m in re.finditer(r'@media[^{]*\(\s*(?:max|min)-width\s*:\s*(\d+)px',c): media[m.group(1)]+=1
    for m in re.finditer(r'([^{}]+)\{([^{}]*)\}',c):
        sel,d=m.group(1).strip(),m.group(2)
        if re.search(r'button|\.btn|\bbtn\b|\.tile|chip|::part\(base\)|-btn|__close|\bselect\b|\.act\b|\.cb-|\.dl\b|\bsummary\b',sel,re.I):
            for k in re.finditer(r'(?<![\w-])(min-height|height|min-width|width)\s*:\s*(\d+(?:\.\d+)?)px',d):
                if float(k.group(2))<44 and not re.search(r'(max-|line-)',k.group(0)): tap.append((r,sel[:60],k.group(1)+':'+k.group(2)+'px'))
        for k in re.finditer(r'font-size\s*:\s*(\d+(?:\.\d+)?)px',d):
            if float(k.group(1))<11: fonts.append((r,sel[:50],k.group(1)))
    if re.search(r'@keyframes|animation\s*:|transition\s*:',c):
        if 'prefers-reduced-motion' not in c: reduce_miss.append(r)
    if 'forced-colors' in c: fc.append(r)
    if 'prefers-reduced-motion' in c: rm.append(r)
src_css=[f for f in CSS]
html=rd('index.html'); man=json.loads(rd('manifest.webmanifest'))
sw=rd('sw.js')
precache=len(re.findall(r'"url":"',sw))
def sh(cmd,cwd=R):
    r=subprocess.run(cmd,shell=True,cwd=cwd,capture_output=True,text=True); return r.returncode,(r.stdout+r.stderr)
rc_dc,out_dc=sh('node tools/design_check.mjs src')
dc=json.loads(out_dc) if rc_dc==0 else {}
rc_t,out_t=sh('node --test tests/*.test.mjs tests/voice/*.mjs 2>&1 | grep -E "^# (pass|fail)"')
rc_mk,out_mk=sh('python3 -I tools/mk_line_check.py 2>&1 | tail -2')
tot_js=sum(os.path.getsize(f) for f in JS if '/vendor/' not in f); tot_css=sum(os.path.getsize(f) for f in CSS)
FACT=dict(tap=len(tap),fonts=len(fonts),media=dict(media),precache=precache,design_ok=dc.get('ok'),tests=out_t.replace('\n',' '),mk=out_mk.strip().replace('\n',' | '),reduce_miss=reduce_miss,fc=fc,rm=len(rm),js_kb=round(tot_js/1024),css_kb=round(tot_css/1024))


# ================= проверки по карточкам =================
def has(p,rx,fl=0): return ln(p,rx,fl)
CH='src/components/nox-chat.js'
def OPEN(p): return os.path.exists(R+p)
def card_checks(cid):
    c=[]
    a=lambda *x,**k: c.append(A(*x,**k))
    if cid=='MOB-101':
        c.append((OPEN('docs/DEVICE_MATRIX.md') or bool(glob.glob(R+'docs/*DEVICE*')),'','файла матрицы устройств в docs/ нет (glob docs/*DEVICE*)'))
    if cid=='MOB-102':
        n=len(media); c.append((n<=4,f'различных ширин в @media: {n} {sorted(media,key=int)}','в src/*.css {n} разных значений ширины в @media (цель ≤4); токены --bp-s/--bp-m не заведены'.format(n=n)))
        a('src/mobile.css',r'@media \(max-width:389px\)','шкала ≤389 в mobile.css','нет правила узкого телефона')
        a('src/mobile.css',r'overflow-x:clip','горизонтальный скролл страницы подавлен (overflow-x:clip)','нет защиты от hscroll')
        c.append((False,'','скрипта elementFromPoint/hscroll в tools/ нет (ls tools)'))
    if cid=='MOB-103':
        a('index.html',r'viewport-fit=cover','meta viewport-fit=cover','нет viewport-fit=cover')
        a('index.html',r'interactive-widget=resizes-content','meta interactive-widget','нет interactive-widget')
        a('src/mobile.css',r'100dvh','dvh в mobile.css','нет dvh')
        a('src/mobile-nav.js',r'visualViewport','visualViewport в mobile-nav.js','нет visualViewport')
        a('src/mobile-nav.css',r'safe-area-inset-bottom','safe-area снизу у панели','нет safe-area снизу')
    if cid in('MOB-104','MOB-105'):
        a('src/mobile-nav.js',r"matchMedia\('\(max-width: 600px\)'\)",'порог ≤600 в mobile-nav.js','порог не 600')
        a('src/mobile-nav.js',r"const LEFT = \['home', 'chat'\]",'слоты LEFT/RIGHT + орб + ЕЩЁ','нет 6 слотов')
        a('src/mobile-nav.css',r'min-height:48px','цель 48px в mobile-nav.css','нет 48px')
    if cid=='MOB-106':
        a('src/mobile.css',r'html\[data-mnav\] nox-dock\{display:none\}','dock скрыт при data-mnav','нет скрытия dock')
        a('src/mobile.css',r'min-width:601px\) and \(max-width:1024px\)','правила 601–1024','нет правил планшета')
    if cid=='MOB-107':
        a('src/mobile.css',r'@media \(pointer:coarse\)','coarse-блок ≥44 в mobile.css','нет coarse-блока')
        c.append((len(tap)==0,f'правил CSS с высотой/шириной <44px у интерактива: {len(tap)} (напр. {tap[3][0]} {tap[3][1]} {tap[3][2]})','{n} правил оставляют цель <44px без отдельного coarse-перекрытия: '.format(n=len(tap))+'; '.join(f'{t[0]} {t[1]} {t[2]}' for t in tap[:8])))
    if cid=='MOB-108':
        a('src/mobile-nav.js',r'nx-mnav__orb','орб в mobile-nav.js','нет орба')
        a('src/mobile-nav.js',r'CORE8','радиал CORE8','нет CORE8')
        a('src/mobile-nav.js',r'LONG_MS','long-press порог','нет long-press')
    if cid=='MOB-109':
        a('src/ai-mobile-panel.js',r'popstate','popstate закрывает лист','нет «назад»')
        a('src/ai-mobile-panel.js',r'inert','inert фона','нет inert')
        a('src/ai-mobile-panel.js',r'Escape','Esc закрывает','нет Esc')
        a('src/mobile-nav.js',r'snap\(','peek/half/full в «Ещё»','нет snap')
    if cid=='MOB-110':
        c.append((man.get('display')=='standalone',f'manifest display={man.get("display")}','manifest не standalone'))
    if cid=='MOB-111':
        a('src/mobile.js',r"data-variant', 'mobile'",'touch-вариант по умолчанию','нет авто-варианта')
        a('src/mobile.css',r'nox-market\[data-variant="mobile"\] \.mk-grid','2 колонки у touch','нет сетки touch')
    if cid=='MOB-112':
        a('src/tiles-market.css',r'max-width:600px\)\{body>\.nz-switch\{display:none','плавающий переключатель скрыт ≤600','переключатель не скрыт')
        a('src/mobile.css',r'nx-ai-fab','позиция FAB «ИИ» над панелью (mobile.css)','нет правила FAB')
    if cid=='MOB-113':
        a('src/market/market.js',r'contextmenu|pointerdown','long-press/контекст на плитке','нет long-press')
        a('src/market/market.js',r'mk-hero','карусель','нет карусели')
        a('src/market/market.js',r'mk-state','пустое состояние','нет empty')
    if cid=='MOB-114':
        a('src/mobile.css',r'nox-chat #inp\{font-size:16px\}','16px в поле чата (coarse)','нет 16px')
        a('src/mobile-nav.js',r"dataset\.kb",'data-kb при клавиатуре','нет data-kb')
        a('src/chat.css',r'safe-area-inset-bottom','safe-area у композера','нет safe-area')
    if cid=='MOB-115':
        a(CH,r'chStop','кнопка STOP в чате','нет STOP')
        a('src/mobile.css',r'nox-chat #chStop','≥44 у STOP (coarse)','нет 44 у STOP')
    if cid=='MOB-116':
        c.append((has(CH,r'type="file"|type=.file') is not None,'','в nox-chat.js нет <input type=file>/capture; контракт загрузки на сервере не объявлен'))
    if cid=='MOB-117':
        c.append((has(CH,r'swipe|touchstart|pointermove') is not None,'','в nox-chat.js нет обработчиков свайпа/long-press по сообщению (grep swipe|touchstart|pointermove пуст)'))
    if cid=='MOB-118':
        a(CH,r'wa-drawer','колонки → wa-drawer','нет drawer')
        c.append((False,'','шапки чата с орб-якорем нет (grep orb в nox-chat.js пуст)') if has(CH,r'nox-orb|orb') is None else (True,'орб в чате',''))
    if cid=='MOB-119':
        a('src/ai-mobile-sheet.js',r'createVoice','createVoice в листе ИИ','нет createVoice')
        a('src/voice/mic.js',r'getUserMedia','getUserMedia','нет захвата mic')
        a('src/voice/ptt.js',r'pointer','PTT на pointer events','нет PTT')
        a('src/voice/mic.js',r'NotAllowed|denied|Permission','обработка отказа в доступе к mic','нет обработки отказа mic')
    if cid=='MOB-120':
        c.append((OPEN('vendor/vad-web/ort/ort-wasm-simd-threaded.wasm') and OPEN('vendor/vad-web/dist/silero_vad_v5.onnx'),'vendor/vad-web: ort-wasm + silero_vad_v5.onnx лежат','нет wasm/onnx'))
        a('src/voice/vad.js',r'MicVAD','MicVAD в vad.js','нет MicVAD')
        c.append((False,'','клиент VAD не запускался на устройстве; батарея/CPU не измерены'))
    if cid=='MOB-121':
        c.append((has('src/voice/index.js',r'smart_?turn|SmartTurn',re.I) is not None,'','Smart Turn в голосовой цепочке src/voice не подключён (grep пуст; только статус-строка в ai-mobile-sheet.js); K1: на ru не различает реплики'))
    if cid=='MOB-122':
        a('src/voice-extras.js',r'attachListenButton','кнопка «Слушать»','нет «Слушать»')
        c.append((has('src/voice/config.js',r'TTS_VOICE:\s*W\.ttsVoice \|\| null') is None,'','TTS_VOICE=null: мужской голос не выбран (OWNER)'))
        a('src/ai-mobile-sheet.js',r'/v7/voice/status','статус /v7/voice/status','нет статуса')
    if cid=='MOB-123':
        a('src/voice-extras.js',r'orbTapAction','barge-in тапом по орбу','нет barge-in')
        a('src/voice/index.js',r'visibilitychange','освобождение mic в фоне','нет visibilitychange')
        c.append((has('src/voice/index.js',r'mediaSession|wakeLock') is not None,'','Media Session / Wake Lock не используются (grep пуст)'))
    if cid=='MOB-124':
        a('src/mobile-nav.js',r'nox:presence','состояние орба из nox:presence','нет привязки')
        c.append((has('src/mobile-nav.js',r'cost|стоимост|eco',re.I) is not None,'','стоимость/ECO орба на телефоне в mobile-nav.js не отображается (grep cost|стоимост|eco пуст)'))
    if cid=='MOB-125':
        l=has('src/scene.js',r'autoLevel'); a('src/scene.js',r"pointer:\s*coarse",'coarse в scene.js','нет coarse-ветки')
        c.append((False,'','патч «coarse → eco» не применён: scene.js защищён (OWNER)'))
    if cid=='MOB-126':
        ic=man.get('icons',[]); c.append((man.get('id') is not None,f'manifest id={man.get("id")}','нет id'))
        c.append((any(i.get('purpose')=='maskable' for i in ic) and any(i.get('purpose')=='any' for i in ic),f'иконки: {[i["purpose"] for i in ic]}','any/maskable не разделены'))
        c.append((len(man.get('shortcuts',[]))>=2,f'shortcuts: {len(man.get("shortcuts",[]))}','мало shortcuts'))
        c.append((OPEN('icons/apple-touch-icon-180.png'),'apple-touch-icon-180.png есть','нет apple-touch 180'))
        c.append((has('index.html',r'apple-mobile-web-app-capable') is not None,'','нет <meta apple-mobile-web-app-capable> и iOS splash (apple-touch-startup-image) — grep index.html пуст'))
    if cid=='MOB-127':
        c.append((False,'','проверка iOS PWA невозможна без iPhone; <meta apple-mobile-web-app-*> и splash отсутствуют'))
    if cid=='MOB-128':
        c.append((precache>0,f'sw.js: записей precache {precache}','нет precache'))
        c.append((has('sw.js',r'offline\.html') is not None,'sw.js: navigate-fallback → offline.html','нет offline-fallback'))
        c.append((False,'','офлайн-навигация отдаёт offline.html, а не кэшированный index.html (sw.js: catch → caches.match(offline.html)); оболочка приложения офлайн не открывается; офлайн-UX экранов не проверен'))
    if cid=='MOB-129':
        c.append((has('src/shell.js',r'pushManager|PushManager') is not None or has('src/pages/settings.js',r'pushManager|PushManager') is not None,'','Push-подписки в коде нет (grep pushManager пуст); VAPID на сервере отсутствует'))
    if cid=='MOB-130':
        c.append((False,f'статика: JS src {FACT["js_kb"]} КБ, CSS src {FACT["css_kb"]} КБ (без vendor)','LCP/INP/CLS не измерялись'))
    if cid=='MOB-131':
        a('src/mobile.js',r'saveData','Save-Data/2G/3G → data-save','нет Save-Data')
        a('src/mobile.css',r'data-save','правила data-save','нет CSS data-save')
    if cid=='MOB-132':
        c.append((len(fonts)==0,f'font-size <11px в CSS: {len(fonts)} {fonts[:2]}','остаются font-size <11px: '+'; '.join(f'{f[0]} {f[1]} {f[2]}px' for f in fonts)))
        c.append((False,'','Dynamic Type/масштаб текста 200% не проверялся (нет rem-аудита)'))
    if cid=='MOB-133':
        a('index.html',r'id="live"[^>]*aria-live|aria-live[^>]*id="live"|id="live"','live-регион #live','нет live')
        a('src/ai-mobile-panel.js',r'aria-modal','aria-modal у листа','нет aria-modal')
        a('src/mobile-nav.js',r'aria-label','aria-label у навигации','нет aria-label')
        c.append((False,'','VoiceOver/TalkBack не прогонялись'))
    if cid=='MOB-134':
        c.append((len(reduce_miss)==0,f'CSS с анимациями без prefers-reduced-motion: {reduce_miss}','файлы с анимациями без reduced-motion: '+', '.join(reduce_miss)))
        a('src/voice-extras.js',r'noxQEff|eco','ECO-гейт хаптики','нет ECO-гейта')
    if cid=='MOB-135':
        a('src/mobile.css',r'forced-colors','forced-colors в mobile.css','нет forced-colors')
        a('index.html',r'theme-color','meta theme-color','нет theme-color')
        c.append((False,'','единый theme-color для светлой схемы (media=prefers-color-scheme) не задан; тема — решение OD-07') if not has('index.html',r'theme-color[^>]*media') else (True,'',''))
    if cid=='MOB-136':
        a('src/ai-scope.js',r'LOCAL_ONLY','метка LOCAL_ONLY (ai-scope.js)','нет LOCAL_ONLY')
        a('src/components/nox-consent.js',r'class|customElements','nox-consent есть','нет consent')
        c.append((False,'','определение LOCAL_ONLY одной строкой от владельца отсутствует; камера/mic-согласия экранов не сведены в один список'))
    if cid=='MOB-137':
        c.append((bool(glob.glob(R+'playwright.config.*')) or bool(glob.glob(R+'tests/e2e')),'','playwright.config.* и tests/e2e отсутствуют'))
    if cid=='MOB-138':
        c.append((False,'','реальные устройства: списка/отчёта нет'))
    if cid=='MOB-139':
        c.append((OPEN('tools/deploy.sh') or OPEN('deploy'),'','скрипта деплоя/отката в ветке нет; деплой выполняет исполнитель K1 (receipt k1x-r15-r5 — вне репо)'))
    if cid=='MOB-140':
        c.append((OPEN('.github/workflows'),'','CI-конфига (.github/workflows) нет'))
        c.append((False,'','package.json scripts.test = заглушка «no test specified» — единой команды гейта нет'))
        c.append((FACT['design_ok'] is True and 'fail 0' in FACT['tests'].replace('# ','') ,f'design_check ok={FACT["design_ok"]}; {FACT["tests"]}',''))
    if cid=='MOB-141':
        c.append((False,'','утверждённой карты 46 пунктов MOBILE_SPEC нет'))
    if cid=='MOB-142':
        a('src/mobile.css',r'min-width:601px\) and \(max-width:1024px\)','601–1024 в mobile.css','нет планшетных правил')
        a('src/mobile.css',r'\.dk-row\{flex-wrap:wrap','dock переносится (flex-wrap)','нет переноса dock')
    return c

# ================= сборка =================
rows=list(csv.DictReader(open(R+'docs/DETAIL_MOBILE_19-12_TASKS.csv')))
BROW=re.compile(r'Lighthouse|axe|Playwright|реальн|iPhone|VoiceOver|TalkBack|INP|LCP|CLS|FPS|устройств|измер|скрин|Dynamic|минут|прогон|батаре|elementFromPoint|hscroll|≥6 строк|матриц',re.I)
OWNERBLOCK={'MOB-101','MOB-104','MOB-110','MOB-116','MOB-121','MOB-125','MOB-127','MOB-129','MOB-136','MOB-138','MOB-141'}
SCRMAP=[('Навигация','Навигация / лист «Ещё» / CORE8'),('Листы','Навигация / лист «Ещё» / CORE8'),('Планшет','Навигация / лист «Ещё» / CORE8'),('Плитки','Главная-экосистема / плитки «Сервисы»'),('Чат','Чат Резонанс'),('Голос','Лист ИИ + голос'),('Орб','Лист ИИ + голос')]
def scr_of(r):
    s=r['экран']
    for k,v in SCRMAP:
        if s.startswith(k): return v
    if s.startswith('Нижняя навигация'): return 'Навигация / лист «Ещё» / CORE8'
    return s if r['карточка']=='screen' else 'сквозные'
NAVF=['src/mobile-nav.js','src/mobile-nav.css']
FILES={'Навигация / лист «Ещё» / CORE8':NAVF,'Нижняя навигация / лист «Ещё» / CORE8':NAVF,'Лист ИИ + голос':['src/ai-mobile-sheet.js','src/ai-mobile-panel.js','src/voice/index.js','src/voice/indicator.js'],'Главная-экосистема / плитки «Сервисы»':['src/market/market.js','src/home-eco.css'],'Фото (Ателье)':['src/pages/photo.js'],'Слои (Konva)':['src/pages/layers.js'],'Граф-нод (litegraph)':['src/pages/flow.js'],'Видео-монтаж / Кинотеатр':['src/pages/vedit.js'],'Музыка (WaveSurfer)':['src/pages/music.js'],'Холст (Excalidraw)':['src/pages/draw.js'],'Persona / Card v3':['src/pages/persona.js'],'ИИ-функции (13 панелей)':['src/pages/ai.js']+['src/'+os.path.basename(x) for x in glob.glob(R+'src/ai-*.js')],'Чат Резонанс':[CH,'src/chat-extras.js'],'Настройки':['src/pages/settings.js'],'Графики (ECharts/uPlot) + зеркала':['src/mobile-studios.js','src/components/chart-mirror.js']}
STX={'loading':r'aria-busy|загрузк|Проверяем|Запрос…|loading|Чтение','empty':r'пуст|Нет данных|нет данных|empty|Пока нет','error':r'ошибк|Не удалось|не удалось|error|catch','offline':r'OFFLINE|офлайн|offline|Нет сети|нет связи','hold':r'HOLD'}
def txt(files): return '\n'.join((rd(f) or '') for f in files)
def screen_check(name,kind):
    fs=[f for f in FILES.get(name,[]) if OPEN(f)]; t=txt(fs); fl=', '.join(fs[:3])+('…' if len(fs)>3 else '')
    if kind==0:
        g=[k for k,v in {'overflow/max-width/minmax(0)':r'overflow-wrap|max-width:\s*100%|minmax\(0|overflow-x','touch-action':r'touch-action'}.items() if re.search(v,t)]
        return 'НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА',f'статически: в {fl} защиты от переполнения: {g or "нет"}; общий mobile.css: overflow-x:clip','нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)',f'{name} × 360/390/430 × Playwright (hscroll, elementFromPoint)'
    if kind==1:
        m=re.findall(r'@media[^{]*(?:min-width:\s*601|max-width:\s*1024|orientation|max-height)',t+txt(['src/mobile.css']))
        return 'НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА',f'статически: медиа-правил планшета/альбома (экран+mobile.css): {len(m)}','нужны скриншоты и hscroll=0 на 768×1024 и 844×390',f'{name} × 768×1024 и 844×390 × Playwright (скрин+hscroll)'
    if kind==2:
        hit={k:bool(re.search(v,t,re.I)) for k,v in STX.items()}
        miss=[k for k,v in hit.items() if not v]; n=sum(hit.values())
        v='ЕСТЬ' if n==5 else ('ЧАСТИЧНО' if n>=2 else 'НЕТ')
        return v,f'grep состояний в {fl}: '+', '.join(f'{k}={"да" if x else "нет"}' for k,x in hit.items()),('не найдено в коде: '+', '.join(miss)) if miss else '',''
    a=len(re.findall(r'aria-[a-z]+',t)); ro=len(re.findall(r'role=',t)); al=len(re.findall(r'alt=|aria-label',t))
    miss='нет aria/role в файлах экрана; ' if a+ro==0 else ''
    return 'НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА',f'статически: в {fl} aria-*={a}, role={ro}, alt/aria-label={al}',miss+'нужен прогон VoiceOver/TalkBack',f'{name} × 390 × VoiceOver (iPhone) и TalkBack (Android)'
out=[];cache={}
for r in rows:
    cid=r['карточка']; scr=scr_of(r); atom=r['требование']
    if cid=='screen':
        k=0 if atom.startswith('360/390/430') else 1 if atom.startswith('Планшет') else 2 if atom.startswith('Состояния') else 3
        v,ev,miss,meas_s=screen_check(r['экран'],k); chk=f'screen_check#{k}: {r["экран"]}'
    else:
        if cid not in cache: cache[cid]=card_checks(cid)
        ch=cache[cid]; n=len(ch); p=sum(1 for x in ch if x[0]); f=p/n if n else 0
        ev='; '.join(x[1] for x in ch if x[0] and x[1]) or '—'
        miss='; '.join(x[2] for x in ch if not x[0] and x[2]) or ''
        br=bool(BROW.search(atom)); meas_s=''
        if (cid in OWNERBLOCK and f<1) or cid in('MOB-104','MOB-110'): v='ТРЕБУЕТ_ВЛАДЕЛЬЦА'
        elif br and f>0: v='НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА'; meas_s=f'{r["экран"]} × 360/390/430 × '+('iOS Safari + Android Chrome (реальные)' if re.search('iPhone|реальн|VoiceOver|TalkBack|устройств',atom,re.I) else 'Playwright + axe + Lighthouse')
        elif br and f==0: v='НЕТ'
        elif f==1: v='ЕСТЬ'
        elif f==0: v='НЕТ'
        else: v='ЧАСТИЧНО'
        chk=f'card_checks({cid}): {p}/{n} проверок прошли'
    out.append(dict(ID=r['ID'],card=cid,экран=scr if (cid!='screen' or scr.startswith('Навигация')) else r['экран'],требование=atom,проверено=chk,факт=ev,не_хватает=miss,вердикт=v,замер=meas_s))
cols=['ID','card','экран','требование','проверено','факт','не_хватает','вердикт','замер']
with open(R+'docs/AUDIT_MOBILE_19-12.csv','w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['ID','карточка','экран','требование','что проверено','вывод/факт','ЧЕГО НЕ ХВАТАЕТ','вердикт','замер (экран×ширина×инструмент)']); [w.writerow([o[c] for c in cols]) for o in out]
cnt=collections.Counter(o['вердикт'] for o in out)
json.dump(dict(out=out,cnt=cnt,FACT=FACT,tap=tap,fonts=fonts),open(os.environ.get('AUDIT_JSON','/tmp/audit_out.json'),'w'),ensure_ascii=False)
print(cnt)
