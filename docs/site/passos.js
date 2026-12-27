// "Como instalar, passo a passo": um passo por vez, sem animacao
const abas = [...document.querySelectorAll('.guia [role=tab]')], volta = document.getElementById('ip-volta'), segue = document.getElementById('ip-segue'), painel = document.querySelector('.guia .painel');
let em = 0;
function passo(n, foco) {
  em = n;
  abas.forEach((b, i) => { const s = i === n; b.setAttribute('aria-selected', String(s)); b.tabIndex = s ? 0 : -1; document.getElementById(b.getAttribute('aria-controls')).hidden = !s; });
  volta.disabled = n === 0; segue.disabled = n === abas.length - 1; if (foco) abas[n].focus({ preventScroll: true });
  const t = painel.getBoundingClientRect().top; if (t < 0 || t > innerHeight * .6) painel.scrollIntoView({ block: 'start' });
}
abas.forEach((b, i) => {
  b.onclick = () => passo(i);
  b.onkeydown = e => { const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); passo((i + d + abas.length) % abas.length, true); } };
});
volta.onclick = () => { if (em) passo(em - 1); };
segue.onclick = () => { if (em < abas.length - 1) passo(em + 1); };
