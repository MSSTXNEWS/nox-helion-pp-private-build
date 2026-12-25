/* NOX · drop-зона (kit): перетаскивание + клик + Enter/Пробел + вставка из буфера. Готовое: нативные HTML5 DnD / File API / <input type=file>; адаптер ≤40 строк.
   dropzone(host, { input?, accept, multiple, onFiles, label, hint, paste, sig, before }) → { open, say, destroy }. Файлы не уходят на сервер. Неподходящие типы отклоняются с причиной. */
let css = false;
const okType = (f, accept) => !accept || accept.split(',').map((s) => s.trim().toLowerCase()).filter(Boolean).some((a) => a.startsWith('.') ? f.name.toLowerCase().endsWith(a) : a.endsWith('/*') ? f.type.startsWith(a.slice(0, -1)) : f.type === a);
export function dropzone(host, o = {}) {
  if (!css) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('./dropzone.css', import.meta.url).href; document.head.append(l); css = true; }
  const inp = o.input || document.createElement('input'); inp.type = 'file'; if (o.accept) inp.accept = o.accept; inp.multiple = o.multiple !== false; inp.hidden = true; if (!inp.isConnected) host.append(inp);
  const z = document.createElement('div'); z.className = 'nx-dz'; z.tabIndex = 0; z.setAttribute('role', 'button'); z.setAttribute('aria-label', o.label || 'Выбрать файл');
  z.innerHTML = `<b>${o.label || 'Перетащите файл сюда или нажмите'}</b>${o.hint ? `<span>${o.hint}</span>` : ''}<i class="nx-dz-m" role="status" aria-live="polite"></i>`;
  const m = z.querySelector('.nx-dz-m'), say = (t) => { m.textContent = t; }, signal = o.sig ? { signal: o.sig } : {};
  const take = (fl) => { const all = [...fl], ok = all.filter((f) => okType(f, o.accept)); say(ok.length < all.length ? `пропущено ${all.length - ok.length}: нужен тип ${o.accept}` : ok.length ? `принято: ${ok.length}` : ''); if (!ok.length) return; if (o.input) { const dt = new DataTransfer(); ok.forEach((f) => dt.items.add(f)); inp.files = dt.files; inp.dispatchEvent(new Event('change', { bubbles: true })); } else o.onFiles?.(ok); };
  const open = () => inp.click(), over = (v) => { z.dataset.over = v; };
  z.addEventListener('click', open, signal); z.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); } }, signal);
  if (!o.input) inp.addEventListener('change', () => { take(inp.files); inp.value = ''; }, signal);
  const isF = (e) => e.dataTransfer?.types?.includes('Files');
  host.addEventListener('dragover', (e) => { if (isF(e)) { e.preventDefault(); over('true'); } }, signal);
  host.addEventListener('dragleave', (e) => { if (!host.contains(e.relatedTarget)) over('false'); }, signal);
  host.addEventListener('drop', (e) => { if (!isF(e)) return; e.preventDefault(); over('false'); take(e.dataTransfer.files); }, signal);
  if (o.paste) document.addEventListener('paste', (e) => { const f = [...(e.clipboardData?.files || [])]; if (f.length && !/^(INPUT|TEXTAREA)$/.test(document.activeElement?.tagName)) take(f); }, signal);
  if (o.zone !== false) o.before ? o.before.before(z) : host.prepend(z);
  return { open, say, destroy: () => { z.remove(); if (!o.input) inp.remove(); } };
}
