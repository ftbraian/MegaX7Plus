import { EN, T, BASE, FOTOS } from './idioma.js';
import { copiar } from './copiar.js';
import { sha, jogo, Acervo, acervoFichas, montarFicha, acervoTrapacas, gravarTrapacas, lerTrapacas, lerCapas, gravarCapas, desenhar, identificar, montar, favoritosVazios, lerPreferencias, mudarPreferencias, MAX_CAPAS, MAX_CODIGOS, lerCodigos, mostrarCodigos, lerSuas, codigosMestre } from './nucleo.js';
import { criarTema, desenharTema, temaServe } from './tema.js';
const $ = id => document.getElementById(id), num = n => n.toLocaleString(EN ? 'en' : 'pt-BR'), GRAVA = 'showDirectoryPicker' in window, BAK = 'MEGAOS-original.bak';
const plural = (n, um, varios) => `${num(n)} ${n === 1 ? um : varios}`, nJogos = n => plural(n, T('jogo', 'game'), T('jogos', 'games')), nCapas = n => plural(n, T('capa', 'cover'), T('capas', 'covers'));
const dados = n => fetch(`${BASE}site/${n}.json`).catch(() => ({})).then(r => { if (!r.ok) throw new Error(T('Não consegui carregar os dados do site. Recarregue a página.', 'Could not load the site data. Reload the page.')); return r.json(); });
let infoP, acervoP, info, acervo, dadosFichas, dadosTrapacas;
let cartao = null;        // { arquivos: Map nome minusculo -> {nome, ler()}, pasta?, jogos }
let original = null, estado = null, prefs = null, capas = new Map(), fichas = new Map(), trapacas = new Set(), suas = new Map(), mudancas = 0, ocupado = false, parou = false, tela = 'entrada';
const porBaixar = new Set();      // os que a pessoa ainda nao baixou
const baixar = new Map();  // arquivos prontos quando o navegador nao grava no cartao
const nova = () => info.versoes[0], nosso = () => estado?.tipo === 'nosso', emDia = () => estado?.v === nova(), data = d => EN ? new Date(d).toLocaleDateString('en-US', { dateStyle: 'medium', timeZone: 'UTC' }) : d.split('-').reverse().join('/');

function avisar(id, texto, erro = false) { const e = $(id); e.hidden = !texto; e.textContent = texto || ''; e.classList.toggle('erro', erro); }
const explicar = e => e.name === 'NotAllowedError' || e.name === 'SecurityError' ? T('O navegador não teve permissão para usar o cartão. Escolha o microSD de novo e permita.', 'The browser was not allowed to use the card. Choose the microSD again and allow access.')
  : e.name === 'NotFoundError' || e.name === 'NotReadableError' ? T('O cartão não foi encontrado. Ele foi retirado? Abra o cartão de novo.', 'The card was not found. Was it removed? Open the card again.')
  : e.name === 'NoModificationAllowedError' || e.name === 'InvalidStateError' ? T('O cartão não aceita gravação agora. Veja a trava do adaptador e feche outros programas que usem o cartão.', 'The card cannot be written to right now. Check the lock switch on the adapter and close other programs that are using the card.')
  : e.name === 'QuotaExceededError' ? T('Falta espaço no cartão.', 'There is not enough space on the card.') : e.message || String(e);
function ocupar(v) {
  ocupado = v; document.querySelectorAll('.botao:not(a), #abas button, #temas button, #sons, #idioma, #estilo, #outras button').forEach(b => { if (b.id !== 'parar' && !b.closest('dialog, .guia, .palco, #incompativel')) b.disabled = v; });
  if (!v) { abas(); botaoInstalar(); } passo();
}
addEventListener('beforeunload', e => { if (ocupado || mudancas) e.preventDefault(); });
const el = (tag, texto, classe) => { const e = document.createElement(tag); if (texto) e.textContent = texto; if (classe) e.className = classe; return e; };

// ---- contador de instalacoes: so soma 1, sem dizer nada da pessoa, do cartao nem dos jogos. Nao espera resposta; se falhar, nada muda
// So conta no site publicado. Nos testes, window.contaTeste troca o endereco ('' desliga)
const CONTA = 'contaTeste' in window ? window.contaTeste : location.hostname === 'ftbraian.github.io' ? 'https://abacus.jasoncameron.dev/' : '';
const CHAVE = 'ftbraian-mega-x7-plus/instalacoes', ANTES = 47;      // ANTES: instalacoes de antes do contador, contadas pelo autor em 27/12/2026
let aContar = false;      // ha um menu gravado, ou preparado para baixar, que ainda nao foi somado
const pedeConta = async que => { const r = await fetch(`${CONTA}${que}/${CHAVE}`, { credentials: 'omit', referrerPolicy: 'no-referrer', cache: 'no-store' }); return r.ok ? r.json() : r.status === 404 ? { value: 0 } : null; };      // 404: ninguem instalou ainda
function contaInstalacao() { if (!CONTA || !aContar) return; aContar = false; pedeConta('hit').catch(() => {}); }
async function mostraConta() {
  if (!CONTA) return;
  try { const j = await pedeConta('get'), n = ANTES + Number(j?.value ?? NaN); if (!(n > 0)) return; $('conta-numero').textContent = num(n); $('conta').hidden = false; } catch {}
}

// ---- telas: entrada -> menu -> capas -> temas -> pronto
const PASSOS = ['menu', 'capas', 'temas', 'pronto'];
function ir(t) {
  tela = t; const inicio = t === 'entrada'; $('entrada').hidden = !inicio; $('cartao').hidden = inicio; document.body.classList.toggle('no-cartao', !inicio);
  for (const a of document.querySelectorAll(EN ? 'a[href^="help/"]' : 'a[href^="ajuda/"]')) a.target = inicio ? '' : '_blank';      // com um cartao aberto, a ajuda nao pode fechar a pagina
  document.querySelectorAll('.tela').forEach(e => { e.hidden = e.dataset.tela !== t; });
  ({ menu: verMenu, capas: verCapas, temas: verTemas, pronto: verPronto })[t]?.(); abas(); passo(); scrollTo(0, 0);
  document.querySelector(`.tela[data-tela="${t}"] h2`)?.focus({ preventScroll: true });
}
function navegar(t) { $('feito').hidden = true; avisar('erro'); ir(t); }
function abas() {      // sem o nosso menu no cartao, so a aba Menu serve
  document.querySelectorAll('#abas button').forEach(b => { const a = b.dataset.tela === tela; a ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'); b.disabled = ocupado || (!nosso() && b.dataset.tela !== 'menu'); });
}
document.querySelectorAll('#abas button').forEach(b => { b.onclick = () => navegar(b.dataset.tela); });
// barra de baixo: um caminho so. O vermelho fica em Avancar quando nao ha outra coisa a fazer na tela
function passo() {
  const i = PASSOS.indexOf(tela); $('passo').hidden = i < 0 || i === 3 || !cartao; if ($('passo').hidden) return;
  const resta = tela === 'menu' ? !emDia() : tela === 'capas' && faltam().length + semFicha().length + semTrapacas().length > 0 && !mudancas;
  $('voltar').hidden = i !== 1 && i !== 2; $('trocar-cartao').hidden = i !== 0; $('avancar').hidden = !nosso(); $('avancar').className = resta ? 'botao leve' : 'botao';
  $('avancar').textContent = tela === 'temas' ? (mudancas ? T('Gravar e terminar', 'Save and finish') : T('Terminei', 'Finish')) : mudancas ? T('Gravar e avançar', 'Save and continue') : tela === 'menu' && !emDia() ? T('Avançar sem atualizar', 'Continue without updating') : T('Avançar', 'Continue');
  $('passo-texto').textContent = mudancas ? plural(mudancas, T('capa trocada, ainda não gravada', 'cover changed, not saved yet'), T('capas trocadas, ainda não gravadas', 'covers changed, not saved yet')) : '';
}
$('voltar').onclick = () => navegar(PASSOS[PASSOS.indexOf(tela) - 1]);
$('avancar').onclick = async () => {
  const proxima = PASSOS[PASSOS.indexOf(tela) + 1], tinha = mudancas; if (tinha && !await gravarTrocas()) return;
  navegar(proxima); if (tinha && proxima !== 'pronto') feito(cartao.pasta ? T('Capas gravadas no cartão.', 'Covers saved to the card.') : T('Capas prontas para baixar no fim.', 'Covers ready to download at the end.'));
};
function feito(t) { $('feito').textContent = t; $('feito').hidden = false; }
function andar(t) { $('andamento').hidden = !t; $('barra').removeAttribute('value'); $('andamento-texto').textContent = t || ''; }
function novidades(v) { const d = el('div', '', 'versao'), u = el('ul'); d.append(el('h3', T(`Versão ${v.versao}`, `Version ${v.versao}`)), el('p', data(v.data), 'nota'), u); u.append(...(EN ? v.novidades_en : v.novidades).map(t => el('li', t))); return d; }
const carregarInfo = () => infoP ??= dados('versoes').catch(e => { infoP = null; throw e; });
carregarInfo().then(i => { const [v, ...velhas] = i.versoes.map(novidades), d = el('details'), c = el('div', '', 'velhas'); c.append(...velhas); d.append(el('summary', T(`Versões anteriores (${velhas.length})`, `Previous versions (${velhas.length})`)), c); $('versoes-lista').replaceChildren(v, d); }).catch(() => { $('versoes').hidden = true; });

// ---- ler o cartao
const TESTES = ['Teste de controle.bin', 'Controller test.bin'], TESTE = T(...TESTES);      // o nosso teste de controle fica na raiz e nao conta como jogo
const deFile = f => ({ nome: f.name, ler: async () => new Uint8Array(await f.arrayBuffer()) });
async function lerPorPasta(raiz) {
  const c = { arquivos: new Map(), jogos: [], pasta: null, raiz, soltos: new Set() };
  async function anda(dir, nivel) {
    for await (const h of dir.values()) {
      if (h.name.startsWith('.')) continue;
      if (h.kind === 'file') { if (nivel === 0) { c.soltos.add(h.name); if (TESTES.includes(h.name)) continue; } const j = jogo(h.name); if (j) c.jogos.push(j); }
      else if (nivel === 0 && h.name.toUpperCase() === 'MEGA') {
        c.pasta = h; for await (const f of h.values()) if (f.kind === 'file') c.arquivos.set(f.name.toLowerCase(), { nome: f.name, ler: async () => deFile(await f.getFile()).ler() });
      } else if (h.name !== 'System Volume Information') await anda(h, nivel + 1);
      if (c.jogos.length % 50 === 0) $('modo').textContent = T(`Lendo o cartão: ${nJogos(c.jogos.length)}...`, `Reading the card: ${nJogos(c.jogos.length)}...`);
    }
  }
  await anda(raiz, 0); return c;
}
function lerPorLista(fs) {
  const c = { arquivos: new Map(), jogos: [], pasta: null, soltos: new Set() };
  for (const f of fs) {
    const p = f.webkitRelativePath.split('/').slice(1);
    if (p.some(x => x.startsWith('.'))) continue;
    if (p[0].toUpperCase() === 'MEGA' && p.length > 1) { if (p.length === 2) c.arquivos.set(f.name.toLowerCase(), deFile(f)); continue; }
    if (p.length === 1) { c.soltos.add(f.name); if (TESTES.includes(f.name)) continue; }
    const j = jogo(f.name); if (j) c.jogos.push(j);
  }
  return c;
}
async function abrir(ler) {
  if (mudancas && !confirm(T('Há capas trocadas que ainda não foram gravadas. Abrir outro cartão e perder essas trocas?', 'Some changed covers have not been saved yet. Open another card and lose those changes?'))) return;
  ocupar(true); avisar('aviso-cartao'); avisar('erro'); $('feito').hidden = true; $('copia').checked = false; if (tela !== 'entrada') { cartao = null; tela = 'entrada'; $('entrada').hidden = false; $('cartao').hidden = true; }
  cartao = original = estado = prefs = null; mudancas = 0; aContar = false; baixar.clear(); let destino = 'entrada', problema = '';
  try {
    [info, [acervo, dadosFichas, dadosTrapacas]] = await Promise.all([carregarInfo(), acervoP ??= Promise.all([dados('capas').then(d => new Acervo(d)), dados('fichas').then(acervoFichas), dados('trapacas').then(acervoTrapacas)])]);
    const c = await ler();
    if (!c.arquivos.has('megaos.bin')) throw new Error(T('Não achei MEGA/MEGAOS.bin. Abra o microSD inteiro do Mega X7, e não uma pasta dentro dele.', 'MEGA/MEGAOS.bin was not found. Open the whole Mega X7 microSD, not a folder inside it.'));
    const vistos = new Map(); for (const j of c.jogos) if (!vistos.has(j.chave)) vistos.set(j.chave, j);
    c.total = c.jogos.length; c.jogos = [...vistos.values()].sort((a, b) => a.nome.localeCompare(b.nome));
    for (const j of c.jogos) { const a = acervo.achar(j); j.achada = a?.capa; j.como = a?.como; j.ficha = dadosFichas.achar(j)?.capa; j.trapacas = dadosTrapacas.achar(j); }
    capas = new Map(); fichas = new Map(); trapacas = new Set(); suas = new Map(); c.meuTema = null;
    if (c.arquivos.has('trapacas.dat')) { const b = await c.arquivos.get('trapacas.dat').ler(); trapacas = lerTrapacas(b); suas = lerSuas(b); }
    if (c.arquivos.has('tema.dat')) { const b = await c.arquivos.get('tema.dat').ler(); if (temaServe(b)) c.meuTema = b; }
    if (c.arquivos.has('covers.dat')) try { capas = lerCapas(await c.arquivos.get('covers.dat').ler()); } catch (e) { problema = e.message + T(' Ele será substituído quando você gravar capas.', ' It will be replaced when you save covers.'); }
    if (c.arquivos.has('fichas.dat')) try { fichas = lerCapas(await c.arquivos.get('fichas.dat').ler(), 'FICHAS.DAT'); } catch (e) { problema = T(`${problema} ${e.message} Ele será refeito quando você buscar as fichas.`, `${problema} ${e.message} It will be rebuilt when you get the game info.`).trim(); }
    const feitas = [...capas.values()]; $('estilo').value = feitas.filter(emCaixa).length * 2 > feitas.length ? 'caixa' : 'frente';
    cartao = c; $('qual').textContent = (c.nome ? T(`Cartão ${c.nome}, `, `Card ${c.nome}, `) : '') + nJogos(c.total); await conferirMenu(); await lerPrefs(); $('filtro').value = ''; $('quais').value = 'todos'; limite = 60; destino = 'menu';
  } catch (e) { acervoP = cartao = estado = null; avisar('aviso-cartao', explicar(e), true); }
  modo(); ocupar(false); ir(destino); avisar('erro', problema, true); if (!$('aviso-cartao').hidden) $('aviso-cartao').scrollIntoView({ block: 'nearest' });
}
function modo() {
  $('modo').textContent = GRAVA ? T('Abra o cartão inteiro, não uma pasta dentro dele. O navegador vai pedir permissão para alterar os arquivos; nenhum arquivo sai do seu computador.', 'Open the whole card, not a folder inside it. The browser will ask for permission to change the files; no file leaves your computer.')
    : T('Este navegador só lê o cartão: no fim, você baixa os arquivos e os copia. Para gravar direto, use o Chrome ou o Edge no computador. Se aparecer um aviso de envio de arquivos, pode aceitar: nenhum arquivo sai do seu computador.', 'This browser can only read the card: at the end, you download the files and copy them yourself. To write directly, use Chrome or Edge on a computer. If you see a message about uploading files, you can accept it: no file leaves your computer.');
}
$('abrir').onclick = $('outro').onclick = $('trocar-cartao').onclick = async () => {
  if (!GRAVA) return $('pasta').click();
  let h; try { h = await showDirectoryPicker({ id: 'megax7', mode: 'readwrite' }); } catch (e) { if (e.name !== 'AbortError') avisar('aviso-cartao', explicar(e), true); return; }
  abrir(async () => Object.assign(await lerPorPasta(h), { nome: h.name.replace(/[\\/]+$/, '') }));
};
$('pasta').onchange = e => { const fs = [...e.target.files]; e.target.value = ''; if (fs.length) abrir(async () => Object.assign(lerPorLista(fs), { nome: fs[0].webkitRelativePath.split('/')[0] })); };

// ---- gravar
async function gravar(nome, bytes, dir = cartao.pasta) {
  const h = await dir.getFileHandle(cartao.arquivos.get(nome.toLowerCase())?.nome ?? nome, { create: true });
  const w = await h.createWritable(); try { await w.write(bytes); await w.close(); } catch (e) { await w.abort().catch(() => {}); throw e; }
  const lido = new Uint8Array(await (await h.getFile()).arrayBuffer());
  if (await sha(lido) !== await sha(bytes)) throw new Error(T(`O arquivo ${nome} não ficou igual depois de gravado. Não ligue o console com este cartão: tente de novo ou use a sua cópia.`, `The file ${nome} did not match after it was written. Do not turn on the console with this card: try again or use your copy.`));
  if (dir === cartao.pasta) cartao.arquivos.set(nome.toLowerCase(), { nome: h.name, ler: async () => new Uint8Array(await (await h.getFile()).arrayBuffer()) });
}
async function entregar(nome, bytes) { if (cartao.pasta) await gravar(nome, bytes); else baixar.set(nome, bytes); }

// ---- menu
async function conferirMenu() {
  const b = await cartao.arquivos.get('megaos.bin').ler(); estado = await identificar(b, info); original = estado.tipo === 'original' ? b : null;
  if (!original && cartao.arquivos.has(BAK.toLowerCase())) { const k = await cartao.arquivos.get(BAK.toLowerCase()).ler(); if ((await identificar(k, info)).tipo === 'original') original = k; }
}
const GANHOS = [T('Ficha de cada jogo, com foto, dados e as opções de jogar, favoritar e usar trapaças', 'A page for each game, with screenshot, details and options to play, favorite and use cheats'), T('Menu principal com favoritos, recentes, busca e tema', 'Main menu with favorites, recent games, search and theme'), T('Capa de cada jogo ao lado da lista', 'A cover for each game, next to the list'), T('Trapaças feitas para a versão exata do jogo', 'Cheats made for the exact version of the game'), T('Busca em todo o cartão', 'Search the whole card'), T('Três temas, ou um feito com a sua imagem', 'Three themes, or one made from your own picture'), T('Menu em português ou inglês', 'Menu in English or Portuguese')];
function ganhos() { const d = el('div', '', 'versao'), u = el('ul'); u.append(...GANHOS.map(t => el('li', t))); d.append(el('h3', T('O que você ganha', 'What you get')), u); return d; }
$('copiar-codigo').onclick = async () => { $('copiado').textContent = await copiar(estado.sha, $('codigo')) ? T('Código copiado.', 'Code copied.') : T('Não deu para copiar sozinho. O código está selecionado: copie com Ctrl+C.', 'It could not be copied automatically. The code is selected: copy it with Ctrl+C.'); };
function verMenu() {
  const t = estado.tipo, n = nova(), dia = emDia(), falta = !original && t === 'nosso';
  const [titulo, texto] = t === 'original' ? [T(`Instalar o menu ${n.versao}`, `Install menu ${n.versao}`), T(`Achei ${nJogos(cartao.total)} e o menu original, que é compatível. Seus jogos e saves não são alterados.`, `Found ${nJogos(cartao.total)} and the original menu, which is compatible. Your games and saves are not changed.`)]
    : t === 'outro' ? [T('Este menu não é compatível', 'This menu is not compatible'), T(`O menu do seu cartão não é da versão que este projeto conhece, e instalar nele poderia impedir o cartucho de abrir. Nada foi alterado, e ele continua funcionando como antes.`, `The menu on your card is not the version this project knows, and installing over it could stop the cartridge from starting. Nothing was changed, and it still works as before.`)]
    : dia ? [`Menu ${n.versao}`, T('Seu cartão tem a versão mais nova. Avance para cuidar das capas e do tema.', 'Your card has the latest version. Continue to set up the covers and the theme.')]
    : [T(`Atualizar para o menu ${n.versao}`, `Update to menu ${n.versao}`), (estado.v ? T(`Você tem a versão ${estado.v.versao}. `, `You have version ${estado.v.versao}. `) : T('Você tem outra versão deste menu. ', 'You have another version of this menu. ')) + T('Capas, favoritos, tema e saves continuam como estão.', 'Covers, favorites, theme and saves stay as they are.') + (falta ? T(' Para atualizar, preciso do MEGAOS.bin original: ele está na pasta MEGA da cópia que você fez do cartão.', ' To update, the original MEGAOS.bin is needed: it is in the MEGA folder of the copy you made of the card.') : '')];
  $('menu-titulo').textContent = titulo; $('menu-texto').textContent = texto;
  $('novidades').replaceChildren(...(t === 'outro' ? [] : [t === 'original' ? ganhos() : novidades(n)]));
  $('incompativel').hidden = t !== 'outro'; $('codigo').textContent = estado.sha; $('copiado').textContent = ''; $('contar-codigo').href = `${EN ? 'help/' : 'ajuda/'}#relatar-cartucho=${estado.sha}`;
  $('escolher-original').hidden = !falta || dia; $('instalar').hidden = !original || dia || t === 'outro'; $('instalar').textContent = t === 'original' ? T('Instalar o menu', 'Install the menu') : T(`Atualizar para a ${n.versao}`, `Update to ${n.versao}`);
  $('linha-copia').hidden = t !== 'original'; $('mais-menu').hidden = t !== 'nosso'; verTeste();
  const linha = (texto, rotulo, f) => { const li = el('li'), b = el('button', rotulo, 'botao leve'); b.onclick = f; li.append(el('span', texto), b); return li; };
  $('outras').replaceChildren(...(falta ? [linha(T('Para trocar de versão, preciso do MEGAOS.bin original, da cópia que você fez do cartão.', 'To change versions, the original MEGAOS.bin is needed, from the copy you made of the card.'), T('Escolher o arquivo', 'Choose the file'), () => $('original').click())]
    : [...info.versoes.filter(v => v !== n && v !== estado.v).map(v => linha(T(`Versão ${v.versao}, de ${data(v.data)}`, `Version ${v.versao}, ${data(v.data)}`), T('Instalar esta', 'Install this one'), () => trocarMenu(v))), linha(T('Menu original do fabricante', 'The manufacturer’s original menu'), T('Voltar ao original', 'Restore the original'), () => trocarMenu(null))]));
  botaoInstalar();
}
function botaoInstalar() { $('instalar').disabled = ocupado || (!$('linha-copia').hidden && !$('copia').checked); }
$('copia').onchange = botaoInstalar;
$('escolher-original').onclick = () => $('original').click();
$('original').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return; avisar('erro');
  const b = await deFile(f).ler(), r = await identificar(b, info);
  if (r.tipo !== 'original') return avisar('erro', r.tipo === 'outro' ? T('Este arquivo não é o MEGAOS.bin original da versão compatível.', 'This file is not the original MEGAOS.bin of the compatible version.') : T('Este é um menu já melhorado. Procure o original na cópia que você fez do cartão.', 'This is an already improved menu. Look for the original in the copy you made of the card.'), true);
  original = b; verMenu(); feito(T('É o arquivo original certo.', 'This is the right original file.'));
};
async function trocarMenu(v) {       // null = voltar ao original
  if (ocupado) return; const antes = estado.tipo; ocupar(true); avisar('erro'); $('feito').hidden = true; andar(cartao.pasta ? T('Gravando o menu. Não retire o cartão...', 'Writing the menu. Do not remove the card...') : T('Preparando o menu...', 'Preparing the menu...'));
  let ok = false;
  try {
    const novo = v ? await montar(original, info, await dados('versoes/' + v.versao)) : original, bak = cartao.arquivos.get(BAK.toLowerCase());
    if (cartao.pasta && (!bak || await sha(await bak.ler()) !== info.shaOriginal)) await gravar(BAK, original);
    if (v && !cartao.arquivos.has('favorito.dat')) await entregar('FAVORITO.DAT', EN && v.idioma ? mudarPreferencias(favoritosVazios(), { tema: 0, sons: true, idioma: 1 }) : favoritosVazios());      // so quando nao existe: nunca apaga os favoritos. Pelo site em ingles, o menu ja comeca em ingles
    await entregar('MEGAOS.bin', novo); estado = await identificar(novo, info); await lerPrefs(); ok = true;
  } catch (e) { avisar('erro', explicar(e), true); } finally { andar(); ocupar(false); }
  if (!ok) return; aContar = !!v; if (cartao.pasta) contaInstalacao(); if (!v) return ir('pronto');
  feito(`Menu ${v.versao} ${cartao.pasta ? (antes === 'original' ? T('instalado', 'installed') : T('gravado', 'written')) : T('preparado: você baixa tudo junto no fim', 'prepared: you download everything together at the end')}.`); ir('menu');
}
$('instalar').onclick = () => trocarMenu(nova());

// ---- teste de controle: um programa nosso, na raiz do cartao, que abre como um jogo. Leva junto a capa e a ficha, tambem nossas
const CHAVE_TESTE = jogo(TESTE).chave;
async function enfeitarTeste() {        // false se nao gravou. Um arquivo que existe e nao foi lido fica como esta
  const ok = (n, m) => (m.size || !cartao.arquivos.has(n)) && (m.has(CHAVE_TESTE) || m.size < MAX_CAPAS);
  const pega = async (n, p) => { const r = await fetch(`${BASE}site/controle/${EN ? 'en' : 'pt'}-${n}.png`).catch(() => ({})); return r.ok ? (await converter({ arquivo: await r.blob(), ...p })).capa : null; };
  if (ok('covers.dat', capas)) { const c = await pega('capa', { caixa: estilo(), nome: TESTE.replace(/\.bin$/, ''), propria: true }); if (c) { capas.set(CHAVE_TESTE, c); if (!await gravarTudo()) return false; } }
  if (estado.v.fichas && ok('fichas.dat', fichas)) { const f = await pega('foto', { foto: true }); fichas.set(CHAVE_TESTE, montarFicha(f, ['2027', T('Utilitário', 'Utility'), T('até 2', 'up to 2'), 'MEGA X7 Plus', 'ftbraian'])); if (!await gravarFichas()) return false; }
  return true;
}
function verTeste() {
  const tem = cartao.soltos.has(TESTE), dir = cartao.raiz; $('teste').hidden = !nosso();
  $('teste-estado').textContent = tem ? T(`Já está no cartão: abra “${TESTE}” na primeira lista do menu. Para tirar, apague esse arquivo.`, `It is on the card: open “${TESTE}” in the first list of the menu. To remove it, delete that file.`) : dir ? '' : T(`Depois de baixar, copie o arquivo para a raiz do cartão, fora da pasta MEGA.`, `After downloading, copy the file to the root of the card, outside the MEGA folder.`);
  $('teste-por').textContent = tem ? T('Gravar de novo', 'Write it again') : dir ? T('Pôr no cartão', 'Add to the card') : T('Baixar o teste', 'Download the test');
}
$('teste-por').onclick = async () => {
  ocupar(true); avisar('erro'); $('feito').hidden = true;
  try {
    const r = await fetch(`${BASE}site/controle/${EN ? 'en' : 'pt'}.bin`).catch(() => ({})); if (!r.ok) throw new Error(T('Não consegui carregar os dados do site. Recarregue a página.', 'Could not load the site data. Reload the page.')); const b = new Uint8Array(await r.arrayBuffer());
    if (!await enfeitarTeste()) { ocupar(false); return verTeste(); }
    if (cartao.raiz) { await gravar(TESTE, b, cartao.raiz); cartao.soltos.add(TESTE); feito(T('Teste de controle gravado no cartão.', 'Controller test saved to the card.')); }
    else { const a = el('a'); a.href = URL.createObjectURL(new Blob([b])); a.download = TESTE; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 10000); }
  } catch (e) { avisar('erro', explicar(e), true); }
  ocupar(false); verTeste();
};

// ---- temas e sons, guardados junto com os favoritos
const FOTO = { 'MEGA X7 PLUS': 'megax7', Hedgehog: 'hedgehog', Kombat: 'kombat' }, temas = () => (estado.v ?? nova()).temas;
async function favoritos() { return baixar.get('FAVORITO.DAT') ?? await cartao.arquivos.get('favorito.dat')?.ler() ?? favoritosVazios(); }
async function lerPrefs() { try { prefs = lerPreferencias(await favoritos()); } catch { prefs = null; } }
function verTemas() {
  $('sons').checked = !!prefs?.sons; $('sons').disabled = $('idioma').disabled = !prefs; $('linha-idioma').hidden = !(estado.v ?? nova()).idioma; $('idioma').value = String(prefs?.idioma ?? 0); if (!prefs) avisar('erro', T('A lista de favoritos do cartão está danificada, e o tema fica guardado nela. Não mexi no arquivo.', 'The favorites list on the card is damaged. The theme is stored in it, so the file was not changed.'), true);
  const pode = !!(estado.v ?? nova()).meuTema, ns = [...temas(), ...(pode && cartao.meuTema ? [MEU] : [])]; $('meu-tema').hidden = !pode; $('tema-escolher').textContent = cartao.meuTema ? T('Trocar a minha imagem', 'Change my picture') : T('Escolher uma imagem', 'Choose a picture'); $('tema-escolher').disabled = !prefs;
  $('temas').replaceChildren(...ns.map((n, i) => {
    const b = el('button'), im = el(n === MEU ? 'canvas' : 'img'); if (n === MEU) desenharTema(cartao.meuTema, im); else { im.src = `${FOTOS}${FOTO[n] ?? 'megax7'}.png`; im.alt = ''; im.width = 640; im.height = 448; } b.append(im, el('span', n)); b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', String(!!prefs && usado(ns) === i)); b.disabled = !prefs; b.tabIndex = usado(ns) === i ? 0 : -1;
    b.onkeydown = e => { const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key], bs = [...$('temas').children]; if (d) { e.preventDefault(); bs[(i + d + bs.length) % bs.length].focus(); } };      // as setas andam; Enter ou espaco escolhe
    b.onclick = () => mudarPrefs({ ...prefs, tema: i }, T(`Tema ${n}`, `${n} theme`)); return b;
  }));
}
const MEU = T('Minha imagem', 'My picture'), usado = ns => (prefs?.tema ?? 0) < ns.length ? prefs?.tema ?? 0 : 0;      // tema que nao existe mais: o menu usa o primeiro
let temaNovo = null, pedidoTema = 0;
$('tema-escolher').onclick = () => $('tema-arquivo').click();
$('tema-arquivo').onchange = async e => {
  const f = e.target.files[0], n = ++pedidoTema; e.target.value = ''; if (!f) return; avisar('erro'); $('feito').hidden = true;
  try { const b = await criarTema(f); if (n !== pedidoTema) return; temaNovo = b; desenharTema(b, $('tema-previa')); $('ver-tema').showModal(); }
  catch { if (n === pedidoTema) avisar('erro', T('Não consegui usar essa imagem. Tente outra, em PNG, JPG ou WebP.', 'This image could not be used. Try another one, in PNG, JPG or WebP.'), true); }
};
$('tema-cancelar').onclick = () => $('ver-tema').close();
$('tema-outra').onclick = () => { $('ver-tema').close(); $('tema-arquivo').click(); };
$('tema-usar').onclick = async () => {
  const b = temaNovo; $('ver-tema').close(); ocupar(true); avisar('erro'); let ok = false;
  try { await entregar('TEMA.DAT', b); cartao.meuTema = b; ok = true; } catch (e) { avisar('erro', explicar(e), true); }
  ocupar(false); if (ok) await mudarPrefs({ ...prefs, tema: temas().length }, T('Tema com a sua imagem', 'Theme with your picture')); else verTemas();
};
async function mudarPrefs(p, nome) {
  if (ocupado) return; const foco = document.activeElement, noTema = $('temas').contains(foco); ocupar(true); avisar('erro'); $('feito').hidden = true; let e1 = '';
  try { await entregar('FAVORITO.DAT', mudarPreferencias(await favoritos(), p)); prefs = lerPreferencias(await favoritos()); feito(`${nome}: ${cartao.pasta ? T('gravado no cartão', 'saved to the card') : T('pronto para baixar no fim', 'ready to download at the end')}.`); }
  catch (e) { e1 = explicar(e); } ocupar(false); verTemas(); (noTema ? $('temas').querySelector('[aria-checked=true]') : foco)?.focus({ preventScroll: true });      // os botoes sao refeitos: devolve o lugar a quem usa o teclado
  if (e1) avisar('erro', e1, true);
}
$('sons').onchange = e => mudarPrefs({ ...prefs, sons: e.target.checked }, e.target.checked ? T('Sons ligados', 'Sounds on') : T('Sons desligados', 'Sounds off'));
$('idioma').onchange = e => mudarPrefs({ ...prefs, idioma: Number(e.target.value) }, e.target.value === '1' ? T('Menu em inglês', 'Menu in English') : T('Menu em português', 'Menu in Portuguese'));

// ---- pronto
function verPronto() {
  const o = estado.tipo === 'original';
  $('pronto-titulo').textContent = baixar.size ? T('Falta copiar para o cartão', 'Now copy the files to the card') : o ? T('O menu original está de volta', 'The original menu is back') : T('Pronto para jogar', 'Ready to play');
  $('pronto-texto').textContent = baixar.size ? T('Baixe os arquivos e copie todos para a pasta MEGA do cartão, substituindo os que já existirem. Depois:', 'Download the files and copy them all to the MEGA folder on the card, replacing the existing ones. Then:') : o ? T('Seus jogos, saves e favoritos continuam no cartão.', 'Your games, saves and favorites are still on the card.') : T('Está tudo gravado no cartão.', 'Everything is saved to the card.');
  porBaixar.clear(); for (const n of baixar.keys()) porBaixar.add(n); destacarConcluir();
  $('botoes-novos').hidden = o; $('baixar-lista').querySelectorAll('a').forEach(a => URL.revokeObjectURL(a.href));
  $('baixar-lista').replaceChildren(...[...baixar].map(([nome, b]) => { const e = el('li'), a = el('a', T(`Baixar ${nome}`, `Download ${nome}`), 'botao'); a.href = URL.createObjectURL(new Blob([b])); a.download = nome; a.onclick = () => { porBaixar.delete(nome); destacarConcluir(); if (nome === 'MEGAOS.bin') contaInstalacao(); }; e.append(a); return e; }));
}

// com arquivos por baixar, o vermelho fica so neles
function destacarConcluir() { $('concluir').className = porBaixar.size ? 'botao leve' : 'botao grande'; }
$('concluir').onclick = () => {
  if (porBaixar.size && !confirm(T('Ainda há arquivos que você não baixou. Voltar ao início e perder esses arquivos?', 'There are files you have not downloaded yet. Go back to the start and lose them?'))) return;
  if (mudancas && !confirm(T('Há capas trocadas que ainda não foram gravadas. Voltar ao início e perder essas trocas?', 'Some changed covers have not been saved yet. Go back to the start and lose those changes?'))) return;
  cartao = original = estado = prefs = null; mudancas = 0; aContar = false; capas = new Map(); fichas = new Map(); trapacas = new Set(); suas = new Map(); baixar.clear(); porBaixar.clear(); $('baixar-lista').querySelectorAll('a').forEach(a => URL.revokeObjectURL(a.href)); $('baixar-lista').replaceChildren();
  $('feito').hidden = true; avisar('erro'); avisar('aviso-cartao'); ir('entrada'); $('abrir').focus({ preventScroll: true }); mostraConta();
};

// ---- converter imagens
const TRAB = Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 2) - 1)), espera = new Map(); let pool = null, proximo = 0;
function converter(pedido) {
  pool ??= Array.from({ length: TRAB }, () => {
    const w = new Worker(BASE + 'site/codificar.js'); w.pend = new Set();
    w.onmessage = ({ data }) => { w.pend.delete(data.id); espera.get(data.id)?.(data); espera.delete(data.id); };
    w.onerror = () => { for (const id of w.pend) { espera.get(id)?.({ erro: 'falha ao converter' }); espera.delete(id); } w.pend.clear(); }; return w;
  });
  const id = ++proximo, w = pool[id % TRAB]; w.pend.add(id);
  return new Promise(r => { espera.set(id, r); w.postMessage({ id, ...pedido }); });
}
const faltam = () => !cartao ? [] : cartao.jogos.filter(j => j.achada && !j.tirada && (!capas.has(j.chave) || j.refazer));
// estilo das capas: so a frente, ou a caixa do jogo em 3D. Os bytes 60 e 61 da capa dizem o que ela e
const emCaixa = c => c[60] === 1, estilo = () => $('estilo').value === 'caixa';
const lombada = n => (n ?? '').replace(/\s*[([].*$/, '').replace(/^\s*\d+\s*[-.]\s*/, '').trim();      // o nome do jogo, sem regiao nem versao
const outroEstilo = () => [...capas].filter(([k, c]) => emCaixa(c) !== estilo() && (estilo() || !c[61] && cartao.jogos.some(j => j.chave === k && j.achada)));
// fichas: so para um menu que saiba mostra-las
const semFicha = () => !cartao || !estado?.v?.fichas ? [] : cartao.jogos.filter(j => j.ficha && !fichas.has(j.chave));
const semTrapacas = () => !cartao || !estado?.v?.trapacas ? [] : cartao.jogos.filter(j => j.trapacas && !trapacas.has(j.chave));
const junta = l => l.length > 1 ? l.slice(0, -1).join(', ') + T(' e ', ' and ') + l.at(-1) : l.join('');
const tipos = (c, f, t) => junta([c && T('as capas', 'covers'), f && T('as fichas', 'game info'), t && T('as trapaças', 'cheats')].filter(Boolean));
function verCapas() {
  const f = faltam(), g = semFicha(), t = semTrapacas(), falta = junta([f.length && nCapas(f.length), g.length && T(plural(g.length, 'ficha', 'fichas'), `info for ${nJogos(g.length)}`), t.length && T(`trapaças de ${nJogos(t.length)}`, `cheats for ${nJogos(t.length)}`)].filter(Boolean)), total = cartao.jogos.length, sem = cartao.jogos.filter(j => !capas.has(j.chave)).length, fora = sem - f.length;
  const mb = [...new Map([...f.map(j => j.achada), ...g.map(j => j.ficha)].filter(a => a.url).map(a => [a.url, a.kb])).values()].reduce((a, b) => a + b, 0) / 1024, tam = num(Math.max(1, Math.round(mb)));
  const [titulo, texto] = !total ? [T('Não há jogos neste cartão', 'There are no games on this card'), T('Copie seus jogos para o cartão e volte aqui para buscar as capas.', 'Copy your games to the card and come back here to get the covers.')]
    : falta ? [!f.length || sem === total ? T('Buscar ', 'Get ') + tipos(f.length, g.length, t.length) + T(' dos jogos', ' for your games') : plural(sem, T('jogo está sem capa', 'game has no cover'), T('jogos estão sem capa', 'games have no cover')),
      (g.length ? T('A ficha traz foto, ano, gênero, jogadores e produtora. ', 'Game info has a screenshot, year, genre, players and developer. ') : '') + (t.length ? T('As trapaças são só as feitas para a versão exata de cada jogo. ', 'Cheats are only the ones made for the exact version of each game. ') : '')
      + T(`Achei ${falta} em um acervo público`, `Found ${falta} in a public collection`) + (mb ? T(`, cerca de ${tam} MB`, `, about ${tam} MB`) : '') + '. ' + (cartao.pasta ? T('Elas vão direto para o cartão.', 'They go straight to the card.') : T('Você baixa o arquivo pronto no fim.', 'You download the finished file at the end.'))
      + (fora ? ' ' + plural(fora, T('jogo não foi encontrado', 'game was not found'), T('jogos não foram encontrados', 'games were not found')) + T('; dá para escolher a capa à mão, na lista.', '; you can choose the cover yourself, in the list.') : '')]
    : fora > 0 ? [plural(total - sem, T('jogo com capa', 'game with a cover'), T('jogos com capa', 'games with covers')), plural(fora, T('jogo não está no acervo com o nome que tem no cartão', 'game is not'), T('jogos não estão no acervo com o nome que têm no cartão', 'games are not')) + T('. Se quiser, escolha a capa à mão, na lista.', ' in the collection under the name used on the card. If you like, choose the cover yourself, in the list.')]
    : [T('Todos os jogos têm capa', 'All games have covers'), T('Se quiser, troque alguma na lista.', 'If you like, change any of them in the list.')];
  $('capas-titulo').textContent = titulo; $('capas-texto').textContent = texto;
  $('buscar').hidden = !falta; $('buscar').textContent = T(`Buscar ${falta}`, `Get ${falta}`);
  const outras = total ? outroEstilo().length : 0; $('linha-estilo').hidden = !total; $('aplicar').hidden = !outras; $('aplicar').textContent = estilo() ? T(`Passar ${nCapas(outras)} para caixa 3D`, `Change ${nCapas(outras)} to 3D boxes`) : T(`Baixar ${nCapas(outras)} só com a frente`, `Download ${nCapas(outras)} with the front only`);
  $('lista').hidden = !total; passo(); grade();
}
$('estilo').onchange = verCapas;
$('aplicar').onclick = async () => {
  const l = outroEstilo(); if (!estilo()) { const ks = new Set(l.map(([k]) => k)); cartao.jogos.forEach(j => { j.refazer = ks.has(j.chave); }); await buscar(); cartao?.jogos.forEach(j => { j.refazer = false; }); return verCapas(); }
  ocupar(true); avisar('erro'); $('feito').hidden = true; $('andamento').hidden = false; let n = 0, falhas = 0; const fila = [...l], novas = new Map();      // a imagem ja esta no cartao: nada e baixado
  await Promise.all(Array.from({ length: TRAB * 2 }, async () => {
    while (fila.length) { const [k, c] = fila.shift(), t = el('canvas'); desenhar(c, t); const r = await converter({ arquivo: await createImageBitmap(t), caixa: true, nome: lombada(k === CHAVE_TESTE ? TESTE.replace(/\.bin$/, '') : cartao.jogos.find(j => j.chave === k)?.nome), propria: c[61] === 1 }); if (r.capa) novas.set(k, r.capa); else falhas++; $('barra').value = ++n / l.length; $('andamento-texto').textContent = T(`${num(n)} de ${num(l.length)} capas`, `${num(n)} of ${num(l.length)} covers`); }
  }));
  const antes = capas; capas = new Map([...capas, ...novas]); const ok = await gravarTudo(); if (!ok) capas = antes; ocupar(false); $('andamento').hidden = true;
  if (ok) feito(cartao.pasta ? T('Capas gravadas no cartão.', 'Covers saved to the card.') : T('Capas prontas para baixar no fim.', 'Covers ready to download at the end.')); if (ok && falhas) avisar('erro', plural(falhas, T('capa não pôde ser refeita', 'cover could not be redone'), T('capas não puderam ser refeitas', 'covers could not be redone')) + '.', true); verCapas(); scrollTo(0, 0);
};
$('buscar').onclick = () => buscar();
async function buscar() {
  const grupos = new Map(), por = (a, j) => grupos.has(a.url) ? grupos.get(a.url).push(j) : grupos.set(a.url, [j]);
  for (const j of faltam()) por(j.achada, j);
  const comTrapaca = semTrapacas(), comFicha = semFicha(), fotos = new Set(comFicha.map(j => j.ficha.url)); for (const j of comFicha) if (j.ficha.url) por(j.ficha, j);
  const fila = [...grupos]; $('feito').hidden = true; if (new Set([...capas.keys(), ...faltam().map(j => j.chave)]).size > MAX_CAPAS || new Set([...fichas.keys(), ...comFicha.map(j => j.chave)]).size > MAX_CAPAS) return avisar('erro', T(`O menu aceita no máximo ${num(MAX_CAPAS)} capas, e este cartão passaria disso.`, `The menu accepts at most ${num(MAX_CAPAS)} covers, and this card would go over that.`), true);
  ocupar(true); parou = false; $('parar').hidden = false; $('parar').disabled = false; $('andamento').hidden = false; avisar('erro'); $('buscar').hidden = $('lista').hidden = $('linha-estilo').hidden = true;
  $('capas-titulo').textContent = T('Buscando ', 'Getting ') + tipos(fila.length > fotos.size, comFicha.length, comTrapaca.length); $('capas-texto').textContent = T('Deixe esta página aberta e não retire o cartão.', 'Keep this page open and do not remove the card.');
  let feitas = 0, novasCapas = 0, falhas = 0, seguidas = 0, livre = 0; const total = fila.length, ini = Date.now(), dorme = ms => new Promise(r => setTimeout(r, ms));
  const mostrar = () => {
    const n = feitas + falhas, s = (Date.now() - ini) / 1000, r = n > 20 ? Math.ceil(s / n * (total - n) / 60) : 0, pausa = Math.ceil((livre - Date.now()) / 1000);
    $('barra').value = n / total; $('andamento-texto').textContent = pausa > 0 ? T(`O acervo pediu uma pausa. Continuo em ${pausa} s; o que já baixei está guardado.`, `The collection asked for a pause. Continuing in ${pausa} s; what was already downloaded is kept.`) : T(`${num(n)} de ${num(total)} imagens`, `${num(n)} of ${num(total)} images`) + (r ? T(`, faltam uns ${r} min`, `, about ${r} min left`) : '') + (falhas ? '; ' + plural(falhas, T('falhou', 'failed'), T('falharam', 'failed')) : '');
  };
  const relogio = setInterval(mostrar, 1000);
  async function linha() {
    while (fila.length && !parou) {
      if (Date.now() < livre) { await dorme(500); continue; }
      const [url, js] = fila.shift(), foto = fotos.has(url), r = await converter({ url, foto, caixa: !foto && estilo(), nome: lombada(js[0].nome) });
      if (r.limite) { fila.unshift([url, js]); livre = Math.max(livre, Date.now() + Math.min(r.limite, 900) * 1000); continue; }
      if (r.capa) { feitas++; seguidas = 0; if (!foto) novasCapas++; for (const j of js) foto ? fichas.set(j.chave, montarFicha(r.capa, j.ficha.textos)) : capas.set(j.chave, r.capa); }
      else { falhas++; if (++seguidas >= 12) parou = true; }
      mostrar();
    }
  }
  try { await Promise.all(Array.from({ length: TRAB * 2 }, linha)); }
  finally { clearInterval(relogio); $('parar').hidden = true; }
  let soTexto = 0; for (const j of comFicha) if (!j.ficha.url) { fichas.set(j.chave, montarFicha(null, j.ficha.textos)); soTexto++; }
  const novas = comFicha.some(j => fichas.has(j.chave)), ok = (!novasCapas || await gravarTudo()) && (!novas || await gravarFichas()) && (!comTrapaca.length || await porTrapacas());
  ocupar(false); $('andamento').hidden = true;
  const fiz = [feitas ? plural(feitas, T('imagem baixada', 'image downloaded'), T('imagens baixadas', 'images downloaded')) : soTexto && T(plural(soTexto, 'ficha feita', 'fichas feitas'), `info for ${nJogos(soTexto)}`), comTrapaca.length && T(`trapaças de ${nJogos(comTrapaca.length)}`, `cheats for ${nJogos(comTrapaca.length)}`)].filter(Boolean);
  if (ok && fiz.length) feito(`${junta(fiz)}: ${cartao.pasta ? T('tudo gravado no cartão', 'all saved to the card') : T('arquivos prontos para baixar no fim', 'files ready to download at the end')}.`);
  verCapas(); $('capas-titulo').focus({ preventScroll: true }); scrollTo(0, 0);
  if (ok && seguidas >= 12) avisar('erro', T('Não consegui baixar várias imagens seguidas. Confira a internet e busque de novo: o que já veio está guardado.', 'Several images in a row could not be downloaded. Check your internet connection and try again: what was already downloaded is kept.'), true);
  else if (ok && falhas) avisar('erro', plural(falhas, T('imagem não pôde ser baixada', 'image could not be downloaded'), T('imagens não puderam ser baixadas', 'images could not be downloaded')) + T('. Você pode tentar de novo.', '. You can try again.'), true);
}
$('parar').onclick = () => { parou = true; $('parar').disabled = true; };
async function gravarFichas() {
  andar(cartao.pasta ? T('Gravando as fichas. Não retire o cartão...', 'Writing the game info. Do not remove the card...') : T('Preparando o arquivo de fichas...', 'Preparing the game info file...'));
  try { await entregar('FICHAS.DAT', gravarCapas(fichas, 'FICHAS.DAT')); return true; } catch (e) { avisar('erro', explicar(e), true); return false; } finally { andar(); }
}
async function porTrapacas() {        // o arquivo e refeito inteiro, com todos os jogos do cartao
  andar(cartao.pasta ? T('Gravando as trapaças. Não retire o cartão...', 'Writing the cheats. Do not remove the card...') : T('Preparando o arquivo de trapaças...', 'Preparing the cheats file...'));
  try { const m = new Map(cartao.jogos.filter(j => j.trapacas).map(j => [j.chave, j.trapacas])); await entregar('TRAPACAS.DAT', gravarTrapacas(m, dadosTrapacas.textos, suas)); trapacas = new Set([...m.keys(), ...suas.keys()]); return true; } catch (e) { avisar('erro', explicar(e), true); return false; } finally { andar(); }
}
async function gravarTudo() {        // true se gravou
  andar(cartao.pasta ? T('Gravando as capas. Não retire o cartão...', 'Writing the covers. Do not remove the card...') : T('Preparando o arquivo de capas...', 'Preparing the covers file...')); avisar('erro');
  try { await entregar('COVERS.DAT', gravarCapas(capas)); mudancas = 0; return true; }
  catch (e) { mudancas ||= 1; avisar('erro', explicar(e), true); return false; } finally { andar(); }
}
async function gravarTrocas() { ocupar(true); $('feito').hidden = true; const ok = await gravarTudo(); ocupar(false); if (ok) feito(cartao.pasta ? T('Capas gravadas no cartão.', 'Covers saved to the card.') : T('Capas prontas para baixar no fim.', 'Covers ready to download at the end.')); if (tela === 'capas') verCapas(); scrollTo(0, 0); return ok; }

// ---- lista de jogos
let limite = 60;
function grade() {
  const p = $('filtro').value.toLowerCase().split(/\s+/).filter(Boolean), q = $('quais').value;
  const js = cartao.jogos.filter(j => p.every(x => j.nome.toLowerCase().includes(x)) && (q === 'todos' || (q === 'sem' ? !capas.has(j.chave) : capas.has(j.chave) && j.como === 'titulo' && !j.manual)));
  $('quantos').textContent = nJogos(js.length); $('mais').hidden = js.length <= limite;
  $('grade').replaceChildren(...js.slice(0, limite).map(j => {
    const li = document.createElement('li'), b = document.createElement('button'), c = capas.get(j.chave), v = document.createElement(c ? 'canvas' : 'span');
    if (c) desenhar(c, v); else { v.className = 'vazia'; v.textContent = T('sem capa', 'no cover'); }
    b.append(v, j.nome); if (c && j.como === 'titulo' && !j.manual) { const s = document.createElement('small'); s.textContent = T('capa de outra versão', 'cover from another version'); b.append(s); }
    b.onclick = () => trocar(j); li.append(b); return li;
  }));
}
$('filtro').oninput = $('quais').onchange = () => { limite = 60; grade(); };
$('mais').onclick = () => { limite += 120; grade(); };

// trocar uma capa: escolher -> ver a previa -> confirmar. Ate confirmar, nada muda
let atual = null, escolha = null, pedido = 0;      // escolha: { capa } ou { tirar: true }
function previa(texto) {
  const c = escolha ? escolha.capa : capas.get(atual.chave), t = $('trocar-previa'), antiga = capas.get(atual.chave);
  if (c) desenhar(c, t); else t.getContext('2d').clearRect(0, 0, 128, 168);
  $('trocar-estado').textContent = texto ?? (escolha?.capa ? T('Nova capa', 'New cover') : escolha ? T('Vai ficar sem capa', 'Will have no cover') : antiga ? T('Capa atual', 'Current cover') : T('Sem capa', 'No cover')); $('trocar-estado').classList.toggle('novo', !texto && !!escolha);
  $('trocar-ok').disabled = !escolha || !!texto; $('trocar-ok').textContent = escolha?.tirar ? T('Tirar a capa', 'Remove the cover') : T('Usar esta capa', 'Use this cover'); $('trocar-tirar').hidden = !antiga || !!escolha?.tirar;
}
function trocar(j) {
  if (ocupado) return; atual = j; escolha = null; pedido++; $('trocar-nome').textContent = j.nome; avisar('trocar-aviso');
  $('trocar-busca').value = j.nome.replace(/\s*[([][^)\]]*[)\]]\s*/g, ' ').replace(/^\s*\d+\s*[-.]\s*/, '').trim(); $('trocar-enviar').textContent = T('Escolher do computador', 'Choose from computer'); previa(); achados(); const s = suas.get(j.chave)?.length ?? 0; $('trocar-trapacas').hidden = !estado.v?.trapacas || j.sistema !== 'md'; $('trocar-trapacas').textContent = T('Trapaças deste jogo', 'Cheats for this game') + (s ? ` (${T(plural(s, 'sua', 'suas'), `${s} yours`)})` : ''); $('trocar').showModal();
}
function achados() {
  const r = acervo.buscar($('trocar-busca').value, atual.sistema);
  $('trocar-lista').replaceChildren(...r.map(i => { const li = el('li'), b = el('button', i.nome); b.onclick = () => escolher({ url: i.url }, b); li.append(b); return li; }));
  if (!r.length) $('trocar-lista').append(el('li', $('trocar-busca').value.trim() ? T('Nada no acervo com esse nome. Tente uma palavra só, em inglês, ou escolha uma imagem do computador.', 'Nothing in the collection with that name. Try a single word, or choose an image from your computer.') : T('Digite parte do nome do jogo.', 'Type part of the game’s name.'), 'nota'));
}
$('trocar-busca').oninput = achados;
async function escolher(p, botao) {
  const n = ++pedido, marcar = b => { $('trocar-lista').querySelectorAll('[aria-current]').forEach(x => x.removeAttribute('aria-current')); b?.setAttribute('aria-current', 'true'); };
  avisar('trocar-aviso'); marcar(botao); previa(T('Preparando...', 'Preparing...')); const r = await converter({ ...p, caixa: estilo(), nome: lombada(atual.nome), propria: !!p.arquivo });
  if (n !== pedido) return;                        // ja escolheu outra ou fechou a janela
  if (r.capa) { escolha = { capa: r.capa }; $('trocar-enviar').textContent = p.arquivo ? T('Escolher outra imagem', 'Choose another image') : T('Escolher do computador', 'Choose from computer'); previa(); $('trocar-ok').focus(); }
  else { marcar(); previa(); avisar('trocar-aviso', r.limite ? T(`O acervo pediu uma pausa. Tente de novo em ${r.limite} s.`, `The collection asked for a pause. Try again in ${r.limite} s.`) : T('Não consegui usar essa imagem. Tente outra, em PNG, JPG ou WebP.', 'This image could not be used. Try another one, in PNG, JPG or WebP.'), true); }
}
$('trocar-enviar').onclick = () => $('trocar-arquivo').click();
$('trocar-arquivo').onchange = e => { const f = e.target.files[0]; e.target.value = ''; if (f) escolher({ arquivo: f }); };
$('trocar-tirar').onclick = () => { pedido++; avisar('trocar-aviso'); escolha = { tirar: true }; previa(); $('trocar-ok').focus(); };
$('trocar-cancelar').onclick = () => $('trocar').close();
$('trocar').onclose = () => { pedido++; escolha = null; };
$('trocar-ok').onclick = () => {
  if (escolha.capa) { capas.set(atual.chave, escolha.capa); atual.manual = true; atual.tirada = false; mudancas++; }
  else { capas.delete(atual.chave); atual.tirada = true; if (capas.size) mudancas++; }
  $('feito').hidden = true; $('trocar').close(); verCapas();
};

// ---- trapacas da pessoa: nome e codigo, gravados junto com as do acervo. So muda o cartao ao gravar
let editando = [], jogoT = null;
$('trocar-trapacas').onclick = () => {
  jogoT = atual; editando = (suas.get(jogoT.chave) ?? []).map(x => [...x]); $('trocar').close(); $('suas-jogo').textContent = jogoT.nome; $('sua-nome').value = $('sua-codigo').value = ''; avisar('suas-aviso');
  const n = jogoT.trapacas ? (jogoT.trapacas.length - 2) / 2 : 0; $('suas-acervo').textContent = n ? plural(n, T('trapaça do acervo aparece junto com as suas no console.', 'cheat from the collection appears on the console together with yours.'), T('trapaças do acervo aparecem junto com as suas no console.', 'cheats from the collection appear on the console together with yours.')) : T('O acervo não tem trapaças para esta versão do jogo.', 'The collection has no cheats for this version of the game.'); verSuas(); $('suas').showModal();
};
function verSuas() {
  $('suas-lista').replaceChildren(...editando.map(([n, h], i) => { const li = el('li'), s = el('span'), b = el('button', T('Tirar', 'Remove'), 'botao leve'); b.type = 'button'; b.setAttribute('aria-label', T(`Tirar ${n}`, `Remove ${n}`)); s.append(el('b', n), el('br'), el('code', mostrarCodigos(h))); b.onclick = () => { editando.splice(i, 1); verSuas(); $('sua-nome').focus(); }; li.append(s, b); return li; }));
  if (!editando.length) $('suas-lista').append(el('li', T('Você ainda não pôs nenhuma.', 'You have not added any yet.'), 'nota'));
}
function porSua() {      // true se entrou, ou se nao havia nada escrito
  const nome = $('sua-nome').value.trim(), cod = $('sua-codigo').value.trim(), mestre = codigosMestre(jogoT.trapacas); avisar('suas-aviso'); if (!nome && !cod) return true;
  try {
    if (!nome) throw new Error(T('Dê um nome à trapaça.', 'Give the cheat a name.')); const h = lerCodigos(cod); if (h.length / 10 + mestre > MAX_CODIGOS) throw new Error(T(`Cabem até ${MAX_CODIGOS - mestre} códigos em cada trapaça deste jogo.`, `Each cheat for this game can have up to ${MAX_CODIGOS - mestre} codes.`));
    if (editando.length >= 64) throw new Error(T('Cabem até 64 trapaças suas em cada jogo.', 'You can add up to 64 of your own cheats to each game.'));
    editando.push([nome.slice(0, 77), h]); $('sua-nome').value = $('sua-codigo').value = ''; verSuas(); $('sua-nome').focus(); return true;
  } catch (e) { avisar('suas-aviso', e.message, true); return false; }
}
$('suas-por').onsubmit = e => { e.preventDefault(); porSua(); };
$('suas-cancelar').onclick = $('suas-fechar').onclick = () => $('suas').close();
$('suas-gravar').onclick = async () => {
  if (!porSua()) return; const antes = suas, novas = new Map(suas); editando.length ? novas.set(jogoT.chave, editando) : novas.delete(jogoT.chave); $('suas').close(); ocupar(true); $('feito').hidden = true; avisar('erro'); suas = novas;
  const ok = cartao.jogos.some(j => j.trapacas) || novas.size ? await porTrapacas() : true; if (!ok) suas = antes; ocupar(false); if (ok) feito(cartao.pasta ? T('Trapaças gravadas no cartão.', 'Cheats saved to the card.') : T('Trapaças prontas para baixar no fim.', 'Cheats ready to download at the end.')); verCapas(); scrollTo(0, 0);
};
modo(); mostraConta();
