"""Gera os dados do site (docs/site). Uso: site.py menu [--refazer] | capas

menu   docs/site/versoes/X.json e docs/site/versoes.json, para a versao mais nova de VERSOES. Uma versao ja gerada so muda com
       --refazer: depois de publicada, crie outra. Cada arquivo diz o que muda entre original/MEGAOS.bin e dist/MEGA/MEGAOS.bin. So entram bytes nossos; os que
       vem da fonte do fabricante (letras com acento) viram copias a partir do arquivo de quem usa o site.
capas  docs/site/capas.json: nomes e tamanhos das capas do libretro-thumbnails (nenhuma imagem)."""
import base64, hashlib, json, os, subprocess, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = R + '/docs/site/'
# a mais nova primeiro. Para lancar outra, acrescente uma linha no topo, rode make e make site, e crie a Release vX no GitHub
VERSOES = [
    {'versao': '1.1', 'data': '2026-12-24', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'novidades': ['A primeira tela mostra só os seus jogos: a pasta MEGA, o nome do cartão e itens ocultos não aparecem mais na lista']},
    {'versao': '1.0', 'data': '2026-12-24', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'novidades': ['Capas dos jogos ao lado da lista', 'Busca em todo o cartão', 'Favoritos e jogados recentemente',
        'Temas MEGA X7 PLUS, Hedgehog e Kombat, com sons no menu', 'Menu em português, com explicação das opções', 'Ao sair de um jogo, volta para a mesma pasta']},
]
sha = lambda b: hashlib.sha256(b).hexdigest()

def menu():
    from textos import ACENTOS, letra
    o, n = (open(R + p, 'rb').read() for p in ('/original/MEGAOS.bin', '/dist/MEGA/MEGAOS.bin')); assert len(o) == len(n)
    h = open(R + '/src/hook.prebuilt.bin', 'rb').read(); assert n[0x34000:0x34000 + len(h)] == h and not any(n[0x34000 + len(h):0x38000]), 'src/hook.prebuilt.bin, usado por montar.py, nao e o deste menu: rode make'
    base = dict(zip('áàâãéêíóôõúç', 'aaaaeeiooouc')); copias = []; feito = set()
    ini = 0x38000 + 4 + 4 * int.from_bytes(n[0x38000:0x38002], 'big')
    for i, c in enumerate(ACENTOS):
        g = letra(c, o); b = base[c.lower()]; b = b.upper() if c.isupper() else b; src = 0x20690 + (ord(b) - 32) * 32
        assert n[ini + i * 32:ini + i * 32 + 32] == g, c
        if c == 'ç' or c == 'Ç': linhas = [(y, y) for y in range(7)]
        elif c.isupper(): linhas = [(2, 1), (3, 2), (4, 4), (5, 5), (6, 6), (7, 7)]
        else: linhas = [(y, y) for y in range(2, 8)]
        for d, s in linhas:
            assert g[d * 4:d * 4 + 4] == o[src + s * 4:src + s * 4 + 4], c
            copias.append([ini + i * 32 + d * 4, src + s * 4, 4]); feito.update(range(copias[-1][0], copias[-1][0] + 4))
    tr = []; i = 0
    while i < len(n):
        if n[i] == o[i] or i in feito: i += 1; continue
        j = i
        while j < len(n) and n[j] != o[j] and j not in feito: j += 1
        tr.append([i, base64.b64encode(n[i:j]).decode()]); i = j
    t = bytearray(o)
    for a, b in tr: b = base64.b64decode(b); t[a:a + len(b)] = b
    for d, s, k in copias: t[d:d + k] = o[s:s + k]
    assert bytes(t) == n
    assert n[:0x20400] == o[:0x20400]          # carregador e FPGA: nunca mudam, identificam a versao do cartucho
    v = VERSOES[0]; arq = S + 'versoes/%s.json' % v['versao']; ind = S + 'versoes.json'
    velhas = {x['versao']: x['sha'] for x in json.load(open(ind))['versoes']} if os.path.exists(ind) else {}
    if velhas.get(v['versao'], sha(n)) != sha(n) and '--refazer' not in sys.argv: sys.exit('A versao %s ja existe com outro menu. Acrescente uma versao em VERSOES.' % v['versao'])
    velhas[v['versao']] = sha(n)
    json.dump({'shaNovo': sha(n), 'copias': copias, 'trechos': tr}, open(arq, 'w'), separators=(',', ':'))
    json.dump({'tamanho': len(o), 'shaOriginal': sha(o), 'shaBase': sha(o[:0x20400]), 'versoes': [{**x, 'sha': velhas[x['versao']]} for x in VERSOES]}, open(ind, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('versao', v['versao'], sha(n)[:8], len(tr), 'trechos,', os.path.getsize(arq), 'bytes')

def baixa(u):
    for t in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'python'}), timeout=60).read()
        except Exception:
            if t == 3: raise
def capas():
    out = {}
    for k, r in (('md', 'Sega_-_Mega_Drive_-_Genesis'), ('sms', 'Sega_-_Master_System_-_Mark_III'), ('32x', 'Sega_-_32X')):
        c = subprocess.check_output(['git', 'ls-remote', 'https://github.com/libretro-thumbnails/' + r, 'HEAD'], text=True).split()[0]
        j = json.loads(baixa('https://api.github.com/repos/libretro-thumbnails/%s/git/trees/%s?recursive=1' % (r, c))); assert not j['truncated']
        P = 'Named_Boxarts/'; t = {x['path'][len(P):]: x for x in j['tree'] if x['path'].startswith(P) and x['path'].endswith('.png')}
        real = {n: x['size'] for n, x in t.items() if x['mode'] != '120000' and x['size'] >= 500}; links = [n for n, x in t.items() if x['mode'] == '120000']
        url = lambda n: 'https://raw.githubusercontent.com/libretro-thumbnails/%s/%s/%s' % (r, c, urllib.parse.quote(P + n))
        with ThreadPoolExecutor(8) as p: alvo = dict(zip(links, p.map(lambda n: baixa(url(n)).decode().strip().split('/')[-1], links)))
        itens = [[n[:-4], s // 1024 + 1] for n, s in real.items()]
        for n in links:
            a = alvo[n]
            for _ in range(5): a = alvo.get(a, a)
            if a in real: itens.append([n[:-4], real[a] // 1024 + 1, a[:-4]])
        out[k] = {'repo': r, 'commit': c, 'itens': sorted(itens)}; print(k, len(itens), 'capas,', len(links), 'atalhos')
    json.dump(out, open(S + 'capas.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('capas.json:', os.path.getsize(S + 'capas.json'), 'bytes')
{'menu': menu, 'capas': capas}[sys.argv[1]]()
