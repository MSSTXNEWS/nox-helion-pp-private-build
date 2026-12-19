/* DSN-208 · Лексикон (#/lexicon): термины, перевод, ударение, пример. Словарь нужен распознаванию (Whisper bias)
   и переводу (глоссарий Hy-MT3). Эндпоинт /v7/lexicon — из канона (EL-17, план): если его нет, ответ 404 → HOLD.
   Оффлайн — только чтение из кэша, добавление заблокировано текстом. Конфликт — термин уже есть. */
import { probe, payloadOf, captionOf, esc, cache } from './ai-core.js';

const ONES = ['', 'один', 'два', 'три', 'четыре', 'пять', 'шесть', 'семь', 'восемь', 'девять', 'десять', 'одиннадцать', 'двенадцать', 'тринадцать', 'четырнадцать', 'пятнадцать', 'шестнадцать', 'семнадцать', 'восемнадцать', 'девятнадцать'];
const ONES_F = ['', 'одна', 'две', 'три', 'четыре', 'пять', 'шесть', 'семь', 'восемь', 'девять', 'десять', 'одиннадцать', 'двенадцать', 'тринадцать', 'четырнадцать', 'пятнадцать', 'шестнадцать', 'семнадцать', 'восемнадцать', 'девятнадцать'];
const TENS = ['', '', 'двадцать', 'тридцать', 'сорок', 'пятьдесят', 'шестьдесят', 'семьдесят', 'восемьдесят', 'девяносто'];
const HUNDS = ['', 'сто', 'двести', 'триста', 'четыреста', 'пятьсот', 'шестьсот', 'семьсот', 'восемьсот', 'девятьсот'];
const VOWELS = 'аеёиоуыэюя';

/** Падеж числительного: plural(5, 'тысяча', 'тысячи', 'тысяч') → 'тысяч'. */
export function plural(n, one, few, many) {
  const m10 = n % 10, m100 = n % 100;
  if (m10 === 1 && m100 !== 11) return one;
  if (m10 >= 2 && m10 <= 4 && (m100 < 10 || m100 >= 20)) return few;
  return many;
}

/** Трёхзначная группа словами; fem — женский род для 1 и 2 (одна/две тысячи). */
function triad(n, fem) {
  const h = Math.floor(n / 100), r = n % 100, t = Math.floor(r / 10), o = r % 10, out = [];
  if (h) out.push(HUNDS[h]);
  if (r >= 10 && r < 20) out.push(ONES[r]);
  else { if (t) out.push(TENS[t]); if (o) out.push(fem ? ONES_F[o] : ONES[o]); }
  return out;
}

/** Целое 0…999 999 999 словами. Иное (дробное, отрицательное, большое) → null: не угадываем. */
export function numberToWordsRu(n) {
  if (!Number.isInteger(n) || n < 0 || n > 999999999) return null;
  if (n === 0) return 'ноль';
  const mil = Math.floor(n / 1e6), th = Math.floor((n % 1e6) / 1000), rest = n % 1000, out = [];
  if (mil) out.push(...triad(mil, false), plural(mil, 'миллион', 'миллиона', 'миллионов'));
  if (th) out.push(...triad(th, true), plural(th, 'тысяча', 'тысячи', 'тысяч'));
  if (rest) out.push(...triad(rest, false));
  return out.join(' ');
}

/** Ударение: знак U+0301 после гласной в позиции pos (индекс символа). Не гласная → null. */
export function stressMark(word, pos) {
  const w = String(word ?? ''), ch = w.charAt(pos);
  if (!ch || !VOWELS.includes(ch.toLowerCase())) return null;
  return w.slice(0, pos + 1) + '\u0301' + w.slice(pos + 1);
}

/** Поиск по термину, переводу и примеру (без регистра, Ё = Е). */
export const normQ = (s) => String(s ?? '').toLowerCase().replace(/ё/g, 'е').trim();
export function filterTerms(rows, q) {
  const n = normQ(q);
  if (!n) return rows;
  return rows.filter((r) => [r.term, r.translation, r.example].some((v) => normQ(v).includes(n)));
}

/** Конфликт: термин уже есть (сравнение без регистра и без ударений). */
export const bareKey = (s) => normQ(s).replace(/\u0301/g, '');
export const hasTerm = (rows, term) => rows.some((r) => bareKey(r.term) === bareKey(term));

/** Разбор ответа /v7/lexicon: массив или { terms: [...] }. Строка без термина отбрасывается. */
export function parseLexicon(res) {
  const p = payloadOf(res);
  const arr = Array.isArray(p) ? p : (Array.isArray(p?.terms) ? p.terms : []);
  return arr.filter((r) => r && typeof r.term === 'string' && r.term.trim()).map((r) => ({
    term: r.term.trim(), translation: String(r.translation ?? ''), stress: Number.isInteger(r.stress) ? r.stress : null,
    example: String(r.example ?? ''), number_words: typeof r.number_words === 'string' ? r.number_words : null,
  }));
}

export function mountLexicon(root, { intervalMs = 60000 } = {}) {
  root.innerHTML = `
    <section class="ai-lex" aria-labelledby="aiLexH">
      <h2 id="aiLexH" class="ai-lex__h">Лексикон</h2>
      <p class="ai-lex__src" role="status" aria-live="polite"></p>
      <label for="aiLexQ">Поиск</label>
      <input id="aiLexQ" type="search" class="ai-lex__q" autocomplete="off">
      <div class="ai-lex__tablewrap"><table class="ai-lex__table">
        <caption class="ai-lex__cap">Термины</caption>
        <thead><tr><th scope="col">Термин</th><th scope="col">Перевод</th><th scope="col">Ударение</th><th scope="col">Пример</th></tr></thead>
        <tbody></tbody></table></div>
      <form class="ai-lex__form" aria-label="добавить термин">
        <label for="aiLexT">Термин</label><input id="aiLexT" name="term" required maxlength="120">
        <label for="aiLexR">Перевод</label><input id="aiLexR" name="translation" maxlength="240">
        <label for="aiLexS">Номер буквы с ударением (с нуля)</label><input id="aiLexS" name="stress" inputmode="numeric">
        <label for="aiLexE">Пример</label><input id="aiLexE" name="example" maxlength="400">
        <button type="submit" class="ai-btn">добавить</button>
        <p class="ai-lex__msg" role="status" aria-live="polite"></p>
      </form>
      <p class="ai-lex__nums" aria-live="polite"></p>
    </section>`;
  const src = root.querySelector('.ai-lex__src'), tbody = root.querySelector('tbody'), q = root.querySelector('#aiLexQ'),
    form = root.querySelector('.ai-lex__form'), msg = root.querySelector('.ai-lex__msg'), nums = root.querySelector('.ai-lex__nums');
  let rows = cache.get('lexicon') ?? [], live = false, hold = '';
  const paint = () => {
    const shown = filterTerms(rows, q.value);
    tbody.innerHTML = shown.length ? shown.map((r) => `<tr><th scope="row">${esc(r.term)}</th><td>${esc(r.translation)}</td><td>${r.stress == null ? 'н/д' : esc(stressMark(r.term, r.stress) ?? 'н/д')}</td><td>${esc(r.example)}</td></tr>`).join('')
      : `<tr><td colspan="4">${rows.length ? 'ничего не найдено' : 'словарь пуст'}</td></tr>`;
    src.textContent = live ? `онлайн · терминов: ${rows.length}` : (rows.length ? 'оффлайн: только чтение из кэша' : hold || 'нет данных');
    form.querySelector('button').disabled = !live;
    msg.textContent = live ? '' : 'добавление заблокировано: связи нет или эндпоинт не подключён';
  };
  const refresh = async () => {
    const res = await probe('lexicon');
    if (res.cls.status === 'LIVE') { rows = parseLexicon(res); live = true; hold = ''; cache.set('lexicon', rows); }
    else { live = false; hold = captionOf(res.cls); }
    paint();
  };
  q.addEventListener('input', paint);
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(form), term = String(fd.get('term') || '').trim();
    if (!term) { msg.textContent = 'введите термин'; return; }
    if (hasTerm(rows, term)) { msg.textContent = 'конфликт: термин уже есть'; return; }
    let stress = null;
    const sraw = String(fd.get('stress') || '').trim();
    if (sraw !== '') { stress = Number(sraw); if (!Number.isInteger(stress) || stress < 0 || stress >= term.length || stressMark(term, stress) === null) { msg.textContent = 'номер буквы: гласная в пределах слова'; return; } }
    const body = { term, translation: String(fd.get('translation') || ''), stress, example: String(fd.get('example') || '') };
    const r = await probe('lexicon', { method: 'POST', body });
    if (r.cls.status === 'LIVE') { msg.textContent = 'добавлено'; form.reset(); await refresh(); }
    else if (r.http === 409) msg.textContent = 'конфликт: термин уже есть на сервере';
    else msg.textContent = 'не добавлено: ' + captionOf(r.cls);
  });
  const numIn = () => { const m = String(q.value).match(/^\s*(\d{1,9})\s*$/); nums.textContent = m ? 'числом словами: ' + (numberToWordsRu(Number(m[1])) ?? 'н/д') : ''; };
  q.addEventListener('input', numIn);
  const timer = setInterval(() => refresh().catch(() => {}), intervalMs);
  paint(); refresh().catch(() => {});
  return { destroy() { clearInterval(timer); } };
}

export const mount = (el) => mountLexicon(el);
