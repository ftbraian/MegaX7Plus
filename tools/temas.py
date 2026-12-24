"""Desenha os temas e gera src/temas.bin. Uso: temas.py   (o .bin ja fica pronto no projeto)
Formato, tudo em u16 big-endian: quantidade de temas, de letras com acento; por tema, inicio u32; letras (32 bytes cada, em branco: patch.py as desenha a partir da fonte do MEGAOS.bin de quem monta). Tema: blocos, barra, 4 icones (pasta, jogo, sms, 32x),
cor 15 das paletas 0 e 1, cores 1-14 da paleta 2, cores da janela (corpo, titulo, borda), mapa 40x28, blocos de 32 bytes (vao para a VRAM a partir de 0x190)."""
import math, os, random, struct
from textos import ACENTOS
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T0, MAXT = 0x190, 0x500 - 0x190
PRETO = 1                # cor 1 de cada tema; quase preta
B4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
ICO = ['........ .###.... .####### .####### .####### .####### .####### ........',   # pasta
       '........ .######. .#....#. .#....#. .######. .######. ..####.. ........',   # cartucho
       '........ .#####.. .#...#.. .#...#.. .#####.. .#####.. .#####.. ........',   # cartao de Master System
       '........ ..####.. .######. .#.##.#. .######. .######. ..#..#.. ........']   # 32X
PLACA = ['eee', 'c86', '048', '4ae']       # cores 11 a 14: branco, ceu, terra e ouro do cromado, iguais em todos os temas
def placa(p, txt='MEGA X7 PLUS', x0=94, x1=226, y0=1, y1=22):    # a placa do site (tools/placa.py) refeita ponto a ponto; cor 1 = preto
    B, CEU, TERRA, OURO = 11, 12, 13, 14; m = (y0 + y1) // 2
    dentro = lambda x, y, k: (d := min(y - y0, y1 - y)) >= k and min(x - x0, x1 - x) >= k + max(0, 7 - d)      # k = distancia da borda; cantos cortados
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if not dentro(x, y, 0): continue
            p[y][x] = PRETO if dentro(x, y, 3) else B if not dentro(x, y, 1) else (CEU if y < m else TERRA if y == m else OURO)
    E = 8; f = ImageFont.truetype(R + '/docs/site/archivo.woff2', 16 * E); f.set_variation_by_axes([900, 100]); a, b, c, d = f.getbbox(txt); alt, larg = 11, x1 - x0 - 17
    i = Image.new('L', (c - a, d - b)); ImageDraw.Draw(i).text((-a, -b), txt, 255, font=f); i = i.resize((larg * E, alt * E), Image.LANCZOS); g = Image.new('L', ((larg + 2) * E, alt * E))
    for y in range(alt * E): g.paste(i.crop((0, y, larg * E, y + 1)), ((alt * E - y) * 2 * E // (alt * E), y))                                    # letras inclinadas
    g = g.resize((larg + 2, alt), Image.BOX); lx, ly = (x0 + x1 - larg - 1) // 2, m - alt // 2; cor = [B, CEU, CEU, CEU, B, TERRA, TERRA, OURO, OURO, OURO, B]
    for y in range(alt):
        for x in range(larg + 2):
            if g.getpixel((x, y)) > 118: p[ly + y][lx + x] = cor[y]
def degrade(n, y0, y1):
    p = []
    for y in range(224):
        t = max(0, min(.999, (y - y0) / (y1 - y0))) * (n - 1); p.append([1 + int(t) + (1 if t % 1 * 16 > B4[y & 3][x & 3] + .5 else 0) for x in range(320)])
    return p
def noite():
    cor = ['000', '200', '400', '600', '820', 'a40', 'ea6', 'c84', 'a24', '4ce', *PLACA]; p = degrade(6, 20, 224); r = random.Random(7)
    for _ in range(26):
        x, y = r.randrange(4, 316), r.randrange(30, 186); p[y][x] = 7
        if r.random() < .35:
            for d in (-1, 1): p[y][x + d] = p[y + d][x] = 8
    for y in range(193, 224): p[y] = [1 + (1 if B4[y & 3][x & 3] > 9 else 0) for x in range(320)]   # faixa escura do rodape
    p[191] = [9] * 320; placa(p); return cor, p, 9, 10, 'ccc', '6ee', ('400', 'a24', 'ea6')
def poente():
    cor = ['000', '202', '404', '406', '208', '42a', '048', '624', 'a08', '2ae', *PLACA]; p = degrade(6, 20, 224)
    for y in range(92, 150):       # sol a direita, atras da capa, para nao atrapalhar os nomes
        w = int(math.sqrt(max(0, 58 ** 2 - (150 - y) ** 2)))
        if y > 112 and (y - 112) % 9 < 3: continue
        for x in range(250 - w, 250 + w): p[y][x] = 7
    for y in range(150, 224): p[y] = [1] * 320                                     # chao em grade
    for k in range(7): p[150 + int(40 * (k / 6) ** 2)] = [8] * 320
    for k in range(-14, 15):
        for y in range(150, 191):
            x = int(160 + k * (10 + (y - 150) * .8))
            if 0 <= x < 320: p[y][x] = 8
    p[191] = [9] * 320; placa(p); return cor, p, 9, 10, 'ccc', '6ee', ('202', 'a08', '2ae')
def colinas():
    cor = ['200', '400', '420', '440', '642', '664', '240', '020', '260', '4ea', *PLACA]; p = degrade(6, 20, 224); r = random.Random(3)
    for _ in range(16): p[r.randrange(28, 110)][r.randrange(320)] = 6
    for x in range(320):
        a = int(150 + 14 * math.sin(x / 38) + 6 * math.sin(x / 13)); b = int(178 + 9 * math.sin(x / 27 + 2))
        for y in range(a, 224): p[y][x] = 7
        for y in range(b, 224): p[y][x] = 8
    p[191] = [9] * 320; placa(p); return cor, p, 9, 10, 'ccc', '6ee', ('220', '260', '4ea')
def bloco(l): return b''.join(bytes(a << 4 | b for a, b in zip(x[::2], x[1::2])) for x in l)
def monta(cor, p, barra, ico, c0, c1, jan):
    assert all(c in '02468ace' for x in [*cor, c0, c1, *jan] for c in x), 'o Mega Drive so tem niveis pares: 0 2 4 6 8 a c e'
    assert len(cor) <= 14; bs = {}; at = lambda b: 0x4000 | T0 + bs.setdefault(b, len(bs))
    mapa = [at(bloco([p[cy * 8 + k][cx * 8:cx * 8 + 8] for k in range(8)])) for cy in range(28) for cx in range(40)]
    bar = at(bloco([[barra] * 8] * 8)); ic = [at(bloco([[ico if c == '#' else 0 for c in l] for l in s.split()])) for s in ICO]
    assert len(bs) <= MAXT, 'imagem com detalhes demais: %d blocos de %d' % (len(bs), MAXT); print(len(bs), 'blocos de', MAXT)
    w = [len(bs), bar, *ic, int(c0, 16), int(c1, 16), *[int(c, 16) for c in cor + ['000'] * (14 - len(cor))], *[int(c, 16) for c in jan], *mapa]
    return struct.pack('>%dH' % len(w), *w) + b''.join(bs)
if __name__ == '__main__':
    # mesma ordem dos nomes em src/troca.h
    t = [monta(*f()) for f in (noite, poente, colinas)]; l = bytes(32 * len(ACENTOS)); o = struct.pack('>HH', len(t), len(ACENTOS)); i = len(o) + 4 * len(t) + len(l)
    for x in t: o += struct.pack('>I', i); i += len(x)
    open(R + '/src/temas.bin', 'wb').write(o + l + b''.join(t)); print('src/temas.bin', i, 'bytes')
