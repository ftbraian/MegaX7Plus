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
CEU, TERRA, OURO = 12, 13, 14
def placa(p, txt='MEGA X7 PLUS', x0=94, x1=226, y0=1, y1=22):    # a placa do site (tools/placa.py) refeita ponto a ponto; cor 1 = preto
    B = 11; m = (y0 + y1) // 2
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
def tela(fundo=1): i = Image.new('L', (320, 224), fundo); return i, ImageDraw.Draw(i)
def pontos(i): b = i.tobytes(); return [list(b[y * 320:y * 320 + 320]) for y in range(224)]
def recorte(p, caixa, dentro, cor):       # pinta com cor(x, y) os pontos da caixa em que dentro(x, y)
    for y in range(caixa[1], caixa[3]):
        for x in range(caixa[0], caixa[2]):
            if dentro(x, y): p[y][x] = cor(x, y)
MINI = {'P': '111101111100100', 'O': '111101101101111', 'W': '101101101111101', 'E': '111100110100111', 'R': '110101110101101', 'N': '111101101101101'}
def mini(p, t, x, y, c):
    for l in t:
        for k, b in enumerate(MINI.get(l, '0' * 15)):
            if b == '1': p[y + k // 3][x + k % 3] = c
        x += 4
# cores: 1 preto ou quase, 2 a 8 livres, 9 barra, 10 icones, 11 a 14 placa. A capa cobre x 184 a 311, y 24 a 191: ali so se ve o desenho nas pastas
def megax7():      # o site: quadriculado, plastico preto e o disco do console
    cor = ['000', '222', '444', '666', '888', 'ccc', '00e', '006', '00a', '4ae', *PLACA]; i, d = tela()
    for v in range(192, 320, 16): d.line((v, 24, v, 191), 3)
    for v in range(39, 191, 16): d.line((0, v, 319, v), 3)
    d.polygon([(-2, 23), (176, 23), (182, 29), (182, 193), (-2, 193)], 2, 4)
    cx, cy = 248, 107; o = lambda r, c: d.ellipse((cx - r, cy + 1 - r, cx + r - 1, cy + r), c)
    o(63, 1); o(62, 4); o(60, 2); o(53, 1); o(51, 3); o(50, 2)
    d.rounded_rectangle((208, 82, 287, 104), 11, 2, 4); d.rounded_rectangle((216, 87, 279, 99), 4, 1, 3); d.line((222, 93, 273, 93), 3)       # encaixe do cartucho
    p = pontos(i); recorte(p, (222, 137, 275, 160), lambda x, y: (x - cx) ** 2 + (y - cy) ** 2 < 49 ** 2, lambda x, y: 6)                       # etiqueta clara
    mini(p, 'POWER', 225, 142, 1); mini(p, 'ON', 264, 142, 1)
    recorte(p, (246, 140, 254, 150), lambda x, y: (x - 249.5) ** 2 + (y - 144) ** 2 < 14, lambda x, y: 7 if (x - 249.5) ** 2 + (y - 144) ** 2 < 6 else 8)
    for y in range(192, 224): p[y] = [1] * 320
    p[191] = [9] * 320; placa(p); return cor, p, 9, 10, 'ccc', '6ee', ('222', '008', 'aaa')
def hedgehog():    # colinas ao sol: ceu azul, mar, chao xadrez com grama, looping, palmeira e aneis
    cor = ['200', '600', '820', '024', '046', '082', '060', '424', 'a40', '0ce', *PLACA]; ceu = lambda x, y: 1 + int(t := max(0, min(1.999, (y - 20) / 46))) + (t % 1 * 16 > B4[y & 3][min(x & 7, 7 - (x & 7))] + .5)      # degrade simetrico
    p = [[ceu(x, y) for x in range(320)] for y in range(224)]
    for x in range(320):           # montanhas ao longe; repetem a cada 64 pontos para gastar poucos blocos
        k = x % 64; a = 118 + abs((k * 5 // 4) % 26 - 13) + (3 if k // 5 % 2 else 0)
        for y in range(a, 132): p[y][x] = 8
    for y in range(132, 153): p[y] = [9] * 320
    for x in range(320):           # brilho no mar
        for y, n, c in ((134, 32, 3), (138, 16, 3), (143, 32, CEU), (147, 16, 3)):
            if (x + y * 7) % n < (5 if c == CEU else 3): p[y][x] = c
    xadrez = lambda x, y: 4 + ((x // 16 + (y - 160) // 16) & 1)
    def chao(y0, x0=0, x1=320):
        for x in range(x0, x1):
            f = (6, 8, 9, 7, 5, 7, 8, 5)[x % 8]
            for y in range(y0, 192): p[y][x] = 6 if y < y0 + f - 2 else 7 if y < y0 + f else xadrez(x, y)
    cx, cy, R1, R2 = 240, 100, 52, 35; anel = lambda x, y: 4 + (((x + 8) // 16 + (y + 4) // 16) & 1); q = lambda x, y: (x - cx + .5) ** 2 + (y - cy + .5) ** 2
    recorte(p, (cx - R1 - 1, cy - R1 - 1, cx + R1 + 1, cy + R1 + 1), lambda x, y: (R2 - 1) ** 2 < q(x, y) < R1 ** 2,
        lambda x, y: 6 if q(x, y) < (R2 + 3) ** 2 or q(x, y) > (R1 - 3) ** 2 else 7 if q(x, y) < (R2 + 5) ** 2 else anel(x, y))
    chao(152)
    for ax, ay in ((222, 100), (240, 100), (258, 100)):           # aneis
        recorte(p, (ax - 7, ay - 7, ax + 7, ay + 7), lambda x, y: 12 < (x - ax + .5) ** 2 + (y - ay + .5) ** 2 < 42, lambda x, y: 11 if (x - ax) + (y - ay) < -6 else 10 if (x - ax) + (y - ay) < 4 else 14)
    for y in range(92, 153):       # palmeira
        t = 304 - (152 - y) // 16
        for x in range(t - 2, t + 3): p[y][x] = 5 if y % 6 < 4 and x < t + 1 else 4
    for a, l in ((-172, 24), (-140, 25), (-105, 18), (-72, 18), (-38, 19), (-6, 18), (22, 14), (160, 18)):
        for k in range(l * 2):
            u = k / 2; x = 300 + u * math.cos(math.radians(a)); y = 92 + u * math.sin(math.radians(a)) + u * u / 34
            for w in range(-2, 3):
                X, Y = int(x), int(y) + w
                if 0 <= X < 320 and abs(w) <= 2 - u / l * 1.6: p[Y][X] = 6 if w < 1 else 7
    for x0 in (188, 280):          # flores
        recorte(p, (x0 - 6, 132, x0 + 7, 153), lambda x, y: (x - x0) ** 2 + (y - 138) ** 2 < 26 or (abs(x - x0) < 1 and y > 138), lambda x, y: 7 if y > 143 else 5 if (x - x0) ** 2 + (y - 138) ** 2 < 6 else 10 if (x + y) % 5 else 14)
    for y in range(192, 224): p[y] = [1] * 320
    p[191] = [9] * 320; placa(p); return cor, p, 7, 10, 'eee', '6ee', ('600', '060', '0ce')
def kombat():      # selecao de lutadores: pedra talhada, molduras e um medalhao de fogo com espadas cruzadas
    cor = ['000', '222', '444', '666', 'aaa', '00a', '04e', '0ae', '008', '0ce', *PLACA]; r = random.Random(11); g = [[r.random() for _ in range(32)] for _ in range(32)]
    m = [[sum(g[(y + a) % 32][(x + b) % 32] for a in (0, 1) for b in (-1, 0, 1, 2)) / 8 for x in range(32)] for y in range(32)]
    pedra = lambda x, y: 4 if m[y % 32][x % 32] > .62 else 2 if m[y % 32][x % 32] < .4 else 3
    p = [[pedra(x, y) for x in range(320)] for y in range(224)]
    def moldura(x0, y0, x1, y1, dentro):
        for k, (a, b) in enumerate(((5, 2), (4, 1), (1, 5))):      # quina clara, face, quina escura: parece talhada
            for x in range(x0 + k, x1 - k + 1): p[y0 + k][x] = a; p[y1 - k][x] = b
            for y in range(y0 + k, y1 - k + 1): p[y][x0 + k] = a; p[y][x1 - k] = b
        for y in range(y0 + 3, y1 - 2):
            for x in range(x0 + 3, x1 - 2): p[y][x] = dentro(x, y)
    moldura(1, 21, 180, 195, lambda x, y: 2); moldura(181, 21, 314, 195, lambda x, y: pedra(min(x, 495 - x), y))
    cx, cy = 248, 107; q = lambda x, y: math.hypot(x - cx + .5, y - cy + .5); fogo = [6, 7, 8]
    def cor_fogo(x, y): t = max(0, min(1.99, (cy + 46 - y) / 46)); return fogo[int(t) + (1 if t % 1 * 16 > B4[y & 3][min(x & 7, 7 - (x & 7))] + .5 else 0)]
    recorte(p, (190, 49, 306, 165), lambda x, y: q(x, y) < 56, lambda x, y: 1 if q(x, y) > 55 or 47 < q(x, y) < 49 else (5 if y < cy - 16 else 2 if y > cy + 26 else 4) if q(x, y) >= 49 else cor_fogo(x, y))
    i, d = tela(0)
    for s in (-1, 1):              # duas espadas; a segunda e o espelho da primeira
        P = lambda *v: [(cx + s * a - (s < 0), cy + b) for a, b in v]
        d.polygon(P((-33, -31), (-24, -29), (17, 12), (12, 17), (-29, -24)), 1); d.line(P((-30, -28), (13, 15)), 5)          # lamina e fio
        d.polygon(P((6, 20), (20, 6), (23, 9), (9, 23)), 1); d.polygon(P((15, 19), (19, 15), (30, 26), (26, 30)), 1); d.ellipse((P((30, 0))[0][0] - 4, cy + 26, P((30, 0))[0][0] + 4, cy + 34), 1)
    e = pontos(i); recorte(p, (194, 53, 302, 161), lambda x, y: e[y][x] and q(x, y) < 47, lambda x, y: e[y][x])
    for y in range(21): p[y] = [1 if v == 2 else 2 for v in (pedra(x, y) for x in range(320))]       # escura sob os textos
    for y in range(192, 224): p[y] = [1] * 320
    p[191] = [6] * 320; placa(p); return cor, p, 9, 10, 'ccc', '6ee', ('222', '008', '888')
def bloco(l): return b''.join(bytes(a << 4 | b for a, b in zip(x[::2], x[1::2])) for x in l)
def monta(cor, p, barra, ico, c0, c1, jan):
    assert all(c in '02468ace' for x in [*cor, c0, c1, *jan] for c in x), 'o Mega Drive so tem niveis pares: 0 2 4 6 8 a c e'
    assert len(cor) <= 14; bs = {}
    vira = lambda b: b''.join(bytes(v >> 4 | (v & 15) << 4 for v in b[k:k + 4][::-1]) for k in range(0, 32, 4)); baixo = lambda b: b''.join(b[k:k + 4] for k in range(28, -4, -4))
    def at(b):                 # o VDP espelha blocos: 0x800 na horizontal, 0x1000 na vertical
        for f, c in ((0, b), (0x800, vira(b)), (0x1000, baixo(b)), (0x1800, baixo(vira(b)))):
            if c in bs: return 0x4000 | f | T0 + bs[c]
        bs[b] = len(bs); return 0x4000 | T0 + bs[b]
    mapa = [at(bloco([p[cy * 8 + k][cx * 8:cx * 8 + 8] for k in range(8)])) for cy in range(28) for cx in range(40)]
    bar = at(bloco([[barra] * 8] * 8)); ic = [at(bloco([[ico if c == '#' else 0 for c in l] for l in s.split()])) for s in ICO]
    assert len(bs) <= MAXT, 'imagem com detalhes demais: %d blocos de %d' % (len(bs), MAXT); print(len(bs), 'blocos de', MAXT)
    w = [len(bs), bar, *ic, int(c0, 16), int(c1, 16), *[int(c, 16) for c in cor + ['000'] * (14 - len(cor))], *[int(c, 16) for c in jan], *mapa]
    return struct.pack('>%dH' % len(w), *w) + b''.join(bs)
if __name__ == '__main__':
    # mesma ordem dos nomes em src/troca.h
    t = [monta(*f()) for f in (megax7, hedgehog, kombat)]; l = bytes(32 * len(ACENTOS)); o = struct.pack('>HH', len(t), len(ACENTOS)); i = len(o) + 4 * len(t) + len(l)
    for x in t: o += struct.pack('>I', i); i += len(x)
    p = [[PRETO] * 320 for _ in range(224)]; placa(p)      # a placa sozinha, para o tema feito no site com a imagem da pessoa (docs/site/tema.js)
    import json; json.dump({'cores': [c for c in PLACA], 'pontos': [''.join('%x' % v for v in l[88:232]) for l in p[:24]]}, open(R + '/docs/site/placa.json', 'w'), separators=(',', ':'))
    open(R + '/src/temas.bin', 'wb').write(o + l + b''.join(t)); print('src/temas.bin', i, 'bytes')
