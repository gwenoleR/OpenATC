const words = document.documentElement.lang === 'fr' ? ['Copier', 'Copié', 'Sélectionne le texte pour le copier'] : ['Copy', 'Copied', 'Select the text to copy it'];
// Copy buttons above code blocks, and column names for tables on phones
for (const pre of document.querySelectorAll('pre')) {
  const b = document.createElement('button');
  b.className = 'copy'; b.type = 'button'; b.textContent = words[0];
  b.addEventListener('click', () => navigator.clipboard.writeText(pre.textContent)
    .then(() => { b.textContent = words[1]; }, () => { b.textContent = words[2]; })
    .finally(() => setTimeout(() => { b.textContent = words[0]; }, 2000)));
  pre.before(b);
}
for (const t of document.querySelectorAll('.stack')) {
  const names = [...t.querySelectorAll('th')].map(c => c.textContent);
  for (const r of t.querySelectorAll('tbody tr')) [...r.cells].forEach((c, i) => { if (i) c.dataset.l = names[i]; });
}
// The language menu closes on a click elsewhere or on Escape
const lang = document.querySelector('.lang');
addEventListener('click', e => { if (!lang.contains(e.target)) lang.open = false; });
addEventListener('keydown', e => { if (e.key === 'Escape' && lang.open) { lang.open = false; lang.querySelector('summary').focus(); } });
