"""Teste de controle no simulador, com controles de 3 e de 6 botoes nas duas portas. Uso: controle.py [pasta para as fotos]"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/sim')
from emu import Emu
OR = 'UDLRBCASZYXM'; POS = {'U': (4, 3), 'D': (4, 7), 'L': (2, 5), 'R': (6, 5), 'A': (11, 8), 'B': (13, 7), 'C': (15, 6), 'S': (9, 5), 'X': (11, 6), 'Y': (13, 5), 'Z': (15, 4), 'M': (12, 3)}
class Dois(Emu):      # cada porta: [tipo, botoes]; tipo 0 vazia, 3 ou 6
    def __init__(s, rom): s.p = [[0, ''], [0, '']]; s.hi = [1, 1]; s.n = [0, 0]; s.q0 = [-1, -1]; super().__init__(rom, rom); s.extra = 0
    def le(s, i):
        t, b = s.p[i]; on = lambda l: sum(1 << k for k, c in enumerate(l) if c in b); h = s.hi[i]
        if not t: return 0x7F if h else 0x3F
        n = s.n[i] if s.q0[i] == s.frames and t == 6 else 0
        if h: v = 0x3F & ~on('UDLRBC') if n != 3 else 0x30 & ~on('....BC') | 15 & ~on('ZYXM')
        else:
            v = 0x30 & ~on('....AS'); v |= 0 if n == 3 else 15 if n == 4 else 3 & ~on('UD')
        return v | h << 6
    def ior8(s, a):
        a &= 0xffffff
        return s.le(0) if a == 0xA10003 else s.le(1) if a == 0xA10005 else super().ior8(a)
    def iow8(s, a, v):
        a &= 0xffffff
        if a in (0xA10003, 0xA10005):
            i = a == 0xA10005; h = v >> 6 & 1
            if s.q0[i] != s.frames: s.q0[i] = s.frames; s.n[i] = 0      # o de 6 botoes recomeca a conta a cada quadro
            if s.hi[i] and not h: s.n[i] += 1
            s.hi[i] = h
        else: super().iow8(a, v)
def bloco(e, x, y): o = 0xC000 + (y * 64 + x) * 2; return e.vram[o] << 8 | e.vram[o + 1]
def main(fotos=None):
    for l in ('pt', 'en'):
        e = Dois(R + '/docs/site/controle/%s.bin' % l); foto = lambda n: fotos and e.shot('%s/%s-%s.png' % (fotos, l, n), 2)
        d = lambda p, b: bloco(e, (21 if p else 0) + POS[b][0], 8 + POS[b][1]); pal = lambda p: bloco(e, (21 if p else 0) + 6, 8 + 2) >> 13 & 3; frase = lambda p: [bloco(e, (26 if p else 5) + i, 20) & 0x7FF for i in range(9)]
        e.frame(30); assert pal(0) == pal(1) == 2, 'sem controle, o desenho fica apagado'; foto('vazio')
        e.p = [[3, ''], [6, '']]; e.frame(30); assert pal(0) == pal(1) == 1; solto = {(p, b): d(p, b) for p in (0, 1) for b in OR}; assert solto[0, 'X'] != solto[1, 'X'] and solto[0, 'A'] == solto[1, 'A']; n0 = frase(0)
        for p, bs in ((0, 'UDLRABCS'), (1, OR)):
            for b in bs:
                antes = {k: d(*k) for k in solto}; e.p[p][1] = b; e.frame(4); a = d(p, b); mudou = {k for k in solto if d(*k) != antes[k]}; assert mudou == {(p, b)}, (p, b, mudou)
                e.p[p][1] = ''; e.frame(4); assert d(p, b) not in (a, solto[p, b]), 'solto depois de apertado fica verde'
                if b == 'L': e.p[p][1] = 'RA' if p == 0 else 'XM'; e.frame(4); foto('usando%d' % p); e.p[p][1] = ''; e.frame(4)
                if p == 0 and b == 'L': assert frase(0) != n0
        assert frase(0) == frase(1) != n0 and bloco(e, 5, 20) >> 13 == 3; foto('completo'); e.p[0] = [0, '']; e.frame(30); assert pal(0) == 2 and pal(1) == 1
        e.p[0] = [6, '']; e.frame(30); assert d(0, 'A') == solto[0, 'A'] and d(0, 'X') == solto[1, 'X'], 'controle trocado comeca do zero'; e.p = [[6, 'UA'], [3, 'S']]; e.frame(30); foto('trocado'); assert e.reg[1] & 0x20, 'sem a interrupcao de video o cartucho nao abre o menu dentro do jogo (tests/sair.py)'
        print('ok   controle', l)
if __name__ == '__main__': main(*sys.argv[1:2])
