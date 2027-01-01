"""Cria imagens de microSD para os testes. Uso como modulo: criar(caminho, modo)
modos: completo (capas), original (sistema original), semcapas, trechos (COVERS.DAT fragmentado),
cheio (todos os jogos do pacote, com arquivos minimos), fat16"""
import os, random, shutil, subprocess as sp, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHA = ['1992', 'Ação', 'até 2', 'Estúdio de Teste', 'Sega']
TRAPACAS = ([(0x202, 0x4E75)], [('Vidas infinitas', [(0x300, 0x4E71)]), ('Energia infinita', [(0x400, 0x6002), (0x1F000, 0x1234)]), ('Começa com 5 vidas', [(0x500, 5)]), ('Começa com 9 vidas', [(0x500, 9)]),
    ('Uma descrição bem comprida, que não cabe em uma linha só e vai para o rodapé', [(0x600 + 2 * i, i) for i in range(12)])] + [('Trapaça %d' % i, [(0x800 + 2 * i, i)]) for i in range(6, 41)])
TR_INGLES = {'Vidas infinitas': 'Infinite lives', 'Começa com 5 vidas': 'Start with 5 lives', 'Trapaça 6': 'A cheat with a long name in English, which needs the two lines'}
def sh(*a): sp.run(a, check=True, stdout=sp.DEVNULL)
def mkfs():
    for n in ('mkfs.fat', 'mkfs.vfat'):
        p = shutil.which(n, path=os.environ.get('PATH', '') + ':/usr/local/sbin:/opt/homebrew/sbin:/usr/sbin:/sbin')
        if p: return p
    raise SystemExit('falta: brew install dosfstools mtools')
def rom(nome):
    d = bytearray(random.Random(nome).randbytes(131072)); d[:8] = b'\0\xff\xff\0\0\0\2\0'; d[0x100:0x110] = b'SEGA MEGA DRIVE '
    d[0x1a4:0x1a8] = b'\0\1\xff\xff'; d[0x1b0:0x1bc] = b' ' * 12; d[0x1f0:0x1f3] = b'JUE'; d[0x200:0x204] = b'\x60\xfe\x4e\x71'; return d
def criar(out, modo):
    frag = modo == 'trechos'
    if os.path.exists(out): os.remove(out)
    with open(out, 'wb') as f: f.truncate((300 if frag else 500 if modo == 'fat16' else 2200) << 20)
    sh(mkfs(), '-F16' if modo == 'fat16' else '-F32', '-s', '1' if frag else '16' if modo == 'fat16' else '64', out)
    sh('mmd', '-i', out, '::MEGA', '::MEGA/SAVE', '::MEGA/SNAP', '::01 USA Games (A-M)', '::Master Games', '::32X')
    sh('mcopy', '-i', out, R + ('/original' if modo == 'original' else '/dist/MEGA') + '/MEGAOS.bin', '::MEGA/MEGAOS.bin')
    sh('mcopy', '-i', out, R + '/original/OSCFG.BIN', '::MEGA/')
    tmp = tempfile.mkdtemp()
    try:
        if frag:   # enche de arquivos pequenos e apaga metade, para o COVERS.DAT ficar em pedacos
            h = [tmp + '/%03d' % i for i in range(240)]; sh('mmd', '-i', out, '::H')
            for p in h: open(p, 'wb').write(b'x' * 61440)
            sh('mcopy', '-i', out, *h, '::H/'); sh('mdel', '-i', out, *['::H/%03d' % i for i in range(0, 240, 2)])
            with open(out, 'r+b') as f: f.seek(512 + 488); f.write(b'\xff' * 8)
        if modo not in ('original', 'semcapas'): sh('mcopy', '-i', out, R + '/dist/MEGA/FAVORITO.DAT', '::MEGA/')
        nomes = [l.rstrip('\n').split('\t')[2] for l in open(R + '/data/lista-do-pacote.tsv', encoding='utf-8')]
        if 'UNICO' in os.environ:      # so nomes que ja se separam nas 4 primeiras letras: a ordem e a mesma nos menus de antes da 1.6
            v = {}; [v.setdefault((p.split('/')[1], os.path.basename(p)[:4].lower()), p) for p in nomes if os.path.basename(p)[:4].isalnum() and os.path.basename(p)[:4].isascii() and not os.path.basename(p)[0].isdigit()]; nomes = list(v.values())
        b = lambda k, ini, n: [x for x in (os.path.basename(p) for p in nomes if k in p and not p.endswith('/')) if x[0] in ini][:n]
        cov = R + '/data/COVERS.DAT'
        if frag:   # so algumas capas, para caber em poucos buracos
            import sys; sys.path.insert(0, R + '/tools'); import capas
            it = capas.unpack(cov); quero = [capas.fnv(os.path.splitext(n)[0]) for n in b('/01 USA', 'CDEG', 40)]
            cov = tmp + '/c.dat'; capas.pack({h: it[h] for h in list(it)[:40] + [q for q in quero if q in it]}, cov)
        if modo in ('completo', 'trechos', 'cheio', 'fat16'): sh('mcopy', '-i', out, cov, '::MEGA/COVERS.DAT')
        if modo in ('completo', 'trechos', 'fat16'):   # fichas de mentira: uma sim, uma sem foto, uma sem alguns dados, uma sem ficha
            import sys; sys.path.insert(0, R + '/tools'); import capas, fichas; from PIL import Image
            g = Image.radial_gradient('L'); im = Image.merge('RGB', (g, g.rotate(90), Image.linear_gradient('L'))); foto = fichas.ficha(im, FICHA); it = {}
            for i, n in enumerate(sorted(b('/01 USA', 'CDEG', 100))):
                if i % 4 < 3: it[capas.fnv(os.path.splitext(n)[0])] = [foto, fichas.ficha(None, FICHA), foto[:344] + fichas.ficha(None, ['', FICHA[1], '', '', FICHA[4]])[344:]][i % 4]
            import trapacas; tr = {capas.fnv('Jogo %d (USA)' % i): trapacas.jogo([], [('Nada', [(2, 3)])]) for i in range(700)}      # enche o indice: varios setores
            for i, n in enumerate(sorted(b('/01 USA', 'CDEG', 100))):
                if i % 2 == 0: tr[capas.fnv(os.path.splitext(n)[0])] = trapacas.jogo(TRAPACAS[0], [(trapacas.dois(t, TR_INGLES.get(t)), c) for t, c in TRAPACAS[1]])
            trapacas.pack(tr, tmp + '/t.dat'); sh('mcopy', '-i', out, tmp + '/t.dat', '::MEGA/TRAPACAS.DAT')
            fichas.pack(it, tmp + '/f.dat'); sh('mcopy', '-i', out, tmp + '/f.dat', '::MEGA/FICHAS.DAT')
        if modo == 'cheio':
            raiz = tmp + '/r'; topo = set()
            for p in nomes:
                p = p.split('/', 1)[1]
                if p.startswith('MEGA/') or not p or p.endswith('/'): continue
                os.makedirs(os.path.dirname(raiz + '/' + p), exist_ok=True); open(raiz + '/' + p, 'wb').write(b'x' * 64); topo.add(p.split('/')[0])
            sh('mcopy', '-s', '-D', 'o', '-i', out, *[raiz + '/' + t for t in sorted(topo)], '::'); return
        for fs, dst in ((b('/01 USA', 'CDEG', 100), '01 USA Games (A-M)'), (b('/Master Games/', 'AS', 40), 'Master Games'), ([x for x in b('/32x/', 'ABCD3', 60) if x.endswith('.32x')][:25], '32X')):
            ps = []
            for n in fs: ps.append(tmp + '/' + n); open(ps[-1], 'wb').write(rom(n))
            sh('mcopy', '-i', out, *ps, '::' + dst + '/')
        if modo == 'semcapas': open(tmp + '/Leia isto.txt', 'w').write('LEIA' * 200); sh('mcopy', '-i', out, tmp + '/Leia isto.txt', '::32X/')
    finally: shutil.rmtree(tmp)
