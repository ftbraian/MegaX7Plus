// Worker: baixa (ou recebe) uma imagem e a converte para o formato das capas ou, com foto = true, das fichas (20 x 14 blocos, tela inteira). Espelha encode() de tools/capas.py.
let PW, PH, TW, N;      // tamanho em pontos, blocos por linha e total de blocos
const WT = [.55, .8, .4], BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map(x => x / 16 - .47);

// a capa como uma caixa em pe, vista de lado: desenho nosso, com a imagem na frente e o nome do jogo na lombada
function caixa3d(x, im, nome) {
  let sx = 0, sy = 0, sw = im.width, sh = im.height, r = sw / sh / .914; const c = new OffscreenCanvas(sw, sh).getContext('2d', { willReadFrequently: true }); c.drawImage(im, 0, 0); const d = c.getImageData(0, 0, sw, sh).data;
  if (sw === 128 && sh === 168) {      // capa que ja estava no cartao: tira as faixas pretas postas para completar o tamanho
    const preta = (x0, y0, w, h) => { for (let b = y0; b < y0 + h; b++) for (let a = x0; a < x0 + w; a++) { const k = (b * sw + a) * 4; if (d[k] + d[k + 1] + d[k + 2] > 30) return false; } return true; };
    while (sy < 50 && preta(0, sy, 128, 1) && preta(0, 167 - sy, 128, 1)) sy++; while (sx < 40 && preta(sx, 0, 1, 168) && preta(127 - sx, 0, 1, 168)) sx++;
    sw -= 2 * sx; sh -= 2 * sy; r = sw / sh;
  }
  const L = 18; let F = 108, H = Math.round(F / r); if (H > 150) { H = 150; F = Math.round(H * r); }      // lombada, frente e altura da quina
  const x0 = (128 - L - F) >> 1, q = x0 + L, meio = 89, fim = .925, fora = .945, alto = a => a < q ? H * (fora + (1 - fora) * (a - x0) / L) : H * (1 - (1 - fim) * (a - q) / F);
  // cor da lombada: a da faixa esquerda da imagem, onde as caixas costumam ter a cor da serie
  const m = [0, 0, 0]; let n = 0; for (let b = sy; b < sy + sh; b += 2) for (let a = sx; a < sx + Math.max(2, sw * .06); a++) { const k = (b * im.width + a) * 4; m[0] += d[k]; m[1] += d[k + 1]; m[2] += d[k + 2]; n++; }
  const cor = m.map(v => Math.max(46, v / n)), lomb = new OffscreenCanvas(L * 4, H * 4), l = lomb.getContext('2d'); l.fillStyle = `rgb(${cor})`; l.fillRect(0, 0, L * 4, H * 4);
  if (nome) {
    const claro = .3 * cor[0] + .59 * cor[1] + .11 * cor[2] > 130; l.fillStyle = claro ? '#101010' : '#fff'; l.textBaseline = 'middle'; l.textAlign = 'center'; l.translate(L * 2, H * 2); l.rotate(Math.PI / 2);
    let t = 46; do l.font = `700 ${t}px Arial, Helvetica, sans-serif`; while (l.measureText(nome).width > H * 3.6 && --t > 30); l.fillText(nome, 0, 2, H * 3.6);
  }
  const topo = a => meio - alto(a) / 2;
  x.fillStyle = '#26272b'; x.beginPath(); const A = q + F * .22, B = q + F * .68; x.moveTo(A, topo(A)); x.lineTo(A + 1, topo(A) - 11); x.lineTo(B, topo(B) - 10); x.lineTo(B + 1, topo(B)); x.fill();      // aba de pendurar
  x.fillStyle = '#000'; x.beginPath(); x.roundRect((A + B) / 2 - 11, topo((A + B) / 2) - 5, 22, 5, 2); x.fill();
  for (let a = x0; a < q + F; a++) {
    const h = alto(a + .5), y = meio - h / 2; x.fillStyle = a < q ? '#1a1b1e' : '#303136'; x.fillRect(a, y - 2, 1, h + 4);      // plastico preto em volta
    if (a < q) x.drawImage(lomb, (a - x0) * 4, 0, 4, H * 4, a, y, 1, h); else x.drawImage(im, sx + (a - q) * sw / F, sy, sw / F, sh, a, y, 1, h);
  }
  const luz = (a, b, ps) => { const g = x.createLinearGradient(a, 0, b, 0); ps.forEach(([p, c]) => g.addColorStop(p, c)); x.fillStyle = g; x.fillRect(a, 0, b - a, 168); };
  x.save(); x.beginPath(); [[x0, -1], [q, -1], [q + F, -1], [q + F, 1], [q, 1], [x0, 1]].forEach(([a, l]) => x.lineTo(a, meio + l * alto(a) / 2)); x.clip();      // a luz fica so na caixa
  luz(x0, q, [[0, '#0007'], [.5, '#0004'], [1, '#0001']]); luz(q, q + 7, [[0, '#fff7'], [.35, '#fff3'], [1, '#fff0']]); luz(q + F * .8, q + F, [[0, '#0000'], [1, '#0004']]); x.restore();
}
function encaixar(im, foto, caixa, nome) {
  [PW, PH] = foto ? [160, 112] : [128, 168]; TW = PW / 8; N = TW * PH / 8;
  const r = im.width / im.height / .914;       // o pixel do Mega Drive na TV e mais estreito
  let w = PW, h = Math.round(PW / r);
  if (h > PH) { w = Math.round(PH * r); h = PH; }
  if (Math.abs(w - PW) <= 10) w = PW;
  if (Math.abs(h - PH) <= 12) h = PH;
  if (foto) { w = PW; h = PH; }
  w = Math.max(w, 1); h = Math.max(h, 1);
  const x = new OffscreenCanvas(PW, PH).getContext('2d', { willReadFrequently: true });
  x.fillRect(0, 0, PW, PH); x.imageSmoothingQuality = 'high'; if (caixa) caixa3d(x, im, nome); else x.drawImage(im, (PW - w) >> 1, (PH - h) >> 1, w, h);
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
onmessage = async ({ data: { id, url, arquivo, foto, caixa, nome, propria } }) => {
  try {
    if (url) {
      const r = await fetch(url, { signal: AbortSignal.timeout(60000), referrerPolicy: 'no-referrer' });
      if (r.status === 429 || r.status === 403) return postMessage({ id, limite: +r.headers.get('retry-after') || 60 });
      if (!r.ok) throw new Error('resposta ' + r.status);
      arquivo = await r.blob();
    }
    const im = await createImageBitmap(arquivo), capa = codificar(encaixar(im, foto, caixa, nome)); im.close(); if (!foto) { capa[60] = caixa ? 1 : 0; capa[61] = propria ? 1 : 0; }      // marcas do site; o menu nao le estes bytes
    postMessage({ id, capa }, [capa.buffer]);
  } catch (e) { postMessage({ id, erro: String(e.message || e) }); }
};
