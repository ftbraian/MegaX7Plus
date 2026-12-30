// Idioma da pagina, dito por <html lang>. Todo texto que aparece: T('português', 'inglês'), com as mesmas aspas nos dois e sem crases dentro de crases (tests/site.py le estes pares)
export const EN = document.documentElement.lang === 'en', T = (pt, en) => EN ? en : pt;
export const BASE = new URL('../', import.meta.url).href;      // a pasta docs, tanto para / quanto para /en/
export const FOTOS = BASE + (EN ? 'img/en/' : 'img/');         // telas com o menu no idioma da pagina
// o link para o outro idioma leva ao mesmo ponto da pagina
for (const a of document.querySelectorAll('.lingua')) a.addEventListener('click', () => { a.hash = location.hash; });

// no celular, os links do topo ficam atras do botao de tres barras. Sem este arquivo, eles aparecem todos
const topo = document.querySelector('.topo'), abre = document.getElementById('abre-menu');
const menu = v => { topo.classList.toggle('aberto', v); abre.setAttribute('aria-expanded', String(v)); };
topo.classList.add('sanfona'); abre.hidden = false; abre.onclick = () => menu(!topo.classList.contains('aberto'));
topo.querySelectorAll('nav a').forEach(a => a.addEventListener('click', () => menu(false)));
addEventListener('keydown', e => { if (e.key === 'Escape' && topo.classList.contains('aberto')) { menu(false); abre.focus(); } });
document.addEventListener('click', e => { if (!topo.contains(e.target)) menu(false); });
