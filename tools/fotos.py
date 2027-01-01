"""Tira as fotos de docs/img, e as do site em ingles (docs/img/en), no simulador. Uso: fotos.py   (precisa das imagens de teste: rode make test e clipes.py antes)"""
import os, sys
from multiprocessing import Pool
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R + '/sim', R + '/tests']; os.environ['PATH'] = R + '/.ferramentas/bin:' + os.environ['PATH']
import run
from PIL import Image
D = R + '/docs/img/'; TMP = R + '/build/foto-'
def teclas(e, ks, n=50): [e.press(k, 4, n) for k in ks]
def ingles(e): teclas(e, 'CDDDDDAUABB', 60); e.frame(60)      # C > Tema, sons e idioma > Idioma
def lista(e): teclas(e, 'ADD'); e.frame(60)
def favs(e):
    e.press('A', 4, 60)
    for _ in 'xxxx': run.segura(e, 'A'); teclas(e, 'DD', 30)
    run.segura(e, 'B'); teclas(e, 'D'); e.frame(60)
def busca(e): e.press('A', 4, 60); run.segura_c(e); run.digitar(e, 'ch'); e.frame(60)
def tema(n):
    def f(e): teclas(e, 'CDDDDDA' + 'D' * n + 'AB', 60); e.frame(60); lista(e)
    return f
def raiz(n): return lambda e: teclas(e, 'CDDDDDA' + 'D' * n + 'AB' + 'D', 60)      # pastas: o desenho do tema fica a mostra
def tela(ks): return lambda e: teclas(e, 'A' + ks)
F = {'lista': lista, 'favoritos': favs, 'busca': busca, 'megax7': raiz(0), 'hedgehog': raiz(1), 'kombat': raiz(2), 'kombat-lista': tema(2), 'menu': tela('C'), 'opcoes': tela('CDDDDA'),
     'tema-e-som': tela('CDDDDDAD'), 'ingles': tela('CDDDDDAUAB'), 'como-usar': tela('CDDDDDDA'), 'sistema': tela('CDDDDDDDA'), 'ficha': None, 'trapacas': None}
EN = ('lista', 'megax7', 'hedgehog', 'kombat')
def foto(n):
    if n[:3] == 'en/': e = run.liga('completo'); ingles(e); F[n[3:]](e); return e.shot(D + n + '.png', 2)
    if n in ('trapacas', 'ficha'):         # com os dados de verdade
        import subprocess; from emu import Emu; img, T = run.cartao_real(); subprocess.run(['mcopy', '-o', '-i', img, R + '/build/clipes-fichas.dat', '::MEGA/FICHAS.DAT'], check=True); e = Emu(run.NV, img); os.remove(img); e.frame(400); e.press('A', 4, 60)
        i = next(i for i, g in enumerate(run.lista(e)) if len(T.get(os.path.splitext(g)[0], ([], []))[1]) > 12); teclas(e, 'D' * i + ('A' if n == 'ficha' else 'ADDADA')); e.frame(90)
    else: e = run.liga('completo'); F[n](e)
    e.shot(D + n + '.png', 2)
def anima(_):   # docs/img/demo.gif, usado no README
    e = run.liga('completo'); q = []
    def f(ms): p = TMP + 'gif.png'; e.shot(p, 2); q.append((Image.open(p).convert('RGB'), ms))
    def t(k, ms, n=40): e.press(k, 4, n); f(ms)
    f(900); t('A', 900, 70)
    for _ in range(5): t('D', 650, 70)
    run.segura(e, 'A'); f(1100)
    run.segura_c(e); f(700)
    for i, c in enumerate('cha'): run.digitar(e, c, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.index('cha'[i - 1].upper()) if i else 0); e.frame(30); f(600)
    e.press('S', 4, 90); f(900); t('D', 900, 80); t('B', 500, 60)
    for k in 'CDDDDDA': t(k, 260, 40)
    t('D', 1200); t('D', 1200); t('A', 400, 90); t('B', 1600, 90)
    a = [i.quantize(128, dither=0) for i, _ in q]; a[0].save(D + 'demo.gif', save_all=True, append_images=a[1:], duration=[m for _, m in q], loop=0, optimize=True)
if __name__ == '__main__':
    os.makedirs(D + 'en', exist_ok=True)
    with Pool(6) as p: y = p.map_async(anima, (0,)); p.map(foto, [*F, *('en/' + n for n in EN)], 1); y.get()
