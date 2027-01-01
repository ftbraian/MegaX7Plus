"""Demonstracoes da pagina inicial do site: docs/img/demo/*.png (tiras de telas) e docs/site/demo.json (botao, tempo e legenda).
Em ingles: docs/img/en/demo/*.png e docs/site/demo-en.json, com as legendas de EN.
Uso: clipes.py   (no simulador; precisa das imagens de teste, make test, e de internet para as fotos das fichas)"""
import io, json, os, subprocess, sys, urllib.parse, urllib.request
from multiprocessing import Pool
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R + '/sim', R + '/tests', R + '/tools']; os.environ['PATH'] = R + '/.ferramentas/bin:' + os.environ['PATH']
import run, capas, fichas
from PIL import Image
D = R + '/docs/img/demo/'; FICHAS = R + '/build/clipes-fichas.dat'
def baixa_fichas(nomes):        # foto e dados de verdade, como o site faz
    d = json.load(open(R + '/docs/site/fichas.json')); s = d['sistemas']['md']; it = {i[0]: i for i in s['itens']}; r = {}
    for n in nomes:
        i = it.get(n)
        if not i or not i[6]: continue
        u = 'https://raw.githubusercontent.com/libretro-thumbnails/%s/%s/Named_Snaps/%s.png' % (s['repo'], s['commit'], urllib.parse.quote(i[7] if len(i) > 7 and i[7] else n))
        r[capas.fnv(n)] = fichas.ficha(Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=60).read())), [d['textos'][x] if x is not None and x >= 0 else '' for x in i[1:6]])
    fichas.pack(r, FICHAS); return len(r)
EN = {'A capa aparece ao lado do jogo': 'The cover appears next to the game',
      'Os lados mudam de página': 'Left and right change the page',
      'Escolha um jogo': 'Choose a game',
      'A abre a ficha do jogo': 'A opens the game page',
      'A de novo joga': 'A again plays',
      'Ou marque como favorito': 'Or add it to your favorites',
      'B volta para a lista': 'B returns to the list',
      'Escolha outro jogo': 'Choose another game',
      'Cada jogo com a sua ficha': 'Each game has its own info',
      'Desça até Trapaças': 'Move down to Cheats',
      'Só as feitas para a versão exata': 'Only those for the exact version',
      'A liga ou desliga': 'A turns it on or off',
      'Escolha outra': 'Choose another one',
      'Ligue mais de uma, se quiser': 'Turn on more than one, if you like',
      'Muitos jogos no cartão?': 'Many games on the card?',
      'Segure C para buscar': 'Hold C to search',
      'Escreva parte do nome': 'Type part of the name',
      'Os jogos já vão aparecendo': 'Games appear as you type',
      'Mais letras, menos jogos': 'More letters, fewer games',
      'START mostra a lista': 'START shows the list',
      'É só escolher': 'Just choose one',
      'Segure A para marcar': 'Hold A to add it',
      'Escolha outro': 'Choose another one',
      'Cabem 252 favoritos': '252 favorites fit',
      'Segure B para ver os favoritos': 'Hold B to see the favorites',
      'Todos em um lugar só': 'All in one place',
      'Segure START para ver os jogos recentes': 'Hold START to see recent games',
      'C abre o menu, com tudo': 'C opens the menu, with everything',
      'Desça até Tema, sons e idioma': 'Move down to Theme',
      'Cima e baixo trocam o tema': 'Up and down change the theme',
      'O tema muda na hora: Hedgehog': 'The theme changes at once: Hedgehog',
      'E o Kombat': 'And Kombat',
      'A guarda a escolha': 'A saves your choice',
      'O menu inteiro muda junto': 'The whole menu changes with it'}
class Filme:
    def __init__(s, en=False):
        from emu import Emu
        img, s.trap = run.cartao_real(en); subprocess.run(['mcopy', '-o', '-i', img, FICHAS, '::MEGA/FICHAS.DAT'], check=True); s.e = Emu(run.NV, img); os.remove(img); s.e.frame(400); s.q = []; s.en = en; s.p = R + '/build/clipe-%d.png' % os.getpid()
        if en: s.muda('CDDDDDAUABB'); s.muda('', 0); s.e.frame(60)
    def foto(s, t, txt, b='', seg=0): s.e.shot(s.p, 1); txt = EN[txt] if s.en else txt; q = {'t': t, 'b': b, 'txt': txt}; s.q.append((Image.open(s.p).convert('RGB'), {**q, 'seg': 1} if seg else q))
    def tecla(s, k, t, txt, n=70): s.e.press(k, 4, n); s.foto(t, txt, k)
    def segura(s, k, t, txt): run.segura(s.e, k); s.foto(t, txt, k, 1)
    def muda(s, ks, n=60): [s.e.press(k, 4, n) for k in ks]      # sem fotografar
def capa(f):
    f.muda('A'); f.muda('', 60); f.foto(1300, 'A capa aparece ao lado do jogo')
    for _ in range(5): f.tecla('D', 1000, 'A capa aparece ao lado do jogo', 90)
    f.tecla('R', 1500, 'Os lados mudam de página', 120); f.tecla('L', 1500, 'Os lados mudam de página', 120)
def ficha(f):
    f.muda('ADDDDD'); f.foto(1000, 'Escolha um jogo'); f.tecla('A', 2600, 'A abre a ficha do jogo', 150); f.foto(2200, 'A de novo joga'); f.tecla('D', 1100, 'Ou marque como favorito'); f.tecla('A', 1800, 'Ou marque como favorito', 120)
    f.tecla('B', 1000, 'B volta para a lista', 120); f.tecla('D', 900, 'Escolha outro jogo', 90); f.tecla('A', 3400, 'Cada jogo com a sua ficha', 150)
def trapacas(f):
    f.muda('A'); i = next(i for i, g in enumerate(run.lista(f.e)) if len(f.trap.get(os.path.splitext(g)[0], ([], []))[1]) > 8); f.muda('D' * i); f.foto(1000, 'Escolha um jogo'); f.tecla('A', 1600, 'A abre a ficha do jogo', 150); f.tecla('D', 450, 'Desça até Trapaças')
    f.tecla('D', 1200, 'Desça até Trapaças'); f.tecla('A', 2200, 'Só as feitas para a versão exata', 120); f.tecla('A', 1500, 'A liga ou desliga'); f.tecla('D', 700, 'Escolha outra'); f.tecla('D', 700, 'Escolha outra'); f.tecla('A', 2400, 'Ligue mais de uma, se quiser')
def busca(f):
    f.muda('A'); f.foto(1000, 'Muitos jogos no cartão?'); run.segura_c(f.e); f.foto(1500, 'Segure C para buscar', 'C', 1)
    for i, c in enumerate('cha'): run.digitar(f.e, c, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.index('cha'[i - 1].upper()) if i else 0); f.e.frame(40); f.foto(1500, ('Escreva parte do nome', 'Os jogos já vão aparecendo', 'Mais letras, menos jogos')[i], 'A')
    f.tecla('S', 1600, 'START mostra a lista', 120); f.tecla('D', 1100, 'É só escolher', 90); f.tecla('D', 1500, 'É só escolher', 90)
def favoritos(f):
    e = f.e; f.muda('A')
    for _ in 'xx':      # dois jogos abertos antes, para a lista de recentes
        f.muda('DD'); e.press('A', 4, 60); e.press('A', 4, 0); run.espera_jogo(e); e.setmap(0x321F); run.reinicia(e); e.frame(120)
    f.muda('D'); f.foto(1000, 'Escolha um jogo'); f.segura('A', 1800, 'Segure A para marcar'); f.tecla('D', 700, 'Escolha outro', 90); f.tecla('D', 700, 'Escolha outro', 90); f.segura('A', 1600, 'Cabem 252 favoritos')
    f.segura('B', 2200, 'Segure B para ver os favoritos'); f.tecla('D', 1200, 'Todos em um lugar só', 90); f.tecla('B', 900, 'B volta para a lista', 120); f.segura('S', 2600, 'Segure START para ver os jogos recentes')
def temas(f):
    f.tecla('C', 2000, 'C abre o menu, com tudo', 90)
    for _ in 'xxxxx': f.tecla('D', 350, 'Desça até Tema, sons e idioma', 40)
    f.tecla('A', 1400, 'Cima e baixo trocam o tema', 90); f.tecla('D', 2200, 'O tema muda na hora: Hedgehog', 120); f.tecla('D', 2200, 'E o Kombat', 120); f.tecla('A', 1000, 'A guarda a escolha', 120); f.muda('B'); f.muda('A', 120); f.foto(2400, 'O menu inteiro muda junto', 'A')
C = [capa, ficha, trapacas, busca, favoritos, temas]
def grava(i):
    i, en = i % len(C), i >= len(C); f = Filme(en); C[i](f); n = len(f.q); t = Image.new('RGB', (320, 224 * n)); [t.paste(im, (0, 224 * k)) for k, (im, _) in enumerate(f.q)]
    t.quantize(256, dither=0).save((D.replace('/demo/', '/en/demo/') if en else D) + C[i].__name__ + '.png', optimize=True); return C[i].__name__, [q for _, q in f.q]
if __name__ == '__main__':
    os.makedirs(D, exist_ok=True); os.makedirs(D.replace('/demo/', '/en/demo/'), exist_ok=True); from emu import Emu; e = run.liga('completo'); e.press('A', 4, 60); print(baixa_fichas([os.path.splitext(x)[0] for x in run.lista(e)[:12]]), 'fichas')
    with Pool(6) as p: r = p.map(grava, range(2 * len(C)), 1)
    for x, n in ((r[:len(C)], 'demo'), (r[len(C):], 'demo-en')): json.dump(dict(x), open(R + '/docs/site/%s.json' % n, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(sum(os.path.getsize(D + x) for x in os.listdir(D)) >> 10, 'KB')
