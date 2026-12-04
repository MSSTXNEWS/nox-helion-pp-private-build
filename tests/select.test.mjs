// Чистый тест селектора шаблонов (node tests/select.test.mjs). Размеченный мини-корпус: ожидаемый шаблон + запреты навязанного визуала.
import { selectTemplate, extractStats } from '../src/templates.js';
const base = { chars: 200, title: '', nTable: 0, tableCols: 0, nChart: 0, nDiagram: 0, pie: false, nPhoto: 0, nSources: 0, nCallout: 0, nCode: 0, olItems: 0, pct: 0, sections: 0, vs: false, figs: 0, nSrcItems: 0, cites: 0, newsy: false };
const C = [
  ['сухое определение', {}, null], ['да/нет', { chars: 40 }, null], ['одно число — не график', { figs: 1, pct: 1 }, null],
  ['сравнение с таблицей', { vs: true, nTable: 1, tableCols: 3 }, 'compare'], ['сравнение по разделам', { vs: true, sections: 3 }, 'compare'],
  ['реальный график', { nChart: 1 }, 'data'], ['3 процента', { pct: 3 }, 'data'], ['числа + таблица', { figs: 2, nTable: 1 }, 'data'],
  ['новости+источники', { nSrcItems: 4, nSources: 1, newsy: true }, 'research'], ['5 ссылок [n]', { cites: 5 }, 'research'], ['3 источника без признаков', { nSrcItems: 3, nSources: 1 }, 'summary'],
  ['шаги', { olItems: 4 }, 'steps'], ['«как»-план 2 шага', { olItems: 2, title: 'Как настроить' }, 'steps'],
  ['диаграмма + текст', { nDiagram: 1, chars: 600 }, 'explainer'], ['фото + текст', { nPhoto: 1, chars: 600 }, 'explainer'], ['только фото', { nPhoto: 1 }, 'summary'], ['вывод-callout', { nCallout: 1 }, 'summary'],
  ['приоритет: сравнение > данные', { vs: true, nTable: 1, tableCols: 2, nChart: 1 }, 'compare'], ['приоритет: данные > исследование', { nChart: 1, nSrcItems: 5, cites: 5 }, 'data']
];
let bad = 0; for (const [n, f, want] of C) { const r = selectTemplate({ ...base, ...f }); const ok = r.template === want && typeof r.reason === 'string' && r.reason; if (!ok) { bad++; console.log('FAIL', n, 'ждали', want, 'получили', r.template, r.reason); } else console.log('PASS', n, '→', r.template || 'сухой', '·', r.reason); }
let det = true; const f0 = { ...base, nChart: 1, nSrcItems: 5 }; const a = JSON.stringify(selectTemplate(f0)); for (let i = 0; i < 100; i++) if (JSON.stringify(selectTemplate(f0)) !== a) det = false; console.log(det ? 'PASS детерминированность x100' : 'FAIL детерминированность'); if (!det) bad++;
const t0 = performance.now(); const big = 'Выручка выросла на 12% до 5 млрд ₽. '.repeat(140); for (let i = 0; i < 20; i++) extractStats(big, 3); const ms = (performance.now() - t0) / 20; console.log(ms <= 15 ? 'PASS' : 'FAIL', `extractStats на ${big.length} знаках: ${ms.toFixed(1)} мс`); if (ms > 15) bad++;
const st = extractStats('Выручка составила 12 млрд ₽, рост 8%, расходы 3 млрд ₽'); console.log(st.length >= 2 ? 'PASS' : 'FAIL', 'плитки только из чисел текста', JSON.stringify(st.map((x) => x.value + x.unit))); if (st.length < 2) bad++;
console.log(extractStats('Определение термина без чисел.').length === 0 ? 'PASS нет чисел — нет плиток' : 'FAIL'); process.exit(bad ? 1 : 0);
