// Regras do menu, sem interface: nomes, capas e montagem do MEGAOS.bin. Espelha tools/capas.py e tools/baixar_capas.py.
export const CAPA = 22 * 512, MAX_CAPAS = 7168;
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
    for (const [k, r] of Object.entries(dados)) {
      const exata = new Map(), porTitulo = new Map();
      const itens = r.itens.map(([nome, kb, alvo]) => ({
        nome, kb, sistema: k, busca: nome.toLowerCase(),
        url: `https://raw.githubusercontent.com/libretro-thumbnails/${r.repo}/${r.commit}/Named_Boxarts/${encodeURIComponent(alvo ?? nome)}.png`
      }));
      for (const it of itens) {
        exata.set(limpa(it.nome), it);
        const t = titulo(it.nome); porTitulo.has(t) ? porTitulo.get(t).push(it) : porTitulo.set(t, [it]);
      }
      this.s[k] = { itens, exata, porTitulo };
    }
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

// ---- COVERS.DAT
export function lerCapas(b) {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength), m = new Map();
  if (b.length < 512 || v.getUint32(0) !== 0x4D444356 || v.getUint16(4) !== 1 || v.getUint16(8) !== 22) throw new Error('O COVERS.DAT do cartão está em um formato desconhecido.');
  const n = v.getUint16(6), ini = 512 * (1 + v.getUint16(10));
  if (b.length < ini + n * CAPA) throw new Error('O COVERS.DAT do cartão está incompleto.');
  for (let i = 0; i < n; i++) m.set(v.getUint32(512 + 4 * i), b.subarray(ini + i * CAPA, ini + (i + 1) * CAPA));
  return m;
}
export function gravarCapas(m) {
  const k = [...m.keys()].sort((a, b) => a - b), s = Math.ceil(k.length * 4 / 512);
  if (!k.length || k.length > MAX_CAPAS) throw new Error(`O menu aceita de 1 a ${MAX_CAPAS} capas; aqui há ${k.length}.`);
  const b = new Uint8Array(512 * (1 + s) + k.length * CAPA), v = new DataView(b.buffer);
  v.setUint32(0, 0x4D444356); [1, k.length, 22, s].forEach((x, i) => v.setUint16(4 + 2 * i, x)); b.fill(255, 512, 512 * (1 + s));
  k.forEach((h, i) => { v.setUint32(512 + 4 * i, h); b.set(m.get(h), 512 * (1 + s) + i * CAPA); });
  return b;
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

// ---- MEGAOS.bin
export async function identificar(b, menu) {
  const h = await sha(b);
  if (h === menu.shaOriginal) return { tipo: 'original' };
  if (h === menu.shaNovo) return { tipo: 'atual', versao: menu.versao };
  if (menu.anteriores[h]) return { tipo: 'antigo', versao: menu.anteriores[h] };
  // carregador igual ao da versao compativel, e nosso codigo em 0x34000, que no original esta vazio
  return { tipo: b.length === menu.tamanho && await sha(b.subarray(0, 0x20400)) === menu.shaBase && [0, 16, 48, 64].every(i => b[0x34000 + i] | b[0x34001 + i]) ? 'antigo' : 'outro' };
}
export async function montar(orig, menu) {
  if (await sha(orig) !== menu.shaOriginal) throw new Error('Este não é o MEGAOS.bin original da versão suportada.');
  const b = orig.slice();
  for (const [a, t] of menu.trechos) b.set(Uint8Array.from(atob(t), c => c.charCodeAt(0)), a);
  for (const [d, s, n] of menu.copias) b.set(orig.subarray(s, s + n), d);
  if (await sha(b) !== menu.shaNovo) throw new Error('A montagem não conferiu. Nada foi gravado.');
  return b;
}
export function favoritosVazios() {
  const b = new Uint8Array(8192); for (let i = 0; i < 16; i++) b.set([77, 68, 70, 86], i * 512); return b;
}
