// Worker: baixa (ou recebe) uma imagem e a converte para o formato das capas ou, com foto = true, das fichas (20 x 14 blocos, tela inteira). Espelha encode() de tools/capas.py.
let PW, PH, TW, N;      // tamanho em pontos, blocos por linha e total de blocos
const WT = [.55, .8, .4], BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map(x => x / 16 - .47);

function encaixar(im, foto) {
  [PW, PH] = foto ? [160, 112] : [128, 168]; TW = PW / 8; N = TW * PH / 8;
  const r = im.width / im.height / .914;       // o pixel do Mega Drive na TV e mais estreito
  let w = PW, h = Math.round(PW / r);
  if (h > PH) { w = Math.round(PH * r); h = PH; }
  if (Math.abs(w - PW) <= 10) w = PW;
  if (Math.abs(h - PH) <= 12) h = PH;
  if (foto) { w = PW; h = PH; }
  w = Math.max(w, 1); h = Math.max(h, 1);
  const x = new OffscreenCanvas(PW, PH).getContext('2d', { willReadFrequently: true });
  x.fillRect(0, 0, PW, PH); x.imageSmoothingQuality = 'high'; x.drawImage(im, (PW - w) >> 1, (PH - h) >> 1, w, h);
  return x.getImageData(0, 0, PW, PH).data;
}
const dist = (p, i, c) => { const a = (p[i] - c[0]) * WT[0], b = (p[i + 1] - c[1]) * WT[1], d = (p[i + 2] - c[2]) * WT[2]; return a * a + b * b + d * d; };
function perto(p, i, cs) { let m = Infinity, k = 0; for (let j = 0; j < cs.length; j++) { const d = dist(p, i, cs[j]); if (d < m) { m = d; k = j; } } return [k, m]; }
const media = (p, ix) => { const s = [0, 0, 0]; for (const i of ix) for (let c = 0; c < 3; c++) s[c] += p[i + c]; return s.map(v => v / ix.length); };
function sementes(p, ix, k) {                   // corte pela mediana
  const faixa = b => { const f = [0, 1, 2].map(c => { let a = 9, z = -9; for (const i of b) { const v = p[i + c]; if (v < a) a = v; if (v > z) z = v; } return z - a; }), c = f.indexOf(Math.max(...f)); return { b, c, f: f[c] }; };
  const cx = [faixa(ix)];
  while (cx.length < k) {
    let m = -1, q = 0; cx.forEach((x, i) => { const v = x.f * x.b.length; if (v > q && x.b.length > 1) { q = v; m = i; } }); if (m < 0) break;
    const { b, c } = cx[m], o = b.slice().sort((x, y) => p[x + c] - p[y + c]), n = o.length >> 1; cx.splice(m, 1, faixa(o.slice(0, n)), faixa(o.slice(n)));
  }
  const r = cx.map(x => media(p, x.b)); while (r.length < k) r.push([0, 0, 0]); return r;
}
function kmeans(p, ix, k, c) {
  c = c ? c.map(x => x.slice()) : sementes(p, ix, k);
  for (let t = 0; t < 8; t++) {
    const s = c.map(() => [0, 0, 0, 0]);
    for (const i of ix) { const q = s[perto(p, i, c)[0]]; q[0] += p[i]; q[1] += p[i + 1]; q[2] += p[i + 2]; q[3]++; }
    s.forEach((q, j) => { if (q[3]) c[j] = [q[0] / q[3], q[1] / q[3], q[2] / q[3]]; });
  }
  return c;
}
function codificar(px) {
  const a = new Float32Array(PW * PH * 3), blocos = [];
  for (let i = 0; i < PW * PH; i++) for (let c = 0; c < 3; c++) a[i * 3 + c] = px[i * 4 + c] / 36.43;
  for (let t = 0; t < N; t++) { const b = []; for (let p = 0; p < 64; p++) b.push((((t / TW | 0) * 8 + (p >> 3)) * PW + t % TW * 8 + (p & 7)) * 3); blocos.push(b); }
  const calor = blocos.map(b => { const m = media(a, b); return m[0] + .3 * m[1] - m[2]; }), ordem = [...blocos.keys()].sort((x, y) => calor[x] - calor[y]);
  const g = new Uint8Array(N); ordem.slice(N >> 1).forEach(t => g[t] = 1);
  let pal = [null, null];
  for (let r = 0; r < 5; r++) {
    [14, 15].forEach((n, k) => {
      const ix = []; let q = 0; blocos.forEach((b, t) => { if (g[t] === k) for (const i of b) if (q++ % 3 === 0) ix.push(i); });
      if (ix.length) pal[k] = kmeans(a, ix, n, pal[k]); else pal[k] ??= Array.from({ length: n }, () => [0, 0, 0]);
    });
    const z = pal.map(p => [[0, 0, 0], ...p]);
    blocos.forEach((b, t) => { let e = 0; for (const i of b) e += perto(a, i, z[0])[1] - perto(a, i, z[1])[1]; g[t] = e > 0 ? 1 : 0; });
  }
  pal = pal.map(p => p.map(c => c.map(v => Math.min(7, Math.max(0, Math.round(v))))));
  const z = pal.map(p => [[0, 0, 0], ...p]), d = new Float32Array(a.length), out = new Uint8Array(Math.ceil(1 + N / 16) * 512), v = new DataView(out.buffer);
  for (let i = 0; i < PW * PH; i++) { const b = BAYER[(i / PW | 0) % 4 * 4 + i % PW % 4] * .75; for (let c = 0; c < 3; c++) d[i * 3 + c] = Math.min(7, Math.max(0, a[i * 3 + c] + b)); }
  pal.flat().forEach((c, i) => v.setUint16(i * 2, c[2] << 9 | c[1] << 5 | c[0] << 1)); out.set(g, 64);
  blocos.forEach((b, t) => b.forEach((i, p) => { out[512 + t * 32 + (p >> 1)] |= perto(d, i, z[g[t]])[0] << (p & 1 ? 0 : 4); }));
  return out;
}
onmessage = async ({ data: { id, url, arquivo, foto } }) => {
  try {
    if (url) {
      const r = await fetch(url, { signal: AbortSignal.timeout(60000), referrerPolicy: 'no-referrer' });
      if (r.status === 429 || r.status === 403) return postMessage({ id, limite: +r.headers.get('retry-after') || 60 });
      if (!r.ok) throw new Error('resposta ' + r.status);
      arquivo = await r.blob();
    }
    const im = await createImageBitmap(arquivo), capa = codificar(encaixar(im, foto)); im.close();
    postMessage({ id, capa }, [capa.buffer]);
  } catch (e) { postMessage({ id, erro: String(e.message || e) }); }
};
