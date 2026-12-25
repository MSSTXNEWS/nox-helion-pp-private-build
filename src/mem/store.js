/* D-B P0: локальное хранилище Памяти 2.0 / Проектов / Напоминаний. ОТДЕЛЬНАЯ БД 'nox-mem' (чужие схемы Dexie не тронуты). Всё — только этот браузер. */
import Dexie from '../../vendor/dexie/dexie.mjs';
import { call } from '../api.js';
import { NoxConsent } from '../components/nox-consent.js';
export const mdb = new Dexie('nox-mem');
mdb.version(1).stores({ facts: 'id, ts, pinned', projects: 'id, updatedAt', reminders: 'id, at, done' });
export const rid = () => (crypto.randomUUID ? crypto.randomUUID() : 'i' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7));
export const LSj = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
export const LSw = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } };
export const undo10 = (t, fn) => import('../kits/toast.js').then((m) => m.toastUndo(t, fn, 10000));
/* W8-29: единая «Запомнить». target 'server' → consent → POST /memory/api op:add; без бэкенда — HOLD-квитанция (локальной копии НЕТ). target 'local' — только по явному выбору. */
export async function remember({ text, source = 'вручную', ref = '', target = 'server' } = {}) {
  text = String(text || '').trim(); if (!text) return { ok: false, reason: 'пустой текст' };
  if (target === 'local') { const f = { id: rid(), text, source, ref, ts: Date.now(), pinned: 0, where: 'local' }; await mdb.facts.put(f); undo10('Запомнено в браузере', () => mdb.facts.delete(f.id).then(() => dispatchEvent(new CustomEvent('nox:mem-changed')))); dispatchEvent(new CustomEvent('nox:mem-changed')); return { ok: true, where: 'local', id: f.id }; }
  const r = await NoxConsent.ask({ category: 'other', title: 'Запомнить на сервере NOX', preview: `Факт: ${text.slice(0, 300)}\nИсточник: ${source}${ref ? ' · ' + ref : ''}\n\nБудет отправлено: POST /memory/api {op:"add"}. Без серверного бэкенда запись не выполнится (HOLD), локальная копия не создаётся.`,
    execute: async () => { const x = await call('/memory/api', { method: 'POST', body: { op: 'add', text, source, ref }, timeout: 6000 }); if (x.cls.status !== 'LIVE') throw new Error('HOLD: ' + (x.cls.reason || 'сервер памяти недоступен') + ' — ничего не записано'); return x.data; } });
  return { ok: !!r?.executed, where: 'server', receipt: r?.receipt };
}
if (typeof window !== 'undefined') { window.noxRemember = remember; addEventListener('nox:remember', (e) => remember(e.detail || {})); }
/* серверные факты (только чтение) — нормализация как в brain.js */
export async function serverFacts() {
  const r = await call('/memory/api', { method: 'POST', body: { op: 'list' }, timeout: 6000 }), d = r.data?.data ?? r.data;
  const items = r.cls.status === 'LIVE' ? (Array.isArray(d) ? d : Array.isArray(d?.items) ? d.items : Array.isArray(d?.facts) ? d.facts : null) : null;
  return { cls: r.cls, items: items && items.map((x, i) => ({ id: String(x.id ?? 'S' + (i + 1)), text: String(x.text ?? x.fact ?? x.value ?? x.key ?? x.id ?? 'факт ' + (i + 1)), source: x.provenance || x.prov || x.source || null, core: x.core || x.kind || null, layer: x.layer || x.m || null, ts: x.ts || x.updated || x.created || null, where: 'server' })) };
}
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const fmtT = (t) => (t ? new Date(t).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : 'н/д');
export const ago = (t) => { if (!t) return 'н/д'; const m = Math.round((Date.now() - t) / 6e4); return m < 1 ? 'сейчас' : m < 60 ? m + ' мин' : m < 1440 ? Math.round(m / 60) + ' ч' : Math.round(m / 1440) + ' дн'; };
