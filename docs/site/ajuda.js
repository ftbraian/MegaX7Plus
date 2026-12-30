// Ajuda: filtro por assunto, busca e link direto para cada pergunta. Sem este arquivo, a pagina mostra tudo
import { T } from './idioma.js';
const $ = id => document.getElementById(id), simples = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const secoes = [...document.querySelectorAll('[data-assunto]')], perguntas = [...document.querySelectorAll('.assunto details')], textos = new Map(perguntas.map(d => [d, simples(d.textContent)]));
let assunto = '';
const botoes = [[T('Todas', 'All'), '', perguntas.length], ...secoes.map(s => [s.dataset.assunto, s.dataset.assunto, s.querySelectorAll('details').length])].map(([nome, valor, n]) => {
  const b = document.createElement('button'), c = document.createElement('span'); b.type = 'button'; c.textContent = n; b.append(nome + ' ', c); b.onclick = () => { assunto = valor; mostrar(); }; b.dataset.valor = valor; return b;
});
function mostrar() {
  const ps = simples($('procurar').value).split(/\s+/).filter(Boolean); let n = 0;
  for (const s of secoes) {
    let k = 0;
    for (const d of s.querySelectorAll('details')) { const ok = (!assunto || s.dataset.assunto === assunto) && ps.every(p => textos.get(d).includes(p)); d.hidden = !ok; k += ok; }
    s.hidden = !k; n += k;
  }
  for (const b of botoes) b.setAttribute('aria-pressed', String(b.dataset.valor === assunto));
  $('achadas').textContent = !ps.length ? '' : n ? `${n} ${n === 1 ? T('pergunta encontrada', 'question found') : T('perguntas encontradas', 'questions found')}` : T('Nenhuma pergunta com essas palavras. Tente uma palavra só ou outro assunto.', 'No question has those words. Try a single word or another topic.');
}
function abrirLink() {        // ajuda/#favoritos abre a pergunta
  const d = perguntas.find(d => d.id === location.hash.slice(1)); if (!d) return;
  if (d.hidden) { assunto = ''; $('procurar').value = ''; mostrar(); }
  d.open = true; d.scrollIntoView({ behavior: 'instant' });
}
for (const d of perguntas) d.querySelector('summary').addEventListener('click', () => { if (!d.open) history.replaceState(null, '', '#' + d.id); });
$('assuntos').append(...botoes); $('assuntos').hidden = $('procurar').hidden = false; $('procurar').oninput = mostrar; addEventListener('hashchange', abrirLink);
mostrar(); abrirLink(); document.fonts.ready.then(abrirLink);      // de novo com a letra certa, que muda a altura do texto
