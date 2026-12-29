// Скелет оболочки из готового: React Bits CardNav (верх) и Dock (низ). Только компьютер; телефон — src/mobile.
import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import CardNav from './rb/CardNav.jsx';
import Dock from './rb/Dock.jsx';
import registry from '../../data/shell.registry.json';
const A = '#e8a254';
const nav = registry.top.map((c, i) => ({ label: c.title, bgColor: ['#2a1a10', '#24150e', '#1f120d', '#1a100c'][i], textColor: '#f3e9dc', links: c.links.map((l) => ({ label: l.t, href: l.h })) }));
// действия старой шапки: поиск, команды, уведомления
document.addEventListener('click', (e) => {
  const a = e.target.closest?.('.nxs-top a[href^="#nxs-"]'); if (!a) return;
  e.preventDefault(); e.stopPropagation();
  const k = a.getAttribute('href').slice(5);
  if (k === 'cmd') document.querySelector('#noxcmd-btn')?.click();
  else document.dispatchEvent(new CustomEvent('nox:' + k));
}, true);
// Канон: низ 10 + ◐ + 10, всплывает по наведению (25.12)
const dock = registry.dock;
// блик под указателем (приём React Bits SpotlightCard) на всех карточках
document.addEventListener('pointermove', (e) => {
  const c = e.target.closest?.('.slab, .hm-tile, .hm-card, .sk-cv, .sk-t'); if (!c) return;
  const r = c.getBoundingClientRect(); c.style.setProperty('--mx', `${e.clientX - r.left}px`); c.style.setProperty('--my', `${e.clientY - r.top}px`);
}, { passive: true });
function Shell() {
  const [route, set] = useState(location.hash);
  useEffect(() => { const f = () => set(location.hash); addEventListener('hashchange', f); return () => removeEventListener('hashchange', f); }, []);
  const items = dock.map(([id, label]) => ({ className: id === 'chat' ? 'nxs-rez' : '', label, href: '#/' + id, active: route.split('/')[1] === id, onClick: () => { location.hash = '#/' + id; }, icon: <img src={`./vendor/pics/${id}.webp`} alt="" style={{ width: '100%', height: '100%', objectFit: 'cover', borderRadius: 'inherit' }} /> }));
  return <>
    <div className="nxs-hot-t" /><div className="nxs-hot-b" />
    <button type="button" className="nxs-stop" onClick={() => document.getElementById('stopAll')?.click()}>STOP</button>
    <div className="nxs-top"><CardNav items={nav} theme="dark" surface="solid" logo={<b style={{ letterSpacing: '.2em', color: '#f3e9dc' }}>NOX</b>} logoHref="#/home" menuLabel="Разделы" accentColor="#e4553f"
      cta={{ label: 'STOP', onClick: () => document.getElementById('stopAll')?.click() }} /></div>
    <div className="nxs-dock"><Dock items={items} accentColor={A} theme="dark" tiles={false} baseItemSize={42} magnification={66} panelHeight={60} gap={8} /></div>
  </>;
}
const mq = matchMedia('(min-width: 900px) and (pointer: fine)');
let root, host;
const sync = () => {
  document.documentElement.toggleAttribute('data-nxs', mq.matches);
  if (mq.matches && !root) { host = document.createElement('nox-shell'); document.body.append(host); root = createRoot(host); root.render(<Shell />); }
  else if (!mq.matches && root) { root.unmount(); host.remove(); root = null; }
};
mq.addEventListener('change', sync); sync();
