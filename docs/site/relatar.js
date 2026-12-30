// Relatar um problema: mostra o que costuma resolver e monta a mensagem. Nada e enviado daqui: a pessoa copia ou abre no GitHub
import { T, BASE } from './idioma.js';
import { copiar } from './copiar.js';
const $ = id => document.getElementById(id), tipos = [...document.querySelectorAll('#relato [name=problema]')];
let qual = '';
function navegador() {
  const u = navigator.userAgent, n = [['Edg/', 'Edge'], ['OPR/', 'Opera'], ['Firefox/', 'Firefox'], ['Chrome/', 'Chrome'], ['Version/', 'Safari']].find(x => u.includes(x[0]));
  const s = /Android/.test(u) ? 'Android' : /iPhone|iPad/.test(u) ? 'iPhone/iPad' : /Windows/.test(u) ? 'Windows' : /Mac OS/.test(u) ? 'Mac' : /Linux/.test(u) ? 'Linux' : '';
  return [n && `${n[1]} ${parseInt(u.split(n[0])[1], 10)}`, s].filter(Boolean).join(', ');
}
const titulo = () => 'MEGA X7 Plus: ' + tipos.find(i => i.value === qual).parentElement.textContent.trim();
function corpo() {
  const l = [[T('Versão do menu', 'Menu version'), $('rl-versao').value], [T('Código do arquivo', 'File code'), qual === 'cartucho' && $('rl-codigo').value.trim()], [T('Navegador', 'Browser'), navegador()]];
  return `${l.filter(x => x[1]).map(x => x.join(': ')).join('\n')}\n\n${$('rl-texto').value.trim()}`;
}
function monta() {
  $('rl-msg').value = `${titulo()}\n\n${corpo()}`; $('rl-estado').textContent = '';
  $('rl-github').href = `https://github.com/ftbraian/MegaX7Plus/issues/new?title=${encodeURIComponent(titulo())}&body=${encodeURIComponent(corpo())}`;
}
function escolhe(q, abre) {
  qual = q; tipos.forEach(i => { i.checked = i.value === q; }); document.querySelectorAll('#rl-solucao [data-para]').forEach(e => { e.hidden = e.dataset.para !== q; });
  $('rl-solucao').hidden = q === 'ideia'; $('rl-campos').hidden = q !== 'ideia' && !abre; $('rl-linha-codigo').hidden = q !== 'cartucho'; monta();
}
tipos.forEach(i => { i.onchange = () => escolhe(i.value); });
$('rl-nao').onclick = () => { $('rl-campos').hidden = false; $('rl-titulo').focus({ preventScroll: true }); $('rl-campos').scrollIntoView({ block: 'start' }); };
$('rl-campos').oninput = monta; $('relato').onsubmit = e => e.preventDefault();
function pronta() { if ($('rl-texto').value.trim() || (qual === 'cartucho' && $('rl-codigo').value.trim())) return true; $('rl-estado').textContent = T('Antes, escreva o que aconteceu.', 'First, write what happened.'); $('rl-texto').focus(); return false; }
$('rl-copiar').onclick = async () => { if (pronta()) $('rl-estado').textContent = await copiar($('rl-msg').value, $('rl-msg')) ? T('Mensagem copiada. Agora, cole na conversa ou no grupo.', 'Message copied. Now paste it in the chat or group.') : T('Não deu para copiar sozinho. A mensagem está selecionada: copie com Ctrl+C.', 'It could not be copied automatically. The message is selected: copy it with Ctrl+C.'); };
$('rl-github').onclick = e => { if (!pronta()) e.preventDefault(); };
function link() {      // #relatar-jogo ja escolhe o assunto; #relatar-cartucho=CODIGO tambem preenche o codigo
  const m = location.hash.match(/^#relatar(?:-([a-z]+))?(?:=([0-9a-f]{64}))?$/); if (!m) return;
  if (tipos.some(i => i.value === m[1])) { if (m[2]) $('rl-codigo').value = m[2]; escolhe(m[1], !!m[2]); }
  $('relatar').scrollIntoView({ behavior: 'instant' });
}
fetch(`${BASE}site/versoes.json`).then(r => r.json()).then(j => $('rl-versao').append(...j.versoes.map(v => new Option(v.versao)), new Option(T('Menu original', 'Original menu')))).catch(() => {});
$('relato').hidden = false; addEventListener('hashchange', link); link(); document.fonts.ready.then(link);
