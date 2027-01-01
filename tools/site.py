"""Gera os dados do site (docs/site). Uso: site.py menu [--refazer] | capas | fichas | trapacas

menu   docs/site/versoes/X.json e docs/site/versoes.json, para a versao mais nova de VERSOES. Uma versao ja gerada so muda com
       --refazer: depois de publicada, crie outra. Cada arquivo diz o que muda entre original/MEGAOS.bin e dist/MEGA/MEGAOS.bin. So entram bytes nossos; os que
       vem da fonte do fabricante (letras com acento) viram copias a partir do arquivo de quem usa o site.
capas  docs/site/capas.json: nomes e tamanhos das capas do libretro-thumbnails (nenhuma imagem).
fichas docs/site/fichas.json: dados dos jogos (libretro-database, CC BY-SA 4.0) e nomes das fotos de tela (libretro-thumbnails).
trapacas docs/site/trapacas.json: trapacas de Mega Drive que mudam a ROM (libretro-database, CC BY-SA 4.0), com as descricoes comuns traduzidas.
       Usa o mesmo commit do arquivo que ja existe; --atualizar pega o mais novo."""
import base64, collections, hashlib, json, os, re, subprocess, sys, unicodedata, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = R + '/docs/site/'
# a mais nova primeiro; novidades_en aparece no site em ingles, e idioma diz que o menu tem as duas linguas. Para lancar outra, acrescente uma linha no topo, rode make e make site, e crie a Release vX no GitHub
VERSOES = [
    {'versao': '1.6', 'data': '2027-01-01', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'fichas': True, 'trapacas': True, 'idioma': True, 'meuTema': True,
     'novidades': ['A em um jogo abre a ficha dele, com Jogar, Favorito e Trapaças. A de novo joga', 'Menu principal refeito, com favoritos, jogos recentes, busca, último jogo, tema e ajuda', 'Telas com mais espaço entre as linhas, e nada mais cortado na borda', 'Quantos jogos há em cada pasta', 'Lista em ordem natural: Sonic 2 antes de Sonic 10', 'Tema com a sua imagem, feito aqui no site',
        'No site: capas em caixa 3D, trapaças suas e um teste de controle'],
     'novidades_en': ['A on a game opens its page, with Play, Favorite and Cheats. A again plays', 'New main menu, with favorites, recent games, search, last game, theme and help', 'More space between the lines, and nothing cut off at the edge', 'How many games each folder has', 'Natural order in the list: Sonic 2 before Sonic 10', 'A theme with your own picture, made here on the site',
        'On the site: 3D box covers, your own cheats and a controller test']},
    {'versao': '1.5', 'data': '2026-12-27', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'fichas': True, 'trapacas': True, 'idioma': True, 'novidades': ['Menu em português ou em inglês: a troca fica em menu principal > Tema e som'],
     'novidades_en': ['Menu in English or Portuguese: switch in main menu > Tema e som > Idioma/Language']},
    {'versao': '1.4', 'data': '2026-12-24', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'fichas': True, 'trapacas': True, 'novidades': ['Trapaças por jogo: vidas infinitas, invencível e outras. Aperte A em um jogo e escolha Trapaças'],
     'novidades_en': ['Cheats for each game: infinite lives, invincibility and more. Press A on a game and choose Cheats']},
    {'versao': '1.3', 'data': '2026-12-24', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'fichas': True, 'novidades': ['Jogos recentes no menu principal: os últimos jogos abertos, com o mais novo em cima'],
     'novidades_en': ['Recent games in the main menu: the last games you opened, newest first']},
    {'versao': '1.2', 'data': '2026-12-24', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'fichas': True, 'novidades': ['Ficha do jogo: foto, ano, gênero, jogadores e produtora. Aperte A em um jogo e escolha Ficha do jogo'],
     'novidades_en': ['Game info: screenshot, year, genre, players and developer. Press A on a game and choose Game info']},
    {'versao': '1.1', 'data': '2026-12-24', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'novidades': ['A primeira tela mostra só os seus jogos: a pasta MEGA, o nome do cartão e itens ocultos não aparecem mais na lista'],
     'novidades_en': ['The first screen shows only your games: the MEGA folder, the card name and hidden items no longer appear in the list']},
    {'versao': '1.0', 'data': '2026-12-24', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'novidades': ['Capas dos jogos ao lado da lista', 'Busca em todo o cartão', 'Favoritos e jogados recentemente',
        'Temas MEGA X7 PLUS, Hedgehog e Kombat, com sons no menu', 'Menu em português, com explicação das opções', 'Ao sair de um jogo, volta para a mesma pasta'],
     'novidades_en': ['Game covers next to the list', 'Search the whole card', 'Favorites and recently played', 'MEGA X7 PLUS, Hedgehog and Kombat themes, with menu sounds', 'Menu in Portuguese, with an explanation of each option', 'When you leave a game, you return to the same folder']},
]
sha = lambda b: hashlib.sha256(b).hexdigest()

def menu():
    from textos import ACENTOS, letra
    o, n = (open(R + p, 'rb').read() for p in ('/original/MEGAOS.bin', '/dist/MEGA/MEGAOS.bin')); assert len(o) == len(n)
    h = open(R + '/src/hook.prebuilt.bin', 'rb').read(); assert n[0x34000:0x34000 + len(h)] == h and not any(n[0x34000 + len(h):0x39800]), 'src/hook.prebuilt.bin, usado por montar.py, nao e o deste menu: rode make'; h = open(R + '/src/velho.prebuilt.bin', 'rb').read(); assert n[0x28444:0x28444 + len(h)] == h and not any(n[0x28444 + len(h):0x29756]), 'src/velho.prebuilt.bin esta velho: rode make'
    base = dict(zip('áàâãéêíóôõúç', 'aaaaeeiooouc')); copias = []; feito = set()
    ini = 0x39800 + 4 + 4 * int.from_bytes(n[0x39800:0x39802], 'big')
    for i, c in enumerate(ACENTOS):
        g = letra(c, o)
        if c == '…': assert n[ini + i * 32:ini + i * 32 + 32] == g; continue      # desenho todo nosso
        b = base[c.lower()]; b = b.upper() if c.isupper() else b; src = 0x20690 + (ord(b) - 32) * 32
        assert n[ini + i * 32:ini + i * 32 + 32] == g, c
        if c == 'ç' or c == 'Ç': linhas = [(y, y) for y in range(7)]
        elif c.isupper(): linhas = [(2, 1), (3, 2), (4, 4), (5, 5), (6, 6), (7, 7)]
        else: linhas = [(y, y) for y in range(2, 8)]
        for d, s in linhas:
            assert g[d * 4:d * 4 + 4] == o[src + s * 4:src + s * 4 + 4], c
            copias.append([ini + i * 32 + d * 4, src + s * 4, 4]); feito.update(range(copias[-1][0], copias[-1][0] + 4))
    x = 0x33C04                                 # tabela do ingles (src/idioma.h): os textos iguais aos do original sao copias
    for _ in 'xx':
        while n[x]:
            t = n[x + 3:x + 3 + n[x]].split(b'\0')[0]; s = o.find(t + b'\0', 0x33400, 0x33B00) if len(t) > 3 else -1
            if s >= 0: copias.append([x + 3, s, len(t)]); feito.update(range(x + 3, x + 3 + len(t)))
            x += 3 + n[x]
        x = int.from_bytes(n[0x33C00:0x33C04], 'big')
    tr = []; i = 0; muda = lambda i: n[i] != o[i] or 0x28444 <= i < 0x29756        # a area antiga e toda nossa: vai inteira
    while i < len(n):
        if not muda(i) or i in feito: i += 1; continue
        j = i
        while j < len(n) and muda(j) and j not in feito: j += 1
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
GG = 'ABCDEFGHJKLMNPRSTVWXYZ0123456789'
def codigo(p):     # Game Genie ou Action Replay -> (endereco, valor); None se nao der para usar
    p = p.strip().upper(); m = re.fullmatch(r'([0-9A-F]{6}):?([0-9A-F]{4})', p)
    if m: r = int(m[1], 16), int(m[2], 16)
    elif re.fullmatch('[%s]{4}-?[%s]{4}' % (GG, GG), p):
        v = 0
        for x in p.replace('-', ''): v = v << 5 | GG.index(x)
        q = dict(zip('ijklmnopIJKLMNOPABCDEFGHdefghabcQRSTUVWX', format(v, '040b'))); r = tuple(int(''.join(map(q.get, x)), 2) for x in ('ABCDEFGHIJKLMNOPQRSTUVWX', 'abcdefghijklmnop'))
    else: return None
    return r if r[0] < 0x400000 and r[0] % 2 == 0 else None        # o cartucho so aplica codigos da ROM
def trapacas():
    import glob, html, tempfile; from textos import ACENTOS; from traduz import traduz
    P = 'cht/Sega - Mega Drive - Genesis'; D = tempfile.mkdtemp(); git = lambda *a: subprocess.check_output(['git', '-C', D, *a], text=True)      # so a pasta das trapacas
    git('clone', '-q', '--depth', '1', '--filter=blob:none', '--sparse', 'https://github.com/libretro/libretro-database', '.'); git('sparse-checkout', 'set', P)
    if '--atualizar' not in sys.argv: c = json.load(open(S + 'trapacas.json', encoding='utf-8'))['commit']; git('fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', c); git('checkout', '-q', c)
    c = git('rev-parse', 'HEAD').strip(); jogos = collections.defaultdict(list); T = collections.Counter(); textos = {}; nomes = {}; ing = collections.defaultdict(collections.Counter); ingles = {}
    for a in sorted(glob.glob(glob.escape(D + '/' + P) + '/*.cht')):
        nome = re.sub(r' \((Action Replay|Game ?Genie)\)$', '', os.path.basename(a)[:-4]); t = open(a, encoding='utf-8', errors='replace').read()
        nome = nomes.setdefault(''.join(x for x in nome.lower().replace('&', '_') if x.isalnum()), nome)      # a fonte repete jogos com outra pontuacao
        ds, cs = ({int(k): v for k, v in re.findall(r'cheat(\d+)_%s\s*=\s*"([^"\n]*)"' % w, t)} for w in ('desc', 'code'))
        for k in sorted(cs):
            v = [codigo(x) for x in re.split(r'[+;, ]+', cs[k]) if x]; T['na fonte'] += 1
            if not v or None in v: continue
            v = list(dict.fromkeys(v)); d = html.unescape(html.unescape(ds.get(k, ''))); tit = re.escape(nome.split(' (')[0]); d = re.sub(r'\s+- +%s(?: \(.*)?$' % tit, '', d)
            d = ' '.join(''.join(x if ' ' <= x <= '~' else ' ' for x in unicodedata.normalize('NFKD', d.replace('\u2019', "'")) if not unicodedata.combining(x)).split())
            if d and len({x for x, _ in v}) == len(v): jogos[nome].append((d, v))
    itens = []
    for nome, l in sorted(jogos.items()):
        ms = [(d, v) for d, v in l if re.fullmatch(r'master code\W*(\(improved\).*|(must be entered|only necessary).*)?', d.lower())]; m = next((v for d, v in ms if 'improved' in d.lower()), ms[0][1] if ms else [])
        fim = []; vistos = set()
        for d, v in l:
            if any(d is x for x, _ in ms) or len(v) + len(m) > 16 or tuple(v) in vistos: continue
            vistos.add(tuple(v)); p = traduz(d); T['traduzidas'] += bool(p); f = (p or d[0].upper() + d[1:])[:77].strip(); ing[f][(d[0].upper() + d[1:].rstrip('.')).replace('ranade', 'renade')] += 1; fim.append((not (p and re.search('nfinit|nvenc|ntoc|parado', p)), p is None, f, v))
        fim.sort(key=lambda x: x[0]); fim = fim if len(fim) <= 128 else sorted(sorted(fim, key=lambda x: x[:2])[:128], key=lambda x: x[0])       # as mais procuradas primeiro; cabem 128
        while fim and 8 + sum(84 + 6 * len(x[3]) for x in fim) + 6 * len(m) > 32 * 512: fim.pop()
        if not fim: continue
        vez = collections.Counter(); novo = []                      # nomes repetidos no mesmo jogo: "Invencivel (2)"
        for a, b, d, v in fim: vez[d] += 1; novo.append((a, b, d if vez[d] == 1 else '%s (%d)' % (d[:71].strip(), vez[d]), v)); ingles[novo[-1][2]] = (d, '' if vez[d] == 1 else ' (%d)' % vez[d], b)
        fim = novo; h = lambda v: ''.join('%06X%04X' % x for x in v); T['jogos'] += 1; T['trapacas'] += len(fim); T['com mestre'] += bool(m)
        itens.append([nome, h(m), *(y for x in fim for y in (textos.setdefault(x[2], len(textos)), h(x[3])))])
    assert all(' ' <= x <= '~' or x in ACENTOS for t in textos for x in t)
    def em_ingles(t):       # '' = igual ao portugues; a grafia mais comum na fonte, no espaco que sobra nos 80 bytes do texto
        d, n, igual = ingles[t]; e = min(ing[d], key=lambda x: (-ing[d][x], x)); k = 78 - len(t) - len(n); T['ingles cortado'] += not igual and len(e) > k
        return '' if igual or k < 12 else e[:k].strip() + n
    json.dump({'commit': c, 'textos': list(textos), 'ingles': [em_ingles(t) for t in textos], 'itens': itens}, open(S + 'trapacas.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(dict(T), 'trapacas.json:', os.path.getsize(S + 'trapacas.json'), 'bytes')
{'menu': menu, 'capas': capas, 'fichas': fichas, 'trapacas': trapacas}[sys.argv[1]]()
