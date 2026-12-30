// "Veja o menu funcionando": toca as telas de img/demo com o controle ao lado. Os quadros vem de demo.json (demo-en.json em ingles), feitos por tools/clipes.py.
import { EN, T, BASE, FOTOS } from './idioma.js';
const L = 320, A = 224, $ = id => document.getElementById(id), abas = [...document.querySelectorAll('#funcoes [role=tab]')], x = $('visor').getContext('2d');
const NOMES = { U: T('cima', 'up'), D: T('baixo', 'down'), L: T('esquerda', 'left'), R: T('direita', 'right'), S: 'START' };
let clipes, im, qs, i = 0, relogio = 0, solta = 0, vez = 0, visivel = false, quer = !matchMedia('(prefers-reduced-motion: reduce)').matches;
function mostra() {
  const q = qs[i], teclas = document.querySelectorAll('#controle [data-b]'), acende = b => teclas.forEach(t => t.classList.toggle('on', t.dataset.b === b));
  x.drawImage(im, 0, i * A, L, A, 0, 0, L, A); $('legenda-texto').textContent = q.txt; $('legenda-tecla').textContent = q.b ? (q.seg ? T('segure ', 'hold ') : '') + (NOMES[q.b] ?? q.b) : ''; $('legenda-tecla').hidden = !q.b;
  acende(q.b); clearTimeout(solta); if (!q.seg && quer) solta = setTimeout(acende, Math.min(600, q.t * .6));
}
function anda() { clearTimeout(relogio); if (qs && quer && visivel && !document.hidden) relogio = setTimeout(() => { i = (i + 1) % qs.length; mostra(); anda(); }, qs[i].t); }
function rotulo() { $('pausar').textContent = quer ? T('Pausar', 'Pause') : T('Tocar', 'Play'); }
async function escolhe(b, foco) {
  const n = ++vez, nome = b.dataset.clipe; abas.forEach(a => { a.setAttribute('aria-selected', String(a === b)); a.tabIndex = a === b ? 0 : -1; }); $('demo').setAttribute('aria-labelledby', b.id); if (foco) b.focus();
  try {
    clipes ??= await fetch(`${BASE}site/demo${EN ? '-en' : ''}.json`).then(r => r.ok ? r.json() : Promise.reject()); const nova = new Image(); nova.src = `${FOTOS}demo/${nome}.png`; await nova.decode(); if (n !== vez) return;
    im = nova; qs = clipes[nome]; i = 0; $('visor').hidden = $('pe').hidden = false; $('visor-reserva').hidden = true; $('visor').setAttribute('aria-label', `${b.querySelector('b').textContent}: ${b.querySelector('span').textContent}`); mostra(); anda();
  } catch { /* sem a demonstracao, fica a foto que ja esta na pagina */ }
}
abas.forEach((b, k) => {
  b.onclick = () => escolhe(b);
  b.onkeydown = e => { const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); escolhe(abas[(k + d + abas.length) % abas.length], true); } };
});
$('pausar').onclick = () => { quer = !quer; rotulo(); if (quer && qs) { i = (i + 1) % qs.length; mostra(); } anda(); };
document.addEventListener('visibilitychange', anda); rotulo();
// so carrega quando a pessoa chega perto, e so toca enquanto aparece na tela
new IntersectionObserver((es, o) => { if (es.at(-1).isIntersecting) { o.disconnect(); if (!vez) escolhe(abas[0]); } }, { rootMargin: '400px' }).observe($('demo'));
new IntersectionObserver(es => { visivel = es.at(-1).isIntersecting; anda(); }, { threshold: .3 }).observe($('demo'));
