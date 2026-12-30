// Demonstracao do topo: passa as telas de img/demo, uma tira de cada vez, com pausa. Quem pede menos movimento ve a foto ate apertar tocar
import { EN, T, BASE, FOTOS } from './idioma.js';
const L = 320, A = 224, $ = id => document.getElementById(id), x = $('tv-tela').getContext('2d'), ORDEM = ['capa', 'busca', 'favoritos', 'temas'];
let clipes, im, qs, vez = 0, i = -1, relogio = 0, quer = !matchMedia('(prefers-reduced-motion: reduce)').matches, visivel = false, andando = false;
async function carrega(n) { const nova = new Image(); clipes ??= await fetch(`${BASE}site/demo${EN ? '-en' : ''}.json`).then(r => r.json()); nova.src = `${FOTOS}demo/${ORDEM[n]}.png`; await nova.decode(); im = nova; qs = clipes[ORDEM[n]]; }
async function passo() {
  if (andando || !quer || !visivel || document.hidden) return; andando = true;
  try {
    if (!qs || i + 1 >= qs.length) { if (qs) vez = (vez + 1) % ORDEM.length; await carrega(vez); i = -1; }
    if (quer) { i++; x.drawImage(im, 0, i * A, L, A, 0, 0, L, A); $('tv-tela').hidden = false; clearTimeout(relogio); relogio = setTimeout(passo, qs[i].t); }
  } catch { $('tv-pausar').hidden = true; quer = false; }      // sem as telas, fica a foto
  andando = false;
}
function rotulo() { $('tv-pausar').classList.toggle('parado', !quer); $('tv-pausar').setAttribute('aria-label', quer ? T('Pausar a demonstração', 'Pause the demo') : T('Tocar a demonstração', 'Play the demo')); }
$('tv-pausar').onclick = () => { quer = !quer; clearTimeout(relogio); rotulo(); passo(); };
document.addEventListener('visibilitychange', passo); rotulo(); $('tv-pausar').hidden = false;
new IntersectionObserver(es => { visivel = es.at(-1).isIntersecting; clearTimeout(relogio); passo(); }, { threshold: .3 }).observe($('tv-tela').parentElement);
