/* Разделы на реальных данных /v7/* (H13, DSN-089): диспетчер по route.id к модулю раздела. Неизвестный id → HOLD. */
import { mountReal, holdCard } from './real-kit.js';
import * as atelier from './atelier.js';
import * as dispatcher from './dispatcher.js';
import * as downloads from './downloads.js';
import * as training from './training.js';
import * as memory from './memory.js';
import * as hw from './hw.js';
import * as status from './status.js';
import * as me from './me.js';
import * as system from './system.js';
import * as projects from './projects.js';
import * as install from './install.js';

const MODS = { atelier, dispatcher, downloads, training, memory, hw, status, me, system, projects, install };

export function mount(el, ctx) {
  const mod = MODS[ctx.route.id];
  if (!mod) { el.innerHTML = `<div class="page"><h1>${ctx.route.title}</h1>${holdCard(ctx.route.title, 'раздел не подключён к данным')}</div>`; return () => {}; }
  return mountReal(el, ctx, mod.build);
}
