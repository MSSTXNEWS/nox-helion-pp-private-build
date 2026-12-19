/* H6 · Хаб: текстовое зеркало графа доказательств (hubs.js, localEvidence / #evG) — список кнопок вместо канвас-only выбора.
   Использует только реальный API cytoscape 3, уже применяемый в hubs.js: cy.nodes(), n.id(), n.data('label'), cy.getElementById(id).select(), cy.$(':selected'). */
export function mirrorGraph(cy, container) {
  if (!cy || !container) return () => {};
  const ul = document.createElement('ul'); ul.className = 'hb-mirror'; ul.setAttribute('aria-label', 'Узлы графа (текстовый список)');
  const render = () => {
    const sel = new Set(cy.$(':selected').map((n) => n.id()));
    ul.innerHTML = '';
    cy.nodes().forEach((n) => {
      const li = document.createElement('li'), b = document.createElement('button');
      b.type = 'button'; b.dataset.id = n.id(); b.setAttribute('aria-pressed', String(sel.has(n.id())));
      b.textContent = String(n.data('label') || n.id());
      b.addEventListener('click', () => { cy.nodes(':selected').unselect(); n.select(); render(); });
      li.append(b); ul.append(li);
    });
    if (!cy.nodes().length) { const li = document.createElement('li'); li.className = 'dim'; li.textContent = 'узлов нет'; ul.append(li); }
  };
  cy.on('add remove select unselect', render);
  container.after(ul);
  render();
  return () => { cy.off('add remove select unselect', render); ul.remove(); };
}
