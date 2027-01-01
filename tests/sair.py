"""Sair do Teste de controle pelo menu dentro do jogo, no simulador. O cartucho ve baixo + START nas leituras do controle e, na interrupcao de video
seguinte, troca o jogo pelo menu (vetor 0x78 do menu) e deixa em 0x1FFFC0 os registradores de video do jogo. Aqui isso e imitado; sem a interrupcao ligada, nao ha saida. Uso: sair.py [pasta para as fotos]"""
import os, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R + '/sim', R + '/tests']
import cartao, run
from emu import Emu
class Cart(Emu):
    seis = False; n = 0; jogo = False; baixo = st = False; cab = None
    def ior8(s, a):
        a &= 0xffffff; v = super().ior8(a)
        if a == 0xA10003 and s.seis and s.frames == s.q0 and s.n == 3 and s.th: v = v & 0x70 | 15      # parte extra do controle de 6 botoes: Z Y X M soltos
        elif a == 0xA10003 and s.seis and s.frames == s.q0 and s.n == 3: v &= 0x70
        if a == 0xA10003 and s.jogo:       # o cartucho guarda a ultima leitura de cada lado
            if v & 0x40: s.baixo = not v & 2
            else: s.st = not v & 0x20
        return v
    q0 = -1
    def iow8(s, a, v):
        if a & 0xffffff == 0xA10003:
            if s.q0 != s.frames: s.q0 = s.frames; s.n = 0
            s.n += s.th != 0 and not v & 0x40
        super().iow8(a, v)
    def iow16(s, a, v):
        if a & 0xffffff == 0xA13040: 
            if v == 0x55AA: salto = bytes(s.r.r_block(0x10C, 6)); s.setmap(0x3210); s.cab = bytes(s.r.r_block(0x10C, 6)); s.r.w_block(0x10C, salto)      # continua o jogo: o salto seguinte ainda vem do menu
            elif v == 0xABCD: s.jogo = False; s.fim = True                # sair ao menu: o sistema comeca de novo
        else: super().iow16(a, v)
    def frame(s, n=1, cyc=128000):
        for _ in range(n):
            if s.jogo and s.baixo and s.st and s.map == 0x3210 and s.c.r_sr() >> 8 & 7 == 6 and s.c.r_pc() == s.r.r32(0x78): r = list(s.reg); s.setmap(0x321F); s.r.w_block(0x1FFFC0, b''.join((0x8000 | i << 8 | r[i]).to_bytes(2, 'big') for i in range(24))); s.c.w_pc(s.r.r32(0x78)); s.baixo = s.st = False      # entrando na interrupcao: vale o vetor do menu
            super().frame(1, cyc)
            if s.cab: s.r.w_block(0x10C, s.cab); s.cab = None
def abre(seis):
    import shutil; m = R + '/build/sair.img'; cartao.criar(m, 'completo'); subprocess.run(['mcopy', '-o', '-i', m, R + '/docs/site/controle/pt.bin', '::Teste de controle.bin'], check=True)
    e = Cart(run.NV, m); e.seis = seis; e.fim = False; e.frame(230); i = run.lista(e).index('Teste de controle.bin')
    for _ in range(i): e.press('D', 4, 40)
    e.press('A', 4, 120); assert run.tela(e, 1) == 'Ficha'; c = e.r.r32(0xF3D1C); e.r.w16(c + 400, 1); e.r.w16(0xF3D24, 1); e.press('A', 4, 0); run.espera_jogo(e); e.jogo = True; e.frame(40)      # menu no jogo ligado, e o teste do Megakey, que o simulador nao faz
    assert int.from_bytes(e.ph[(15 << 20) + 0x78:(15 << 20) + 0x7C], 'big') == 0x23B26, 'o sistema nao instalou o menu dentro do jogo'; return e
def main(fotos=None):
    for seis in (False, True):
        foto = lambda n: fotos and e.shot('%s/sair-%d-%s.png' % (fotos, seis, n), 2)
        e = abre(seis); assert e.map == 0x3210; antes = bytes(e.vram[0xC000:0xD000]); foto('teste')
        for k in ('U', 'D', 'S', 'A'): e.press(k, 6, 6); assert e.map == 0x3210, 'so os dois juntos abrem o menu'
        meio = bytes(e.vram[0xC000:0xD000]); assert meio != antes
        e.press('D', 10, 0); e.press('DS', 20, 60); e.frame(60); assert e.map == 0x321F, 'baixo + START nao abriu o menu dentro do jogo'; foto('menu'); print('     ', [t for t in (run.tela(e, y) for y in range(28)) if t])
        e.press('B', 6, 90); foto('volta'); assert e.map == 0x3210, 'B volta para o teste'; assert bytes(e.vram[0xC000:0xC500]) == meio[:0x500], 'o teste continua de onde estava'; e.press('C', 6, 10); foto('segue'); assert not e.fim
        e.press('D', 10, 0); e.press('DS', 20, 120); assert e.map == 0x321F; e.press('D', 4, 20); e.press('D', 4, 20); e.press('A', 6, 60); assert e.fim, 'sair ao menu'; run.reinicia(e); foto('saiu'); assert e.fim and e.map == 0x321F and 'Teste de controle.bin' in run.lista(e), 'sair ao menu tem de mostrar a lista'; print('ok   sair do teste,', 6 if seis else 3, 'botoes')
if __name__ == '__main__': main(*sys.argv[1:2])
