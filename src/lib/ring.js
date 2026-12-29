/* Тонкий адаптер к готовому cytoscape: граф в стиле палитры. */
let p;
const load = () => window.cytoscape ? Promise.resolve() : (p ||= new Promise((ok, no) => { const s = document.createElement('script'); s.src = new URL('../../vendor/cytoscape/cytoscape.min.js', import.meta.url).href; s.onload = ok; s.onerror = no; document.head.append(s); }));
export async function graph(box, elements, layout, onTap) {
  await load(); if (!box.isConnected) return null;
  const cy = window.cytoscape({ container: box, elements, layout, style: [
    { selector: 'node', style: { shape: 'round-rectangle', width: 54, height: 34, 'background-color': '#2a1a10', 'border-width': 2, 'border-color': '#a86d3c', label: 'data(label)', color: '#f3e9dc', 'font-size': 12, 'text-valign': 'center', 'text-wrap': 'wrap', 'text-max-width': 120 } },
    { selector: 'node.hub', style: { shape: 'ellipse', width: 110, height: 110, 'border-width': 6, 'border-color': '#e8a254', 'background-color': '#140d09', 'font-size': 14 } },
    { selector: 'node.sat', style: { shape: 'ellipse', width: 42, height: 42, 'text-valign': 'bottom', 'text-margin-y': 5 } },
    { selector: 'edge', style: { width: 1.5, 'line-color': '#7a4a22', 'curve-style': 'bezier', 'target-arrow-shape': 'triangle', 'target-arrow-color': '#7a4a22' } },
    { selector: ':selected', style: { 'border-color': '#fff1dc', 'background-color': '#7a4a22' } }] });
  cy.on('tap', 'node', (e) => onTap?.(e.target.data()));
  return cy;
}
