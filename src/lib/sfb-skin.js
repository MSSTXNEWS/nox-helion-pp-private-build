/* NOX · дизайнер B: подключение src/lib/sfb.css (@layer sfb) и общие мелочи студий. Только добавление. */
let done = false;
export function sfbSkin(el) {
  if (!done) { done = true; const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('./sfb.css', import.meta.url).href; document.head.append(l); }
  el.classList.add('sfb');
}
export const dlBlob = (name, blob) => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 3000); };
export const dlText = (name, text, type = 'text/plain;charset=utf-8') => dlBlob(name, new Blob([text], { type }));
/* кнопка «серверное, HOLD»: disabled + причина (title и видимая подпись) */
export const holdBtn = (label, reason) => `<button type="button" class="sfb-btn" disabled aria-disabled="true" title="HOLD · ${reason.replace(/"/g, '&quot;')}">${label}</button>`;
export const holdNote = (what, reason) => `<div class="sfb-hold"><b>HOLD</b><span>${what}: ${reason}</span></div>`;
