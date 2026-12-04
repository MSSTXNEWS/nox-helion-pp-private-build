// R3 perf: огромный ответ (≈260 разделов: проза+список+таблица+код → 1000+ блоков) — инкрементальный рендер vs наивная полная пересборка на каждом кадре (как в раунде 1).
(async () => {
  const { md } = await import('/src/md.js'); const { cardify } = await import('/src/cards.js'); const { StreamRenderer } = await import('/src/stream-render.js');
  let full = '## Большой ответ\n\n';
  for (let i = 0; i < 340; i++) full += `### Раздел ${i}\n\nАбзац с **текстом** и [ссылкой](https://example.org/${i}).\n\n- пункт а\n- пункт б\n\n| a | b |\n|---|---|\n| ${i} | x |\n\n\`\`\`py\nprint(${i})\n\`\`\`\n\n`;
  const frames = 1100, step = Math.ceil(full.length / frames); const acc = []; for (let k = step; k < full.length + step; k += step) acc.push(full.slice(0, k));
  const mk = () => { const d = document.createElement('div'); d.className = 'card-b'; document.body.append(d); return d; };
  const b1 = mk(); const sr = new StreamRenderer(b1, md); let t0 = performance.now(), mx = 0; for (const t of acc) { const a = performance.now(); sr.update(t); mx = Math.max(mx, performance.now() - a); } const incr = performance.now() - t0;
  const b2 = mk(); t0 = performance.now(); let mx2 = 0; const sample = acc.filter((_, i) => i % 11 === 0);   // наивно: каждый 11-й кадр (в 11 раз меньше работы!), итог экстраполируется ×11
  for (const t of sample) { const a = performance.now(); b2.innerHTML = md(t); cardify(b2); mx2 = Math.max(mx2, performance.now() - a); } const naive = (performance.now() - t0) * 11;
  const b3 = mk(); b3.innerHTML = md(full); t0 = performance.now(); const model = cardify(b3); const fin = performance.now() - t0;
  return { chars: full.length, frames: acc.length, blocks: model.blocks.length, incremental_total_ms: Math.round(incr), incremental_worst_frame_ms: Math.round(mx), naive_full_rerender_total_ms_est: Math.round(naive), naive_worst_frame_ms: Math.round(mx2), final_cardify_ms: Math.round(fin) };
})()
