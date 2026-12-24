"""Gera os dados do site (docs/site). Uso: site.py menu [--refazer] | capas | fichas

menu   docs/site/versoes/X.json e docs/site/versoes.json, para a versao mais nova de VERSOES. Uma versao ja gerada so muda com
       --refazer: depois de publicada, crie outra. Cada arquivo diz o que muda entre original/MEGAOS.bin e dist/MEGA/MEGAOS.bin. So entram bytes nossos; os que
       vem da fonte do fabricante (letras com acento) viram copias a partir do arquivo de quem usa o site.
capas  docs/site/capas.json: nomes e tamanhos das capas do libretro-thumbnails (nenhuma imagem).
fichas docs/site/fichas.json: dados dos jogos (libretro-database, CC BY-SA 4.0) e nomes das fotos de tela (libretro-thumbnails)."""
import base64, collections, hashlib, json, os, re, subprocess, sys, unicodedata, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = R + '/docs/site/'
# a mais nova primeiro. Para lancar outra, acrescente uma linha no topo, rode make e make site, e crie a Release vX no GitHub
VERSOES = [
    {'versao': '1.3', 'data': '2026-12-24', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'fichas': True, 'novidades': ['Jogos recentes no menu principal: os últimos jogos abertos, com o mais novo em cima']},
    {'versao': '1.2', 'data': '2026-12-24', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'fichas': True, 'novidades': ['Ficha do jogo: foto, ano, gênero, jogadores e produtora. Aperte A em um jogo e escolha Ficha do jogo']},
    {'versao': '1.1', 'data': '2026-12-24', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'novidades': ['A primeira tela mostra só os seus jogos: a pasta MEGA, o nome do cartão e itens ocultos não aparecem mais na lista']},
    {'versao': '1.0', 'data': '2026-12-24', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'novidades': ['Capas dos jogos ao lado da lista', 'Busca em todo o cartão', 'Favoritos e jogados recentemente',
        'Temas MEGA X7 PLUS, Hedgehog e Kombat, com sons no menu', 'Menu em português, com explicação das opções', 'Ao sair de um jogo, volta para a mesma pasta']},
]
sha = lambda b: hashlib.sha256(b).hexdigest()

def menu():
    from textos import ACENTOS, letra
    o, n = (open(R + p, 'rb').read() for p in ('/original/MEGAOS.bin', '/dist/MEGA/MEGAOS.bin')); assert len(o) == len(n)
    h = open(R + '/src/hook.prebuilt.bin', 'rb').read(); assert n[0x34000:0x34000 + len(h)] == h and not any(n[0x34000 + len(h):0x38800]), 'src/hook.prebuilt.bin, usado por montar.py, nao e o deste menu: rode make'
    base = dict(zip('áàâãéêíóôõúç', 'aaaaeeiooouc')); copias = []; feito = set()
    ini = 0x38800 + 4 + 4 * int.from_bytes(n[0x38800:0x38802], 'big')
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
GENEROS = {'Action': 'Ação', 'Sports': 'Esportes', 'Platform': 'Plataforma', 'Role-playing (RPG)': 'RPG', 'Racing': 'Corrida', 'Shooter': 'Tiro', "Shoot'em Up": 'Navinha', 'Strategy': 'Estratégia',
    'Adventure': 'Aventura', 'Fighting': 'Luta', "Beat'em Up": 'Briga de rua', "Beat 'em up": 'Briga de rua', 'Puzzle': 'Quebra-cabeça', 'Simulation': 'Simulação', 'Board': 'Tabuleiro', 'Compilation': 'Coletânea',
    'Educational': 'Educativo', 'Pinball': 'Pinball', 'Various': 'Variado', 'Lightgun Shooter': 'Tiro com pistola', 'Gambling': 'Cassino', 'Hunting and Fishing': 'Caça e pesca', 'Quiz': 'Perguntas', 'Music / Dancing': 'Música e dança', 'Casual Game': 'Casual'}
def curto(s):      # cabe na tela: 28 letras, cortando em um espaco
    s = ' '.join(re.sub(r'\?{2,}', '', s).split()); s = 'Sega' if s == 'SEGA' else s; return s if len(s) <= 28 else s[:29].rsplit(' ', 1)[0].rstrip(' /,&-')
def fichas():
    REPO = 'libretro/libretro-database'; c = subprocess.check_output(['git', 'ls-remote', 'https://github.com/' + REPO, 'HEAD'], text=True).split()[0]
    fixo = json.load(open(S + 'capas.json', encoding='utf-8')); textos = {}; out = {'commit': c, 'textos': textos, 'sistemas': {}}     # fotos do mesmo commit das capas
    limpa = lambda s: ''.join(x for x in unicodedata.normalize('NFC', s).lower().replace('&', '_') if x.isalnum()); titulo = lambda s: limpa(re.split(r'\s*[(\[]', s)[0])
    ref = lambda s: textos.setdefault(s, len(textos)) if s else -1
    for k, nome in (('md', 'Sega - Mega Drive - Genesis'), ('sms', 'Sega - Master System - Mark III'), ('32x', 'Sega - 32X')):
        jogos = collections.defaultdict(lambda: [None] * 6)
        for i, (pasta, campo) in enumerate((('releaseyear', 'releaseyear'), ('genre', 'genre'), ('maxusers', 'users'), ('developer', 'developer'), ('publisher', 'publisher'))):
            t = baixa('https://raw.githubusercontent.com/%s/%s/metadat/%s/%s.dat' % (REPO, c, pasta, urllib.parse.quote(nome))).decode()
            for b in re.split(r'\ngame \(', t)[1:]:
                j = re.search(r'(?:comment|name) "([^"]+)"', b); v = re.search(campo + r' (?:"([^"]*)"|(\S+))', b)
                if not j or not v: continue
                v = v[1] or v[2]; v = [lambda: v if re.fullmatch(r'(19|20)\d\d', v) else None, lambda: GENEROS[v], lambda: v if v == '1' else 'até ' + v, lambda: curto(v), lambda: curto(v)][i]()
                if v: jogos[j[1]][i] = v
        r = fixo[k]; a = json.loads(baixa('https://api.github.com/repos/libretro-thumbnails/%s/git/trees/%s?recursive=1' % (r['repo'], r['commit']))); assert not a['truncated']
        P = 'Named_Snaps/'; kb = {}
        for x in a['tree']:
            if x['path'].startswith(P) and x['path'].endswith('.png') and x['mode'] != '120000' and x['size'] >= 300: n = x['path'][len(P):-4]; kb[n] = x['size'] // 1024 + 1; jogos[n][5] = n
        porchave = collections.defaultdict(list); grupos = collections.defaultdict(list)
        for n, v in jogos.items(): porchave[limpa(n)].append(v); grupos[titulo(n)].append(v)
        itens = []
        for n in sorted(jogos):      # o que falta vem do mesmo jogo em outra regiao: o valor mais comum e, no empate, o menor
            v = []
            for i in range(6):
                x = jogos[n][i] or next((w[i] for w in porchave[limpa(n)] if w[i]), None)
                if not x and titulo(n):
                    q = collections.Counter(w[i] for w in grupos[titulo(n)] if w[i]); x = min(q, key=lambda y: (-q[y], len(y), y)) if q else None
                v.append(x)
            itens.append([n, *map(ref, v[:5])] + ([kb[v[5]]] if v[5] else []) + ([v[5]] if v[5] and v[5] != n else []))
        out['sistemas'][k] = {'repo': r['repo'], 'commit': r['commit'], 'itens': itens}; print(k, len(itens), 'fichas,', sum(len(x) > 6 for x in itens), 'com foto')
    out['textos'] = list(textos)
    json.dump(out, open(S + 'fichas.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('fichas.json:', os.path.getsize(S + 'fichas.json'), 'bytes')
{'menu': menu, 'capas': capas, 'fichas': fichas}[sys.argv[1]]()
