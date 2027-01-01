// Tema com a imagem da pessoa: TEMA.DAT, no formato de tools/temas.py, lido por src/tema.h. Cores em niveis de 0 a 7, como no console
import { BASE } from './idioma.js';
const L = 320, A = 224, T0 = 0x190, CAB = 2290, MAX = 560, BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map(x => x / 16 - .47);
const PRETO = 1, BARRA = 9, ICONE = 10, WT = [.55, .8, .4];
// pasta, cartucho, cartao e 32X: os mesmos icones dos outros temas
const ICONES = ['........ .###.... .####### .####### .####### .####### .####### ........', '........ .######. .#....#. .#....#. .######. .######. ..####.. ........', '........ .#####.. .#...#.. .#...#.. .#####.. .#####.. .#####.. ........', '........ ..####.. .######. .#.##.#. .######. .######. ..#..#.. ........'];
const cor = ([r, g, b]) => b << 9 | g << 5 | r << 1, niveis = w => [w >> 1 & 7, w >> 5 & 7, w >> 9 & 7];
let placaP;
const suave = t => { t = Math.min(1, Math.max(0, t)); return t * t * (3 - 2 * t); };
const placa = () => placaP ??= fetch(BASE + 'site/placa.json').then(r => r.json()).catch(e => { placaP = null; throw e; });
function encaixar(im) {      // enche a tela, cortando as sobras; na TV o ponto do Mega Drive e mais estreito
  const r = L * .914 / A, w = Math.min(im.width, im.height * r), h = w / r, c = document.createElement('canvas'); c.width = L; c.height = A;
  const x = c.getContext('2d', { willReadFrequently: true }); x.fillRect(0, 0, L, A); x.imageSmoothingQuality = 'high'; x.drawImage(im, (im.width - w) / 2, (im.height - h) / 2, w, h, 0, 0, L, A);
  return x.getImageData(0, 0, L, A).data;
}
const dist = (a, b) => ((a[0] - b[0]) * WT[0]) ** 2 + ((a[1] - b[1]) * WT[1]) ** 2 + ((a[2] - b[2]) * WT[2]) ** 2;
function grupos(ps, k) {      // k cores que resumem os pontos: comeca com pontos distantes entre si e ajusta pela media
  const c = [ps[0]]; while (c.length < k) { let m = -1, q = ps[0]; for (const p of ps) { const d = Math.min(...c.map(x => dist(p, x))); if (d > m) { m = d; q = p; } } c.push(q); }
  for (let t = 0; t < 10; t++) {
    const s = c.map(() => [0, 0, 0, 0]);
    for (const p of ps) { let m = Infinity, j = 0; c.forEach((x, i) => { const d = dist(p, x); if (d < m) { m = d; j = i; } }); const q = s[j]; q[0] += p[0]; q[1] += p[1]; q[2] += p[2]; q[3]++; }
    s.forEach((q, j) => { if (q[3]) c[j] = [q[0] / q[3], q[1] / q[3], q[2] / q[3]]; });
  }
  return c;
}
function corDaBarra(cs) {      // a cor mais viva da imagem, escura o bastante para o texto branco
  const viva = c => Math.max(...c) - Math.min(...c), c = cs.reduce((a, b) => viva(b) > viva(a) ? b : a); if (viva(c) < 1.2) return [5, 0, 0];
  const m = Math.min(...c), p = c.map(v => Math.max(0, v - m * .7)), k = Math.min(5 / Math.max(...p), 2.4 / (.3 * p[0] + .59 * p[1] + .11 * p[2])); return p.map(v => Math.round(v * k));
}
// imagem com detalhes demais: troca os blocos mais parecidos por um so, ate caber. Os de fixos (placa, barra, icones) nao mudam
function juntar(lista, mapa, pal, fixos, max) {
  const n = lista.length, pai = Array.from({ length: n }, (_, i) => i), raiz = i => { while (pai[i] !== i) i = pai[i]; return i; }; let sobra = n - max;
  if (sobra > 0) {
    // resumo de cada bloco: a cor media de cada quarto
    const r = lista.map(b => { const q = new Float32Array(12); for (let i = 0; i < 64; i++) { const c = pal[(i & 1 ? b[i >> 1] & 15 : b[i >> 1] >> 4) - 1] ?? pal[0], k = ((i >> 5) * 2 + (i >> 2 & 1)) * 3; for (let j = 0; j < 3; j++) q[k + j] += c[j] * WT[j] / 16; } return q; });
    const livres = pai.filter(i => !fixos.has(i)), pares = [];
    livres.forEach((a, x) => { for (let y = x + 1; y < livres.length; y++) { const b = livres[y]; let d = 0; for (let k = 0; k < 12; k++) d += (r[a][k] - r[b][k]) ** 2; pares.push([d, a, b]); } });
    pares.sort((a, b) => a[0] - b[0]); for (const [, a, b] of pares) { if (sobra <= 0) break; const x = raiz(a), y = raiz(b); if (x !== y) { pai[y] = x; sobra--; } }
  }
  const nova = [], de = []; lista.forEach((b, i) => { if (raiz(i) === i) { de[i] = nova.length; nova.push(b); } }); lista.forEach((_, i) => { de[i] = de[raiz(i)]; }); nova.de = de; return nova;
}
export async function criarTema(arquivo) {
  const [im, pl] = await Promise.all([createImageBitmap(arquivo), placa()]), px = encaixar(im); im.close();
  const em = (x, y) => { const i = (y * L + x) * 4, k = (.28 + .57 * suave((x - 150) / 76)) / 36.43; return [px[i] * k, px[i + 1] * k, px[i + 2] * k]; };      // escura atras dos textos, clareando aos poucos ate a direita
  const ps = [], direita = []; for (let y = 24; y < 191; y += 2) for (let x = 8; x < 312; x += 2) { const p = em(x, y); ps.push(p); if (x >= 184) direita.push(p); }
  const redonda = c => c.map(v => Math.min(7, Math.max(0, Math.round(v)))), barra = corDaBarra(grupos(direita, 6)), pal = [[0, 0, 0], ...grupos(ps, 7).map(redonda), barra, [7, 5, 2], ...pl.cores.map(c => niveis(parseInt(c, 16)))];
  const usa = pal.map((c, i) => [c, i + 1]).filter(([, i]) => i !== BARRA && i !== ICONE), perto = p => { let m = Infinity, k = 1; for (const [c, i] of usa) { const d = dist(p, c); if (d < m) { m = d; k = i; } } return k; };
  const tela = new Uint8Array(L * A).fill(PRETO); pl.pontos.forEach((l, y) => [...l].forEach((c, x) => { tela[y * L + 88 + x] = parseInt(c, 16); }));
  for (let y = 24; y < 191; y++) for (let x = 8; x < 312; x++) { const b = BAYER[(y & 3) * 4 + (x & 3)] * .8, p = em(x, y); tela[y * L + x] = perto(p.map(v => Math.min(7, Math.max(0, v + b)))); }
  tela.fill(BARRA, 191 * L, 192 * L);
  const blocos = new Map(); let lista = []; const por = b => { const k = b.join(); if (!blocos.has(k)) { blocos.set(k, lista.length); lista.push(b); } return 0x4000 | T0 + blocos.get(k); };
  const mapa = []; for (let y = 0; y < 28; y++) for (let x = 0; x < 40; x++) { const b = new Uint8Array(32); for (let i = 0; i < 64; i++) b[i >> 1] |= tela[(y * 8 + (i >> 3)) * L + x * 8 + (i & 7)] << (i & 1 ? 0 : 4); mapa.push(por(b)); }
  const bar = por(new Uint8Array(32).fill(BARRA * 17)), ic = ICONES.map(s => { const b = new Uint8Array(32); [...s.replaceAll(' ', '')].forEach((c, i) => { if (c === '#') b[i >> 1] |= ICONE << (i & 1 ? 0 : 4); }); return por(b); });
  lista = juntar(lista, mapa, pal, new Set([bar, ...ic, ...mapa.slice(0, 120)].map(m => (m & 0x7FF) - T0)), MAX); const novo = m => 0x4000 | T0 + lista.de[(m & 0x7FF) - T0];
  const w = [lista.length, novo(bar), ...ic.map(novo), 0xCCC, 0x6EE, ...pal.map(cor), 0x222, cor(barra), 0xAAA, ...mapa.map(novo)], n = Math.ceil((512 + CAB + lista.length * 32) / 512), r = new Uint8Array(n * 512), v = new DataView(r.buffer);
  v.setUint32(0, 0x4D44544D); v.setUint16(4, 1); w.forEach((x, i) => v.setUint16(512 + i * 2, x)); lista.forEach((b, i) => r.set(b, 512 + CAB + i * 32)); return r;
}
export function temaServe(b) {
  if (b.length < 512 + CAB || b.length > 64 * 512) return false; const v = new DataView(b.buffer, b.byteOffset, b.byteLength), n = v.getUint16(512); return v.getUint32(0) === 0x4D44544D && n <= MAX && b.length >= 512 + CAB + n * 32;
}
export function desenharTema(b, canvas) {      // como o console mostra, com a barra na segunda linha da lista
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength), u = i => v.getUint16(512 + i * 2), x = canvas.getContext('2d'); canvas.width = L; canvas.height = A; const im = x.createImageData(L, A);
  const pal = Array.from({ length: 14 }, (_, i) => niveis(u(8 + i)).map(n => n * 36.43));
  for (let t = 0; t < 1120; t++) {
    const cx = t % 40, cy = t / 40 | 0, m = cy === 5 && cx < 23 ? u(1) : u(25 + t), o = 512 + CAB + ((m & 0x7FF) - T0) * 32;
    for (let p = 0; p < 64; p++) { const q = b[o + (p >> 1)], [r, g, a] = pal[(p & 1 ? q & 15 : q >> 4) - 1] ?? [0, 0, 0]; im.data.set([r, g, a, 255], ((cy * 8 + (p >> 3)) * L + cx * 8 + (p & 7)) * 4); }
  }
  x.putImageData(im, 0, 0);
}
