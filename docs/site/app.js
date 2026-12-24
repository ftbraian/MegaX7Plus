import { sha, jogo, Acervo, lerCapas, gravarCapas, desenhar, identificar, montar, favoritosVazios, lerPreferencias, mudarPreferencias, MAX_CAPAS } from './nucleo.js';
const $ = id => document.getElementById(id), num = n => n.toLocaleString('pt-BR'), GRAVA = 'showDirectoryPicker' in window, BAK = 'MEGAOS-original.bak';
const plural = (n, um, varios) => `${num(n)} ${n === 1 ? um : varios}`;
const dados = n => fetch(`site/${n}.json`).then(r => { if (!r.ok) throw new Error('Não consegui carregar os dados do site. Recarregue a página.'); return r.json(); });
let infoP, acervoP, info, acervo;
let cartao = null;        // { arquivos: Map nome minusculo -> {nome, ler()}, pasta?, jogos }
let original = null, estado = null, prefs = null, capas = new Map(), mudancas = 0, ocupado = false, parou = false, tela = 'entrada';
const baixar = new Map();  // arquivos prontos quando o navegador nao grava no cartao
const nova = () => info.versoes[0], nosso = () => estado?.tipo === 'nosso', emDia = () => estado?.v === nova(), data = d => d.split('-').reverse().join('/');

function avisar(id, texto, erro = false) { const e = $(id); e.hidden = !texto; e.textContent = texto || ''; e.classList.toggle('erro', erro); }
const explicar = e => e.name === 'NotAllowedError' ? 'O navegador não teve permissão para usar o cartão. Escolha o microSD de novo e permita.'
  : e.name === 'NotFoundError' ? 'O cartão não foi encontrado. Ele foi retirado? Abra o cartão de novo.'
  : e.name === 'QuotaExceededError' ? 'Falta espaço no cartão.' : e.message || String(e);
function ocupar(v) {
  ocupado = v; document.querySelectorAll('.botao:not(a), #abas button, #temas button, #sons, #outras button').forEach(b => { if (b.id !== 'parar' && !b.closest('dialog')) b.disabled = v; });
  if (!v) { abas(); botaoInstalar(); } pendente();
}
addEventListener('beforeunload', e => { if (ocupado || mudancas) e.preventDefault(); });
const el = (tag, texto, classe) => { const e = document.createElement(tag); if (texto) e.textContent = texto; if (classe) e.className = classe; return e; };

// ---- telas: entrada -> painel (ou menu, na primeira vez) -> pronto
function ir(t) {
  tela = t; const inicio = t === 'entrada'; $('entrada').hidden = !inicio; $('cartao').hidden = inicio; document.body.classList.toggle('no-cartao', !inicio);
  document.querySelectorAll('.tela').forEach(e => { e.hidden = e.dataset.tela !== t; });
  ({ painel: verPainel, menu: verMenu, capas: verCapas, temas: verTemas, pronto: verPronto })[t]?.(); abas(); pendente(); scrollTo(0, 0);
  document.querySelector(`.tela[data-tela="${t}"] h2`)?.focus({ preventScroll: true });
}
function navegar(t) { $('feito').hidden = true; avisar('erro'); ir(t); }
function abas() {      // sem o nosso menu no cartao, so a aba Menu serve
  document.querySelectorAll('#abas button').forEach(b => { const a = b.dataset.tela === tela; a ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'); b.disabled = ocupado || (!nosso() && b.dataset.tela !== 'menu'); });
  $('terminar').hidden = tela === 'pronto' || (!nosso() && !baixar.size); $('terminar').className = tela === 'painel' && emDia() && !faltam().length ? 'botao' : 'botao leve';
}
document.querySelectorAll('#abas button').forEach(b => { b.onclick = () => navegar(b.dataset.tela); });
$('p-menu-ir').onclick = () => navegar('menu'); $('p-capas-ir').onclick = () => navegar('capas'); $('p-temas-ir').onclick = () => navegar('temas');
$('terminar').onclick = async () => { if (!mudancas || await gravarTrocas()) navegar('pronto'); };
function pendente() { $('pendente').hidden = !mudancas || tela === 'entrada' || tela === 'pronto' || ocupado; $('pendente-texto').textContent = plural(mudancas, 'capa trocada, ainda não gravada', 'capas trocadas, ainda não gravadas'); }
function feito(t) { $('feito').textContent = t; $('feito').hidden = false; }
function andar(t) { $('andamento').hidden = !t; $('barra').removeAttribute('value'); $('andamento-texto').textContent = t || ''; }
function verPainel() {
  const f = faltam().length, com = cartao.jogos.filter(j => capas.has(j.chave)).length, v = estado.v?.versao;
  $('p-texto').textContent = `Mude só o que quiser. ${cartao.pasta ? 'Cada mudança é gravada na hora; quando' : 'Quando'} acabar, clique em Terminei.`;
  $('p-menu').textContent = emDia() ? `Versão ${v}, a mais nova.` : `A versão ${nova().versao} está disponível. ${v ? `Você tem a ${v}.` : 'Você tem outra versão.'}`;
  $('p-menu-ir').textContent = emDia() ? 'Ver detalhes' : `Atualizar para a ${nova().versao}`; $('p-menu-ir').className = emDia() ? 'botao leve' : 'botao';
  $('p-capas').textContent = `${num(com)} de ${plural(cartao.jogos.length, 'jogo tem', 'jogos têm')} capa.` + (f ? ` Achei mais ${num(f)}.` : '');
  $('p-capas-ir').textContent = f ? 'Buscar capas' : 'Ver e trocar'; $('p-capas-ir').className = f && emDia() ? 'botao' : 'botao leve';
  $('p-temas').textContent = prefs ? `Tema ${temas()[prefs.tema] ?? temas()[0]}, sons ${prefs.sons ? 'ligados' : 'desligados'}.` : 'A lista de favoritos está danificada.';
}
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
  cartao = original = estado = prefs = null; mudancas = 0; baixar.clear(); let destino = 'entrada', problema = '';
  try {
    [info, acervo] = await Promise.all([carregarInfo(), acervoP ??= dados('capas').then(d => new Acervo(d))]);
    const c = await ler();
    if (!c.arquivos.has('megaos.bin')) throw new Error('Não achei MEGA/MEGAOS.bin. Abra o microSD inteiro do Mega X7, e não uma pasta dentro dele.');
    const vistos = new Map(); for (const j of c.jogos) if (!vistos.has(j.chave)) vistos.set(j.chave, j);
    c.total = c.jogos.length; c.jogos = [...vistos.values()].sort((a, b) => a.nome.localeCompare(b.nome));
    for (const j of c.jogos) { const a = acervo.achar(j); j.achada = a?.capa; j.como = a?.como; }
    capas = new Map();
    if (c.arquivos.has('covers.dat')) try { capas = lerCapas(await c.arquivos.get('covers.dat').ler()); } catch (e) { problema = e.message + ' Ele será substituído quando você gravar capas.'; }
    cartao = c; await conferirMenu(); await lerPrefs(); $('filtro').value = ''; $('quais').value = 'todos'; limite = 60; destino = nosso() ? 'painel' : 'menu';
  } catch (e) { acervoP = cartao = estado = null; avisar('aviso-cartao', explicar(e), true); }
  modo(); ocupar(false); ir(destino); avisar('erro', problema, true);
}
function modo() {
  $('modo').textContent = GRAVA ? 'Abra o cartão inteiro, não uma pasta dentro dele. O navegador vai pedir permissão para alterar os arquivos; nada sai do seu computador.'
    : 'Este navegador só lê o cartão: no fim, você baixa os arquivos e os copia. Para gravar direto, use o Chrome ou o Edge no computador. Se aparecer um aviso de envio de arquivos, pode aceitar: nada sai do seu computador.';
}
$('abrir').onclick = $('outro').onclick = async () => {
  if (!GRAVA) return $('pasta').click();
  let h; try { h = await showDirectoryPicker({ id: 'megax7', mode: 'readwrite' }); } catch (e) { if (e.name !== 'AbortError') avisar('aviso-cartao', explicar(e), true); return; }
  abrir(() => lerPorPasta(h));
};
$('pasta').onchange = e => { const fs = [...e.target.files]; e.target.value = ''; if (fs.length) abrir(async () => lerPorLista(fs)); };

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
    : dia ? [`Menu ${n.versao}`, 'Seu cartão tem a versão mais nova.']
    : [`Atualizar para o menu ${n.versao}`, 'Capas, favoritos, tema e saves continuam como estão.' + (falta ? ' Para atualizar, preciso do MEGAOS.bin original: ele está na pasta MEGA da cópia que você fez do cartão.' : '')];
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
  if (!ok) return; if (!v) return ir('pronto');
  feito(`Menu ${v.versao} ${cartao.pasta ? (antes === 'original' ? 'instalado' : 'gravado') : 'preparado: você baixa tudo junto no fim'}.`); ir('painel');
}
$('instalar').onclick = () => trocarMenu(nova());

// ---- temas e sons, guardados junto com os favoritos
const FOTO = { Noite: 'lista', Poente: 'poente', Colinas: 'colinas' }, temas = () => (estado.v ?? nova()).temas;
async function favoritos() { return baixar.get('FAVORITO.DAT') ?? await cartao.arquivos.get('favorito.dat')?.ler() ?? favoritosVazios(); }
async function lerPrefs() { try { prefs = lerPreferencias(await favoritos()); } catch { prefs = null; } }
function verTemas() {
  $('sons').checked = !!prefs?.sons; $('sons').disabled = !prefs; if (!prefs) avisar('erro', 'A lista de favoritos do cartão está danificada, e o tema fica guardado nela. Não mexi no arquivo.', true);
  $('temas').replaceChildren(...temas().map((n, i) => {
    const b = el('button'), im = el('img'); im.src = `img/${FOTO[n] ?? 'lista'}.png`; im.alt = ''; im.width = 640; im.height = 448; b.append(im, el('span', n)); b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', String(prefs?.tema === i)); b.disabled = !prefs;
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
  $('botoes-novos').hidden = o; $('baixar-lista').querySelectorAll('a').forEach(a => URL.revokeObjectURL(a.href));
  $('baixar-lista').replaceChildren(...[...baixar].map(([nome, b]) => { const e = el('li'), a = el('a', `Baixar ${nome}`, 'botao'); a.href = URL.createObjectURL(new Blob([b])); a.download = nome; e.append(a); return e; }));
}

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
function verCapas() {
  const f = faltam(), total = cartao.jogos.length, sem = cartao.jogos.filter(j => !capas.has(j.chave)).length, fora = sem - f.length;
  const mb = [...new Map(f.map(j => [j.achada.url, j.achada.kb])).values()].reduce((a, b) => a + b, 0) / 1024;
  const [titulo, texto] = !total ? ['Não há jogos neste cartão', 'Copie seus jogos para o cartão e volte aqui para buscar as capas.']
    : f.length ? [sem === total ? 'Buscar as capas dos jogos' : `${plural(sem, 'jogo está', 'jogos estão')} sem capa`,
      `Achei ${plural(f.length, 'capa', 'capas')} em um acervo público, cerca de ${num(Math.max(1, Math.round(mb)))} MB. ${cartao.pasta ? 'Elas vão direto para o cartão.' : 'Você baixa o arquivo pronto no fim.'}${fora ? ` ${plural(fora, 'jogo não foi encontrado', 'jogos não foram encontrados')}; dá para escolher a capa à mão, na lista.` : ''}`]
    : fora ? [`${plural(total - sem, 'jogo com capa', 'jogos com capa')}`, `${plural(fora, 'jogo não está', 'jogos não estão')} no acervo com o nome que têm no cartão. Se quiser, escolha a capa à mão, na lista.`]
    : ['Todos os jogos têm capa', 'Se quiser, troque alguma na lista.'];
  $('capas-titulo').textContent = titulo; $('capas-texto').textContent = texto;
  $('buscar').hidden = !f.length; $('buscar').textContent = `Buscar ${plural(f.length, 'capa', 'capas')}`;
  $('lista').hidden = !total; pendente(); grade();
}
$('buscar').onclick = async () => {
  const grupos = new Map(); for (const j of faltam()) grupos.has(j.achada.url) ? grupos.get(j.achada.url).push(j) : grupos.set(j.achada.url, [j]);
  const fila = [...grupos]; $('feito').hidden = true; if (new Set([...capas.keys(), ...faltam().map(j => j.chave)]).size > MAX_CAPAS) return avisar('erro', `O menu aceita no máximo ${num(MAX_CAPAS)} capas, e este cartão passaria disso.`, true);
  ocupar(true); parou = false; $('parar').hidden = false; $('parar').disabled = false; $('andamento').hidden = false; avisar('erro'); $('buscar').hidden = $('lista').hidden = true;
  $('capas-titulo').textContent = 'Buscando as capas'; $('capas-texto').textContent = 'Deixe esta página aberta e não retire o cartão.';
  let feitas = 0, falhas = 0, seguidas = 0, livre = 0; const total = fila.length, ini = Date.now(), dorme = ms => new Promise(r => setTimeout(r, ms));
  const mostrar = () => {
    const n = feitas + falhas, s = (Date.now() - ini) / 1000, r = n > 20 ? Math.ceil(s / n * (total - n) / 60) : 0, pausa = Math.ceil((livre - Date.now()) / 1000);
    $('barra').value = n / total; $('andamento-texto').textContent = pausa > 0 ? `O acervo pediu uma pausa. Continuo em ${pausa} s; o que já baixei está guardado.` : `${num(n)} de ${num(total)} imagens${r ? `, faltam uns ${r} min` : ''}${falhas ? `; ${plural(falhas, 'falhou', 'falharam')}` : ''}`;
  };
  const relogio = setInterval(mostrar, 1000);
  async function linha() {
    while (fila.length && !parou) {
      if (Date.now() < livre) { await dorme(500); continue; }
      const [url, js] = fila.shift(), r = await converter({ url });
      if (r.limite) { fila.unshift([url, js]); livre = Math.max(livre, Date.now() + Math.min(r.limite, 900) * 1000); continue; }
      if (r.capa) { feitas++; seguidas = 0; for (const j of js) capas.set(j.chave, r.capa); }
      else { falhas++; if (++seguidas >= 12) parou = true; }
      mostrar();
    }
  }
  try { await Promise.all(Array.from({ length: TRAB * 2 }, linha)); }
  finally { clearInterval(relogio); $('parar').hidden = true; }
  const ok = !feitas || await gravarTudo();
  ocupar(false); $('andamento').hidden = true;
  if (ok && feitas) feito(`${plural(feitas, 'imagem baixada', 'imagens baixadas')} e ${cartao.pasta ? 'gravadas no cartão' : 'prontas para baixar no fim'}.`);
  verCapas(); $('capas-titulo').focus({ preventScroll: true }); scrollTo(0, 0);
  if (ok && seguidas >= 12) avisar('erro', 'Não consegui baixar várias imagens seguidas. Confira a internet e busque de novo: o que já veio está guardado.', true);
  else if (ok && falhas) avisar('erro', `${plural(falhas, 'imagem não pôde ser baixada', 'imagens não puderam ser baixadas')}. Você pode tentar de novo.`, true);
};
$('parar').onclick = () => { parou = true; $('parar').disabled = true; };
async function gravarTudo() {        // true se gravou
  andar(cartao.pasta ? 'Gravando as capas. Não retire o cartão...' : 'Preparando o arquivo de capas...'); avisar('erro');
  try { await entregar('COVERS.DAT', gravarCapas(capas)); mudancas = 0; return true; }
  catch (e) { mudancas ||= 1; avisar('erro', explicar(e), true); return false; } finally { andar(); }
}
async function gravarTrocas() { ocupar(true); $('feito').hidden = true; const ok = await gravarTudo(); ocupar(false); if (ok) feito(cartao.pasta ? 'Capas gravadas no cartão.' : 'Capas prontas para baixar no fim.'); if (tela === 'capas') verCapas(); scrollTo(0, 0); return ok; }
$('gravar').onclick = gravarTrocas;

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

let atual = null;
function previa() { const c = capas.get(atual.chave), t = $('trocar-previa'); if (c) desenhar(c, t); else t.getContext('2d').clearRect(0, 0, 128, 168); $('trocar-tirar').disabled = !c; }
function trocar(j) { if (ocupado) return; atual = j; $('trocar-nome').textContent = j.nome; $('trocar-busca').value = j.nome.split(/\s*[([]/)[0].replace(/^\d+\s*[-.]\s*/, ''); $('trocar-aviso').textContent = ''; previa(); achados(); $('trocar').showModal(); }
function achados() {
  const r = acervo.buscar($('trocar-busca').value, atual.sistema);
  $('trocar-lista').replaceChildren(...r.map(i => { const li = document.createElement('li'), b = document.createElement('button'); b.textContent = i.nome; b.onclick = () => usar({ url: i.url }); li.append(b); return li; }));
  if (!r.length) { const li = document.createElement('li'); li.className = 'nota'; li.textContent = 'Nada no acervo com esse nome. Tente uma palavra só, em inglês.'; $('trocar-lista').append(li); }
}
$('trocar-busca').oninput = achados;
async function usar(pedido) {
  const j = atual; $('trocar-aviso').textContent = 'Preparando a capa...'; const r = await converter(pedido);
  if (!r.capa) { if (atual === j) $('trocar-aviso').textContent = r.limite ? `O acervo pediu uma pausa. Tente de novo em ${r.limite} s.` : 'Não consegui usar essa imagem: ' + r.erro; return; }
  capas.set(j.chave, r.capa); j.manual = true; j.tirada = false; mudancas++; verCapas(); if (atual === j) { previa(); $('trocar-aviso').textContent = 'Capa trocada. Pode fechar esta janela.'; }
}
$('trocar-enviar').onclick = () => $('trocar-arquivo').click();
$('trocar-arquivo').onchange = e => { const f = e.target.files[0]; e.target.value = ''; if (f) usar({ arquivo: f }); };
$('trocar-tirar').onclick = () => { capas.delete(atual.chave); atual.tirada = true; if (capas.size) mudancas++; verCapas(); previa(); $('trocar-aviso').textContent = 'Este jogo ficou sem capa.'; };
modo();
