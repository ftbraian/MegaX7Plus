// Regras do menu, sem interface: nomes, capas e montagem do MEGAOS.bin. Espelha tools/capas.py e tools/baixar_capas.py.
import { T } from './idioma.js';
export const CAPA = 22 * 512, FICHA = 19 * 512, MAX_CAPAS = 7168;
const SISTEMA = { md: 0, sms: 0x534D5321, '32x': 0x33325821 };
const EXT = { bin: 'md', gen: 'md', md: 'md', smd: 'md', sms: 'sms', '32x': '32x' };

export async function sha(b) {
  return [...new Uint8Array(await crypto.subtle.digest('SHA-256', b))].map(x => x.toString(16).padStart(2, '0')).join('');
}
export function jogo(arquivo) {      // null se nao for um jogo
  const i = arquivo.lastIndexOf('.'), s = EXT[arquivo.slice(i + 1).toLowerCase()];
  if (i < 1 || !s || arquivo[0] === '.') return null;
  const nome = arquivo.slice(0, i);
  return { nome, sistema: s, chave: (fnv(nome) ^ SISTEMA[s]) >>> 0 };
}
export function fnv(nome) {
  let h = 0x811C9DC5;
  for (const c of nome.toLowerCase()) if (/[a-z0-9]/.test(c)) h = Math.imul(h ^ c.charCodeAt(0), 0x01000193) >>> 0;
  return h || 1;
}

// ---- achar a capa pelo nome
const limpa = s => s.normalize('NFC').toLowerCase().replaceAll('&', '_').replace(/[^\p{L}\p{N}]/gu, '');
const titulo = s => limpa(s.split(/\s*[([]/)[0].replace(/^\d+\s*[-.]\s*/, ''));
const regiao = s => new Set((s.match(/\(([^)]*)\)/)?.[1] ?? '').split(/,\s*/).filter(Boolean));
export class Acervo {
  constructor(dados) {
    this.s = {};
    for (const [k, r] of Object.entries(dados)) this.juntar(k, r.itens.map(([nome, kb, alvo]) => ({
      nome, kb, sistema: k, busca: nome.toLowerCase(),
      url: `https://raw.githubusercontent.com/libretro-thumbnails/${r.repo}/${r.commit}/Named_Boxarts/${encodeURIComponent(alvo ?? nome)}.png`
    })));
  }
  juntar(k, itens) {
    const exata = new Map(), porTitulo = new Map();
    for (const it of itens) {
      exata.set(limpa(it.nome), it);
      const t = titulo(it.nome); porTitulo.has(t) ? porTitulo.get(t).push(it) : porTitulo.set(t, [it]);
    }
    this.s[k] = { itens, exata, porTitulo };
  }
  achar({ nome, sistema }) {
    const { exata, porTitulo } = this.s[sistema], e = exata.get(limpa(nome));
    if (e) return { capa: e, como: 'exata' };
    let c = porTitulo.get(titulo(nome));
    if (!c && nome.includes('~')) for (const q of nome.split('~')) c ??= porTitulo.get(titulo(q));
    if (!c || !titulo(nome)) return null;
    const r = regiao(nome), nota = i => [[...regiao(i.nome)].filter(x => r.has(x)).length, /Beta|Proto/.test(i.nome) ? 0 : 1, -i.nome.length];
    const capa = c.reduce((a, b) => { const x = nota(a), y = nota(b), i = x.findIndex((v, n) => v !== y[n]); return i >= 0 && y[i] > x[i] ? b : a; });
    return { capa, como: 'titulo' };
  }
  buscar(texto, sistema, max = 24) {
    const p = texto.toLowerCase().split(/\s+/).filter(Boolean);
    return p.length ? this.s[sistema].itens.filter(i => p.every(x => i.busca.includes(x))).slice(0, max) : [];
  }
}

// ---- fichas: fichas.json -> { nome, textos: [ano, genero, jogadores, produtora, editora], kb, url }
export function acervoFichas(d) {
  const r = new Acervo({}), foto = (s, n) => `https://raw.githubusercontent.com/libretro-thumbnails/${s.repo}/${s.commit}/Named_Snaps/${encodeURIComponent(n)}.png`;
  for (const [k, s] of Object.entries(d.sistemas)) r.juntar(k, s.itens.map(([nome, a, g, j, p, e, kb, alvo]) => ({ nome, textos: [a, g, j, p, e].map(i => d.textos[i] ?? ''), kb: kb ?? 0, url: kb ? foto(s, alvo ?? nome) : null })));
  return r;
}
const ACENTOS = 'áàâãéêíóôõúçÁÂÃÉÊÍÓÔÕÚÇ';      // na ordem de tools/textos.py; o menu usa os codigos a partir de 0xA0
const letras = (t, n) => [...t.replaceAll('ø', 'o')].map(c => { const a = ACENTOS.indexOf(c); return a >= 0 ? 0xA0 + a : c.normalize('NFD').charCodeAt(0); }).map(c => c > 126 && c < 0xA0 || c > 0xB6 ? 63 : c).slice(0, n);
export function montarFicha(foto, textos) {      // foto: ficha sem textos, feita por codificar.js, ou null. Espelha tools/fichas.py
  const b = foto ? foto.slice() : new Uint8Array(FICHA); b[58] = foto ? 1 : 0;
  textos.forEach((t, i) => letras(t, 28).forEach((c, j) => { b[344 + i * 32 + j] = c; }));
  return b;
}

// ---- COVERS.DAT e FICHAS.DAT: o mesmo formato, com outra marca e outro tamanho
const TIPOS = { 'COVERS.DAT': [0x4D444356, CAPA], 'FICHAS.DAT': [0x4D444649, FICHA] };
export function lerCapas(b, nome = 'COVERS.DAT') {
  const [marca, CAPA] = TIPOS[nome];
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength), m = new Map();
  if (b.length < 512 || v.getUint32(0) !== marca || v.getUint16(4) !== 1 || v.getUint16(8) !== CAPA / 512) throw new Error(T(`O ${nome} do cartão está em um formato desconhecido.`, `The ${nome} on the card is in an unknown format.`));
  const n = v.getUint16(6), ini = 512 * (1 + v.getUint16(10));
  if (b.length < ini + n * CAPA) throw new Error(T(`O ${nome} do cartão está incompleto.`, `The ${nome} on the card is incomplete.`));
  for (let i = 0; i < n; i++) m.set(v.getUint32(512 + 4 * i), b.subarray(ini + i * CAPA, ini + (i + 1) * CAPA));
  return m;
}
export function gravarCapas(m, nome = 'COVERS.DAT') {
  const [marca, CAPA] = TIPOS[nome], k = [...m.keys()].sort((a, b) => a - b), s = Math.ceil(k.length * 4 / 512);
  if (!k.length || k.length > MAX_CAPAS) throw new Error(T(`O menu aceita de 1 a ${MAX_CAPAS} capas; aqui há ${k.length}.`, `The menu accepts from 1 to ${MAX_CAPAS} covers; there are ${k.length} here.`));
  const b = new Uint8Array(512 * (1 + s) + k.length * CAPA), v = new DataView(b.buffer);
  v.setUint32(0, marca); [1, k.length, CAPA / 512, s].forEach((x, i) => v.setUint16(4 + 2 * i, x)); b.fill(255, 512, 512 * (1 + s));
  k.forEach((h, i) => { v.setUint32(512 + 4 * i, h); b.set(m.get(h), 512 * (1 + s) + i * CAPA); });
  return b;
}

// ---- trapacas: trapacas.json -> TRAPACAS.DAT. Espelha tools/trapacas.py
export function acervoTrapacas(d) {      // so o nome identico: os codigos valem para uma versao exata do jogo
  const m = new Map(d.itens.map(i => [limpa(i[0]), i]));
  return { achar: ({ nome, sistema }) => sistema === 'md' && m.get(limpa(nome)) || null, textos: d.textos.map((t, i) => d.ingles?.[i] ? `${t}\0${d.ingles[i]}` : t) };      // portugues e ingles
}
// trapacas da pessoa: [[nome, codigos em hexa]], marcadas com 1 no segundo byte, que o menu nao le
const pares = h => h.match(/.{10}/g) ?? [], GG = 'ABCDEFGHJKLMNPRSTVWXYZ0123456789';
export const MAX_CODIGOS = 16;
export function lerCodigos(t) {      // Game Genie (ABCD-EFGH) ou Action Replay (123456:789A), um ou mais -> hexa. Espelha codigo() de tools/site.py
  const ps = t.toUpperCase().split(/[\s+;,]+/).filter(Boolean), r = new Map(); if (!ps.length) throw new Error(T('Digite o código.', 'Type the code.'));
  for (const p of ps) {
    let m = p.match(/^([0-9A-F]{6}):?([0-9A-F]{4})$/), a, v;
    if (m) { a = parseInt(m[1], 16); v = parseInt(m[2], 16); }
    else if ((m = p.replace('-', '')).length === 8 && /^.{4}-?.{4}$/.test(p) && [...m].every(c => GG.includes(c))) {
      const b = [...m].map(c => GG.indexOf(c).toString(2).padStart(5, '0')).join(''), q = Object.fromEntries([...'ijklmnopIJKLMNOPABCDEFGHdefghabcQRSTUVWX'].map((l, i) => [l, b[i]])), num = s => parseInt([...s].map(l => q[l]).join(''), 2); a = num('ABCDEFGHIJKLMNOPQRSTUVWX'); v = num('abcdefghijklmnop');
    } else throw new Error(T(`Não entendi o código ${p}. Use ABCD-EFGH (Game Genie) ou 123456:789A (Action Replay).`, `The code ${p} was not understood. Use ABCD-EFGH (Game Genie) or 123456:789A (Action Replay).`));
    if (a >= 0x400000) throw new Error(T(`O código ${p} muda a memória do console, e o cartucho só aceita os que mudam o jogo.`, `The code ${p} changes the console’s memory, and the cartridge only accepts codes that change the game.`));
    if (a % 2) throw new Error(T(`O código ${p} não é válido: o endereço é ímpar.`, `The code ${p} is not valid: its address is odd.`));
    r.set(a, v);
  }
  return [...r].map(([a, v]) => (a.toString(16).padStart(6, '0') + v.toString(16).padStart(4, '0')).toUpperCase()).join('');
}
export function mostrarCodigos(h) { return pares(h).map(x => x.slice(0, 6) + ':' + x.slice(6)).join(' + '); }
export function lerSuas(b) {      // chave do jogo -> trapacas da pessoa
  const m = new Map(), v = new DataView(b.buffer, b.byteOffset, b.byteLength), ks = [...lerTrapacas(b)]; if (!ks.length) return m;
  const s = v.getUint16(10), t = 512 * (1 + s), u = 512 * (1 + s + Math.ceil(ks.length * 2 / 512)), hex = (x, n) => x.toString(16).padStart(n, '0').toUpperCase();
  ks.forEach((k, i) => {
    const o = u + 512 * v.getUint16(t + 2 * i), n = v.getUint16(o), l = [];
    for (let j = 0; j < n && j < 128; j++) { const p = o + 8 + 84 * j; if (b[p + 1] !== 1) continue; let nome = '', h = ''; for (let q = p + 4; b[q] && q < p + 84; q++) nome += b[q] >= 0xA0 ? ACENTOS[b[q] - 0xA0] : String.fromCharCode(b[q]);
      for (let c = 0; c < b[p]; c++) { const q = o + 8 + 84 * n + 6 * (v.getUint16(p + 2) + c); h += hex(v.getUint32(q), 6) + hex(v.getUint16(q + 4), 4); } l.push([nome, h]); }
    if (l.length) m.set(k, l);
  });
  return m;
}
export const codigosMestre = item => item ? item[1].length / 10 : 0;
function montarTrapacas(item, textos, suas = []) {
  const mestre = item?.[1] ?? '', r = [...suas.flatMap(([t, h]) => [t, h]), ...(item?.slice(2) ?? [])], nosso = suas.length; const cheio = () => 8 + 42 * r.length + 6 * (pares(mestre).length + r.reduce((a, x, i) => i % 2 ? a + x.length / 10 : a, 0)) > 32 * 512;
  while (r.length > 256 || cheio()) r.splice(-2);      // com as da pessoa passou do limite do menu: saem as ultimas do acervo
  const n = r.length / 2; let c = pares(mestre).length; const total = c + r.reduce((a, x, i) => i % 2 ? a + x.length / 10 : a, 0);
  const s = Math.ceil((8 + 84 * n + 6 * total) / 512), b = new Uint8Array(512 * s), v = new DataView(b.buffer); [n, s, c].forEach((x, i) => v.setUint16(2 * i, x));
  const por = (h, i) => pares(h).forEach((x, k) => { const p = 8 + 84 * n + 6 * (i + k); v.setUint32(p, parseInt(x.slice(0, 6), 16)); v.setUint16(p + 4, parseInt(x.slice(6), 16)); });
  por(mestre, 0);
  for (let i = 0; i < n; i++) { const h = r[2 * i + 1], p = 8 + 84 * i; b[p] = h.length / 10; b[p + 1] = i < nosso ? 1 : 0; v.setUint16(p + 2, c); b.set(letras(i < nosso ? r[2 * i] : textos[r[2 * i]], i < nosso ? 77 : 79), p + 4); por(h, c); c += h.length / 10; }
  return b;
}
export function gravarTrapacas(m, textos, suas = new Map()) {      // m: chave do jogo -> item do acervo; suas: chave -> trapacas da pessoa
  const k = [...new Set([...m.keys(), ...suas.keys()])].sort((a, b) => a - b), n = k.length, s = Math.ceil(n * 4 / 512), t = Math.ceil(n * 2 / 512), js = k.map(h => montarTrapacas(m.get(h), textos, suas.get(h))), ini = 512 * (1 + s + t);
  const b = new Uint8Array(ini + js.reduce((a, j) => a + j.length, 0)), v = new DataView(b.buffer); v.setUint32(0, 0x4D445452); [1, n, 1, s, 1].forEach((x, i) => v.setUint16(4 + 2 * i, x)); b.fill(255, 512, 512 * (1 + s));
  if (!n || n > MAX_CAPAS || b.length - ini > 65535 * 512) throw new Error(T('Há jogos demais para o arquivo de trapaças.', 'There are too many games for the cheats file.'));
  let p = 0; js.forEach((j, i) => { v.setUint32(512 + 4 * i, k[i]); v.setUint16(512 * (1 + s) + 2 * i, p / 512); b.set(j, ini + p); p += j.length; });
  return b;
}
export function lerTrapacas(b) {      // as chaves dos jogos que o arquivo tem; vazio se ele nao servir
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength), n = b.length < 1536 || v.getUint32(0) !== 0x4D445452 || v.getUint16(4) !== 1 || v.getUint16(12) !== 1 ? 0 : v.getUint16(6), s = n && v.getUint16(10);      // 12: tem os textos em ingles (1.5)
  if (!n || s !== Math.ceil(n * 4 / 512)) return new Set();
  const t = 512 * (1 + s), u = 512 * (1 + s + Math.ceil(n * 2 / 512)); if (b.length < u) return new Set();
  const f = u + 512 * v.getUint16(t + 2 * n - 2); if (b.length < f + 512 || b.length !== f + 512 * v.getUint16(f + 2)) return new Set();      // incompleto
  return new Set(Array.from({ length: n }, (_, i) => v.getUint32(512 + 4 * i)));
}
export function desenhar(c, canvas) {     // a capa como o console mostra
  const v = new DataView(c.buffer, c.byteOffset, c.byteLength), x = canvas.getContext('2d'); canvas.width = 128; canvas.height = 168;
  const im = x.createImageData(128, 168), cor = i => { const w = v.getUint16(i * 2); return [w >> 1 & 7, w >> 5 & 7, w >> 9 & 7].map(n => n * 36.43); };
  const pal = [[[0, 0, 0]], [[0, 0, 0]]]; for (let i = 0; i < 29; i++) pal[i < 14 ? 0 : 1].push(cor(i));
  for (let t = 0; t < 336; t++) for (let p = 0; p < 64; p++) {
    const q = c[512 + t * 32 + (p >> 1)], [r, g, b] = pal[c[64 + t]][p & 1 ? q & 15 : q >> 4] ?? [0, 0, 0];
    im.data.set([r, g, b, 255], (((t >> 4) * 8 + (p >> 3)) * 128 + (t & 15) * 8 + (p & 7)) * 4);
  }
  x.putImageData(im, 0, 0);
}

// ---- MEGAOS.bin. info = versoes.json; receita = versoes/X.json
export async function identificar(b, info) {      // tipo: original, nosso (com a versao, se conhecida) ou outro
  const h = await sha(b), v = info.versoes.find(x => x.sha === h);
  if (h === info.shaOriginal) return { tipo: 'original', sha: h };
  if (v) return { tipo: 'nosso', v, sha: h };
  // carregador igual ao da versao compativel, e nosso codigo em 0x34000, que no original esta vazio
  return { sha: h, tipo: b.length === info.tamanho && await sha(b.subarray(0, 0x20400)) === info.shaBase && [0, 16, 48, 64].every(i => b[0x34000 + i] | b[0x34001 + i]) ? 'nosso' : 'outro' };
}
export async function montar(orig, info, receita) {
  if (await sha(orig) !== info.shaOriginal) throw new Error(T('Este não é o MEGAOS.bin original da versão compatível.', 'This is not the original MEGAOS.bin of the compatible version.'));
  const b = orig.slice();
  for (const [a, t] of receita.trechos) b.set(Uint8Array.from(atob(t), c => c.charCodeAt(0)), a);
  for (const [d, s, n] of receita.copias) b.set(orig.subarray(s, s + n), d);
  if (await sha(b) !== receita.shaNovo) throw new Error(T('A montagem não conferiu. Nada foi gravado.', 'The assembled menu did not match. Nothing was written.'));
  return b;
}

// ---- FAVORITO.DAT: favoritos, recentes, tema, sons e idioma (0 portugues, 1 ingles). Espelha src/favoritos.h
const MARCA = 0x4D444656;
export function favoritosVazios() {
  const v = new DataView(new ArrayBuffer(8192)); for (let i = 0; i < 16; i++) v.setUint32(i * 512, MARCA); return new Uint8Array(v.buffer);
}
const soma = (v, o) => { let s = 0x4D37; for (let i = 0; i < 1024; i++) s = ((s << 1 >>> 0) + (s >>> 31) + (i === 3 ? 0 : v.getUint32(o + i * 4))) >>> 0; return s; };
function copiaBoa(b) {      // 0 ou 1: a que o menu usaria; -1 se nenhuma vale ainda
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength);
  if (b.length !== 8192 || Array.from({ length: 16 }, (_, i) => v.getUint32(i * 512)).some(m => m !== MARCA)) throw new Error(T('A lista de favoritos do cartão está danificada. Não mexi nela.', 'The favorites list on the card is damaged. It was not changed.'));
  const n = [0, 4096].map(o => v.getUint32(o + 12) === soma(v, o) && v.getUint16(o + 8) <= 252 && v.getUint16(o + 10) <= 21 ? v.getUint32(o + 4) : 0);
  return n[1] > n[0] ? 1 : n[0] ? 0 : -1;
}
export function lerPreferencias(b) {
  const c = copiaBoa(b), v = new DataView(b.buffer, b.byteOffset, b.byteLength), o = c * 4096;
  return c < 0 ? { tema: 0, sons: true, idioma: 0, favoritos: 0 } : { tema: v.getUint32(o + 16), sons: !v.getUint32(o + 20), idioma: v.getUint32(o + 24), favoritos: v.getUint16(o + 8) };
}
export function mudarPreferencias(b, { tema, sons, idioma = 0 }) {   // escreve na outra copia, como o menu faz; favoritos e recentes vao junto
  const c = copiaBoa(b), r = b.slice(), v = new DataView(r.buffer), d = c === 0 ? 4096 : 0;
  if (c < 0) { r.fill(0, 0, 4096); for (let i = 0; i < 8; i++) v.setUint32(i * 512, MARCA); } else r.copyWithin(d, c * 4096, c * 4096 + 4096);
  v.setUint32(d + 4, v.getUint32(d + 4) + 1); v.setUint32(d + 16, tema); v.setUint32(d + 20, sons ? 0 : 1); v.setUint32(d + 24, idioma); v.setUint32(d + 12, soma(v, d));
  return r;
}
