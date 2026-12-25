/* NOX · §13 новые роли и разделы (ID по ТЗ NOX_TZ_DESIGN_DETAIL.md §13). Один каталог → маршруты, хаб, Ctrl+K. */
export const NX13 = [
  { id: 'roles-registry', nid: 'SEC-NEW-01', kind: 'sec', label: 'РЕЕСТР РОЛЕЙ', title: 'Реестр ролей и служб (C01–C08, G0–G5, HF01–HF08)', icon: 'topology-star-ring-3', d: 'Заявленные каноном роли и службы: что где живёт и что подключено к вебу', hold: 'службы NOX на сервере; в вебе только реестр по канону и проба /v7/health' },
  { id: 'agenda', nid: 'SEC-NEW-02', kind: 'sec', label: 'ПОВЕСТКА', title: 'Повестка дня (топ-3, план, фокус-таймер)', icon: 'list-check', d: 'Три приоритета, план по времени, Pomodoro с блокировкой сна экрана', hold: 'синхронизация с календарём и устройствами — сервер' },
  { id: 'okr', nid: 'SEC-NEW-03', kind: 'sec', label: 'ЦЕЛИ · OKR', title: 'Цели и OKR', icon: 'star', d: 'Цели, ключевые результаты, кольца прогресса', hold: 'авто-подсчёт из задач и памяти NOX — сервер (C01)' },
  { id: 'habits', nid: 'SEC-NEW-04', kind: 'sec', label: 'ПРИВЫЧКИ', title: 'Привычки (серии и тепловая карта)', icon: 'heart-rate-monitor', d: 'Отметки по дням, серии, карта 12 недель', hold: 'напоминания вне вкладки — сервер/push' },
  { id: 'digest', nid: 'SEC-NEW-05', kind: 'sec', label: 'ДАЙДЖЕСТ', title: 'Дайджест (сводка по локальным данным)', icon: 'bell', d: 'Утренняя сводка: цели, привычки, риски, карточки к повтору, связи', hold: 'внешние новости и ночные итоги NOX — сервер' },
  { id: 'risks', nid: 'SEC-NEW-06', kind: 'sec', label: 'РИСКИ', title: 'Реестр рисков (матрица 5×5)', icon: 'scale', d: 'Вероятность × влияние, тепловая матрица, меры', hold: 'авто-детект рисков из журнала NOX — сервер (C05)' },
  { id: 'wiki', nid: 'SEC-NEW-07', kind: 'sec', label: 'ВИКИ', title: 'База знаний (вики с [[ссылками]])', icon: 'book', d: '[[Wiki-ссылки]], обратные ссылки, поиск по базе', hold: 'общая память S03 и семантический поиск — сервер' },
  { id: 'decide', nid: 'SEC-NEW-08', kind: 'sec', label: 'РЕШЕНИЯ', title: 'Сравнение решений (взвешенная матрица)', icon: 'route', d: 'Варианты × критерии, веса, устойчивость победителя', hold: 'ИИ-оценка вариантов — серверная роль' },
  { id: 'cards', nid: 'SEC-NEW-09', kind: 'sec', label: 'КАРТОЧКИ', title: 'Обучающие карточки (FSRS-6)', icon: 'school', d: 'Интервальное повторение по алгоритму FSRS-6', hold: 'генерация карточек из материалов — серверная роль' },
  { id: 'crm', nid: 'SEC-NEW-10', kind: 'sec', label: 'ОТНОШЕНИЯ', title: 'Отношения (CRM лайт)', icon: 'users-group', d: 'Контакты, ритм связи, «пора написать»', hold: 'импорт контактов и почты — сервер/коннекторы' },
  { id: 'finance', nid: 'SEC-NEW-11', kind: 'sec', label: 'ФИНЗАМЕТКИ', title: 'Финзаметки (лайт)', icon: 'database', d: 'Доходы/расходы, категории, итоги месяца, CSV', hold: 'банки и счета не подключаем; не финансовый совет' },
  { id: 'r-strategist', nid: 'ROLE-NEW-01', kind: 'role', label: 'СТРАТЕГ', title: 'Роль · Стратег (SWOT → ходы)', icon: 'brain', d: 'SWOT, пересечения TOWS, три хода, бриф', hold: 'серверное исполнение роли (C01/HF07)' },
  { id: 'r-critic', nid: 'ROLE-NEW-02', kind: 'role', label: 'КРИТИК', title: 'Роль · Критик-оппонент (адвокат дьявола)', icon: 'message-chatbot', d: 'Поиск слабых мест в тексте по правилам + пре-мортем', hold: 'глубокая критика ИИ — серверное' },
  { id: 'r-factcheck', nid: 'ROLE-NEW-03', kind: 'role', label: 'ФАКТЧЕК', title: 'Роль · Фактчекер (specialist factcheck)', icon: 'search', d: 'Выделение проверяемых утверждений, статусы и источники', hold: 'автопроверка по источникам — сервер (CAN-ROLE-029)' },
  { id: 'r-style', nid: 'ROLE-NEW-04', kind: 'role', label: 'РЕДАКТОР СТИЛЯ', title: 'Роль · Редактор стиля', icon: 'pencil', d: 'Читаемость, длинные фразы, канцелярит, повторы', hold: 'ИИ-переписывание — серверное' },
  { id: 'r-coach', nid: 'ROLE-NEW-05', kind: 'role', label: 'КОУЧ', title: 'Роль · Коуч (модель GROW)', icon: 'sparkles', d: 'Пошаговая сессия Цель–Реальность–Варианты–План, недельный обзор', hold: 'диалоговый коуч-ИИ — серверное' },
  { id: 'r-negotiator', nid: 'ROLE-NEW-06', kind: 'role', label: 'ПЕРЕГОВОРЩИК', title: 'Роль · Переговорщик (ZOPA / BATNA)', icon: 'scale', d: 'Зона соглашения, якорь, лестница уступок', hold: 'симуляция оппонента ИИ — серверное' },
  { id: 'r-lawopp', nid: 'ROLE-NEW-07', kind: 'role', label: 'ЮРИСТ-ОППОНЕНТ', title: 'Роль · Юрист-оппонент (карта аргументов)', icon: 'scale', d: 'Моя позиция против позиции оппонента, слабые места', hold: 'нормы права — RAG-корпус не подключён; не юридическая консультация' },
  { id: 'r-inspector', nid: 'ROLE-NEW-08', kind: 'role', label: 'ИНСПЕКТОР', title: 'Роль · Инспектор-часовой (проверки по таймеру)', icon: 'lock', d: 'Локальные проверки здоровья по расписанию, журнал', hold: 'часовая проверка при закрытой вкладке — сервер (CAN-ROLE-030)' },
  { id: 'r-judge', nid: 'ROLE-NEW-09', kind: 'role', label: 'СУДЬЯ A/B', title: 'Роль · Судья (pairrank по рубрике)', icon: 'bolt', d: 'Сравнение двух ответов по взвешенной рубрике', hold: 'независимый авто-судья JUDGE — сервер (CAN-ROLE-019)' }
];
/* Роли (kind:'role') — НЕ маршруты: живут в пульте Резонанса (roles-pult.js). Маршруты — только самостоятельные разделы. */
const MORE = new Set(['crm', 'finance', 'decide']);
export const NX13_ROUTES = [
  { id: 'nexus', label: 'РОЛИ И РАЗДЕЛЫ', title: 'Центр ролей и разделов (§13)', area: 'palette', icon: 'layout-grid', cue: 'work', tpl: 'T8', page: 'nx13', pkg: 'SEC-NEW-00', next: '11 разделов; роли — в пульте Резонанса; серверное — честный HOLD' },
  ...NX13.filter((x) => x.kind === 'sec').map((x) => ({ id: x.id, label: x.label, title: x.title, area: MORE.has(x.id) ? 'more' : 'palette', icon: x.icon, cue: 'work', tpl: x.kind === 'role' ? 'T6' : 'T8', page: 'nx13', pkg: x.nid, next: x.d }))
];
