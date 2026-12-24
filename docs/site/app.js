import { sha, jogo, Acervo, lerCapas, gravarCapas, desenhar, identificar, montar, favoritosVazios, MAX_CAPAS } from './nucleo.js';
const $ = id => document.getElementById(id), num = n => n.toLocaleString('pt-BR'), GRAVA = 'showDirectoryPicker' in window, BAK = 'MEGAOS-original.bak';
const plural = (n, um, varios) => `${num(n)} ${n === 1 ? um : varios}`;
const dados = n => fetch(`site/${n}.json`).then(r => { if (!r.ok) throw new Error('Não consegui carregar os dados do site. Recarregue a página.'); return r.json(); });
let menuP, acervoP, menu, acervo;
let cartao = null;        // { arquivos: Map nome minusculo -> {nome, ler()}, pasta?, jogos }
let original = null, estado = null, capas = new Map(), mudou = false, ocupado = false, parou = false;

function avisar(id, texto, erro = false) { const e = $(id); e.hidden = !texto; e.textContent = texto || ''; e.classList.toggle('erro', erro); }
const explicar = e => e.name === 'NotAllowedError' ? 'O navegador não teve permissão para usar o cartão. Escolha o microSD de novo e permita.'
  : e.name === 'NotFoundError' ? 'O cartão não foi encontrado. Ele foi retirado? Abra o cartão de novo.'
  : e.name === 'QuotaExceededError' ? 'Falta espaço no cartão.' : e.message || String(e);
function ocupar(v) { ocupado = v; for (const b of ['abrir', 'instalar', 'restaurar', 'buscar', 'gravar', 'escolher-original']) $(b).disabled = v; if (!v) botaoInstalar(); }
addEventListener('beforeunload', e => { if (ocupado || mudou) e.preventDefault(); });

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
  if (mudou && !confirm('Há capas que ainda não foram gravadas. Abrir outro cartão e perder essas capas?')) return;
  ocupar(true); avisar('aviso-cartao'); avisar('menu-aviso'); avisar('capas-aviso'); $('menu-baixar').replaceChildren(); $('capas-baixar').replaceChildren();
  $('resumo').hidden = true; $('menu').inert = $('capas').inert = true; cartao = null; original = null; mudou = false;
  try {
    [menu, acervo] = await Promise.all([menuP ??= dados('menu'), acervoP ??= dados('capas').then(d => new Acervo(d))]);
    const c = await ler();
    if (!c.arquivos.has('megaos.bin')) throw new Error('Não achei MEGA/MEGAOS.bin. Escolha o microSD inteiro do Mega X7, e não uma pasta dentro dele.');
    const vistos = new Map(); for (const j of c.jogos) if (!vistos.has(j.chave)) vistos.set(j.chave, j);
    c.total = c.jogos.length; c.jogos = [...vistos.values()].sort((a, b) => a.nome.localeCompare(b.nome));
    for (const j of c.jogos) { const a = acervo.achar(j); j.achada = a?.capa; j.como = a?.como; }
    capas = new Map(); let problema = '';
    if (c.arquivos.has('covers.dat')) try { capas = lerCapas(await c.arquivos.get('covers.dat').ler()); } catch (e) { problema = e.message + ' Ao gravar, ele será substituído.'; }
    cartao = c; await verMenu(); $('menu').inert = $('capas').inert = false; $('resumo').hidden = false; verCapas(); avisar('capas-aviso', problema, true);
  } catch (e) { menuP = acervoP = null; avisar('aviso-cartao', explicar(e), true); }
  finally { modo(); ocupar(false); }
}
function modo() {
  $('modo').textContent = GRAVA ? 'O navegador vai pedir permissão para ver e alterar os arquivos do cartão.'
    : 'Este navegador só lê o cartão: no fim, você baixa os arquivos e os copia. Para gravar direto, use o Chrome ou o Edge no computador. Se aparecer um aviso de envio de arquivos, pode aceitar: nada sai do seu computador.';
}
$('abrir').onclick = async () => {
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
function oferecer(lista, itens) {
  lista.querySelectorAll('a').forEach(a => URL.revokeObjectURL(a.href));
  lista.replaceChildren(...itens.map(([nome, b]) => { const li = document.createElement('li'), a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([b])); a.download = nome; a.textContent = `Baixar ${nome}`; li.append(a); return li; }));
}

// ---- menu
async function verMenu() {
  const b = await cartao.arquivos.get('megaos.bin').ler(); estado = await identificar(b, menu);
  original = estado.tipo === 'original' ? b : null;
  if (!original && cartao.arquivos.has(BAK.toLowerCase())) { const k = await cartao.arquivos.get(BAK.toLowerCase()).ler(); if ((await identificar(k, menu)).tipo === 'original') original = k; }
  const v = estado.versao ? ` ${estado.versao}` : '', t = estado.tipo;
  estado.rotulo = { original: 'Original', atual: `Melhorado${v}`, antigo: `Melhorado${v || ', outra versão'}`, outro: 'Não compatível' }[t];
  $('menu-texto').textContent = {
    original: `Seu cartão tem o menu original, e ele é compatível. A versão ${menu.versao} do menu melhorado pode ser instalada.`,
    atual: `Seu cartão já tem a versão mais nova do menu (${menu.versao}).`,
    antigo: `Seu cartão tem outra versão do menu melhorado. A mais nova é a ${menu.versao}. Seus favoritos continuam como estão.`,
    outro: `Este menu não é da versão compatível, então não dá para instalar. Código do arquivo: ${await sha(b)}`
  }[t];
  botoesMenu(); resumo();
}
function botoesMenu() {
  const t = estado.tipo, falta = !original && (t === 'antigo' || t === 'atual');
  $('pedir-original').hidden = !falta;
  if (falta) $('menu-texto').textContent += t === 'antigo' ? ' Para atualizar, escolha o MEGAOS.bin original, da cópia que você fez do cartão.' : ' Para poder voltar ao original por aqui, escolha o MEGAOS.bin da cópia que você fez do cartão.';
  $('instalar').hidden = !original || t === 'atual' || t === 'outro'; $('instalar').textContent = (t === 'original' ? 'Instalar' : 'Atualizar') + (GRAVA ? ' o menu' : ': preparar os arquivos');
  $('linha-copia').hidden = $('instalar').hidden || t !== 'original'; $('restaurar').hidden = !original || t === 'original' || t === 'outro'; botaoInstalar();
}
function botaoInstalar() { $('instalar').disabled = ocupado || (!$('linha-copia').hidden && !$('copia').checked); }
$('copia').onchange = botaoInstalar;
$('escolher-original').onclick = () => $('original').click();
$('original').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return;
  const b = await deFile(f).ler(), r = await identificar(b, menu);
  if (r.tipo !== 'original') return avisar('menu-aviso', r.tipo === 'outro' ? 'Este arquivo não é o MEGAOS.bin original da versão compatível.' : 'Este é um menu já melhorado. Procure o original na cópia que você fez do cartão.', true);
  original = b; avisar('menu-aviso', 'Arquivo original conferido.'); $('menu-texto').textContent = 'O arquivo original está certo.'; botoesMenu();
};
async function trocarMenu(restaurar) {
  if (ocupado) return; ocupar(true); avisar('menu-aviso', restaurar ? 'Voltando ao original...' : 'Gravando o menu. Não retire o cartão...');
  try {
    const novo = restaurar ? original : await montar(original, menu), fav = !restaurar && !cartao.arquivos.has('favorito.dat');
    if (cartao.pasta) {
      const bak = cartao.arquivos.get(BAK.toLowerCase());
      if (!bak || await sha(await bak.ler()) !== menu.shaOriginal) await gravar(BAK, original);
      if (fav) await gravar('FAVORITO.DAT', favoritosVazios());      // so quando nao existe: nunca apaga os favoritos
      await gravar('MEGAOS.bin', novo); await verMenu();
      avisar('menu-aviso', (restaurar ? 'O menu original voltou ao cartão.' : `Menu ${menu.versao} gravado e conferido.`) + ' Você já pode ejetar o cartão ou cuidar das capas abaixo.');
    } else {
      oferecer($('menu-baixar'), [['MEGAOS.bin', novo], ...(fav ? [['FAVORITO.DAT', favoritosVazios()]] : [])]);
      avisar('menu-aviso', 'Baixe e copie para a pasta MEGA do cartão, substituindo o MEGAOS.bin que está lá.');
    }
  } catch (e) { avisar('menu-aviso', explicar(e), true); } finally { ocupar(false); }
}
$('instalar').onclick = () => trocarMenu(false);
$('restaurar').onclick = () => trocarMenu(true);
function resumo() {
  const com = cartao.jogos.filter(j => capas.has(j.chave)).length, pares = [['Menu no cartão', estado.rotulo], ['Jogos', num(cartao.total)], ['Nomes com capa', `${num(com)} de ${num(cartao.jogos.length)}`], ['Lista de favoritos', cartao.arquivos.has('favorito.dat') ? 'Já existe' : 'Ainda não existe']];
  $('resumo').replaceChildren(...pares.map(([a, b]) => { const d = document.createElement('div'), t = document.createElement('dt'), v = document.createElement('dd'); t.textContent = a; v.textContent = b; d.append(t, v); return d; }));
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
const faltam = () => cartao.jogos.filter(j => j.achada && !j.tirada && !capas.has(j.chave));
function verCapas() {
  const f = faltam(), sem = cartao.jogos.filter(j => !capas.has(j.chave) && !j.achada).length, mb = [...new Map(f.map(j => [j.achada.url, j.achada.kb])).values()].reduce((a, b) => a + b, 0) / 1024;
  $('capas-texto').textContent = !cartao.jogos.length ? 'Não há jogos neste cartão.' : f.length
    ? `Achei no acervo a capa de ${plural(f.length, 'jogo que ainda não tem', 'jogos que ainda não têm')}. São cerca de ${num(Math.max(1, Math.round(mb)))} MB para baixar; você pode parar, gravar e continuar outro dia.${sem ? ` ${plural(sem, 'jogo não está', 'jogos não estão')} no acervo com esse nome.` : ''}`
    : sem ? `Não há mais capas para buscar. ${plural(sem, 'jogo continua sem capa', 'jogos continuam sem capa')}: clique neles para escolher uma.` : 'Todos os jogos têm capa. Clique em um jogo para trocar a dele.';
  $('buscar').hidden = !f.length; $('gravar').hidden = !mudou; $('gravar').textContent = cartao.pasta ? 'Gravar as capas no cartão' : 'Preparar o arquivo de capas'; $('lista').hidden = !cartao.jogos.length; resumo(); grade();
}
$('buscar').onclick = async () => {
  const grupos = new Map(); for (const j of faltam()) grupos.has(j.achada.url) ? grupos.get(j.achada.url).push(j) : grupos.set(j.achada.url, [j]);
  const fila = [...grupos]; if (new Set([...capas.keys(), ...faltam().map(j => j.chave)]).size > MAX_CAPAS) return avisar('capas-aviso', `O menu aceita no máximo ${num(MAX_CAPAS)} capas, e este cartão passaria disso.`, true);
  ocupar(true); parou = false; $('parar').hidden = false; $('parar').disabled = false; $('andamento').hidden = false; avisar('capas-aviso');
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
      if (r.capa) { feitas++; seguidas = 0; for (const j of js) capas.set(j.chave, r.capa); mudou = true; }
      else { falhas++; if (++seguidas >= 12) parou = true; }
      mostrar();
    }
  }
  try { await Promise.all(Array.from({ length: TRAB * 2 }, linha)); }
  finally { clearInterval(relogio); ocupar(false); $('parar').hidden = $('andamento').hidden = true; verCapas(); }
  avisar('capas-aviso', seguidas >= 12 ? 'Não consegui baixar várias imagens seguidas. Confira a internet e tente de novo.' + (feitas ? ' Você já pode gravar o que foi baixado.' : '')
    : `${plural(feitas, 'imagem pronta', 'imagens prontas')}${falhas ? `, ${plural(falhas, 'falhou', 'falharam')}` : ''}.${feitas ? ' Falta gravar no cartão.' : ''}`, seguidas >= 12);
};
$('parar').onclick = () => { parou = true; $('parar').disabled = true; };
$('gravar').onclick = async () => {
  ocupar(true); avisar('capas-aviso', 'Gravando as capas. Não retire o cartão...');
  try {
    const b = gravarCapas(capas);
    if (cartao.pasta) { await gravar('COVERS.DAT', b); avisar('capas-aviso', `${plural(capas.size, 'capa gravada e conferida', 'capas gravadas e conferidas')}. Você já pode ejetar o cartão.`); }
    else { oferecer($('capas-baixar'), [['COVERS.DAT', b]]); avisar('capas-aviso', 'Baixe e copie para a pasta MEGA do cartão, substituindo o arquivo se ele já existir.'); }
    mudou = false; verCapas();
  } catch (e) { avisar('capas-aviso', explicar(e), true); } finally { ocupar(false); }
};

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
  capas.set(j.chave, r.capa); j.manual = true; j.tirada = false; mudou = true; verCapas(); if (atual === j) { previa(); $('trocar-aviso').textContent = 'Capa trocada. Feche esta janela e grave as capas no cartão.'; }
}
$('trocar-enviar').onclick = () => $('trocar-arquivo').click();
$('trocar-arquivo').onchange = e => { const f = e.target.files[0]; e.target.value = ''; if (f) usar({ arquivo: f }); };
$('trocar-tirar').onclick = () => { capas.delete(atual.chave); atual.tirada = true; mudou = capas.size > 0; verCapas(); previa(); $('trocar-aviso').textContent = 'Este jogo ficou sem capa.'; };
modo();
