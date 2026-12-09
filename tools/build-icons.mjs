/* Phosphor Icons (MIT) -> подмножество thin + duotone в src/lib/phosphor-set.js (вес не раздуваем: только имена из ICONS).
   Запуск: npm pack @phosphor-icons/core && tar xzf ... && node tools/build-icons.mjs <путь/package>. Добавить иконку = дописать имя в ICONS и перегенерировать. */
import fs from 'fs'; import path from 'path';
const SRC = process.argv[2] || '/tmp/ph/package', LIB = path.resolve(import.meta.dirname, '../src/lib');
const ICONS = `house chat-circle chat-circle-dots chat-teardrop-text translate pencil-ruler paint-brush palette camera image images film-strip video-camera code terminal music-notes microphone waveform presentation notepad note note-pencil brain database memory shield shield-check lock lock-open key fingerprint gear gear-six sliders sliders-horizontal cpu hard-drives circuits graph tree-structure network globe globe-hemisphere-west magnifying-glass plus minus x check check-circle warning warning-circle info question bell bell-ringing clock timer calendar calendar-blank file file-text file-pdf folder folder-open download-simple upload-simple link share-network copy trash arrow-left arrow-right arrow-up arrow-down caret-left caret-right caret-up caret-down arrows-clockwise arrow-counter-clockwise play pause stop record skip-forward skip-back lightning lightning-slash sparkle star heart eye eye-slash user users user-circle robot scales gavel books book-open lightbulb target crosshair compass map-pin radar atom flask flame moon sun cloud wifi-high wifi-slash battery-charging power fan thermometer chart-line chart-bar chart-pie gauge list list-bullets squares-four dots-three dots-three-vertical sidebar sidebar-simple microphone-slash speaker-high speaker-slash paper-plane-tilt paperclip hand-pointing cursor selection pulse heartbeat fire planet infinity seal-check bug git-branch git-commit package archive clipboard`.split(/\s+/);
const inner = (s) => s.replace(/^[\s\S]*?<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '').trim();
const set = { thin: {}, duotone: {} }, miss = [];
for (const n of ICONS) {
  const t = path.join(SRC, 'assets/thin', n + '-thin.svg'), d = path.join(SRC, 'assets/duotone', n + '-duotone.svg');
  if (!fs.existsSync(t) || !fs.existsSync(d)) { miss.push(n); continue; }
  set.thin[n] = inner(fs.readFileSync(t, 'utf8')); set.duotone[n] = inner(fs.readFileSync(d, 'utf8'));
}
for (const w of ['thin', 'duotone']) fs.writeFileSync(path.join(LIB, `phosphor-${w}.js`), `/* GENERATED tools/build-icons.mjs · Phosphor Icons (MIT, vendor/licenses/phosphor-icons.LICENSE) · viewBox 0 0 256 256 · вес ${w} */\nexport default ${JSON.stringify(set[w])};\n`);
console.log('icons', Object.keys(set.thin).length, 'missing', miss.join(',') || '-');
