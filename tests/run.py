"""Testes no simulador. Uso: run.py [nome ...]   Cada caso roda em seu proprio processo."""
import concurrent.futures as cf, os, random, subprocess, sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))) + '/tools'); from textos import ACENTOS
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/sim')
OR, NV = R + '/original/MEGAOS.bin', R + '/dist/MEGA/MEGAOS.bin'; sd = lambda m: R + '/build/%s-%s.img' % ('u' if 'UNICO' in os.environ else 't', m)
PAN = 0xF1030   # plano B: onde fica o mapa da capa

def capa(e):       # os 16 x 21 blocos da capa estao todos no lugar
    return all(e.r.r16(PAN + ((3 + y) * 64 + 23 + x) * 2) & 0x7FF == 0x40 + y * 16 + x for y in range(21) for x in range(16))
def navegar(so, img, ks):
    from emu import Emu
    e = Emu(so, img); e.frame(150); r = []
    for k in ks:
        if so == OR and not e.r.r16(0xF000A): e.r.w_block(e.r.r32(0xF01A2), b'\0\3')     # o novo esconde MEGA, a ultima das 4 pastas da raiz
        e.press(k, 4, 40)
        if so == OR and not e.r.r16(0xF000A): e.r.w_block(e.r.r32(0xF01A2), b'\0\3')
        if e.map != 0x321F: r.append('jogo'); break
        n = e.r.r32(0xF01A2); nome = bytes(e.r.r_block(0xF3E38, 16)).split(b'\0')[0]
        r.append((0 if nome in (b'SAVE',) else e.r.r16(n), e.r.r16(0xF0008), e.r.r16(0xF000A), nome))
    return r
def igual(seed):   # mesmos botoes no original e no novo: mesma pasta, linha e lista
    ks = [random.Random(100 + seed).choice('DDDUURLABBACB') for _ in range(25)]
    # a pasta MEGA tem um arquivo a mais (COVERS.DAT); a partir dela a comparacao para
    a, b = navegar(OR, sd('original'), ks), navegar(NV, sd('completo'), ks)
    for x, y in zip(a, b):
        if 'jogo' not in (x, y) and x[3] == y[3] == b'SAVE': return
        assert x == y, (x, y)
def abrir(so, img, ks, alvo=None):      # alvo = [nome]: vazio, anota o jogo escolhido; senao, procura o mesmo jogo, porque a ordem da lista mudou na 1.6
    from emu import Emu
    e = Emu(so, img); e.frame(150); nome = lambda: bytes(e.r.r_block(0xF3E38 + e.r.r16(0xF0008) % PAG * 272, 250)).split(b'\0')[0]
    for i, k in enumerate(ks):
        if alvo is not None and i == len(ks) - 2:
            if not alvo: alvo.append(nome())
            n = 0
            while nome() != alvo[0]: e.press('D', 4, 30); n += 1; assert n < 90, alvo
        e.press(k, 4, 30)
    n = 0
    while e.map != 0x3210 and n < 900: e.frame(1); n += 1
    e.frame(3); assert e.map == 0x3210, 'o jogo nao abriu'
    for w in range(4): e.ph[w << 20:(w + 1) << 20] = bytes(e.r.r_block(w << 20, 1 << 20))
    return bytes(e.ph[:15 << 20]), [(x, v) for a, x, v in e.regs if x not in (0x14, 0x18, 0x1A)]
def jogo(ks):      # memoria do jogo e registradores do cartucho iguais aos do original
    alvo = []; b = abrir(NV, sd('completo'), ks, alvo); a = abrir(OR, sd('original'), ks, alvo); assert a[0] == b[0] and a[1] == b[1] and any(a[0][:1 << 20])
def com_capa(modo, tem):
    from emu import Emu
    e = Emu(NV, sd(modo)); e.frame(200); e.press('A', 4, 40); v = []
    for _ in range(12): e.press('D', 4, 40); v.append(capa(e))
    assert any(v) == tem, v
    if modo == 'trechos':   # a tabela em 0xA4000 {setor, lba} tem de ter varios pedacos
        n = 0
        while e.r.r32(0xA4000 + 8 * (n + 1)) > e.r.r32(0xA4000 + 8 * n): n += 1
        assert n > 3, n
def boot():        # o carregador do proprio arquivo le o MEGAOS.bin inteiro do cartao e entra no menu
    from emu import Emu
    e = Emu(NV, sd('completo')); full = bytes(e.r.r_block(0x20400, 0x1FC00)); e.r.w_block(0x20400, b'\x11' * (0x100000 - 0x20400)); e.c.w_pc(0x200)
    for _ in range(40):
        e.frame(60)
        if e.sd_reads > 2000: break
    e.frame(150); assert bytes(e.r.r_block(0x39800, 0x6800)) == full[0x19400:] and bytes(e.r.r_block(0x20400, 0x13000)) == full[:0x13000]; assert e.r.r16(e.r.r32(0xF01A2)) == 3, 'a lista nao abriu'
def simples(n):    # mesma regra de busca.h: sem extensao, so letras e numeros, sem acento
    acc = 'aaaaaaaceeeeiiiidnooooo.ouuuuypy'; n = os.path.splitext(n)[0].lower()
    return ''.join(c if c.isascii() and c.isalnum() else acc[ord(c) & 31] if ord(c) >= 0xC0 else '' for c in n).replace('.', '')
def nomes(modo):   # jogos da imagem, segundo o mtools
    o = subprocess.run(['mdir', '-/', '-b', '-i', sd(modo), '::'], capture_output=True, text=True, check=True).stdout
    return [p[3:] for p in o.splitlines() if p[-1] != '/' and not p.startswith('::/MEGA/') and p.rsplit('.', 1)[-1].lower() in ('bin', 'sms', 'gen', '32x', 'md', 'smd', 'sg') and not os.path.basename(p).startswith('.')]
def esperado(modo, texto):
    ps = [w for w in texto.lower().split()]; j = ''.join(ps)
    a = [(not simples(os.path.basename(p)).startswith(j), simples(os.path.basename(p))) for p in nomes(modo)]
    return [n for r, n in sorted(x for x in a if all(w in x[1] for w in ps))]
def esperar(e, f, n=6000):
    while not f():
        e.frame(1); n -= 1; assert n, 'demorou demais'
def segura_c(e):   # abre a busca e espera o teclado
    e.press('C', 40, 0); esperar(e, lambda: tela(e, 26).startswith(('A digita', 'A type'))); e.frame(10)
def ver(e): e.press('S', 4, 0); esperar(e, lambda: tela(e, 1).startswith(('Pág.', 'Pg.')), 600); e.frame(40)
def letra(c): return chr(c) if 32 <= c < 127 else ACENTOS[c - 0xA0] if 0xA0 <= c < 0xA0 + len(ACENTOS) else ' '
PAG, MEIA, BARRA = 13, 0x410, 0x3C0      # src/tema.h: linhas por pagina, letras meio bloco abaixo, blocos da barra
def caractere(t):      # bloco -> codigo da letra. Nas linhas a meio bloco, a letra conta na linha do pedaco de cima
    if MEIA <= t < 0x500: return 32 if t & 1 else (c := (t - MEIA) // 2) + (32 if c < 96 else 64)
    return t - 0x4E0
def tela(e, y): return ''.join(letra(caractere(e.r.r16(0xF2E38 + (y * 64 + x) * 2) & 0x7FF)) for x in range(40)).strip()
def linha(i): return (8 + 3 * i) // 2      # linha da tela em que fica o item i da lista
def digitar(e, texto, pos=0):
    for ch in texto.upper():
        if ch == ' ': e.press('C', 3, 3); continue
        k = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'.index(ch)
        while pos // 10 < k // 10 and pos < 30:  # desce primeiro; a ultima linha so tem 6 teclas
            e.press('D', 3, 3); pos = 35 if 25 < pos < 30 else pos + 10
        while pos // 10 > k // 10: e.press('U', 3, 3); pos -= 10
        while pos % 10 < k % 10: e.press('R', 3, 3); pos += 1
        while pos % 10 > k % 10: e.press('L', 3, 3); pos -= 1
        e.press('A', 3, 3)
    return pos
def lista(e):      # nomes que o sistema le da lista atual, pelos ponteiros {setor, _, posicao}
    l = e.r.r32(0xF01A2); r = []
    for i in range(e.r.r16(l)):
        p = e.r.r32(l + 0x6012 + 4 * i); lba, idx = e.r.r32(p), e.r.r16(p + 8); o = lba * 512 + idx * 32 - 32; n = b''
        while e.img[o + 11] == 15:
            x = e.img[o:o + 32]; n += x[1:11] + x[14:26] + x[28:32]
            if x[0] & 0x40: break
            o -= 32
        r.append(n.decode('utf-16le').split('\0')[0])
    return r
# O menu original le cortado o nome que cai na divisa entre dois pedacos (clusters) da pasta; so esse caso, sem extensao, e aceito
def busca(modo, textos, ini=''):
    from emu import Emu
    e = Emu(NV, sd(modo)); e.frame(150)
    for k in ini: e.press(k, 4, 30)
    antes = (lista(e) if ini else None, e.r.r16(0xF0008), e.r.r16(0xF000A))
    for t in textos:
        segura_c(e); assert int(tela(e, 1).split()[-2]) == len(nomes(modo)), tela(e, 1)
        digitar(e, t); ver(e); v = esperado(modo, t); assert v, 'texto sem resultado: ' + t
        l = lista(e); r = [simples(n) for n in l]; v = v[:2048]
        dif = [(n, y) for n, x, y in zip(l, r, v) if x != y and ('.' in n[-5:] or not y.startswith(x[:3]))]   # nome cortado na divisa: ver abaixo
        assert len(r) == len(v) and not dif, (t, len(r), len(v), dif[:5])
        assert e.r.r16(0xF000A) == antes[2] + 1 and e.r.r16(0xF0008) == 0
        assert bytes(e.r.r_block(0xF3E38, 100)).split(b'\0')[0].decode('latin1') == lista(e)[0]
        e.press('D', 4, 40); assert e.r.r16(0xF0008) == (len(r) > 1)
    e.press('B', 4, 60); assert (e.r.r16(0xF0008), e.r.r16(0xF000A)) == antes[1:]; assert not ini or lista(e) == antes[0]
def busca_teclas(): # apagar, cancelar, sem resultado, toque curto em C e area temporaria estragada
    from emu import Emu
    e = Emu(NV, sd('completo')); e.frame(150); e.press('A', 4, 40); e.press('D', 4, 40); a = lista(e)
    segura_c(e); p = digitar(e, 'zzzq'); e.frame(30); assert 'Nenhum' in tela(e, 13), tela(e, 13)
    e.press('S', 4, 40); assert tela(e, 26).startswith(('A digita', 'A type')), 'START sem resultado nao pode sair'
    for _ in range(4): e.press('B', 4, 20)
    assert 'Nenhum' not in tela(e, 13); e.press('B', 4, 40); assert lista(e) == a and e.r.r16(0xF0008) == 1 and tela(e, 1).startswith('Pág.'), tela(e, 1)
    e.press('C', 4, 40); assert tela(e, 1) == 'Menu'; e.press('B', 4, 40); assert lista(e) == a
    e.r.w_block(0x60000, b'lixo' * 64); segura_c(e); digitar(e, 'chase'); ver(e); assert [simples(n) for n in lista(e)] == esperado('completo', 'chase') != []
def busca_jogo():  # abrir pelo resultado carrega o mesmo jogo que abrir pela pasta
    from emu import Emu
    e = Emu(NV, sd('completo')); e.frame(150); e.press('A', 4, 40); e.press('D', 4, 40); alvo = lista(e)[1]
    a = abrir(NV, sd('completo'), 'ADAA')
    e = Emu(NV, sd('completo')); e.frame(150); segura_c(e); digitar(e, simples(alvo)[:12]); ver(e); assert lista(e)[0] == alvo, lista(e)[:3]
    assert com(e), 'sem capa no resultado'
    for k in 'AA': e.press(k, 4, 30)
    n = 0
    while e.map != 0x3210 and n < 900: e.frame(1); n += 1
    e.frame(3); assert e.map == 0x3210, 'o jogo nao abriu'
    for w in range(4): e.ph[w << 20:(w + 1) << 20] = bytes(e.r.r_block(w << 20, 1 << 20))
    assert bytes(e.ph[:15 << 20]) == a[0] and [(x, v) for _, x, v in e.regs if x not in (0x14, 0x18, 0x1A)] == a[1]
def com(e): e.frame(60); return capa(e)
# --- favoritos e recentes
def liga(modo, grav=(), so=NV):   # liga o console com as gravacoes ja feitas no cartao
    from emu import Emu
    e = Emu(so, sd(modo))
    for lba, d in grav: e.img[lba * 512:lba * 512 + 512] = d
    e.frame(150); e.press('', 0, 60); return e
def segura(e, b, n=90): e.press(b, 40, n)
def titulo(e): return ' '.join(tela(e, 1).split()[2:])
def so_nosso(e, modo, extra=()):   # tudo o que foi gravado caiu em setores que ja eram do FAVORITO.DAT
    with open(sd(modo), 'rb') as f:
        for lba, d in e.wrote:
            f.seek(lba * 512); v = f.read(512); assert v[:4] == d[:4] == b'MDFV' or lba in extra, hex(lba)
def estrela(e): return [i for i in range(PAG) if caractere(e.r.r16(0xF2E38 + (linha(i) * 64 + 21) * 2) & 0x7FF) == 42]
def favoritos(modo):
    e = liga(modo); segura(e, 'B'); assert e.r.r16(0xF000A) == 0 and not e.wrote   # vazio: so avisa
    e.press('', 0, 150); e.press('A', 4, 40); nomes_ = lista(e)
    for i in range(4):
        if i != 2: segura(e, 'A'); assert i in estrela(e), estrela(e)
        e.press('D', 4, 40)
    assert estrela(e) == [0, 1, 3] and e.r.r16(0xF0008) == 4; so_nosso(e, modo); g = list(e.wrote); assert len(g) == 24
    segura(e, 'B'); assert lista(e) == [nomes_[0], nomes_[1], nomes_[3]] and titulo(e) == 'Favoritos', (lista(e), titulo(e))
    assert estrela(e) == [0, 1, 2]; e.press('B', 4, 60); assert lista(e) == nomes_ and e.r.r16(0xF0008) == 4 and titulo(e) == '' and estrela(e) == [0, 1, 3]
    e = liga(modo, g); segura(e, 'B'); assert lista(e) == [nomes_[0], nomes_[1], nomes_[3]] and e.r.r16(0xF000A) == 1   # depois de desligar
    e.press('D', 4, 40); segura(e, 'A'); assert estrela(e) == [0, 2]; so_nosso(e, modo); g += e.wrote   # tira o segundo
    e = liga(modo, g); segura(e, 'B'); assert lista(e) == [nomes_[0], nomes_[3]] and not e.wrote; return nomes_, g
def fav_energia():  # corta a energia depois de cada setor gravado: vale a lista antiga ou a nova, nunca lixo
    e = liga('fat16'); e.press('A', 4, 40); n = lista(e); segura(e, 'A'); a = list(e.wrote); e.press('D', 4, 40); segura(e, 'A'); b = e.wrote[len(a):]; assert len(a) == len(b) == 8
    for k in range(9):
        e = liga('fat16', a + b[:k]); segura(e, 'B'); assert lista(e) == (n[:2] if k == 8 else n[:1]), (k, lista(e))
        if 0 < k < 8 and k % 3 == 0:   # setor pela metade
            e = liga('fat16', a + b[:k] + [(b[k][0], b[k][1][:200] + bytes(312))]); segura(e, 'B'); assert lista(e) == n[:1], k
def fav_protege():  # um setor do arquivo perdeu a marca: nada e gravado; sem o arquivo: so avisa
    e = liga('fat16'); e.press('A', 4, 40); segura(e, 'A'); g = list(e.wrote)
    e = liga('fat16', g); e.press('A', 4, 40); alvo = g[3][0]
    f = [x for x in range(alvo - 16, alvo + 17) if e.img[x * 512:x * 512 + 4] == b'MDFV']; assert len(f) == 16
    for x in f: e.img[x * 512:x * 512 + 512] = b'jogo' * 128   # como se o arquivo tivesse mudado de lugar
    e.press('D', 4, 40); segura(e, 'A', 10); assert not e.wrote and 'Erro ao gravar' in tela(e, 24), (len(e.wrote), tela(e, 24))
    e = liga('semcapas'); e.press('A', 4, 40); segura(e, 'A', 10); assert 'Falta o arquivo' in tela(e, 24) and not e.wrote, tela(e, 24)
def fav_mudou():    # o jogo mudou de lugar no cartao: acha pelo nome; o que sumiu sai da lista
    e = liga('fat16'); e.press('A', 4, 40); n = lista(e)
    for _ in range(3): segura(e, 'A'); e.press('D', 4, 40)
    g = list(e.wrote); l = e.r.r32(0xF01A2); p = [e.r.r32(l + 0x6012 + 4 * i) for i in (0, 1)]; a, b = [e.r.r32(x) * 512 + e.r.r16(x + 8) * 32 for x in p]
    e = liga('fat16', g)
    ini = lambda o: next(o - 32 * k for k in range(1, 9) if e.img[o - 32 * k] & 0x40 and e.img[o - 32 * k + 11] == 15)
    ea, eb = bytes(e.img[ini(a):a + 32]), bytes(e.img[ini(b):b + 32]); o = ini(a); assert ini(b) == a + 32
    e.img[o:o + len(ea) + len(eb)] = eb + ea        # troca os dois de lugar na pasta
    c = b + 32
    while e.img[c + 11] == 15: e.img[c] = 0xE5; c += 32
    e.img[c] = 0xE5                                 # apaga o terceiro
    segura(e, 'B', 600); assert lista(e) == n[:2], lista(e); so_nosso(e, 'fat16')
def oscfg(modo):    # setores do OSCFG.BIN, que o sistema original regrava ao abrir um jogo
    d = open(R + '/original/OSCFG.BIN', 'rb').read(512); f = open(sd(modo), 'rb'); i = 0
    while (b := f.read(1 << 20)):
        for k in range(0, len(b), 512):
            if b[k:k + 512] == d: return [i + k // 512 + x for x in range(4)]
        i += len(b) // 512
def roda(e):        # abre o jogo escolhido
    for k in 'AA': e.press(k, 4, 30)
    n = 0
    while e.map != 0x3210 and n < 900: e.frame(1); n += 1
    assert e.map == 0x3210, 'o jogo nao abriu'
def recentes():
    cfg = oscfg('fat16'); g = []; e = liga('fat16'); e.press('A', 4, 40); n = lista(e)
    for i in (2, 0, 1, 0):
        e = liga('fat16', g); e.press('A', 4, 40)
        for _ in range(i): e.press('D', 4, 40)
        roda(e); so_nosso(e, 'fat16', cfg); assert any(d[:4] == b'MDFV' for _, d in e.wrote); g += e.wrote
    e = liga('fat16', g); segura(e, 'S'); assert lista(e) == [n[0], n[1], n[2]] and titulo(e) == 'Recentes', (lista(e), titulo(e))
    e.press('D', 4, 40); roda(e); g += e.wrote; e = liga('fat16', g); segura(e, 'S'); assert lista(e) == [n[1], n[0], n[2]]
    e = liga('fat16', g); e.press('S', 4, 0); k = 0
    while e.map != 0x3210 and k < 900: e.frame(1); k += 1
    assert e.map == 0x3210 and not e.wrote, 'START curto tem de abrir o ultimo jogo, sem gravar de novo'
def fav_cheio():    # 252 favoritos: abre todos, recusa o 253o e tira um do meio
    import struct
    e = liga('cheio'); e.press('A', 4, 60); n = lista(e); assert len(n) > 253; segura(e, 'A'); g = list(e.wrote); l = e.r.r32(0xF01A2); it = []
    for i in range(252):
        p = e.r.r32(l + 0x6012 + 4 * i); h = 0x811C9DC5
        for c in simples(n[i]).encode(): h = (h ^ c) * 0x01000193 & 0xFFFFFFFF
        it.append(struct.pack('>IHHI', e.r.r32(p), e.r.r16(p + 8), 0, h))
    b = [bytearray(b'MDFV' + bytes(508)) for _ in range(8)]; struct.pack_into('>IHH', b[0], 4, 9, 252, 0)
    for i, x in enumerate(it): o = 4 + i % 42 * 12; b[2 + i // 42][o:o + 12] = x
    s = 0x4D37
    for x in struct.unpack('>1024I', b''.join(b)): s = ((s << 1) + (s >> 31) + x) & 0xFFFFFFFF
    struct.pack_into('>I', b[0], 12, s); g = list(zip(sorted(x for x, _ in g), map(bytes, b)))
    e = liga('cheio', g); segura(e, 'B', 200); assert lista(e) == n[:252], len(lista(e))
    e.press('B', 4, 60); e.press('A', 4, 60)
    for k in 'R' * (252 // PAG) + 'D' * (252 % PAG): e.press(k, 4, 40)
    e.press('D', 4, 40); assert e.r.r16(0xF0008) == 253; segura(e, 'A', 10); assert 'Limite' in tela(e, 24) and not e.wrote, tela(e, 24); e.press('', 0, 150)
    e.press('U', 4, 40); e.press('U', 4, 40); assert e.r.r16(0xF0008) == 251; segura(e, 'A'); assert e.wrote; so_nosso(e, 'cheio'); g += e.wrote   # tira o 252o
    e = liga('cheio', g); segura(e, 'B', 200); assert lista(e) == n[:251]
def segurado():     # botao mantido apertado ao entrar numa pasta nao favorita nada nem abre jogo
    e = liga('completo'); e.press('A', 120, 40); assert not e.wrote and e.r.r16(0xF000A) == 1 and tela(e, 1).startswith('Pág.')
    e.press('A', 4, 40); assert tela(e, 1) == 'Ficha' and tela(e, 4).startswith('Jogar')
def fundo(e, item, larg, t=0, passo=3):   # o fundo esta inteiro, com a barra de 12 pontos so na linha escolhida; conferido ponto a ponto onde a barra passa
    d = open(R + '/src/temas.bin', 'rb').read(); o = int.from_bytes(d[4 + 4 * t:8 + 4 * t], 'big'); w = lambda i: int.from_bytes(d[o + 2 * i:o + 2 * i + 2], 'big'); tem = capa(e)
    a = (8 + passo * item) * 4 - 2
    def pontos(m, l): b = e.vram[(m & 0x7FF) * 32 + (7 - l if m & 0x1000 else l) * 4:][:4]; v = [b[k >> 1] >> (0 if k & 1 else 4) & 15 for k in range(8)]; return v[::-1] if m & 0x800 else v
    for y in range(28):
        for x in range(40):
            if tem and 3 <= y < 24 and 23 <= x < 39: continue
            v = w(25 + y * 40 + (x if larg or x < 20 or not 3 <= y < 24 else x - 16 if x < 36 else x - 32)); m = e.r.r16(PAN + (y * 64 + x) * 2); assert m == (e.vram[0xE000 + (y * 64 + x) * 2] << 8 | e.vram[0xE001 + (y * 64 + x) * 2]), (x, y)
            if larg and x < larg and y * 8 < a + 12 and y * 8 + 8 > a:
                for l in range(8): assert pontos(m, l) == pontos(w(1) if a <= y * 8 + l < a + 12 else v, l), ('barra', x, y, l)
            else: assert m == v, (x, y)
    n = w(0); assert bytes(e.vram[0x190 * 32:(0x190 + n) * 32]) == d[o + 2 * (25 + 1120):o + 2 * (25 + 1120) + n * 32], 'blocos do fundo estragados'
    assert e.cram[33:47] == [w(8 + i) for i in range(14)]
def tema():         # o fundo volta inteiro depois de cada tela do menu
    e = liga('completo'); fundo(e, 0, 23); e.press('D', 4, 60); fundo(e, 1, 23); e.press('U', 4, 40); e.press('A', 4, 60); fundo(e, 0, 23)
    for ks in ('DDD', 'R', 'CB', 'CDDDDAB', 'CDDDDDDDAB', 'CDDDDDAB', 'CDDDDDDAB', 'AB', 'ADAB', 'ADDAB'):
        for k in ks: e.press(k, 4, 60)
        for _ in range(3):   # fecha as telas que ficaram abertas
            if not tela(e, 1).startswith('Pág.'): e.press('B', 4, 90)
        e.frame(60); assert e.r.r16(0xF000A) == 1; fundo(e, e.r.r16(0xF0008) % PAG, 23)
    segura_c(e); fundo(e, 99, 0); digitar(e, 'chase'); ver(e); e.frame(60); fundo(e, 0, 23)
    segura(e, 'A'); segura(e, 'B'); e.frame(60); fundo(e, 0, 23); e.press('B', 4, 60); e.press('B', 4, 60); fundo(e, 0, 23)
    a = tela(e, 26); e.frame(300); b = tela(e, 26); assert a != b and 'Favoritos' in a + b, (a, b)
def terminal():     # montar.py, usado por quem instala pelo terminal, gera o mesmo menu; roda em uma copia so com os arquivos publicados
    import shutil, tempfile
    t = tempfile.mkdtemp()
    try:
        for p in subprocess.run(['git', 'ls-files', '-co', '--exclude-standard', 'src', 'tools', 'montar.py'], cwd=R, capture_output=True, text=True, check=True).stdout.splitlines(): os.makedirs(os.path.dirname(t + '/' + p), exist_ok=True); shutil.copy(R + '/' + p, t + '/' + p)
        subprocess.run([sys.executable, t + '/montar.py', OR], check=True, capture_output=True); assert open(t + '/dist/MEGA/MEGAOS.bin', 'rb').read() == open(NV, 'rb').read(), 'src/hook.prebuilt.bin esta velho: rode make'
    finally: shutil.rmtree(t)
def oculta():       # raiz sem MEGA, sem o nome do cartao e sem itens ocultos; tambem ao voltar de pasta, de jogo e no cartao so com MEGA
    def poe(modo, so_mega=False):
        from emu import Emu
        e = Emu(NV, sd(modo)); m = e.img; o = next(o for o in range(0, 80 << 20, 512) if m[o:o + 11] == b'MEGA       ')
        if so_mega: m[o + 32:o + 512] = bytes(480); return e
        livre = o
        while m[livre]: livre += 32
        for n, a in ((b'MEGA X7    ', 8), (b'SYSTEM~1   ', 0x16), (b'OCULTO  BIN', 0x22), (b'MEGA2      ', 0x10)): m[livre:livre + 32] = n + bytes([a]) + bytes(20); livre += 32
        return e
    for modo in ('completo', 'fat16'):
        def raiz():
            l = e.r.r32(0xF01A2); assert e.r.r16(0xF000A) == 0; s = [tela(e, linha(y)) for y in range(6)]; assert e.r.r16(l) == 4 and s == ['01 USA Games (A-M)', '32X', 'Master Games', 'MEGA2', '', ''], (e.r.r16(l), s)
        e = poe(modo); e.frame(210); raiz(); assert not e.wrote; e.press('U', 4, 40); raiz(); e.press('D', 4, 40); e.press('A', 4, 60); assert e.r.r16(0xF000A) == 1
        e.press('B', 4, 60); raiz(); assert e.r.r16(0xF0008) == 0; segura(e, 'B'); e.press('B', 4, 60); raiz(); e.press('A', 4, 60); segura(e, 'A'); assert e.wrote; e.press('B', 4, 60); raiz()     # favoritos seguem funcionando
        [e.press(k, 4, 60) for k in 'AAA']; espera_jogo(e); e.setmap(0x321F); reinicia(e); assert e.r.r16(0xF000A) == 1; e.press('B', 4, 60); raiz()
    e = poe('completo', True); e.frame(210); assert e.r.r16(e.r.r32(0xF01A2)) == 1 and tela(e, 4) == 'MEGA'     # nada mais para mostrar: fica como antes
    for k in 'DUABLRB': e.press(k, 4, 40)
    e.press('C', 4, 60); assert tela(e, 1) == 'Menu'
def reinicia(e):    # o que acontece ao voltar de um jogo: a memoria abaixo de 0x80000 fica, a de cima e a de video se perdem
    e.vram[:] = bytes(65536); e.cram[:] = [0] * 64; e.c.w_sr(0x2700); e.c.w_pc(0x20400); e.frame(260)
def volta():        # tema, capas, favoritos e busca voltam; favoritar depois disso grava uma copia valida
    e = liga('completo'); e.press('A', 4, 60); n = lista(e); segura(e, 'A'); segura_c(e); digitar(e, 'c'); ver(e); a = len(e.wrote)
    reinicia(e); assert e.r.r16(0xF000A) == 0 and len(e.wrote) == a; fundo(e, 0, 23)
    e.press('A', 4, 90); assert lista(e) == n and capa(e) and estrela(e) == [0]; fundo(e, 0, 23)
    e.press('D', 4, 40); segura(e, 'A'); assert estrela(e) == [0, 1]; so_nosso(e, 'completo'); segura(e, 'B'); assert lista(e) == n[:2]
    reinicia(e); segura_c(e); digitar(e, 'chase'); ver(e); assert [simples(x) for x in lista(e)] == esperado('completo', 'chase')
    reinicia(e); reinicia(e); segura(e, 'B'); assert lista(e) == n[:2] and titulo(e) == 'Favoritos'; g = list(e.wrote)
    e = liga('completo', g); segura(e, 'B'); assert lista(e) == n[:2]
    e.r.w_block(0xD0000, bytes(4096)); e.press('B', 4, 60); e.press('A', 4, 60); segura(e, 'A', 10); assert not e.wrote and 'Erro ao gravar' in tela(e, 24)   # memoria estragada
def janelas():      # titulo branco (paleta 2), textos traduzidos e cores da janela; nada em ingles; desligar opcao funciona
    ESP = {'CDDDDA': ('Opções', 'Região:', 'TODAS', 'Megakey:', 'Menu no jogo:', 'Reset p/ jogo:', 'SIM'), 'CDDDDDDDA': ('Informações do sistema', 'Versão firm.:', 'Console:', '0.0.1980', 'Código KY:')}
    e = liga('completo'); e.press('A', 4, 60); n = lista(e); e.press('C', 4, 60); m = [tela(e, 4 + 2 * i) for i in range(10)]; assert m[:8] == ['Favoritos', 'Jogos recentes', 'Buscar jogo', 'Abrir o último jogo', 'Opções dos jogos', 'Tema, sons e idioma', 'Como usar', 'Dados do cartucho'] and 'CD' not in m[8], m
    for i in range(8): fundo(e, i, 23, passo=4); assert tela(e, 24) and ('segure' in tela(e, 24)) == (i < 3) and ('Atalho' in tela(e, 24)) == (i < 4); e.press('D', 4, 40)
    fundo(e, 0, 23, passo=4); e.press('U', 4, 40); fundo(e, 7, 23, passo=4); [e.press(k, 4, 90) for k in 'AB']; assert tela(e, 1) == 'Menu', 'os dados do cartucho voltam para o menu'; e.press('C', 4, 90); assert lista(e) == n and capa(e); fundo(e, 0, 23)
    e.r.w_block(0xF3D2C, b'\0\0'); e.press('C', 4, 60); assert tela(e, 20) == 'Rodar CD'; e.press('U', 4, 40); fundo(e, 8, 23, passo=4)      # com um Sega CD ligado
    for ks, tx in ESP.items():
        e = liga('completo'); e.press('A', 4, 60)
        for k in ks: e.press(k, 4, 50)
        e.frame(60); s = [tela(e, y) for y in range(28)]; faltam = [t for t in tx if not any(t in l for l in s)]; assert not faltam, (ks, faltam, s)
        y = next(y for y in range(28) if tx[0] in s[y] and y > 1); c = [e.r.r16(0xF2E38 + (y * 64 + x) * 2) for x in range(40)]; x = next(x for x in range(40) if ''.join(letra((v & 0x7FF) - 0x4E0) for v in c[x:x + len(tx[0])]) == tx[0])
        assert all(v >> 13 == 2 for v in c[x:x + len(tx[0])] if v & 0x7FF != 0x500), 'titulo sem ser branco: ' + tx[0]
        assert e.cram[1:5] == [0x222, 0, 0x008, 0xaaa], e.cram[:5]; assert not any(w in l for l in s for w in ('Menu:', 'Game Region', 'Options', 'Select', 'Version', 'System'))
        if ks == 'CDDDDA':
            for k in 'DA': e.press(k, 4, 40)
            assert any('Megakey:' in tela(e, y) and 'NÃO' in tela(e, y) for y in range(28))
def sobre():        # instrucoes com o fundo do tema; A abre os creditos; B volta ao menu e a lista fica inteira
    e = liga('completo'); e.press('A', 4, 60); n = lista(e)
    for k in 'CDDDDDDA': e.press(k, 4, 50)
    s = [tela(e, y) for y in range(28)]; assert s[1].split() == ['Como', 'usar', '1/2'] and s[10].split() == ['A', 'abre', 'favorito'] and s[14].split() == ['C', 'menu', 'busca'] and s[16].split() == ['START', 'último', 'recentes'] and s[19] == 'No jogo    baixo + START: menu' and s[26] == 'A mais  B volta', s; fundo(e, 99, 0)
    e.press('A', 4, 60); s = [tela(e, y) for y in range(28)]; assert s[1].split()[-1] == '2/2' and 'créditos' in s[26] and 'C > Tema, sons e idioma' in s[19], s; fundo(e, 99, 0)
    e.press('A', 4, 60); s = [tela(e, y) for y in range(28)]; assert any('KY Technology' in l for l in s) and 'ftbraian' in s and not any('Botões' in l or 'START' in l for l in s), s
    e.press('B', 4, 60); assert tela(e, 1).startswith('Como usar'); fundo(e, 99, 0)
    e.press('B', 4, 60); assert tela(e, 1) == 'Menu'
    e.press('B', 4, 90); assert lista(e) == n and capa(e); fundo(e, 0, 23)
    e.press('D', 4, 60); fundo(e, 1, 23); assert not e.wrote
def troca():        # experimentar, desistir, guardar; continua depois de desligar e de voltar de um jogo, sem mexer nos favoritos
    def abre(e): [e.press(k, 4, 50) for k in 'CDDDDDA']; assert tela(e, 1) == 'Temas', tela(e, 1)
    e = liga('completo'); e.press('A', 4, 60); n = lista(e); segura(e, 'A'); g0 = len(e.wrote)
    abre(e); fundo(e, 0, 23, 0, 4)
    for t in (1, 2, 3, 4, 0, 1): e.press('D', 4, 40); fundo(e, t + .75 * (t > 2), 23, min(t, 2), 4); assert e.reg[1] & 0x40
    [e.press('U', 4, 40) for _ in 'xxxx']; fundo(e, 2, 23, 2, 4); e.press('B', 4, 60); assert len(e.wrote) == g0 and tela(e, 1) == 'Menu'
    e.press('B', 4, 90); assert lista(e) == n and capa(e) and estrela(e) == [0]; fundo(e, 0, 23)          # desistiu
    for t, k in ((1, 'D'), (2, 'D')):
        abre(e); e.press(k, 4, 40); e.press('A', 4, 120); assert tela(e, 1) == 'Menu'; fundo(e, 5, 23, t, 4); e.press('B', 4, 120); assert lista(e) == n and capa(e) and estrela(e) == [0] and tela(e, 1).startswith('Pág.'), [tela(e, y) for y in range(28)]; fundo(e, 0, 23, t)
    so_nosso(e, 'completo'); e.press('D', 4, 60); fundo(e, 1, 23, 2); g = list(e.wrote)
    segura_c(e); fundo(e, 99, 0, 2); e.press('B', 4, 60); e.press('C', 4, 60); e.press('B', 4, 60); reinicia(e); fundo(e, 0, 23, 2); segura(e, 'B'); assert lista(e) == n[:1]
    e = liga('completo', g); fundo(e, 0, 23, 2); segura(e, 'B'); assert lista(e) == n[:1]; fundo(e, 0, 23, 2)
    e = liga('semcapas'); m = [e.press(k, 4, 50) for k in 'CDDDDDAD']; e.press('A', 4, 10)               # sem o arquivo ou sem capas: troca mesmo assim
    e.frame(200); e.press('B', 4, 90); w = tela(e, 1); assert w.startswith('Pág.'), w; fundo(e, 0, 23, 1)
def espera_jogo(e):
    n = 0
    while e.map != 0x3210 and n < 900: e.frame(1); n += 1
    e.frame(3); assert e.map == 0x3210, 'o jogo nao abriu'
def retorno():      # sair do jogo volta para a pasta e a linha; favoritos e recentes tambem; ligar de novo comeca na raiz
    def joga(e, ks='AA'):
        for k in ks: e.press(k, 4, 60)
        espera_jogo(e); e.setmap(0x321F); reinicia(e)
    e = liga('completo'); e.press('A', 4, 60); [e.press('R', 4, 60) for _ in 'xx']; [e.press('D', 4, 20) for _ in 'xxx']; n = lista(e); p = e.r.r16(0xF0008); assert p >= 2 * PAG
    joga(e); assert lista(e) == n and e.r.r16(0xF0008) == p and e.r.r16(0xF000A) == 1 and capa(e), (lista(e), e.r.r16(0xF0008), p); fundo(e, p % PAG, 23)
    e.press('B', 4, 60); assert e.r.r16(0xF000A) == 0 and e.r.r16(0xF0008) == 0; fundo(e, 0, 23)
    reinicia(e); assert e.r.r16(0xF000A) == 0                                                  # so vale uma vez
    e.press('A', 4, 60); segura(e, 'A'); e.press('D', 4, 40); segura(e, 'A'); segura(e, 'B'); e.press('D', 4, 40); f = lista(e); assert len(f) == 2
    joga(e); assert titulo(e) == 'Favoritos' and lista(e) == f and e.r.r16(0xF0008) == 1; e.press('B', 4, 60); assert e.r.r16(0xF0008) == 1 and e.r.r16(0xF000A) == 1
    segura(e, 'S'); x = lista(e); joga(e); assert titulo(e) == 'Recentes' and lista(e)[0] == x[0] and e.r.r16(0xF0008) == 0; e.press('B', 4, 60)
    segura_c(e); digitar(e, 'chase'); ver(e); joga(e); assert titulo(e) == '' and e.r.r16(0xF000A) == 1 and e.r.r16(0xF0008) == 1          # busca: volta a pasta
    g = list(e.wrote); e = liga('completo', g); assert e.r.r16(0xF000A) == 0; so_nosso(e, 'completo') if e.wrote else None
    for m in ('fat16', 'trechos'):
        e = liga(m); d = 0
        while e.r.r16(0xF3E2A + 270) and d < 4: e.press('A', 4, 60); d += 1
        e.press('D', 4, 40); n = lista(e); p = e.r.r16(0xF0008); joga(e); assert lista(e) == n and e.r.r16(0xF0008) == p and e.r.r16(0xF000A) == d, m
def som():          # cada botao toca e cala sozinho; nada toca ao abrir o jogo; desligar fica guardado
    vol = lambda L: [v & 15 for _, v in L if v & 0xF0 == 0x90]
    e = liga('completo'); e.press('A', 4, 60); e.psg.clear()
    for k in 'DAB':
        e.press(k, 4, 60); v = vol(e.psg); assert len(v) >= 3 and v[-1] == 15 and min(v) < 10 and e.psg[-1][0] - e.psg[0][0] < 15, (k, e.psg); e.psg.clear()
    e.frame(120); assert not e.psg; e.pad = 2; e.frame(150); e.pad = 0; e.frame(30); assert vol(e.psg)[-1] == 15 and len(vol(e.psg)) > 20; a = e.r.r16(0xF0008)
    for k in 'CDDDDDAUU': e.press(k, 4, 40)
    fundo(e, 3.75, 23, passo=4); assert any('Sons:' in tela(e, y) and 'SIM' in tela(e, y) for y in range(28)); e.press('A', 4, 60); assert any('NÃO' in tela(e, y) for y in range(28)); e.frame(20); e.psg.clear()
    e.press('B', 4, 60); e.press('B', 4, 60); e.press('U', 4, 60); assert not e.psg; so_nosso(e, 'completo'); g = list(e.wrote); reinicia(e); e.psg.clear(); e.press('D', 4, 60); assert not e.psg, e.psg
    e = liga('completo', g); e.psg.clear(); e.press('D', 4, 60); assert not e.psg, e.psg
    for k in 'CDDDDDAUUA': e.press(k, 4, 60)
    assert e.psg and any('SIM' in tela(e, y) for y in range(28)); e.press('B', 4, 60); e.press('B', 4, 60); e.press('U', 4, 40); e.press('A', 4, 60)
    for k in 'AA': e.press(k, 4, 60)
    espera_jogo(e); assert vol(e.psg)[-1] == 15 and e.psg[-1][0] < e.frames
def inteiro(e):     # o texto do rodape; o que nao cabe aparece em pedacos, um de cada vez, cortados em um espaco
    v = []
    for _ in range(40):
        x = tela(e, 24)
        if v and x == v[-1]: e.frame(25); continue
        if x in v: break
        v.append(x)
    i = next((i for i, x in enumerate(v) if not x.endswith('…')), 0); v = v[i + 1:] + v[:i + 1]; return ' '.join(x.rstrip('…').strip() for x in v)
def rodape():       # nome comprido: o rodape mostra tudo, e a lista, o comeco com reticencias
    e = liga('completo'); e.press('A', 4, 60); n = lista(e); q = max(range(len(n)), key=lambda i: len(n[i]))
    for k in 'R' * (q // PAG) + 'D' * (q % PAG): e.press(k, 4, 60)
    e.frame(60); r = os.path.splitext(n[q])[0]; assert len(r) > 38 and inteiro(e).replace(' ', '') == r.replace(' ', ''), (r, inteiro(e)); e.frame(7)
    assert tela(e, linha(q % PAG)) == r[:17] + '…', tela(e, linha(q % PAG)); assert not e.wrote
def paginas():      # o codigo do sistema que vira paginas foi alterado de 21 para 13 linhas: cada toque contra a conta feita aqui
    e = liga('cheio'); e.press('A', 4, 90); n = len(lista(e)); p = 0; r = random.Random(5); assert n > 250
    for i in range(260):
        k = r.choice('RRRLLUD'); e.press(k, 3, 22); b = p // PAG * PAG; t = min(PAG, n - b); u = (n - 1) // PAG * PAG
        p = b + (p - b + (1 if k == 'D' else -1)) % t if k in 'UD' else min(p % PAG + (b + PAG if k == 'R' and b < u else 0 if k == 'R' else b - PAG if b else u), n - 1)
        assert e.r.r16(0xF0008) == p, (i, k, e.r.r16(0xF0008), p, n)
    assert not e.wrote
def abre_ficha(e, n=120): e.press('A', 4, n)
def ficha(modo):    # cada tipo de ficha, volta para a lista com a capa, e nada e gravado no cartao
    from cartao import FICHA; import capas
    e = liga(modo); e.press('A', 4, 60); antes = []            # as capas, sem abrir nenhuma ficha
    for q in range(9): e.frame(60); antes.append(capa(e) and bytes(e.vram[0x800:0x3200])); e.press('D', 4, 40)
    e = liga(modo); e.press('A', 4, 60); n = lista(e); raiz = [os.path.splitext(x)[0] for x in n]; ordem = sorted(x for x in (os.path.basename(p) for p in nomes(modo) if '01 USA' in p)); visto = set()
    for q in range(9):
        if modo == 'trechos' and n[q] not in ordem: e.press('D', 4, 40); continue      # nome cortado na divisa
        i = ordem.index(n[q]) % 4; visto.add(i); abre_ficha(e); s = [tela(e, y) for y in range(28)]; foto = e.r.r16(PAN + (4 * 64 + 19) * 2) & 0x7FF == 0x40 and e.r.r16(PAN + (17 * 64 + 38) * 2) & 0x7FF == 0x40 + 279
        assert s[1] == 'Ficha' and inteiro(e) == raiz[q] and s[26] == 'A escolhe  B volta  START joga' and s[4] == 'Jogar' and s[6].split() == ['Favorito:', 'NÃO'], (s, inteiro(e))
        tudo = [k.ljust(10) + v for k, v in zip(('Ano', 'Gênero', 'Jogadores', 'Produtora', 'Editora'), FICHA)]
        d = [s[y] for y in (11, 18, 13, 20, 21)]; assert d == [tudo, tudo, ['', tudo[1], '', '', tudo[4]], ['', '', s[13], '', '']][i], (i, d); assert foto == (i in (0, 2)), (i, foto)
        assert ('Sem foto' in s[10]) == (i == 1) and ('ainda não tem ficha' in s[13]) == (i == 3)
        if foto: assert bytes(e.vram[0x40 * 32:0x40 * 32 + 280 * 32]) == bytes(e.r.r_block(0xA0200, 280 * 32)), 'foto errada na memoria de video'
        e.press('B', 4, 90); assert lista(e) == n and e.r.r16(0xF0008) == q and tela(e, 1).startswith('Pág.') and tela(e, 26)[:7] in ('A Abrir', 'Segure'), [tela(e, y) for y in (1, 26)]
        fundo(e, q, 23); assert (capa(e) and bytes(e.vram[0x800:0x3200])) == antes[q], 'a capa nao voltou'
        e.press('D', 4, 40)
    assert visto == {0, 1, 2, 3} and not e.wrote and any(antes)
def ficha_jogo():   # abrir pela ficha carrega o mesmo que o original, entra nos recentes e volta para a mesma linha; tambem dos favoritos
    a, b = abrir(OR, sd('original'), 'ADDDAA'), abrir(NV, sd('completo'), 'ADDDADDAA'); assert a[0] == b[0] and a[1] == b[1]
    e = liga('completo'); e.press('A', 4, 60); n = lista(e); e.press('D', 4, 40); segura(e, 'A'); segura(e, 'B'); assert lista(e) == [n[1]]; abre_ficha(e); assert tela(e, 1) == 'Ficha'
    e.press('A', 4, 0); k = 0
    while e.map != 0x3210 and k < 900: e.frame(1); k += 1
    assert e.map == 0x3210; e.setmap(0x321F); reinicia(e); assert lista(e) == [n[1]] and titulo(e) == 'Favoritos'; segura(e, 'S'); assert lista(e) == [n[1]]; so_nosso(e, 'completo', oscfg('completo'))
def ficha_outros(): # arquivo que nao e jogo: ver em hexa, como antes; cartao sem FICHAS.DAT: avisa; busca e capas continuam depois
    e = liga('semcapas')
    for k in 'DA': e.press(k, 4, 60)
    n = lista(e); q = n.index('Leia isto.txt')
    e.press('R', 4, 40)
    for _ in range(q - PAG): e.press('D', 4, 40)
    assert e.r.r16(0xF0008) == q; e.press('A', 4, 40); assert any('Ver em hexa' in tela(e, y) for y in range(28)) and not any('Ficha' in tela(e, y) for y in range(28))
    for k in 'DDA': e.press(k, 4, 60)
    s = [tela(e, y) for y in range(28)]; assert any('4C' in l.upper() and '45' in l for l in s), s
    for _ in range(3):
        if not tela(e, 1).startswith('Pág.') or any('Arquivo' in tela(e, y) for y in range(28)): e.press('B', 4, 60)
    assert lista(e) == n; e.press('U', 4, 40); abre_ficha(e); assert 'ainda não tem ficha' in tela(e, 13) and 'site' in tela(e, 15); e.press('B', 4, 60); assert lista(e) == n
    e = liga('completo'); e.press('A', 4, 60); abre_ficha(e); e.press('B', 4, 60); segura_c(e); digitar(e, 'chase'); ver(e); assert [simples(x) for x in lista(e)] == esperado('completo', 'chase') and com(e)
    abre_ficha(e); assert tela(e, 1) == 'Ficha'; e.press('B', 4, 60); assert com(e) and titulo(e)
def ficha_acoes():  # favorito na ficha; A duas vezes seguidas joga sem esperar a foto; START joga; codigos velhos escondidos no OSCFG nao entram
    from cartao import rom
    e = liga('completo'); e.press('A', 4, 60); n = lista(e); [e.press(k, 4, 90) for k in 'ADA']; assert tela(e, 6).split() == ['Favorito:', 'SIM'] and e.wrote, tela(e, 6); so_nosso(e, 'completo'); fav = list(e.wrote)
    e.press('B', 4, 90); assert lista(e) == n and estrela(e) == [0] and capa(e); [e.press(k, 4, 90) for k in 'ADAB']; assert estrela(e) == []; e = liga('completo', fav); segura(e, 'B'); assert lista(e) == n[:1]
    [e.press(k, 4, 90) for k in 'ADAB']; assert lista(e) == n[:1] and estrela(e) == []; e.press('B', 4, 90)                     # tirar dos favoritos por dentro deles
    e = liga('completo'); e.press('A', 4, 60); q = len(e.psg); e.press('A', 3, 3); e.press('A', 3, 0); esperar(e, lambda: e.map == 0x3210, 400); e.frame(3); assert rom_na_memoria(e)[:131072] == bytes(rom(n[0]))[:131072]
    e = liga('completo'); [e.press(k, 4, 90) for k in 'ADA']; assert tela(e, 1) == 'Ficha'; g = e.r.r32(0xF3D1C); e.r.w_block(g + 0x0C, bytes([0, 0, 3, 0])); e.r.w_block(g + 0x4C, b'\x4e\x71'); e.r.w_block(g + 0x6C, b'\1')
    assert roda_ja(e, 'S')[:131072] == bytes(rom(n[1]))[:131072], 'codigo que ninguem mais ve entrou no jogo'
    e = liga('semcapas'); e.press('A', 4, 60); [e.press(k, 4, 60) for k in 'AD']; e.press('A', 4, 20); assert 'Falta o arquivo' in tela(e, 24), tela(e, 24); e.frame(200); assert tela(e, 1) == 'Ficha' and not e.wrote
def conta_pasta():  # quantos jogos ha na pasta escolhida, contando as de dentro; botao apertado antes: desiste e conta na proxima parada
    for modo in ('completo', 'cheio', 'trechos', 'fat16'):
        v = nomes(modo); e = liga(modo); m = e.r.r16(e.r.r32(0xF01A2)); vistos = 0
        for i in range(m):
            e.frame(240); nome = bytes(e.r.r_block(0xF3E38 + i * 272, 250)).split(b'\0')[0].decode('latin1'); q = sum(p.startswith(nome + '/') for p in v); s = tela(e, 1); d = e.r.r16(0xF3E2A + 270 + i * 272)
            assert s.endswith(' %d %s' % (q, 'jogos' if q != 1 else 'jogo')) if d and q else 'jogo' not in s, (modo, nome, q, s); vistos += bool(q); e.press('D', 4, 0)
        assert vistos and not e.wrote; e.frame(30); e.press('A', 4, 90); assert 'jogo' not in tela(e, 1), (modo, [tela(e, y) for y in range(28)])
    e = liga('cheio'); e.press('D', 4, 14); e.press('A', 4, 120); assert e.r.r16(0xF000A) == 1 and len(lista(e)) > 100; segura_c(e); assert int(tela(e, 1).split()[-2]) == len(nomes('cheio')), 'a contagem atrapalhou a busca'
def meu_tema():     # TEMA.DAT: quarta opcao, guardada, volta depois de um jogo e de desligar; arquivo estragado ou ausente = tema de fabrica
    import shutil, struct; from emu import Emu; d = open(R + '/src/temas.bin', 'rb').read(); o = struct.unpack('>I', d[12:16])[0]; k = struct.unpack('>H', d[o:o + 2])[0]; bom = b'MDTM' + struct.pack('>H', 1) + bytes(506) + d[o:o + 2290 + k * 32]; img = R + '/build/t-meutema.img'; a = img + '.dat'
    def cartao_(c): shutil.copy(sd('completo'), img); open(a, 'wb').write(c); subprocess.run(['mcopy', '-o', '-i', img, a, '::MEGA/TEMA.DAT'], check=True)
    def com_grav(g):
        e = Emu(NV, img)
        for lba, x in g: e.img[lba * 512:lba * 512 + 512] = x
        e.frame(150); e.press('', 0, 60); return e
    try:
        cartao_(bom); e = com_grav([]); e.press('A', 4, 60); n = lista(e); [e.press(x, 4, 50) for x in 'CDDDDDADDD']; assert tela(e, 10) == 'Minha imagem', [tela(e, y) for y in range(28)]; fundo(e, 3, 23, 2, 4); assert 'Sons' in tela(e, 13)
        e.press('A', 4, 90); e.press('B', 4, 120); assert lista(e) == n and capa(e); fundo(e, 0, 23, 2); g = list(e.wrote); so_nosso(e, 'completo'); roda(e); e.setmap(0x321F); reinicia(e); assert lista(e) == n; fundo(e, 0, 23, 2)
        e = com_grav(g); fundo(e, 0, 23, 2); segura_c(e); digitar(e, 'chase'); ver(e); fundo(e, 0, 23, 2)
        for ruim in (b'MDTX' + bom[4:], bom[:3000], bom[:512] + b'\xff\xff' + bom[514:], bytes(70000), b'x'):
            cartao_(ruim); e = com_grav(g); fundo(e, 0, 23, 0); assert lista(e) and not e.wrote
        shutil.copy(sd('completo'), img); e = com_grav(g); fundo(e, 0, 23, 0); [e.press(x, 4, 50) for x in 'CDDDDDAU']; assert 'Idioma' in tela(e, 13)
    finally: [os.remove(x) for x in (img, a) if os.path.exists(x)]
def menu_recentes(): # menu principal > Jogos recentes: a mesma lista de segurar START, do mais novo ao mais velho
    M = lambda e: [e.press(k, 4, 60) for k in 'CDA']
    e = liga('completo'); e.press('A', 4, 60); n = lista(e); M(e); assert 'Nenhum jogo aberto' in tela(e, 24) and lista(e) == n and not e.wrote; g = []
    for i in range(6):
        e = liga('completo', g); e.press('A', 4, 60)
        for _ in range(i): e.press('D', 4, 40)
        roda(e); g += e.wrote
    e = liga('completo', g); M(e); assert lista(e) == n[5::-1] and titulo(e) == 'Recentes' and com(e); fundo(e, 0, 23); assert e.r.r16(0xF000A) == 1
    e.press('B', 4, 60); assert e.r.r16(0xF000A) == 0; segura(e, 'S'); assert lista(e) == n[5::-1]; e.press('B', 4, 60)
    e.press('A', 4, 60); M(e); e.press('D', 4, 40); e.press('D', 4, 40); roda(e); e.setmap(0x321F); reinicia(e); assert titulo(e) == 'Recentes' and lista(e)[0] == n[3] and len(lista(e)) == 6, lista(e); so_nosso(e, 'completo', oscfg('completo'))
    e.press('B', 4, 60); assert lista(e) == n, 'B volta para a pasta'
    e = liga('semcapas'); e.press('A', 4, 60); M(e); assert 'Falta o arquivo' in tela(e, 24)
def rom_na_memoria(e): return bytes(e.r.r_block(0, 1 << 20))
def roda_ja(e, ks):  # aperta e espera o jogo
    for k in ks[:-1]: e.press(k, 4, 40)
    e.press(ks[-1], 4, 0); esperar(e, lambda: e.map == 0x3210, 1200); e.frame(3); return rom_na_memoria(e)
def abre_trapacas(e):
    for k in 'ADD': e.press(k, 4, 60)
    e.press('A', 4, 60); assert tela(e, 1).startswith('Trapaças'), [tela(e, y) for y in range(28)]
def trapacas_jogo(modo):  # os codigos entram so no jogo escolhido, com o mestre, e nada deles vai para o cartao
    from cartao import rom, TRAPACAS as T
    limpa = lambda n: bytes(rom(n))
    def com_codigos(n, quais):
        b = bytearray(rom(n))
        for a, v in T[0] * bool(quais) + [c for q in quais for c in T[1][q][1]]: b[a:a + 2] = v.to_bytes(2, 'big')
        return bytes(b)
    volta = lambda e: (e.setmap(0x321F), reinicia(e))
    e = liga(modo); e.press('A', 4, 60); n = lista(e); assert modo != 'completo' or len(n) > 5
    assert roda_ja(e, 'AA')[:131072] == limpa(n[0]), 'sem escolher nada, o jogo tem de abrir limpo'
    volta(e); abre_trapacas(e); e.press('A', 4, 40); e.press('D', 4, 40); e.press('A', 4, 40); assert tela(e, linha(0)).startswith('*') and tela(e, linha(1)).startswith('*')
    assert roda_ja(e, 'S')[:131072] == com_codigos(n[0], [0, 1]); so_nosso(e, modo, oscfg(modo))
    assert not any(b'\x4e\x71\0\0' in d[0x4C:0x6C] or d[0x0C:0x10] == b'\0\0\x03\0' for a, d in e.wrote if a in oscfg(modo)), 'codigo gravado no OSCFG'
    volta(e); assert roda_ja(e, 'S')[:131072] == com_codigos(n[0], [0, 1]), 'START abre o mesmo jogo com as mesmas trapacas'
    volta(e); abre_trapacas(e); assert tela(e, linha(0)).startswith('*') and tela(e, linha(1)).startswith('*'); e.press('A', 4, 40); e.press('B', 4, 90); assert tela(e, 8).split() == ['Trapaças:', '1/%d' % len(T[1])], tela(e, 8); e.press('B', 4, 90)       # so a energia; sai com B e abre pela ficha
    assert lista(e) == n and capa(e); assert roda_ja(e, 'AA')[:131072] == com_codigos(n[0], [1])
    volta(e); e.press('D', 4, 40); assert roda_ja(e, 'AA')[:131072] == limpa(n[1]), 'codigo passou para outro jogo'
    volta(e); e.press('U', 4, 40); assert roda_ja(e, 'AA')[:131072] == limpa(n[0]), 'a escolha tinha de ser esquecida'
    volta(e); abre_trapacas(e); assert not tela(e, linha(0)).startswith('*'); e.press('A', 4, 40); assert roda_ja(e, 'S')[:131072] == com_codigos(n[0], [0]); volta(e); abre_trapacas(e); e.press('A', 4, 40); assert roda_ja(e, 'S')[:131072] == limpa(n[0]), 'desligar tudo'
    volta(e); abre_trapacas(e); e.press('A', 4, 40); e.press('B', 4, 60); e.press('U', 4, 30); e.press('U', 4, 30); roda_ja(e, 'A'); g = list(e.wrote); e = liga(modo, g); assert roda_ja(e, 'S')[:131072] == limpa(n[0]), 'depois de desligar o console, comeca limpo'
def cartao_real(ing=False):   # o cartao de teste com as trapacas de verdade, de docs/site/trapacas.json
    import json, capas, trapacas; d = json.load(open(R + '/docs/site/trapacas.json')); cs = lambda h: [(int(h[i:i + 6], 16), int(h[i + 6:i + 10], 16)) for i in range(0, len(h), 10)]
    a = R + '/build/t-real%d' % os.getpid(); subprocess.run(['cp', '-c', sd('completo'), a + '.img'], check=True)
    trapacas.pack({capas.fnv(i[0]): trapacas.jogo(cs(i[1]), [(trapacas.dois(d['textos'][x], d['ingles'][x]) if ing else d['textos'][x], cs(h)) for x, h in zip(i[2::2], i[3::2])]) for i in d['itens']}, a + '.dat')
    subprocess.run(['mcopy', '-o', '-i', a + '.img', a + '.dat', '::MEGA/TRAPACAS.DAT'], check=True); os.remove(a + '.dat'); return a + '.img', {i[0]: (cs(i[1]), [(d['textos'][x], cs(h)) for x, h in zip(i[2::2], i[3::2])]) for i in d['itens']}
def trapacas_reais():
    from cartao import rom; from emu import Emu; img, T = cartao_real(); e = Emu(NV, img); os.remove(img); e.frame(400); e.press('A', 4, 60); n = lista(e); vistos = 0
    for i, g in enumerate(n[:12]):
        t = T.get(os.path.splitext(g)[0]); e.press('A', 4, 50); j = [tela(e, y) for y in range(28)]; assert any('Trapaças' in x for x in j) == bool(t), (g, bool(t)); e.press('B', 4, 50)
        if t and vistos < 3:
            vistos += 1; abre_trapacas(e); ls = [x[0] for x in t[1]]; assert [tela(e, linha(y)).strip() for y in range(min(PAG, len(ls)))] == [x if len(x) < 36 else x[:34] + '…' for x in ls[:PAG]], g; e.press('A', 4, 40)
            b = bytearray(rom(g)); [b.__setitem__(slice(a, a + 2), v.to_bytes(2, 'big')) for a, v in t[0] + t[1][0][1] if a < len(b)]
            assert roda_ja(e, 'S')[:len(b)] == bytes(b), g; e.setmap(0x321F); reinicia(e)
        e.press('D', 4, 40)
    assert vistos == 3, vistos
def trapacas_tela():  # limite, conflito, paginas, janela sem trapacas, 32X e cartao sem o arquivo
    from cartao import TRAPACAS as T
    N = len(T[1]); e = liga('completo'); e.press('A', 4, 60); n = lista(e); abre_trapacas(e); assert tela(e, 1).split()[1:] == ['1/' + str(N)] and tela(e, 4) == T[1][0][0] and tela(e, 26) == 'A liga  B volta  START joga', tela(e, 26)
    for k in 'DDA': e.press(k, 4, 30)
    e.press('D', 4, 30); e.press('A', 4, 30); assert [tela(e, linha(i))[0] == '*' for i in (2, 3)] == [False, True], 'conflito'
    e.press('D', 4, 30); assert inteiro(e).replace(' ', '') == T[1][4][0].replace(' ', ''), inteiro(e); e.press('A', 4, 30); assert tela(e, linha(4))[0] == '*'      # 1 mestre + 1 + 12 = 14
    for k in 'DADADA': e.press(k, 4, 30)
    assert '16 códigos' in tela(e, 24); e.frame(150); assert [tela(e, linha(i))[0] for i in (5, 6)] == ['*', '*'] and tela(e, linha(7))[0] != '*'
    e.press('R', 4, 30); assert tela(e, 4) == T[1][PAG][0]; [e.press('R', 4, 30) for _ in 'xxx']; assert tela(e, 1).split()[1] == '%d/%d' % (N, N); e.press('D', 4, 30); assert tela(e, 1).split()[1] == '1/%d' % N; e.press('U', 4, 30); assert tela(e, 1).split()[1] == '%d/%d' % (N, N)
    e.press('B', 4, 90); assert tela(e, 1) == 'Ficha'; e.press('B', 4, 90); assert lista(e) == n and capa(e) and e.r.r16(0xF0008) == 0; fundo(e, 0, 23); assert not e.wrote
    j = lambda: any('Trapaças' == tela(e, y).split('  ')[-1].strip() or 'Trapaças' in tela(e, y) for y in range(28)); tem = []
    for i in range(6):
        e.press('A', 4, 50); tem.append(j()); e.press('B', 4, 50); e.press('D', 4, 40)
    assert True in tem and False in tem, tem; e.press('B', 4, 60)
    for m, ks in (('completo', 'DAA'), ('semcapas', 'AA')):
        e = liga(m); [e.press(k, 4, 50) for k in ks]; assert not j() and tela(e, 1) == 'Ficha', (m, ks); [e.press(k, 4, 30) for k in 'DD']; assert not e.wrote
def explica():      # uma explicacao por opcao, a janela inteira, e o rodape volta ao sair
    e = liga('completo'); e.press('A', 4, 60); r = [tela(e, y) for y in (24, 24)]
    for k in 'CDDDDA': e.press(k, 4, 60)
    for t in ('A região do', 'SIM: a opção', 'Salva e', 'Normal: MD', 'SIM: reinicia', 'A região do'):
        assert tela(e, 24).startswith(t) and tela(e, 26) == 'A muda  B volta' and any('Opções' in tela(e, y) for y in range(20)), (t, tela(e, 24)); e.press('D', 4, 40)
    e.press('B', 4, 60); e.press('B', 4, 60); assert [tela(e, y) for y in (24, 24)] == r and tela(e, 26).startswith('A Abrir')
def ingles():       # troca na hora, fica guardado, resiste a jogo e a desligar; nada em portugues; voltar devolve cada byte
    import re; from cartao import TR_INGLES as TI, TRAPACAS as T; from textos import INGLES, TEXTOS
    src = ''.join(open(R + '/src/' + f, encoding='latin1').read() for f in os.listdir(R + '/src') if f.endswith(('.h', '.c'))); pares = re.findall(r'(?<!like )T\("((?:[^"\\]|\\.)*)","([^"]*)"\)', src); assert len(pares) > 90
    soltos = re.findall(r'(?<![T,])\((?:"([^"]*\\2[4-6][0-7][^"]*)")', src); assert not soltos, soltos; assert all(len(b) < 40 and b.isascii() for _, b in pares), [b for _, b in pares if len(b) > 39]
    PT = re.compile(r'[^\x00-\x7f]|\b(jogos?|volta|abre|abrir|busca|cart|trapa|ficha|menu principal|segure|muda|liga|desliga|favoritos|recentes|sistema|sobre|tema|sons|aviso|arquivo|erro|nenhum|falta|digita|apaga|sem|com|vidas|energia|ano|jogadores|editora|produtora|voc|sim)\b', re.I)
    ler = lambda e: [tela(e, y) for y in range(28)]; vistos = []
    def limpo(e, *tem):
        s = [l for l in ler(e)]; j = '\n'.join(s); vistos.append(j); assert all(t in j for t in tem), (tem, s)
        nomes = lista(e) if tela(e, 1).startswith('Pg.') else []; ruim = [l for l in s if PT.search(re.sub(r'\(.*|Português / English|^Cart$|^(Developer|Publisher) .*', '', l)) and not any(n[:12] in l for n in nomes)]; assert not ruim, ruim
    def troca_idioma(e, volta=True):
        for k in 'CDDDDDA' + 'U' * (e.tema + 1): e.press(k, 4, 50)
        assert ('Idioma:' in tela(e, 13) or 'Language:' in tela(e, 13)) and tela(e, 24) == 'Português / English', ler(e); fundo(e, 4.75, 23, 0, 4); e.press('A', 4, 60)
        if volta: e.press('B', 4, 90); e.press('B', 4, 90)
    e = liga('completo'); e.tema = 0; e.press('A', 4, 60); n = lista(e); segura(e, 'A'); antes = bytes(e.r.r_block(0x20400, 0x13C00)) + bytes(e.r.r_block(0x3FC00, 0x400)); g0 = len(e.wrote)
    troca_idioma(e, False); assert tela(e, 1).startswith('Theme') and 'English' in tela(e, 13) and len(e.wrote) > g0, ler(e); limpo(e, 'Sounds:', 'ON', 'A change', 'back'); e.press('B', 4, 90); limpo(e, 'Menu', 'Favorites', 'Cartridge info'); e.press('B', 4, 90)
    assert lista(e) == n and capa(e) and estrela(e) == [0]; fundo(e, 0, 23); limpo(e, 'Pg.', 'A Open'); so_nosso(e, 'completo')
    for a, (o, p) in TEXTOS.items():
        x = bytes(e.r.r_block(a, len(o) + 1)).split(b'\0')[0].decode('latin1'); assert not p or x in (o, INGLES.get(a, o)), (hex(a), x)
    def passeio(e):
        for ks, tx in {'C': ('Favorites', 'Recent games', 'Find a game', 'hold B', 'select'), 'CD': ('Last 21',), 'CDD': ('Searches by name', 'hold C'), 'CDDD': ('Open the last',), 'CDDDD': ('Region,',), 'CDDDDD': ('Look, sounds',), 'CDDDDDD': ('Every button',), 'CU': ('System and',), 'CDDDDA': ('Game Region:', 'MULTI', 'A set'), 'CDDDDAD': ('ON: the Game',), 'CDDDDADD': ('Save and load',), 'CDDDDADDD': ('Normal: MD',),
                       'CDDDDAU': ('ON: restarts',), 'CUA': ('Firm. Version', 'KY Identifier'), 'CDDDDDA': ('Theme', 'use this', 'cancel'), 'CDDDDDDA': ('How to use', 'recent games', 'hold'), 'CDDDDDDAA': ('type the letter', 'Language', 'credits'), 'A': ('Play', 'Favorite:', 'YES', 'Cheats', 'START play')}.items():
            for k in ks: e.press(k, 4, 50)
            limpo(e, *tx)
            for _ in 'xxx':
                if not tela(e, 1).startswith('Pg.'): e.press('B', 4, 60)
            assert lista(e) == n, ks
    passeio(e); e.frame(300); limpo(e); [e.frame(60) or limpo(e) for _ in 'xxxx']; assert any('Hold' in v and 'Favorites' in v for v in vistos)
    abre_ficha(e); limpo(e, 'Info', 'Year', 'Genre', 'Action', 'up to 2', 'Players'); e.press('B', 4, 60)
    for k in 'ADDA': e.press(k, 4, 60)
    s = ler(e); assert s[1].startswith('Cheats') and [s[linha(0)], s[linha(2)]] == [TI[T[1][0][0]], TI[T[1][2][0]]] and s[linha(1)] == T[1][1][0] and 'turn on' in s[26] and s[24] == TI[T[1][0][0]], s       # sem o ingles, fica o portugues
    for k in 'DDDDD': e.press(k, 4, 30)
    assert inteiro(e).replace(' ', '') == TI['Trapaça 6'].replace(' ', ''), ler(e); [e.press(k, 4, 60) for k in 'UUUUUABB']; assert lista(e) == n
    segura(e, 'B'); assert titulo(e) == 'Favorites'; limpo(e); [e.press(k, 4, 60) for k in 'AA']; espera_jogo(e); e.setmap(0x321F); reinicia(e); assert titulo(e) == 'Favorites' and e.r.r16(0xF0008) == 0, titulo(e); limpo(e)       # volta do jogo
    segura(e, 'S'); assert titulo(e) == 'Recent'; e.press('B', 4, 60); segura_c(e); limpo(e, 'Find', 'games', 'C space'); digitar(e, 'zzqx'); e.frame(60); assert 'No games found' in tela(e, 13); [e.press('B', 4, 40) for _ in 'xxxxx']; reinicia(e)
    g = [w for w in e.wrote]; e = liga('completo', g); e.tema = 0; assert tela(e, 1).startswith('Pg.'); e.press('A', 4, 60); assert lista(e) == n and estrela(e) == [0]; passeio(e)              # desligou e ligou
    e.press('C', 4, 50); [e.press(k, 4, 50) for k in 'DDDDDADA']; e.tema = 1; e.press('A', 4, 60) if tela(e, 1).startswith('Theme') else None; e.press('B', 4, 90); fundo(e, 0, 23, 1); limpo(e)       # trocar o tema nao mexe no idioma
    troca_idioma(e); assert tela(e, 1).startswith('Pág.') and tela(e, 26).startswith('A Abrir') and estrela(e) == [0]; fundo(e, 0, 23, 1); so_nosso(e, 'completo'); e.frame(5)
    assert bytes(e.r.r_block(0x20400, 0x13C00)) + bytes(e.r.r_block(0x3FC00, 0x400)) == antes, 'a troca nao devolveu os textos'; g += e.wrote; e = liga('completo', g); assert tela(e, 1).startswith('Pág.'); fundo(e, 0, 23, 1)
    e = liga('semcapas'); e.tema = 0; e.press('A', 4, 60); n = lista(e); [e.press(k, 4, 50) for k in 'CDDDDDAU']; e.press('A', 4, 20); assert 'Missing file' in tela(e, 24); e.frame(200); e.press('B', 4, 90); e.press('B', 4, 90); assert tela(e, 1).startswith('Pg.') and lista(e) == n and not e.wrote; reinicia(e); assert tela(e, 1).startswith('Pg.')      # sem o arquivo: vale ate desligar
def natural(n, pasta=False):     # a mesma regra de busca.h, escrita de outro jeito: lista de palavras, numeros como numeros
    import re, unicodedata
    if not pasta and '.' in n: n = n[:n.rindex('.')]
    n = ''.join(c for c in unicodedata.normalize('NFD', n.lower()) if not unicodedata.combining(c)).replace("'", '').replace('.', ''); rom = {'ii': 2, 'iii': 3, 'iv': 4, 'vi': 6, 'vii': 7, 'viii': 8, 'ix': 9}; k = [(-1, 0 if pasta else 1)]; prim = True
    for sep, w in re.findall(r'([^a-z0-9]*)([a-z0-9]+)', n):
        if not prim or sep: k.append((0, 0 if '(' in sep or '[' in sep else 1))
        prim = False
        if w in rom: k.append((1, rom[w])); continue
        for num, c in re.findall(r'([0-9]+)|([a-z])', w): k.append((1, int(num)) if num else (2, c))
    return k
def conteudo(img, pasta):      # {nome: e pasta?}, segundo o mtools
    o = subprocess.run(['mdir', '-b', '-a', '-i', img, '::' + pasta + '/'], capture_output=True, text=True, check=True).stdout
    return {p.rstrip('/').split('/')[-1]: p.endswith('/') for p in o.splitlines()}
def confere_ordem(e, img, pasta):      # lista() nao le nome curto nem nome na divisa de dois clusters: esses ficam fora da conta
    c = conteudo(img, pasta); l = lista(e); falta = [n for n in c if n not in l]; assert len(l) == len(c) and len(falta) <= 8, falta; l = [n for n in l if n in c]; [c.pop(n) for n in falta]; assert sorted(l) == sorted(c), (pasta, set(l) ^ set(c)); k = [natural(n, c[n]) for n in l]
    for a, b, x, y in zip(l, l[1:], k, k[1:]): assert x <= y or a[:65] == b[:65], (pasta, a, b)      # o menu compara ate umas 70 letras
    return l
def ordem():        # as pastas grandes do pacote, um cartao picado, FAT16 e uma pasta com nomes dificeis
    import shutil, tempfile
    for modo, pastas in (('cheio', {0: '01 USA Games (A-M)', 1: '02 USA Games (N-Z)', 7: 'Master Games'}), ('trechos', {0: '01 USA Games (A-M)'}), ('fat16', {0: '01 USA Games (A-M)', 2: 'Master Games'})):
        for i, p in pastas.items():
            e = liga(modo); [e.press('D', 4, 12) for _ in range(i)]; e.press('A', 4, 120); l = confere_ordem(e, sd(modo), p); assert not e.wrote
            if i == 1: r = [n for n in l if n.startswith('Road Rash')]; assert [n.split(' (')[0] for n in r] == ['Road Rash', 'Road Rash II', 'Road Rash II', 'Road Rash 3'], r
    img = R + '/build/t-ordem.img'; shutil.copy(sd('semcapas'), img); t = tempfile.mkdtemp(); certo = \
        ['2 pasta', '10 pasta', 'Vazia', "'94 Copa.bin", 'Ação 1.bin', 'acao 02.bin', 'AÇÃO 10.bin', 'B' * 200 + '.bin', 'Jogo.bin', 'Jogo (USA).bin', 'Jogo (USA) (Beta).bin', 'Jogo 2.bin', 'Jogo II (USA).bin', 'Jogo III.bin', 'Jogo IV.bin', 'Jogo 5.bin', 'Jogo IX.bin', 'Jogo 10.bin', 'Jogo 100.bin', 'Jogo - Extra.bin', 'Jogo X.bin', 'Jogo2.bin', 'Jogos.bin', 'Vivid.bin', 'Zero 00.bin', 'Zero 7.bin']
    try:
        subprocess.run(['mmd', '-i', img, '::AAA', *['::AAA/' + n for n in certo[:3]]], check=True); fs = []
        for n in certo[3:]: fs.append(t + '/' + n); open(fs[-1], 'wb').write(b'x')
        random.Random(1).shuffle(fs); subprocess.run(['mcopy', '-i', img, *fs, '::AAA/'], check=True)
        from emu import Emu
        e = Emu(NV, img); e.frame(210); i = lista(e).index('AAA') if 'AAA' in lista(e) else [n for n in range(4) if bytes(e.r.r_block(0xF3E38 + n * 272, 4)) == b'AAA\0'][0]; [e.press('D', 4, 20) for _ in range(i)]; e.press('A', 4, 90)
        assert lista(e) == certo, [x for x in zip(lista(e), certo) if x[0] != x[1]][:6]
        [e.press('D', 4, 20) for _ in range(2)]; assert e.r.r16(0xF0008) == 2; e.press('A', 4, 60); assert e.r.r16(0xF000A) == 2 and e.r.r16(e.r.r32(0xF01A2)) == 0; e.press('B', 4, 60)      # pasta vazia: entra e volta para a mesma linha
        assert e.r.r16(0xF0008) == 2 and lista(e) == certo; e.press('B', 4, 60); assert e.r.r16(0xF000A) == 0 and e.r.r16(0xF0008) == i; e.press('A', 4, 60); segura_c(e); digitar(e, 'chase'); ver(e); assert len(lista(e)) >= 1; e.press('B', 4, 60); assert lista(e) == certo and not e.wrote
    finally: shutil.rmtree(t); os.remove(img)
def ordem_cheia():  # 2100 arquivos: o limite do sistema continua em 2048, sem invadir nada
    import shutil, tempfile
    from emu import Emu
    img = R + '/build/t-ordem2.img'; shutil.copy(sd('semcapas'), img); t = tempfile.mkdtemp()
    try:
        fs = [t + '/Jogo %d com um nome bem comprido para encher a memoria das chaves (USA, Europe) (Rev A).bin' % i for i in range(2100)]
        for f in fs: open(f, 'wb').close()
        random.Random(2).shuffle(fs); subprocess.run(['mmd', '-i', img, '::AAA'], check=True); subprocess.run(['mcopy', '-i', img, *fs, '::AAA/'], check=True); e = Emu(NV, img); e.frame(210)
        i = [n for n in range(4) if bytes(e.r.r_block(0xF3E38 + n * 272, 4)) == b'AAA\0'][0]; [e.press('D', 4, 20) for _ in range(i)]; a = bytes(e.r.r_block(0xD4000, 0x10000)) + bytes(e.r.r_block(0xD0000, 0x1500)); e.press('A', 4, 600); l = lista(e); q = [int(n.split()[1]) for n in l]
        assert len(l) == 2048 and q == sorted(q) and sorted(l) == sorted(os.path.basename(f) for f in fs[:2048]); assert bytes(e.r.r_block(0xD4000, 0x10000)) == a[:0x10000] and bytes(e.r.r_block(0xD0000, 0x1000)) == a[0x10000:0x11000]
        e.press('B', 4, 90); assert e.r.r16(0xF000A) == 0
    finally: shutil.rmtree(t); os.remove(img)
def controle():     # o Teste de controle, na raiz do cartao, abre pelo menu como um jogo e chega inteiro a memoria
    import shutil; img = R + '/build/t-controle.img'; shutil.copy(sd('completo'), img); rom = open(R + '/docs/site/controle/pt.bin', 'rb').read()
    try:
        subprocess.run(['mcopy', '-i', img, R + '/docs/site/controle/pt.bin', '::Teste de controle.bin'], check=True)
        from emu import Emu
        e = Emu(NV, img); e.frame(210); l = lista(e); assert l[-1] == 'Teste de controle.bin' and len(l) == 4, l; [e.press('D', 4, 30) for _ in l[1:]]; roda_ja(e, 'AA'); assert rom_na_memoria(e)[:len(rom)] == rom
    finally: os.remove(img)
CASOS = {'ficha-acoes': ficha_acoes, 'conta-pasta': conta_pasta, 'meu-tema': meu_tema, 'controle': controle, 'ordem': ordem, 'ordem-cheia': ordem_cheia, 'ingles': ingles, **{'navegar%d' % s: (lambda s=s: igual(s)) for s in range(4)}, 'jogo-md': lambda: jogo('ADDDAA'), 'jogo-32x': lambda: jogo('DADAA'), 'jogo-sms': lambda: jogo('DDADAA'),
         'capas': lambda: com_capa('completo', True), 'sem-capas': lambda: com_capa('semcapas', False), 'em-trechos': lambda: com_capa('trechos', True), 'boot': boot,
         'busca': lambda: busca('completo', ['chase', 'ga me', 'c'], 'AD'), 'busca-raiz': lambda: busca('completo', ['chase']), 'busca-trechos': lambda: busca('trechos', ['c', 'de'], 'AD'),
         'busca-fat16': lambda: busca('fat16', ['co', 'alex'], 'AD'), 'busca-cheio': lambda: busca('cheio', ['sonic 2', 'street of rage', 'pokemon', 'a'], 'AD'), 'busca-teclas': busca_teclas, 'busca-jogo': busca_jogo,
         'favoritos': lambda: favoritos('completo'), 'favoritos-fat16': lambda: favoritos('fat16'), 'favoritos-trechos': lambda: favoritos('trechos'), 'fav-energia': fav_energia, 'fav-protege': fav_protege,
         'fav-mudou': fav_mudou, 'recentes': recentes, 'segurado': segurado, 'fav-cheio': fav_cheio, 'tema': tema, 'volta': volta, 'janelas': janelas, 'sobre': sobre, 'troca': troca, 'retorno': retorno, 'som': som, 'explica': explica, 'oculta': oculta, 'terminal': terminal, 'menu-recentes': menu_recentes, 'trapacas': lambda: trapacas_jogo('completo'), 'trapacas-fat16': lambda: trapacas_jogo('fat16'), 'trapacas-trechos': lambda: trapacas_jogo('trechos'), 'trapacas-tela': trapacas_tela, 'trapacas-reais': trapacas_reais, 'ficha': lambda: ficha('completo'), 'ficha-fat16': lambda: ficha('fat16'), 'ficha-trechos': lambda: ficha('trechos'), 'ficha-jogo': ficha_jogo, 'rodape': rodape, 'paginas': paginas, 'ficha-outros': ficha_outros}
if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--um': CASOS[sys.argv[2]](); sys.exit()
    if not os.path.exists(NV): sys.exit('rode make ou make patch antes')
    os.makedirs(R + '/build', exist_ok=True); import cartao
    with cf.ThreadPoolExecutor(min(8, os.cpu_count() or 4)) as p:
        list(p.map(lambda m: cartao.criar(sd(m), m), ('completo', 'original', 'semcapas', 'trechos', 'cheio', 'fat16')))
        f = {n: p.submit(subprocess.run, [sys.executable, __file__, '--um', n], capture_output=True, text=True) for n in (sys.argv[1:] or CASOS)}; ruim = 0
        for n, x in f.items():
            r = x.result(); ruim += r.returncode != 0; print('ok   ' if r.returncode == 0 else 'FALHA', n, '' if r.returncode == 0 else r.stderr.strip()[-400:], flush=True)
    sys.exit(ruim > 0)
