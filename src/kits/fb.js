/* NOX · тонкий слой над готовыми блоками Flowbite 5: из блока берутся КЛАССЫ (card-form, toggle, range, btngroup, badges, listgroup, stepper, chatroom-input), наша разметка только подставляет данные.
   Общий для «Консилиума» и «Ателье». Блоки: vendor/kits/blocks/flowbite-blocks.html (дословно из github.com/themesberg/flowbite, MIT). */
import { kit, kitRoot, kitJs, esc } from './kit.js';
export async function fb(el) {
  await kitRoot(el, 'flowbite'); const K = await kit('flowbite', ['card-form', 'toggle', 'range', 'textarea', 'btngroup', 'badges-pill-border', 'listgroup-icons', 'stepper-detailed', 'progress-label', 'chatroom-input', 'accordion', 'sidebar-separator', 'tabs-pills']);
  const c = K.c, bd = K.all('badges-pill-border', 'span'), B = ['brand', 'alt', 'gray', 'danger', 'success', 'warning'];
  const U = {
    K, esc, card: c('card-form').replace(/\b(w-full|max-w-sm|p-6)\b/g, '').trim() + ' p-3', side: c('sidebar-separator', 'aside > div'),
    btn: c('card-form', 'button[type=submit]').replace(/\bw-full\b/, '').trim(), ghost: c('btngroup', 'button').replace('rounded-s-base', ''), ibtn: c('chatroom-input', 'button'), input: c('card-form', 'input[type=email]'), area: c('textarea', 'textarea'), label: c('card-form', 'label'),
    group: c('btngroup'), ol: c('stepper-detailed'), list: c('listgroup-icons'), row: c('listgroup-icons', 'a:nth-child(2)').replace(/\b(cursor-pointer|hover:\S+|focus:\S+)\b/g, '').trim(), bar: c('progress-label', 'div:nth-child(2)'), barIn: c('progress-label', 'div:nth-child(2) > div'),
    bc: (k) => bd[B.indexOf(k)] || bd[2], tab: (on) => c('tabs-pills', on ? 'a.active' : 'li:nth-child(2) a'), tabs: c('tabs-pills'),
    badge: (k, t, extra = '') => `<span class="${bd[B.indexOf(k)] || bd[2]} ${extra}">${t}</span>`,
    toggle: (id, t, hint, on) => `<div><label class="${c('toggle')}"><input id="${id}" type="checkbox" class="${c('toggle', 'input')}" ${on ? 'checked' : ''}><div class="${c('toggle', 'div')}"></div><span class="${c('toggle', 'span')}">${t}</span></label>${hint ? `<p class="text-xs text-body-subtle ms-12 -mt-0.5">${hint}</p>` : ''}</div>`,
    range: (id, t, min, max, v, out) => `<div><div class="flex justify-between items-end"><label for="${id}" class="${c('range', 'label')}">${t}</label><output id="${out}" class="font-mono text-2xl text-fg-brand mb-2">${v}</output></div><input id="${id}" type="range" min="${min}" max="${max}" step="1" value="${v}" class="${c('range', 'input')}"></div>`,
    step: (k, n, sub, st) => { const on = st === 'run', dn = st === 'done', li = c('stepper-detailed', `li:nth-child(${on ? 1 : 2})`).replace('text-fg-brand', dn ? 'text-fg-success' : 'text-fg-brand'), ci = c('stepper-detailed', `li:nth-child(${on ? 1 : 2}) > span`).replace('bg-neutral-tertiary', dn ? 'bg-success-soft' : 'bg-neutral-tertiary');
      return `<li class="${li}" data-s="${st}"><span class="${ci} font-mono font-semibold">${k}</span><span><h3 class="font-medium leading-tight">${n}</h3><p class="text-xs">${sub}</p></span></li>`; },
    acc: (id, t, body, open) => `<div id="${id}" data-accordion="${open ? 'open' : 'collapse'}" class="${c('accordion')}"><h2><button type="button" class="${c('accordion', 'button')} !p-3 text-sm" data-accordion-target="#${id}-b" aria-expanded="${!!open}" aria-controls="${id}-b"><span>${t}</span>${K.q('accordion', 'button svg')}</button></h2><div id="${id}-b" class="${c('accordion', 'h2 + div').replace('hidden', open ? '' : 'hidden')}" aria-labelledby="${id}"><div class="p-3">${body}</div></div></div>`,
    accordion: () => kitJs('flowbite/flowbite.min.js').then(() => window.initFlowbite?.())
  };
  return U;
}
