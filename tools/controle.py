"""Desenha e compila o Teste de controle, um programa nosso que abre como um jogo. Uso: controle.py (ou make controle)
Gera docs/site/controle/{pt,en}.bin. Desenhos e letras sao feitos aqui; nada vem do menu original nem de outro projeto."""
import os, shutil, subprocess, sys
from PIL import Image, ImageDraw
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = R + '/build/controle'; S = R + '/docs/site/controle'
# letras de 5 x 7, uma linha por numero (bit 4 = esquerda)
F = {' ': '0000000', 'A': 'ehhvhhh', 'B': 'uhhuhhu', 'C': 'ehggghe', 'D': 'uhhhhhu', 'E': 'vgguggv', 'F': 'vgguggg', 'G': 'ehgnhhf', 'H': 'hhhvhhh', 'I': 'e44444e', 'J': '72222ic', 'K': 'hikokih', 'L': 'ggggggv',
     'M': 'hrllhhh', 'N': 'hhpljhh', 'O': 'ehhhhhe', 'P': 'uhhuggg', 'Q': 'ehhhlid', 'R': 'uhhukih', 'S': 'fgge11u', 'T': 'v444444', 'U': 'hhhhhhe', 'V': 'hhhhha4', 'W': 'hhhllla', 'X': 'hha4ahh', 'Y': 'hha4444', 'Z': 'v1248gv',
     '0': 'ehjlphe', '1': '4c4444e', '2': 'eh1248v', '3': 'v2421he', '4': '26aiv22', '5': 'vgu11he', '6': '68guhhe', '7': 'v124888', '8': 'ehhehhe', '9': 'ehhf12c', '+': '044v440', ':': '0cc0cc0', '-': '000v000', '.': '00000cc', ',': '0000c48', '/': '0124800', '!': '4444404'}
dig = lambda c: int(c.lower(), 32)
ACC = {'Õ': ('O', '9m'), 'Ã': ('A', '9m'), 'É': ('E', '24'), 'Ç': ('C', None)}
def glifo(c):
    if c in ACC:
        b, a = ACC[c]; g = [dig(x) for x in F[b]]
        return g + [4] if a is None else [dig(a[0]), dig(a[1])] + g[0:1] + g[2:7]      # letra um ponto mais baixa, com o acento em cima
    return [0] + [dig(x) for x in F[c]]
LETRAS = list(F) + list(ACC)
MINI = {'S': '74717', 'T': '72222', 'A': '75755', 'R': '75665', 'M': '57755', 'O': '75557', 'D': '65556', 'E': '74647'}
# ---- o controle: 19 x 12 blocos. Cada bloco pertence a um botao ou a nenhum; cada botao tem tres desenhos: solto, apertado e ja testado
LA, AL = 19, 12; BT = {'U': (4, 3, 2, 2), 'D': (4, 7, 2, 2), 'L': (2, 5, 2, 2), 'R': (6, 5, 2, 2), 'A': (11, 8, 2, 2), 'B': (13, 7, 2, 2), 'C': (15, 6, 2, 2), 'S': (9, 5, 3, 1), 'X': (11, 6, 2, 2), 'Y': (13, 5, 2, 2), 'Z': (15, 4, 2, 2), 'M': (12, 3, 3, 1)}
ORDEM = 'UDLRBCASZYXM'          # bit de cada botao em main.c
COR = [(0, 0, 0), (36, 36, 36), (73, 73, 73), (109, 109, 109), (0, 0, 0), (182, 182, 182), (255, 255, 255), (218, 0, 0), (255, 72, 72), (109, 0, 0), (0, 145, 36), (72, 218, 109), (0, 72, 20), (145, 145, 145), (73, 73, 73), (200, 160, 40)]
def controle(seis, est):
    k = 4; im = Image.new('RGB', (LA * 8 * k, AL * 8 * k), COR[0]); d = ImageDraw.Draw(im); q = lambda *b: [v * k for v in b]
    def corpo(m, c):
        d.ellipse(q(4 + m, 12 + m, 78 - m, 86 - m), fill=c); d.ellipse(q(74 + m, 12 + m, 148 - m, 86 - m), fill=c); d.rounded_rectangle(q(30 + m, 16 + m, 122 - m, 83 - m), radius=8 * k, fill=c)
    corpo(0, COR[3]); corpo(1.5, COR[2]); corpo(3.5, COR[1])
    d.ellipse(q(13, 21, 67, 75), fill=COR[14]); d.ellipse(q(15, 23, 65, 73), fill=COR[4])
    d.line(q(66, 26, 84, 26), fill=COR[7], width=k * 2)
    f = {0: (COR[2], COR[3], COR[5]), 1: (COR[7], COR[8], COR[6]), 2: (COR[10], COR[11], COR[6])}[est]
    d.rectangle(q(32, 40, 47.8, 55.8), fill=COR[2])
    for n, (x, y, w, h) in BT.items():
        if n in 'XYZM' and not seis: continue
        x *= 8; y *= 8; w *= 8; h *= 8
        if n in 'UDLR':
            d.rectangle(q(x + .5, y + .5, x + w - .7, y + h - .7), fill=f[0]); cx, cy = x + 8, y + 8; p = {'U': ((0, -4), (-4, 3), (4, 3)), 'D': ((0, 4), (-4, -3), (4, -3)), 'L': ((-4, 0), (3, -4), (3, 4)), 'R': ((4, 0), (-3, -4), (-3, 4))}[n]
            d.polygon([((cx + a) * k, (cy + b) * k) for a, b in p], fill=f[2])
        elif n in 'SM': d.rounded_rectangle(q(x + .5, y, x + w - .7, y + h - .5), radius=3.5 * k, fill=f[0])
        else: d.ellipse(q(x + .5, y + .5, x + w - .7, y + h - .7), fill=f[1]); d.ellipse(q(x + 1.7, y + 1.7, x + w - 1.9, y + h - 1.9), fill=f[0])
    im = im.resize((LA * 8, AL * 8), Image.BOX); px = im.load(); perto = {}
    def cor(c):
        if c not in perto: perto[c] = min(range(16), key=lambda i: sum((a - b) ** 2 for a, b in zip(c, COR[i])))
        return perto[c]
    m = [[cor(px[x, y]) for x in range(LA * 8)] for y in range(AL * 8)]
    def ponto(g, larg, x, y, c):
        for j, l in enumerate(g):
            for i in range(larg):
                if l >> (larg - 1 - i) & 1: m[y + j][x + i] = c
    c = 5 if est == 0 else 6
    for n, (x, y, w, h) in BT.items():
        if n in 'XYZM' and not seis or n in 'UDLR': continue
        if n in 'SM':
            t = 'START' if n == 'S' else 'MODE'; x0 = x * 8 + (24 - len(t) * 4 + 1) // 2
            for i, l in enumerate(t): ponto([int(v) for v in MINI[l]], 3, x0 + i * 4, y * 8 + 1, c)
        else: ponto([dig(v) for v in F[n]], 5, x * 8 + 5, y * 8 + 4, c)
    return m
def main():
    os.makedirs(B, exist_ok=True); os.makedirs(S, exist_ok=True); blocos = [(0,) * 64]; onde = {blocos[0]: 0}
    def bloco(p):
        if p not in onde: onde[p] = len(blocos); blocos.append(p)
        return onde[p]
    letras = {}
    for c in LETRAS:
        g = glifo(c); letras[c] = len(blocos); blocos.append(tuple(1 if x < 5 and g[y] >> (4 - x) & 1 else 0 for y in range(8) for x in range(8)))
    mapas = []
    for seis in (0, 1):
        for est in (0, 1, 2):
            m = controle(seis, est); mapas.append([bloco(tuple(m[y * 8 + j][x * 8 + i] for j in range(8) for i in range(8))) for y in range(AL) for x in range(LA)])
    dono = [255] * (LA * AL)
    for n, (x, y, w, h) in BT.items():
        for j in range(h):
            for i in range(w): dono[(y + j) * LA + x + i] = ORDEM.index(n)
    cram = lambda c: sum(min(7, round(v / 36.4)) << s for v, s in zip(c, (1, 5, 9)))
    escuro = [tuple(v // 3 for v in c) for c in COR]
    texto = lambda s: '{' + ','.join(str(letras[c]) for c in s) + ',0xFFFF}'
    T = {'pt': dict(TIT='TESTE DE CONTROLE', P1='PORTA 1', P2='PORTA 2', N0='VAZIA    ', N1='3 BOTÕES ', N2='6 BOTÕES ', FALTA='FALTAM   ', OK='TUDO OK! ', NADA='         ', AJ1='APERTE TODOS OS BOTÕES, UM POR UM.', AJ2='VERMELHO: APERTADO', AJ3='VERDE: FUNCIONOU', SAI='SAIR: SEGURE BAIXO E APERTE START'),
         'en': dict(TIT='CONTROLLER TEST', P1='PORT 1', P2='PORT 2', N0='EMPTY    ', N1='3 BUTTONS', N2='6 BUTTONS', FALTA='LEFT:    ', OK='ALL OK!  ', NADA='         ', AJ1='PRESS EVERY BUTTON, ONE BY ONE.', AJ2='RED: PRESSED', AJ3='GREEN: IT WORKS', SAI='EXIT: HOLD DOWN AND PRESS START')}
    gcc = next(filter(None, (shutil.which(n, path=R + '/.ferramentas/bin:' + os.environ['PATH']) for n in ('m68k-elf-gcc', 'm68k-linux-gnu-gcc'))), None) or sys.exit('falta o compilador: make compilador')
    for l, t in T.items():
        t = {k: v.replace('Á', 'A') for k, v in t.items()}
        o = ['/* gerado por tools/controle.py */', '#define NB %d' % len(blocos), '#define LA %d' % LA, '#define AL %d' % AL, '#define DIG0 %d' % letras['0'], 'static const u32 blocos[NB][8]={' + ','.join('{' + ','.join('0x%s' % ''.join('%x' % v for v in b[y * 8:y * 8 + 8]) for y in range(8)) + '}' for b in blocos) + '};',
             'static const u16 mapas[6][LA*AL]={' + ','.join('{' + ','.join(map(str, m)) + '}' for m in mapas) + '};', 'static const u8 dono[LA*AL]={' + ','.join(map(str, dono)) + '};',
             'static const u16 cores[64]={' + ','.join('0x%03x' % v for v in [0, 0xEEE] + [0] * 14 + [cram(c) for c in COR] + [cram(c) for c in escuro] + [0, 0x2CE] + [0] * 14) + '};'] + ['static const u16 t_%s[]=%s; /* %s */' % (k, texto(v), k) for k, v in t.items()] + ['#define L_%s %d' % (k, len(v)) for k, v in t.items()]
        open(B + '/dados.h', 'w').write('\n'.join(o) + '\n'); elf = B + '/%s.elf' % l
        subprocess.run([gcc, '-m68000', '-Os', '-fno-auto-inc-dec', '-fno-strict-aliasing', '-ffreestanding', '-fno-builtin', '-fno-pic', '-fomit-frame-pointer', '-fno-stack-protector', '-Wall', '-Werror', '-nostdlib', '-static', '-Wl,--build-id=none,--no-warn-rwx-segments', '-I' + B, '-T', R + '/src/controle/link.ld', R + '/src/controle/inicio.s', R + '/src/controle/main.c', '-o', elf], check=True)
        subprocess.run([gcc[:-3] + 'objcopy', '-O', 'binary', elf, B + '/%s.bin' % l], check=True); d = bytearray(open(B + '/%s.bin' % l, 'rb').read()); d += b'\xff' * (-len(d) % 0x8000)
        nome = t['TIT'].encode('ascii').ljust(48); d[0x120:0x150] = nome; d[0x150:0x180] = nome; d[0x1A4:0x1A8] = (len(d) - 1).to_bytes(4, 'big'); d[0x18E:0x190] = (sum(int.from_bytes(d[i:i + 2], 'big') for i in range(0x200, len(d), 2)) & 0xFFFF).to_bytes(2, 'big')
        open(S + '/%s.bin' % l, 'wb').write(d); print('docs/site/controle/%s.bin' % l, len(d), 'bytes,', len(blocos), 'blocos')
def imagens():      # para a lista e a ficha: {pt,en}-foto.png, a tela no simulador, e {pt,en}-capa.png
    sys.path[:0] = [R + '/tests', R + '/sim']; import controle as teste
    for l, nome in (('pt', ('TESTE DE', 'CONTROLE')), ('en', ('CONTROLLER', 'TEST'))):
        e = teste.Dois(S + '/%s.bin' % l); e.p = [[3, ''], [6, '']]; e.frame(30)
        for p, bs in ((0, 'UL'), (1, 'UDRXY')):
            for b in bs: e.p[p][1] = b; e.frame(4); e.p[p][1] = ''; e.frame(4)
        e.p = [[3, 'A'], [6, 'C']]; e.frame(4); e.shot(S + '/%s-foto.png' % l, 1); Image.open(S + '/%s-foto.png' % l).convert('RGB').quantize(32, dither=0).save(S + '/%s-foto.png' % l, optimize=True)
        im = Image.new('RGB', (300, 420), (20, 20, 24)); d = ImageDraw.Draw(im)
        for x in range(0, 300, 20): d.line((x, 0, x, 420), fill=(44, 44, 50))
        for y in range(0, 420, 20): d.line((0, y, 300, y), fill=(44, 44, 50))
        def escreve(t, y, k, c):
            x0 = (300 - (len(t) * 6 - 1) * k) // 2
            for i, ch in enumerate(t):
                for j, v in enumerate(F[ch]):
                    for b in range(5):
                        if dig(v) >> (4 - b) & 1: d.rectangle((x0 + (i * 6 + b) * k, y + j * k, x0 + (i * 6 + b + 1) * k - 1, y + (j + 1) * k - 1), fill=c)
        d.rectangle((0, 0, 300, 138), fill=(190, 0, 0)); d.rectangle((0, 138, 300, 143), fill=(255, 255, 255)); k = 6 if l == 'pt' else 4
        for i, t in enumerate(nome): escreve(t, (18 if k == 6 else 30) + i * (k * 7 + 16), k, (255, 255, 255))
        m = controle(True, 2); g = Image.new('RGB', (LA * 8, AL * 8)); g.putdata([COR[v] for linha in m for v in linha]); g = g.resize((280, 177), Image.LANCZOS); im.paste(g, (10, 172), g.convert('L').point(lambda v: 255 if v > 8 else 0))
        d.rectangle((0, 370, 300, 420), fill=(0, 0, 0)); escreve('MEGA X7 PLUS', 385, 3, (255, 205, 60)); im.quantize(64, dither=0).save(S + '/%s-capa.png' % l, optimize=True)
if __name__ == '__main__': main(); imagens()
