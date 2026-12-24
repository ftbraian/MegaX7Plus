#!/usr/bin/env python3
"""Cria o COVERS.DAT do menu com capas do Mega X7 Ultra.

  python3 capas.py PASTA_DAS_IMAGENS COVERS.DAT

Se o COVERS.DAT ja existe, as imagens novas entram nele e as outras capas ficam.
Cada imagem (png, jpg, webp) deve ter o mesmo nome do jogo, sem a extensao.
Precisa de Python 3 e do Pillow (pip install pillow numpy)."""
import os, struct, sys
import numpy as np
from PIL import Image
W, H, SECT = 16, 21, 22          # capa em blocos de 8x8; setores por capa

def fnv(name):
    h = 0x811C9DC5
    for c in name.lower().encode('ascii', 'ignore'):
        if chr(c).isalnum(): h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return h or 1

def fit(im):
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, (0, 0, 0, 255)); im = Image.alpha_composite(bg, im)
    im = im.convert('RGB'); PW, PH = W * 8, H * 8
    # pixel do Mega Drive (320 de largura) em TV 4:3 e mais estreito: 0,914
    r = im.width / im.height / 0.914; w, h = PW, round(PW / r)
    if h > PH: w, h = round(PH * r), PH
    if abs(w - PW) <= 10: w = PW
    if abs(h - PH) <= 12: h = PH
    im = im.resize((max(w, 1), max(h, 1)), Image.LANCZOS); o = Image.new('RGB', (PW, PH)); o.paste(im, ((PW - w) // 2, (PH - h) // 2)); return o

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .47
WT = np.array([.55, .8, .4])     # peso de cada cor para o olho

def kmeans(px, k, seed=None, it=10):
    if seed is None:
        q = Image.fromarray(np.clip(px * 36.43, 0, 255).astype('uint8').reshape(-1, 1, 3)).quantize(k, Image.MEDIANCUT)
        p = (q.getpalette() or [])[:k * 3]; p += [0] * (k * 3 - len(p)); seed = np.array(p, float).reshape(-1, 3) / 36.43
    c = seed.copy()
    for _ in range(it):
        a = ((((px[:, None] - c[None]) * WT) ** 2).sum(2)).argmin(1)
        for i in range(k):
            m = a == i
            if m.any(): c[i] = px[m].mean(0)
    return c

def encode(im, W=W, H=H, fit=fit):
    a = np.asarray(fit(im)).astype(float) / 36.43                          # 0..7
    t = a.reshape(H, 8, W, 8, 3).transpose(0, 2, 1, 3, 4).reshape(W * H, 64, 3)
    mean = t.mean(1); order = np.argsort(mean @ np.array([1, .3, -1.]))    # separa blocos quentes e frios
    g = np.zeros(W * H, int); g[order[len(order) // 2:]] = 1; pal = [None, None]
    z = np.zeros((1, 3))
    for r in range(5):
        for k, n in ((0, 14), (1, 15)):
            px = t[g == k].reshape(-1, 3)
            if len(px): pal[k] = kmeans(px[::3], n, None if pal[k] is None else pal[k], 8)
            elif pal[k] is None: pal[k] = np.zeros((n, 3))
        e = [(((t[:, :, None] - np.vstack([z, p])[None, None]) * WT) ** 2).sum(3).min(2).sum(1) for p in pal]
        g = (e[1] < e[0]).astype(int)
    pal = [np.clip(np.rint(p), 0, 7) for p in pal]
    d = np.clip(a + np.tile(BAYER, (H * 2, W * 2))[:, :, None] * .75, 0, 7)
    td = d.reshape(H, 8, W, 8, 3).transpose(0, 2, 1, 3, 4).reshape(W * H, 64, 3)
    ix = np.zeros((W * H, 64), int)
    for k in (0, 1):
        m = g == k
        if m.any(): ix[m] = (((td[m][:, :, None] - np.vstack([z, pal[k]])[None, None]) * WT) ** 2).sum(3).argmin(2)
    md = lambda c: int(c[2]) << 9 | int(c[1]) << 5 | int(c[0]) << 1
    head = b''.join(struct.pack('>H', md(c)) for p in pal for c in p).ljust(64, b'\0') + bytes(g.tolist())
    tiles = (ix[:, 0::2] << 4 | ix[:, 1::2]).astype('uint8').tobytes()
    return head.ljust(512, b'\0') + tiles

def unpack(path):
    d = open(path, 'rb').read(); v, n, sect, s = struct.unpack('>HHHH', d[4:12])
    if d[:4] != b'MDCV' or v != 1 or sect != SECT: sys.exit('COVERS.DAT desconhecido')
    b = 512 * (1 + s); return {h: d[b + i * SECT * 512:b + (i + 1) * SECT * 512] for i, h in enumerate(struct.unpack('>%dI' % n, d[512:512 + 4 * n]))}

def pack(items, out):
    items = sorted(items.items()); n = len(items); idx = b''.join(struct.pack('>I', h) for h, _ in items)
    s = (len(idx) + 511) // 512
    if not n or s > 56: sys.exit('numero de capas invalido: %d (maximo 7168)' % n)
    with open(out, 'wb') as f:
        f.write((b'MDCV' + struct.pack('>HHHH', 1, n, SECT, s)).ljust(512, b'\0')); f.write(idx.ljust(s * 512, b'\xff'))
        for _, c in items: f.write(c)

if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    it = unpack(sys.argv[2]) if os.path.exists(sys.argv[2]) else {}; novas = 0
    for root, _, fs in os.walk(sys.argv[1]):
        for f in sorted(fs):
            n, x = os.path.splitext(f)
            if x.lower() in ('.png', '.jpg', '.jpeg', '.webp') and not f.startswith('.'):
                try:
                    c = encode(Image.open(os.path.join(root, f))); h = fnv(n); it[h] = c; novas += 1
                    for k in (0x534D5321, 0x33325821):   # mesmo nome no Master System ou 32X
                        if h ^ k in it: it[h ^ k] = c
                except Exception as e: print('pulei', f, e)
    pack(it, sys.argv[2]); print(novas, 'imagens novas;', len(it), 'capas em', sys.argv[2])
