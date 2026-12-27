import { sha, jogo, Acervo, acervoFichas, montarFicha, acervoTrapacas, gravarTrapacas, lerTrapacas, lerCapas, gravarCapas, desenhar, identificar, montar, favoritosVazios, lerPreferencias, mudarPreferencias, MAX_CAPAS } from './nucleo.js';
const $ = id => document.getElementById(id), num = n => n.toLocaleString('pt-BR'), GRAVA = 'showDirectoryPicker' in window, BAK = 'MEGAOS-original.bak';
const plural = (n, um, varios) => `${num(n)} ${n === 1 ? um : varios}`;
const dados = n => fetch(`site/${n}.json`).catch(() => ({})).then(r => { if (!r.ok) throw new Error('Não consegui carregar os dados do site. Recarregue a página.'); return r.json(); });
let infoP, acervoP, info, acervo, dadosFichas, dadosTrapacas;
let cartao = null;        // { arquivos: Map nome minusculo -> {nome, ler()}, pasta?, jogos }
let original = null, estado = null, prefs = null, capas = new Map(), fichas = new Map(), trapacas = new Set(), mudancas = 0, ocupado = false, parou = false, tela = 'entrada';
const porBaixar = new Set();      // os que a pessoa ainda nao baixou
const baixar = new Map();  // arquivos prontos quando o navegador nao grava no cartao
const nova = () => info.versoes[0], nosso = () => estado?.tipo === 'nosso', emDia = () => estado?.v === nova(), data = d => d.split('-').reverse().join('/');

function avisar(id, texto, erro = false) { const e = $(id); e.hidden = !texto; e.textContent = texto || ''; e.classList.toggle('erro', erro); }
const explicar = e => e.name === 'NotAllowedError' || e.name === 'SecurityError' ? 'O navegador não teve permissão para usar o cartão. Escolha o microSD de novo e permita.'
  : e.name === 'NotFoundError' || e.name === 'NotReadableError' ? 'O cartão não foi encontrado. Ele foi retirado? Abra o cartão de novo.'
  : e.name === 'NoModificationAllowedError' || e.name === 'InvalidStateError' ? 'O cartão não aceita gravação agora. Veja a trava do adaptador e feche outros programas que usem o cartão.'
  : e.name === 'QuotaExceededError' ? 'Falta espaço no cartão.' : e.message || String(e);
function ocupar(v) {
  ocupado = v; document.querySelectorAll('.botao:not(a), #abas button, #temas button, #sons, #outras button').forEach(b => { if (b.id !== 'parar' && !b.closest('dialog, .guia')) b.disabled = v; });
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
  for (const a of document.querySelectorAll('a[href^="ajuda/"]')) a.target = inicio ? '' : '_blank';      // com um cartao aberto, a ajuda nao pode fechar a pagina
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
  $('avancar').textContent = tela === 'temas' ? (mudancas ? 'Gravar e terminar' : 'Terminei') : mudancas ? 'Gravar e avançar' : tela === 'menu' && !emDia() ? 'Avançar sem atualizar' : 'Avançar';
  $('passo-texto').textContent = mudancas ? plural(mudancas, 'capa trocada, ainda não gravada', 'capas trocadas, ainda não gravadas') : '';
}
$('voltar').onclick = () => navegar(PASSOS[PASSOS.indexOf(tela) - 1]);
$('avancar').onclick = async () => {
  const proxima = PASSOS[PASSOS.indexOf(tela) + 1], tinha = mudancas; if (tinha && !await gravarTrocas()) return;
  navegar(proxima); if (tinha && proxima !== 'pronto') feito(cartao.pasta ? 'Capas gravadas no cartão.' : 'Capas prontas para baixar no fim.');
};
function feito(t) { $('feito').textContent = t; $('feito').hidden = false; }
function andar(t) { $('andamento').hidden = !t; $('barra').removeAttribute('value'); $('andamento-texto').textContent = t || ''; }
function novidades(v) { const d = el('div', '', 'versao'), u = el('ul'); d.append(el('h3', `Versão ${v.versao}`), el('p', data(v.data), 'nota'), u); u.append(...v.novidades.map(t => el('li', t))); return d; }
const carregarInfo = () => infoP ??= dados('versoes').catch(e => { infoP = null; throw e; });
carregarInfo().then(i => $('versoes-lista').replaceChildren(...i.versoes.map(novidades))).catch(() => { $('versoes').hidden = true; });

// ---- ler o cartao
const deFile = f => ({ nome: f.name, ler: async () => new Uint8Array(await f.arrayBuffer()) });
async function lerPorPasta(raiz) {
  const c = { arquivos: new Map(), jogos: [], pasta: null };
  async function anda(dir, nivel) {
    for await (const h of dir.values()) {
      if (h.name.startsWith('.')) continue;
      if (h.kind === 'file') { const j = jogo(h.name); if (j) c.jogos.push(j); }
      else if (nivel === 0 && h.name.toUpperCase() === 'MEGA') {
        c.pasta = h; for await (const f of h.values()) if (f.kind === 'file') c.arquivos.set(f.name.toLowerCase(), { nome: f.name, ler: async () => deFile(await f.getFile()).ler() });
      } else if (h.name !== 'System Volume Information') await anda(h, nivel + 1);
      if (c.jogos.length % 50 === 0) $('modo').textContent = `Lendo o cartão: ${plural(c.jogos.length, 'jogo', 'jogos')}...`;
    }
  }
  await anda(raiz, 0); return c;
}
function lerPorLista(fs) {
  const c = { arquivos: new Map(), jogos: [], pasta: null };
  for (const f of fs) {
    const p = f.webkitRelativePath.split('/').slice(1);
    if (p.some(x => x.startsWith('.'))) continue;
    if (p[0].toUpperCase() === 'MEGA' && p.length > 1) { if (p.length === 2) c.arquivos.set(f.name.toLowerCase(), deFile(f)); continue; }
    const j = jogo(f.name); if (j) c.jogos.push(j);
  }
  return c;
}
async function abrir(ler) {
  if (mudancas && !confirm('Há capas trocadas que ainda não foram gravadas. Abrir outro cartão e perder essas trocas?')) return;
  ocupar(true); avisar('aviso-cartao'); avisar('erro'); $('feito').hidden = true; $('copia').checked = false; if (tela !== 'entrada') { cartao = null; tela = 'entrada'; $('entrada').hidden = false; $('cartao').hidden = true; }
  cartao = original = estado = prefs = null; mudancas = 0; aContar = false; baixar.clear(); let destino = 'entrada', problema = '';
  try {
    [info, [acervo, dadosFichas, dadosTrapacas]] = await Promise.all([carregarInfo(), acervoP ??= Promise.all([dados('capas').then(d => new Acervo(d)), dados('fichas').then(acervoFichas), dados('trapacas').then(acervoTrapacas)])]);
    const c = await ler();
    if (!c.arquivos.has('megaos.bin')) throw new Error('Não achei MEGA/MEGAOS.bin. Abra o microSD inteiro do Mega X7, e não uma pasta dentro dele.');
    const vistos = new Map(); for (const j of c.jogos) if (!vistos.has(j.chave)) vistos.set(j.chave, j);
    c.total = c.jogos.length; c.jogos = [...vistos.values()].sort((a, b) => a.nome.localeCompare(b.nome));
    for (const j of c.jogos) { const a = acervo.achar(j); j.achada = a?.capa; j.como = a?.como; j.ficha = dadosFichas.achar(j)?.capa; j.trapacas = dadosTrapacas.achar(j); }
    capas = new Map(); fichas = new Map(); trapacas = c.arquivos.has('trapacas.dat') ? lerTrapacas(await c.arquivos.get('trapacas.dat').ler()) : new Set();
    if (c.arquivos.has('covers.dat')) try { capas = lerCapas(await c.arquivos.get('covers.dat').ler()); } catch (e) { problema = e.message + ' Ele será substituído quando você gravar capas.'; }
    if (c.arquivos.has('fichas.dat')) try { fichas = lerCapas(await c.arquivos.get('fichas.dat').ler(), 'FICHAS.DAT'); } catch (e) { problema = `${problema} ${e.message} Ele será refeito quando você buscar as fichas.`.trim(); }
    cartao = c; $('qual').textContent = `${c.nome ? `Cartão ${c.nome}, ` : ''}${plural(c.total, 'jogo', 'jogos')}`; await conferirMenu(); await lerPrefs(); $('filtro').value = ''; $('quais').value = 'todos'; limite = 60; destino = 'menu';
  } catch (e) { acervoP = cartao = estado = null; avisar('aviso-cartao', explicar(e), true); }
  modo(); ocupar(false); ir(destino); avisar('erro', problema, true);
}
function modo() {
  $('modo').textContent = GRAVA ? 'Abra o cartão inteiro, não uma pasta dentro dele. O navegador vai pedir permissão para alterar os arquivos; nenhum arquivo sai do seu computador.'
    : 'Este navegador só lê o cartão: no fim, você baixa os arquivos e os copia. Para gravar direto, use o Chrome ou o Edge no computador. Se aparecer um aviso de envio de arquivos, pode aceitar: nenhum arquivo sai do seu computador.';
}
$('abrir').onclick = $('outro').onclick = $('trocar-cartao').onclick = async () => {
  if (!GRAVA) return $('pasta').click();
  let h; try { h = await showDirectoryPicker({ id: 'megax7', mode: 'readwrite' }); } catch (e) { if (e.name !== 'AbortError') avisar('aviso-cartao', explicar(e), true); return; }
  abrir(async () => Object.assign(await lerPorPasta(h), { nome: h.name.replace(/[\\/]+$/, '') }));
};
$('pasta').onchange = e => { const fs = [...e.target.files]; e.target.value = ''; if (fs.length) abrir(async () => Object.assign(lerPorLista(fs), { nome: fs[0].webkitRelativePath.split('/')[0] })); };

// ---- gravar
async function gravar(nome, bytes) {
  const h = await cartao.pasta.getFileHandle(cartao.arquivos.get(nome.toLowerCase())?.nome ?? nome, { create: true });
  const w = await h.createWritable(); try { await w.write(bytes); await w.close(); } catch (e) { await w.abort().catch(() => {}); throw e; }
  const lido = new Uint8Array(await (await h.getFile()).arrayBuffer());
  if (await sha(lido) !== await sha(bytes)) throw new Error(`O arquivo ${nome} não ficou igual depois de gravado. Não ligue o console com este cartão: tente de novo ou use a sua cópia.`);
  cartao.arquivos.set(nome.toLowerCase(), { nome: h.name, ler: async () => new Uint8Array(await (await h.getFile()).arrayBuffer()) });
}
async function entregar(nome, bytes) { if (cartao.pasta) await gravar(nome, bytes); else baixar.set(nome, bytes); }

// ---- menu
async function conferirMenu() {
  const b = await cartao.arquivos.get('megaos.bin').ler(); estado = await identificar(b, info); original = estado.tipo === 'original' ? b : null;
  if (!original && cartao.arquivos.has(BAK.toLowerCase())) { const k = await cartao.arquivos.get(BAK.toLowerCase()).ler(); if ((await identificar(k, info)).tipo === 'original') original = k; }
}
function verMenu() {
  const t = estado.tipo, n = nova(), dia = emDia(), falta = !original && t === 'nosso';
  const [titulo, texto] = t === 'original' ? [`Instalar o menu ${n.versao}`, `Achei ${plural(cartao.total, 'jogo', 'jogos')} e o menu original, que é compatível. Seus jogos e saves não são alterados.`]
    : t === 'outro' ? ['Este menu não é compatível', `O menu do seu cartão não é da versão que este projeto conhece, e instalar nele poderia impedir o cartucho de abrir. Nada foi alterado. Código do arquivo: ${estado.sha}`]
    : dia ? [`Menu ${n.versao}`, 'Seu cartão tem a versão mais nova. Avance para cuidar das capas e do tema.']
    : [`Atualizar para o menu ${n.versao}`, (estado.v ? `Você tem a versão ${estado.v.versao}. ` : 'Você tem outra versão deste menu. ') + 'Capas, favoritos, tema e saves continuam como estão.' + (falta ? ' Para atualizar, preciso do MEGAOS.bin original: ele está na pasta MEGA da cópia que você fez do cartão.' : '')];
  $('menu-titulo').textContent = titulo; $('menu-texto').textContent = texto;
  $('novidades').replaceChildren(...(t === 'outro' ? [] : [novidades(n)]));
  $('escolher-original').hidden = !falta || dia; $('instalar').hidden = !original || dia || t === 'outro'; $('instalar').textContent = t === 'original' ? 'Instalar o menu' : `Atualizar para a ${n.versao}`;
  $('linha-copia').hidden = t !== 'original'; $('mais-menu').hidden = t !== 'nosso';
  const linha = (texto, rotulo, f) => { const li = el('li'), b = el('button', rotulo, 'botao leve'); b.onclick = f; li.append(el('span', texto), b); return li; };
  $('outras').replaceChildren(...(falta ? [linha('Para trocar de versão, preciso do MEGAOS.bin original, da cópia que você fez do cartão.', 'Escolher o arquivo', () => $('original').click())]
    : [...info.versoes.filter(v => v !== n && v !== estado.v).map(v => linha(`Versão ${v.versao}, de ${data(v.data)}`, 'Instalar esta', () => trocarMenu(v))), linha('Menu original do fabricante', 'Voltar ao original', () => trocarMenu(null))]));
  botaoInstalar();
}
function botaoInstalar() { $('instalar').disabled = ocupado || (!$('linha-copia').hidden && !$('copia').checked); }
$('copia').onchange = botaoInstalar;
$('escolher-original').onclick = () => $('original').click();
$('original').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return; avisar('erro');
  const b = await deFile(f).ler(), r = await identificar(b, info);
  if (r.tipo !== 'original') return avisar('erro', r.tipo === 'outro' ? 'Este arquivo não é o MEGAOS.bin original da versão compatível.' : 'Este é um menu já melhorado. Procure o original na cópia que você fez do cartão.', true);
  original = b; verMenu(); feito('É o arquivo original certo.');
};
async function trocarMenu(v) {       // null = voltar ao original
  if (ocupado) return; const antes = estado.tipo; ocupar(true); avisar('erro'); $('feito').hidden = true; andar(cartao.pasta ? 'Gravando o menu. Não retire o cartão...' : 'Preparando o menu...');
  let ok = false;
  try {
    const novo = v ? await montar(original, info, await dados('versoes/' + v.versao)) : original, bak = cartao.arquivos.get(BAK.toLowerCase());
    if (cartao.pasta && (!bak || await sha(await bak.ler()) !== info.shaOriginal)) await gravar(BAK, original);
    if (v && !cartao.arquivos.has('favorito.dat')) await entregar('FAVORITO.DAT', favoritosVazios());      // so quando nao existe: nunca apaga os favoritos
    await entregar('MEGAOS.bin', novo); estado = await identificar(novo, info); await lerPrefs(); ok = true;
  } catch (e) { avisar('erro', explicar(e), true); } finally { andar(); ocupar(false); }
  if (!ok) return; aContar = !!v; if (cartao.pasta) contaInstalacao(); if (!v) return ir('pronto');
  feito(`Menu ${v.versao} ${cartao.pasta ? (antes === 'original' ? 'instalado' : 'gravado') : 'preparado: você baixa tudo junto no fim'}.`); ir('menu');
}
$('instalar').onclick = () => trocarMenu(nova());

// ---- temas e sons, guardados junto com os favoritos
const FOTO = { 'MEGA X7 PLUS': 'megax7', Hedgehog: 'hedgehog', Kombat: 'kombat' }, temas = () => (estado.v ?? nova()).temas;
async function favoritos() { return baixar.get('FAVORITO.DAT') ?? await cartao.arquivos.get('favorito.dat')?.ler() ?? favoritosVazios(); }
async function lerPrefs() { try { prefs = lerPreferencias(await favoritos()); } catch { prefs = null; } }
function verTemas() {
  $('sons').checked = !!prefs?.sons; $('sons').disabled = !prefs; if (!prefs) avisar('erro', 'A lista de favoritos do cartão está danificada, e o tema fica guardado nela. Não mexi no arquivo.', true);
  $('temas').replaceChildren(...temas().map((n, i) => {
    const b = el('button'), im = el('img'); im.src = `img/${FOTO[n] ?? 'megax7'}.png`; im.alt = ''; im.width = 640; im.height = 448; b.append(im, el('span', n)); b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', String(prefs?.tema === i)); b.disabled = !prefs;
    b.onclick = () => mudarPrefs({ ...prefs, tema: i }, `Tema ${n}`); return b;
  }));
}
async function mudarPrefs(p, nome) {
  if (ocupado) return; ocupar(true); avisar('erro'); $('feito').hidden = true; let e1 = '';
  try { await entregar('FAVORITO.DAT', mudarPreferencias(await favoritos(), p)); prefs = lerPreferencias(await favoritos()); feito(`${nome}: ${cartao.pasta ? 'gravado no cartão' : 'pronto para baixar no fim'}.`); }
  catch (e) { e1 = explicar(e); } ocupar(false); verTemas(); if (e1) avisar('erro', e1, true);
}
$('sons').onchange = e => mudarPrefs({ ...prefs, sons: e.target.checked }, e.target.checked ? 'Sons ligados' : 'Sons desligados');

// ---- pronto
function verPronto() {
  const o = estado.tipo === 'original';
  $('pronto-titulo').textContent = baixar.size ? 'Falta copiar para o cartão' : o ? 'O menu original está de volta' : 'Pronto para jogar';
  $('pronto-texto').textContent = baixar.size ? 'Baixe os arquivos e copie todos para a pasta MEGA do cartão, substituindo os que já existirem. Depois:' : o ? 'Seus jogos, saves e favoritos continuam no cartão.' : 'Está tudo gravado no cartão.';
  porBaixar.clear(); for (const n of baixar.keys()) porBaixar.add(n); destacarConcluir();
  $('botoes-novos').hidden = o; $('baixar-lista').querySelectorAll('a').forEach(a => URL.revokeObjectURL(a.href));
  $('baixar-lista').replaceChildren(...[...baixar].map(([nome, b]) => { const e = el('li'), a = el('a', `Baixar ${nome}`, 'botao'); a.href = URL.createObjectURL(new Blob([b])); a.download = nome; a.onclick = () => { porBaixar.delete(nome); destacarConcluir(); if (nome === 'MEGAOS.bin') contaInstalacao(); }; e.append(a); return e; }));
}

// com arquivos por baixar, o vermelho fica so neles
function destacarConcluir() { $('concluir').className = porBaixar.size ? 'botao leve' : 'botao grande'; }
$('concluir').onclick = () => {
  if (porBaixar.size && !confirm('Ainda há arquivos que você não baixou. Voltar ao início e perder esses arquivos?')) return;
  if (mudancas && !confirm('Há capas trocadas que ainda não foram gravadas. Voltar ao início e perder essas trocas?')) return;
  cartao = original = estado = prefs = null; mudancas = 0; aContar = false; capas = new Map(); fichas = new Map(); trapacas = new Set(); baixar.clear(); porBaixar.clear(); $('baixar-lista').querySelectorAll('a').forEach(a => URL.revokeObjectURL(a.href)); $('baixar-lista').replaceChildren();
  $('feito').hidden = true; avisar('erro'); avisar('aviso-cartao'); ir('entrada'); $('abrir').focus({ preventScroll: true }); mostraConta();
};

// ---- converter imagens
const TRAB = Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 2) - 1)), espera = new Map(); let pool = null, proximo = 0;
function converter(pedido) {
  pool ??= Array.from({ length: TRAB }, () => {
    const w = new Worker('site/codificar.js'); w.pend = new Set();
    w.onmessage = ({ data }) => { w.pend.delete(data.id); espera.get(data.id)?.(data); espera.delete(data.id); };
    w.onerror = () => { for (const id of w.pend) { espera.get(id)?.({ erro: 'falha ao converter' }); espera.delete(id); } w.pend.clear(); }; return w;
  });
  const id = ++proximo, w = pool[id % TRAB]; w.pend.add(id);
  return new Promise(r => { espera.set(id, r); w.postMessage({ id, ...pedido }); });
}
const faltam = () => !cartao ? [] : cartao.jogos.filter(j => j.achada && !j.tirada && !capas.has(j.chave));
// fichas: so para um menu que saiba mostra-las
const semFicha = () => !cartao || !estado?.v?.fichas ? [] : cartao.jogos.filter(j => j.ficha && !fichas.has(j.chave));
const semTrapacas = () => !cartao || !estado?.v?.trapacas ? [] : cartao.jogos.filter(j => j.trapacas && !trapacas.has(j.chave));
const junta = l => l.length > 1 ? `${l.slice(0, -1).join(', ')} e ${l.at(-1)}` : l.join('');
function verCapas() {
  const f = faltam(), g = semFicha(), t = semTrapacas(), falta = junta([f.length && plural(f.length, 'capa', 'capas'), g.length && plural(g.length, 'ficha', 'fichas'), t.length && `trapaças de ${plural(t.length, 'jogo', 'jogos')}`].filter(Boolean)), total = cartao.jogos.length, sem = cartao.jogos.filter(j => !capas.has(j.chave)).length, fora = sem - f.length;
  const mb = [...new Map([...f.map(j => j.achada), ...g.map(j => j.ficha)].filter(a => a.url).map(a => [a.url, a.kb])).values()].reduce((a, b) => a + b, 0) / 1024;
  const [titulo, texto] = !total ? ['Não há jogos neste cartão', 'Copie seus jogos para o cartão e volte aqui para buscar as capas.']
    : falta ? [!f.length || sem === total ? `Buscar ${junta([f.length && 'as capas', g.length && 'as fichas', t.length && 'as trapaças'].filter(Boolean))} dos jogos` : `${plural(sem, 'jogo está', 'jogos estão')} sem capa`,
      `${g.length ? 'A ficha traz foto, ano, gênero, jogadores e produtora. ' : ''}${t.length ? 'As trapaças são só as feitas para a versão exata de cada jogo. ' : ''}Achei ${falta} em um acervo público${mb ? `, cerca de ${num(Math.max(1, Math.round(mb)))} MB` : ''}. ${cartao.pasta ? 'Elas vão direto para o cartão.' : 'Você baixa o arquivo pronto no fim.'}${fora ? ` ${plural(fora, 'jogo não foi encontrado', 'jogos não foram encontrados')}; dá para escolher a capa à mão, na lista.` : ''}`]
    : fora ? [`${plural(total - sem, 'jogo com capa', 'jogos com capa')}`, `${plural(fora, 'jogo não está', 'jogos não estão')} no acervo com o nome que têm no cartão. Se quiser, escolha a capa à mão, na lista.`]
    : ['Todos os jogos têm capa', 'Se quiser, troque alguma na lista.'];
  $('capas-titulo').textContent = titulo; $('capas-texto').textContent = texto;
  $('buscar').hidden = !falta; $('buscar').textContent = `Buscar ${falta}`;
  $('lista').hidden = !total; passo(); grade();
}
$('buscar').onclick = async () => {
  const grupos = new Map(), por = (a, j) => grupos.has(a.url) ? grupos.get(a.url).push(j) : grupos.set(a.url, [j]);
  for (const j of faltam()) por(j.achada, j);
  const comTrapaca = semTrapacas(), comFicha = semFicha(), fotos = new Set(comFicha.map(j => j.ficha.url)); for (const j of comFicha) if (j.ficha.url) por(j.ficha, j);
  const fila = [...grupos]; $('feito').hidden = true; if (new Set([...capas.keys(), ...faltam().map(j => j.chave)]).size > MAX_CAPAS || new Set([...fichas.keys(), ...comFicha.map(j => j.chave)]).size > MAX_CAPAS) return avisar('erro', `O menu aceita no máximo ${num(MAX_CAPAS)} capas, e este cartão passaria disso.`, true);
  ocupar(true); parou = false; $('parar').hidden = false; $('parar').disabled = false; $('andamento').hidden = false; avisar('erro'); $('buscar').hidden = $('lista').hidden = true;
  $('capas-titulo').textContent = `Buscando ${junta([fila.length > fotos.size && 'as capas', comFicha.length && 'as fichas', comTrapaca.length && 'as trapaças'].filter(Boolean))}`; $('capas-texto').textContent = 'Deixe esta página aberta e não retire o cartão.';
  let feitas = 0, novasCapas = 0, falhas = 0, seguidas = 0, livre = 0; const total = fila.length, ini = Date.now(), dorme = ms => new Promise(r => setTimeout(r, ms));
  const mostrar = () => {
    const n = feitas + falhas, s = (Date.now() - ini) / 1000, r = n > 20 ? Math.ceil(s / n * (total - n) / 60) : 0, pausa = Math.ceil((livre - Date.now()) / 1000);
    $('barra').value = n / total; $('andamento-texto').textContent = pausa > 0 ? `O acervo pediu uma pausa. Continuo em ${pausa} s; o que já baixei está guardado.` : `${num(n)} de ${num(total)} imagens${r ? `, faltam uns ${r} min` : ''}${falhas ? `; ${plural(falhas, 'falhou', 'falharam')}` : ''}`;
  };
  const relogio = setInterval(mostrar, 1000);
  async function linha() {
    while (fila.length && !parou) {
      if (Date.now() < livre) { await dorme(500); continue; }
      const [url, js] = fila.shift(), foto = fotos.has(url), r = await converter({ url, foto });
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
  const fiz = [feitas ? plural(feitas, 'imagem baixada', 'imagens baixadas') : soTexto && plural(soTexto, 'ficha feita', 'fichas feitas'), comTrapaca.length && `trapaças de ${plural(comTrapaca.length, 'jogo', 'jogos')}`].filter(Boolean);
  if (ok && fiz.length) feito(`${junta(fiz)}: ${cartao.pasta ? 'tudo gravado no cartão' : 'arquivos prontos para baixar no fim'}.`);
  verCapas(); $('capas-titulo').focus({ preventScroll: true }); scrollTo(0, 0);
  if (ok && seguidas >= 12) avisar('erro', 'Não consegui baixar várias imagens seguidas. Confira a internet e busque de novo: o que já veio está guardado.', true);
  else if (ok && falhas) avisar('erro', `${plural(falhas, 'imagem não pôde ser baixada', 'imagens não puderam ser baixadas')}. Você pode tentar de novo.`, true);
};
$('parar').onclick = () => { parou = true; $('parar').disabled = true; };
async function gravarFichas() {
  andar(cartao.pasta ? 'Gravando as fichas. Não retire o cartão...' : 'Preparando o arquivo de fichas...');
  try { await entregar('FICHAS.DAT', gravarCapas(fichas, 'FICHAS.DAT')); return true; } catch (e) { avisar('erro', explicar(e), true); return false; } finally { andar(); }
}
async function porTrapacas() {        // o arquivo e refeito inteiro, com todos os jogos do cartao
  andar(cartao.pasta ? 'Gravando as trapaças. Não retire o cartão...' : 'Preparando o arquivo de trapaças...');
  try { const m = new Map(cartao.jogos.filter(j => j.trapacas).map(j => [j.chave, j.trapacas])); await entregar('TRAPACAS.DAT', gravarTrapacas(m, dadosTrapacas.textos)); trapacas = new Set(m.keys()); return true; } catch (e) { avisar('erro', explicar(e), true); return false; } finally { andar(); }
}
async function gravarTudo() {        // true se gravou
  andar(cartao.pasta ? 'Gravando as capas. Não retire o cartão...' : 'Preparando o arquivo de capas...'); avisar('erro');
  try { await entregar('COVERS.DAT', gravarCapas(capas)); mudancas = 0; return true; }
  catch (e) { mudancas ||= 1; avisar('erro', explicar(e), true); return false; } finally { andar(); }
}
async function gravarTrocas() { ocupar(true); $('feito').hidden = true; const ok = await gravarTudo(); ocupar(false); if (ok) feito(cartao.pasta ? 'Capas gravadas no cartão.' : 'Capas prontas para baixar no fim.'); if (tela === 'capas') verCapas(); scrollTo(0, 0); return ok; }

// ---- lista de jogos
let limite = 60;
function grade() {
  const p = $('filtro').value.toLowerCase().split(/\s+/).filter(Boolean), q = $('quais').value;
  const js = cartao.jogos.filter(j => p.every(x => j.nome.toLowerCase().includes(x)) && (q === 'todos' || (q === 'sem' ? !capas.has(j.chave) : capas.has(j.chave) && j.como === 'titulo' && !j.manual)));
  $('quantos').textContent = plural(js.length, 'jogo', 'jogos'); $('mais').hidden = js.length <= limite;
  $('grade').replaceChildren(...js.slice(0, limite).map(j => {
    const li = document.createElement('li'), b = document.createElement('button'), c = capas.get(j.chave), v = document.createElement(c ? 'canvas' : 'span');
    if (c) desenhar(c, v); else { v.className = 'vazia'; v.textContent = 'sem capa'; }
    b.append(v, j.nome); if (c && j.como === 'titulo' && !j.manual) { const s = document.createElement('small'); s.textContent = 'capa de outra versão'; b.append(s); }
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
  $('trocar-estado').textContent = texto ?? (escolha?.capa ? 'Nova capa' : escolha ? 'Vai ficar sem capa' : antiga ? 'Capa atual' : 'Sem capa'); $('trocar-estado').classList.toggle('novo', !texto && !!escolha);
  $('trocar-ok').disabled = !escolha || !!texto; $('trocar-ok').textContent = escolha?.tirar ? 'Tirar a capa' : 'Usar esta capa'; $('trocar-tirar').hidden = !antiga || !!escolha?.tirar;
}
function trocar(j) {
  if (ocupado) return; atual = j; escolha = null; pedido++; $('trocar-nome').textContent = j.nome; avisar('trocar-aviso');
  $('trocar-busca').value = j.nome.replace(/\s*[([][^)\]]*[)\]]\s*/g, ' ').replace(/^\s*\d+\s*[-.]\s*/, '').trim(); $('trocar-enviar').textContent = 'Escolher do computador'; previa(); achados(); $('trocar').showModal();
}
function achados() {
  const r = acervo.buscar($('trocar-busca').value, atual.sistema);
  $('trocar-lista').replaceChildren(...r.map(i => { const li = el('li'), b = el('button', i.nome); b.onclick = () => escolher({ url: i.url }, b); li.append(b); return li; }));
  if (!r.length) $('trocar-lista').append(el('li', $('trocar-busca').value.trim() ? 'Nada no acervo com esse nome. Tente uma palavra só, em inglês, ou escolha uma imagem do computador.' : 'Digite parte do nome do jogo.', 'nota'));
}
$('trocar-busca').oninput = achados;
async function escolher(p, botao) {
  const n = ++pedido, marcar = b => { $('trocar-lista').querySelectorAll('[aria-current]').forEach(x => x.removeAttribute('aria-current')); b?.setAttribute('aria-current', 'true'); };
  avisar('trocar-aviso'); marcar(botao); previa('Preparando...'); const r = await converter(p);
  if (n !== pedido) return;                        // ja escolheu outra ou fechou a janela
  if (r.capa) { escolha = { capa: r.capa }; $('trocar-enviar').textContent = p.arquivo ? 'Escolher outra imagem' : 'Escolher do computador'; previa(); $('trocar-ok').focus(); }
  else { marcar(); previa(); avisar('trocar-aviso', r.limite ? `O acervo pediu uma pausa. Tente de novo em ${r.limite} s.` : 'Não consegui usar essa imagem. Tente outra, em PNG, JPG ou WebP.', true); }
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
modo(); mostraConta();
