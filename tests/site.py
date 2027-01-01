"""Testes do site no Chrome, com um cartao de mentira. Uso: tests/site.py [pasta para as fotos] [testes]
Precisa de "pip install playwright" (usa o Chrome instalado), de original/MEGAOS.bin e de internet para poucas capas."""
import asyncio, functools, hashlib, http.server, os, sys, tempfile, threading
from playwright.async_api import async_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools'); import capas
F = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); rd = lambda p: open(p, 'rb').read(); sha = lambda b: hashlib.sha256(b).hexdigest()
OR = rd(R + '/original/MEGAOS.bin')
def publicado(v=None):      # o menu como a receita do site manda, e nao o que esta em desenvolvimento em dist/
    import base64, json; S = R + '/docs/site/versoes'; v = v or json.load(open(S + '.json'))['versoes'][0]['versao']; r = json.load(open(S + '/%s.json' % v)); t = bytearray(OR)
    for a, b in r['trechos']: b = base64.b64decode(b); t[a:a + len(b)] = b
    for d, s, k in r['copias']: t[d:d + k] = OR[s:s + k]
    assert sha(t) == r['shaNovo']; return bytes(t)
NV = publicado()
JOGOS = ['01 USA/Columns (World).bin', '01 USA/Castle of Illusion Starring Mickey Mouse (USA, Europe).bin', '01 USA/sub/Doom (Japan, USA).32x', 'Master/Alex Kidd in Miracle World (USA, Europe).sms', '01 USA/Jogo Inexistente (Brazil).bin', '01 USA/leia.txt']
BIOS = '01 USA/[BIOS] 32X M68000 (USA).32x'
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=R + '/docs')); threading.Thread(target=srv.serve_forever, daemon=True).start(); U = 'http://127.0.0.1:%d/' % srv.server_port
# showDirectoryPicker devolve uma pasta do proprio navegador, com a mesma API do cartao
FALSO = "window.showDirectoryPicker = async () => { const r = await navigator.storage.getDirectory(); return r.getDirectoryHandle('sd'); }"
POR = """async fs => { const r = await navigator.storage.getDirectory(); try { await r.removeEntry('sd', {recursive: true}) } catch {}
 const s = await r.getDirectoryHandle('sd', {create: true}); for (const [p, b] of fs) { let d = s; const q = p.split('/'); for (const n of q.slice(0, -1)) d = await d.getDirectoryHandle(n, {create: true});
 const w = await (await d.getFileHandle(q.at(-1), {create: true})).createWritable(); await w.write(Uint8Array.from(atob(b), c => c.charCodeAt(0))); await w.close(); } }"""
LER = """async n => { try { const r = await navigator.storage.getDirectory(), d = await (await r.getDirectoryHandle('sd')).getDirectoryHandle('MEGA'); const b = new Uint8Array(await (await (await d.getFileHandle(n)).getFile()).arrayBuffer());
 let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s) } catch (e) { return null } }"""
import base64; b64 = lambda b: base64.b64encode(b).decode()
async def pagina(nav, extra=None, **k):
    c = await nav.new_context(viewport={'width': k.pop('larg', 1200), 'height': 900}, **k); p = await c.new_page(); p.erros = []
    p.on('pageerror', lambda e: p.erros.append(str(e))); p.on('console', lambda m: p.erros.append(m.text) if m.type == 'error' else None); p.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
    await p.add_init_script("window.contaTeste = ''")      # nunca somar no contador de verdade, nem na pagina publicada
    if extra: await p.add_init_script(extra)
    await p.goto(U); return p
async def cartao(p, arqs, erro=False):
    await p.evaluate(POR, [[a, b64(b)] for a, b in arqs.items()]); await p.evaluate("document.getElementById('aviso-cartao').hidden = true"); await p.click('#abrir' if await p.is_visible('#abrir') else '#outro')   # nao confundir com o cartao anterior
    await p.wait_for_selector('#aviso-cartao:not([hidden])' if erro else '#cartao:not([hidden]) .tela:not([hidden])')
async def ler(p, n): x = await p.evaluate(LER, n); return x and base64.b64decode(x)
sd = lambda os_, **k: {'MEGA/MEGAOS.bin': os_, **{j: b'x' for j in JOGOS}, **{'MEGA/' + a.replace('_', '.'): b for a, b in k.items()}}

foto = lambda p, n, **k: p.screenshot(path=F + '/' + n + '.png', **k); aba = lambda p, n: p.click('#abas [data-tela=%s]' % n); tem = lambda p, s, x, **k: p.wait_for_selector('%s:has-text("%s")' % (s, x), **k)
def fav_real():      # copia 1 valida, com 2 favoritos, tema 1; a copia 0 e mais velha
    def copia(seq, nf, tema):
        w = [0x4D444656 if i % 128 == 0 else 0 for i in range(1024)]; w[1] = seq; w[2] = nf << 16 | 1; w[4] = tema; w[257:263] = [111, 1 << 16, 7, 222, 2 << 16, 8]; s = 0x4D37
        for i, x in enumerate(w): s = ((s << 1) + (s >> 31) + (0 if i == 3 else x)) & 0xFFFFFFFF
        w[3] = s; return b''.join(x.to_bytes(4, 'big') for x in w)
    return copia(4, 1, 0) + copia(5, 2, 1)

async def t_primeira_vez_e_volta(nav):
    p = await pagina(nav, FALSO); await p.wait_for_selector('#versoes-lista li'); await foto(p, 'inicio', full_page=True); await cartao(p, sd(OR)); assert await p.is_disabled('#instalar') and await p.is_disabled('#abas [data-tela=capas]'); await foto(p, 'menu')
    await p.check('#copia'); await p.click('#instalar'); await tem(p, '#feito', 'Menu 1.6 instalado'); assert 'ejet' not in (await p.inner_text('#cartao')).lower(); await foto(p, 'painel'); await tem(p, '#avancar', 'Avançar')
    assert await ler(p, 'MEGAOS.bin') == NV and await ler(p, 'MEGAOS-original.bak') == OR and await ler(p, 'FAVORITO.DAT') == rd(R + '/dist/MEGA/FAVORITO.DAT')
    await p.click('#avancar'); await tem(p, '#capas-titulo', 'Buscar'); assert 'Terminei' not in await p.inner_text('#cartao'); await p.click('#avancar'); await tem(p, '#avancar', 'Terminei'); await p.click('#voltar'); await tem(p, '#capas-titulo', 'Buscar'); await p.click('#avancar'); await p.click('#avancar'); await tem(p, '#pronto-titulo', 'Pronto'); assert await p.is_hidden('#passo'); await foto(p, 'pronto'); await aba(p, 'menu'); await p.click('#mais-menu summary'); await foto(p, 'detalhes'); await p.click('#outras button:has-text("Instalar esta")'); await tem(p, '#feito', 'Menu 1.5'); assert sha(await ler(p, 'MEGAOS.bin')) == __import__('json').load(open(R + '/docs/site/versoes/1.5.json'))['shaNovo']; await aba(p, 'menu'); await p.click('#mais-menu summary') if not await p.is_visible('#outras') else None; await p.click('#outras button:has-text("original")'); await tem(p, '#pronto-titulo', 'original'); assert await ler(p, 'MEGAOS.bin') == OR
    await aba(p, 'menu'); await p.click('#instalar'); await tem(p, '#feito', 'instalado'); assert await ler(p, 'MEGAOS.bin') == NV; assert not p.erros, p.erros
async def t_versao_nova(nav):      # finge que saiu a 1.7; tambem da para instalar a 1.6 de novo
    import json; info = json.load(open(R + '/docs/site/versoes.json')); rec = json.load(open(R + '/docs/site/versoes/1.6.json')); n = bytearray(NV); assert n[0x3FFF0] == 0; n[0x3FFF0] = 1; rec['trechos'].append([0x3FFF0, 'AQ==']); rec['shaNovo'] = sha(n)
    info['versoes'].insert(0, {'versao': '1.7', 'data': '2027-02-15', 'temas': ['MEGA X7 PLUS', 'Hedgehog', 'Kombat'], 'novidades': ['Uma novidade'], 'sha': sha(n)}); fav = fav_real()
    p = await pagina(nav, FALSO); await p.route('**/site/versoes.json', lambda r: r.fulfill(json=info)); await p.route('**/site/versoes/1.7.json', lambda r: r.fulfill(json=rec)); await p.reload()
    await cartao(p, sd(NV, FAVORITO_DAT=fav)); await tem(p, '#menu-texto', 'Você tem a versão 1.6'); await tem(p, '#avancar', 'sem atualizar'); await foto(p, 'atualizar'); assert await p.is_hidden('#instalar')
    await p.set_input_files('#original', {'name': 'x.bin', 'mimeType': '', 'buffer': NV}); await tem(p, '#erro', 'já melhorado'); await p.set_input_files('#original', {'name': 'x.bin', 'mimeType': '', 'buffer': OR}); await p.click('#instalar'); await tem(p, '#feito', 'Menu 1.7 gravado')
    assert await ler(p, 'MEGAOS.bin') == bytes(n) and await ler(p, 'FAVORITO.DAT') == fav and await ler(p, 'MEGAOS-original.bak') == OR; await aba(p, 'menu'); await p.click('#mais-menu summary'); await p.click('#outras button:has-text("Instalar esta")'); await tem(p, '#feito', 'Menu 1.6'); assert await ler(p, 'MEGAOS.bin') == NV; assert not p.erros, p.erros
async def t_temas(nav):
    fav = fav_real(); p = await pagina(nav, FALSO); await cartao(p, sd(NV, FAVORITO_DAT=fav)); await aba(p, 'temas'); await p.wait_for_selector('#temas [aria-checked=true]:has-text("Hedgehog")'); assert await p.is_checked('#sons'); await p.click('#temas button:has-text("Kombat")'); await tem(p, '#feito', 'Kombat'); await foto(p, 'temas')
    a = await ler(p, 'FAVORITO.DAT'); assert a[4096:] == fav[4096:] and a[4:8] == (6).to_bytes(4, 'big') and a[8:12] == fav[4104:4108] and a[16:20] == b'\0\0\0\2' and a[24:4096] == fav[4096 + 24:]
    await p.click('#sons'); await tem(p, '#feito', 'desligados'); b = await ler(p, 'FAVORITO.DAT'); assert b[:4096] == a[:4096] and b[4100:4104] == (7).to_bytes(4, 'big') and b[4116:4120] == b'\0\0\0\1' and b[4120:] == fav[4120:]; open(F + '/FAVORITO.DAT', 'wb').write(b)
    await cartao_de_novo(p, sd(NV, FAVORITO_DAT=b'x' * 8192)); await aba(p, 'temas'); await tem(p, '#erro', 'danificada'); assert await p.is_disabled('#sons') and await ler(p, 'FAVORITO.DAT') == b'x' * 8192; assert not p.erros, p.erros
async def cartao_de_novo(p, a): await p.click('#avancar'); await cartao(p, a)
async def t_recusa(nav):
    p = await pagina(nav, FALSO); z = b'z' * len(OR); await cartao(p, sd(z)); assert await p.is_hidden('#instalar') and await p.is_hidden('#mais-menu') and await p.is_hidden('#avancar') and await p.is_visible('#trocar-cartao') and sha(z) == await p.inner_text('#codigo')
    outro = bytearray(NV); outro[0x100] ^= 1; await p.reload(); await cartao(p, sd(bytes(outro))); assert await p.is_hidden('#instalar') and 'não é da versão' in await p.inner_text('#menu-texto')
    await p.reload(); await cartao(p, {'jogos/a.bin': b'x'}, True); assert 'microSD inteiro' in await p.inner_text('#aviso-cartao') and await p.is_enabled('#abrir'); assert not p.erros, p.erros
async def t_nome_com_colchetes(nav):
    p = await pagina(nav, FALSO); await cartao(p, {**sd(NV), BIOS: b'x'}); await aba(p, 'capas'); await p.fill('#filtro', 'bios'); await p.click('#grade button'); assert await p.input_value('#trocar-busca') == '32X M68000'; await p.keyboard.press('Escape'); assert await p.is_hidden('#trocar'); assert not p.erros, p.erros
async def t_trocar_cartao(nav):      # desistir da escolha mantem o cartao aberto; escolher outro troca tudo
    p = await pagina(nav, FALSO); await cartao(p, sd(b'z' * len(OR))); await p.evaluate("window.bom = window.showDirectoryPicker; window.showDirectoryPicker = async () => { throw new DOMException('', 'AbortError') }; 0")
    await p.click('#trocar-cartao'); await p.wait_for_timeout(200); await tem(p, '#menu-titulo', 'não é compatível'); await p.evaluate("window.showDirectoryPicker = window.bom; 0"); await p.evaluate(POR, [[a, b64(b)] for a, b in sd(NV).items()])
    await p.click('#trocar-cartao'); await tem(p, '#menu-titulo', 'Menu 1.6'); await tem(p, '#qual', 'Cartão sd, 5 jogos'); await foto(p, 'trocar-cartao'); await p.click('#avancar'); assert await p.is_hidden('#trocar-cartao') and await p.is_visible('#voltar'); assert not p.erros, p.erros
async def t_capas(nav):
    velha = {capas.fnv('Outro Jogo (USA)'): bytes(22 * 512)}; q = F + '/velho.dat'; capas.pack(velha, q)
    p = await pagina(nav, FALSO); await cartao(p, sd(NV, COVERS_DAT=rd(q))); await p.click('#avancar'); await foto(p, 'antes'); await p.click('#buscar'); await tem(p, '#feito', 'tudo gravado', timeout=60000)
    open(F + '/1.dat', 'wb').write(await ler(p, 'COVERS.DAT')); assert len(capas.unpack(F + '/1.dat')) == 5
    b = await ler(p, 'FICHAS.DAT'); open(F + '/FICHAS.DAT', 'wb').write(b); n = int.from_bytes(b[6:8], 'big'); assert b[:12] == b'MDFI\0\1' + bytes([0, n, 0, 19, 0, 1]) and n == 4 and len(b) == 1024 + n * 19 * 512, b[:12]
    from textos import cod; k = [int.from_bytes(b[512 + i * 4:516 + i * 4], 'big') for i in range(n)]; assert k == sorted(k); i = 1024 + k.index(capas.fnv('Castle of Illusion Starring Mickey Mouse (USA, Europe)')) * 19 * 512
    assert b[i + 58] == 1 and [b[i + 344 + 32 * x:i + 376 + 32 * x].rstrip(b'\0') for x in range(5)] == [cod(x) for x in ('1990', 'Ação', '1', 'Sega', 'Sega')] and len(set(b[i + 512:i + 9472])) > 50
    # imagem propria para o jogo que nao esta no acervo
    from PIL import Image; Image.new('RGB', (300, 420), (0, 200, 0)).save(F + '/minha.png'); await p.select_option('#quais', 'sem'); assert await p.locator('#grade li').count() == 1
    await p.click('#grade button'); await p.set_input_files('#trocar-arquivo', F + '/minha.png'); await tem(p, '#trocar-estado', 'Nova capa'); await foto(p, 'trocar'); assert await p.locator('.vazia').count() == 1
    await p.click('#trocar-cancelar'); assert await p.locator('#grade li').count() == 1 and await p.is_hidden('#passo-texto:has-text("trocada")')      # cancelar nao muda nada
    await p.click('#grade button'); await tem(p, '#trocar-estado', 'Sem capa'); assert await p.is_disabled('#trocar-ok'); await p.fill('#trocar-busca', 'sonic'); await p.click('#trocar-lista button >> nth=1'); await tem(p, '#trocar-estado', 'Nova capa', timeout=20000); await foto(p, 'trocar2')
    await p.set_input_files('#trocar-arquivo', {'name': 'x.png', 'mimeType': 'image/png', 'buffer': b'nada'}); await tem(p, '#trocar-aviso', 'Tente outra')
    await p.set_input_files('#trocar-arquivo', F + '/minha.png'); await p.wait_for_selector('#trocar-aviso', state='hidden'); await tem(p, '#trocar-enviar', 'Escolher outra imagem'); await p.click('#trocar-ok'); assert await p.is_hidden('#trocar'); await tem(p, '#passo-texto', '1 capa trocada')
    await p.select_option('#quais', 'todos'); await foto(p, 'capas'); await tem(p, '#avancar', 'Gravar e avançar'); await p.click('#avancar'); await tem(p, '#feito', 'Capas gravadas'); await tem(p, '#avancar', 'Terminei')
    open(F + '/COVERS.DAT', 'wb').write(await ler(p, 'COVERS.DAT')); it = capas.unpack(F + '/COVERS.DAT')
    quer = {capas.fnv(os.path.splitext(os.path.basename(j))[0]) ^ {'.sms': 0x534D5321, '.32x': 0x33325821}.get(j[-4:], 0) for j in JOGOS[:5]} | set(velha); assert set(it) == quer, (len(it), len(quer)); assert await ler(p, 'MEGAOS.bin') == NV; assert not p.erros, p.erros
async def t_so_fichas(nav):      # ja tem todas as capas: busca so as fichas, sem mexer no COVERS.DAT; repetir nao baixa de novo; menu antigo nao oferece
    it = {capas.fnv(os.path.splitext(os.path.basename(j))[0]) ^ {'.sms': 0x534D5321, '.32x': 0x33325821}.get(j[-4:], 0): bytes([1]) * (22 * 512) for j in JOGOS[:5]}; q = F + '/todas.dat'; capas.pack(it, q)
    p = await pagina(nav, FALSO); await cartao(p, sd(NV, COVERS_DAT=rd(q))); await aba(p, 'capas'); await tem(p, '#capas-titulo', 'Buscar as fichas'); await tem(p, '#buscar', 'Buscar 4 fichas'); await tem(p, '#buscar', 'e trapaças de'); await foto(p, 'fichas'); await p.click('#buscar'); await tem(p, '#feito', '4 imagens', timeout=40000)
    f = await ler(p, 'FICHAS.DAT'); assert len(f) == 1024 + 4 * 19 * 512 and await ler(p, 'COVERS.DAT') == rd(q) and await p.is_hidden('#buscar'); await tem(p, '#capas-titulo', 'Todos os jogos')
    await p.reload(); await cartao(p, sd(NV, COVERS_DAT=rd(q), FICHAS_DAT=f, TRAPACAS_DAT=await ler(p, 'TRAPACAS.DAT'))); await aba(p, 'capas'); assert await p.is_hidden('#buscar')
    await p.reload(); await cartao(p, sd(publicado('1.1'), COVERS_DAT=rd(q))); await aba(p, 'capas'); assert await p.is_hidden('#buscar')
    await p.reload(); await cartao(p, sd(NV, COVERS_DAT=rd(q), FICHAS_DAT=b'lixo' * 300)); await tem(p, '#erro', 'FICHAS.DAT'); await aba(p, 'capas'); await tem(p, '#buscar', 'Buscar 4 fichas'); assert not p.erros, p.erros
async def t_trapacas(nav):      # o arquivo sai igual ao de tools/trapacas.py; so jogos com o nome identico; menu 1.3 nao oferece; arquivo cortado, ou de antes do ingles, e refeito
    import json, trapacas; d = json.load(open(R + '/docs/site/trapacas.json')); cs = lambda h: [(int(h[i:i + 6], 16), int(h[i + 6:i + 10], 16)) for i in range(0, len(h), 10)]; quer = {}
    nomes = ['Sonic The Hedgehog (USA, Europe)', 'Streets of Rage 2 (USA)'] + [i[0] for i in d['itens'][::9]]
    for i in d['itens']:
        if i[0] in nomes: quer[capas.fnv(i[0])] = trapacas.jogo(cs(i[1]), [(trapacas.dois(d['textos'][a], d['ingles'][a]), cs(h)) for a, h in zip(i[2::2], i[3::2])])
    q = F + '/trapacas.dat'; trapacas.pack(quer, q); so = {'MEGA/MEGAOS.bin': NV, **{'j/%s.bin' % n: b'x' for n in nomes}, 'j/Sonic The Hedgehog (Brazil).bin': b'x', 'j/Sonic The Hedgehog (USA, Europe) (Rev Z).md': b'x', 'j/Sonic The Hedgehog (USA, Europe).sms': b'x'}
    p = await pagina(nav, FALSO); await p.context.route('https://raw.githubusercontent.com/**', lambda r: r.fulfill(status=404)); await cartao(p, so); await aba(p, 'capas'); await tem(p, '#buscar', 'trapaças de %d jogos' % len(quer)); await foto(p, 'trapacas')
    await p.click('#buscar'); await tem(p, '#feito', 'trapaças de %d jogos' % len(quer), timeout=60000); b = await ler(p, 'TRAPACAS.DAT'); assert b == rd(q), (len(b), os.path.getsize(q)); assert 'trapaças' not in await p.inner_text('#buscar')
    for os_, arq, oferece in ((NV, b, False), (NV, b[:-512], True), (NV, b[:12] + bytes(2) + b[14:], True), (NV, b'lixo' * 900, True), (publicado('1.3'), None, False)):
        await p.reload(); await cartao(p, {**so, 'MEGA/MEGAOS.bin': os_, **({'MEGA/TRAPACAS.DAT': arq} if arq else {})}); await aba(p, 'capas'); assert ('trapaças' in await p.inner_text('#buscar')) == oferece, (len(arq or b''), oferece)
async def t_pausa_do_acervo(nav):
    p = await pagina(nav, FALSO); n = []
    async def rota(r): n.append(1); await (r.fulfill(status=429, headers={'retry-after': '2', 'access-control-allow-origin': '*', 'access-control-expose-headers': 'retry-after'}) if len(n) <= 2 else r.continue_())
    await p.context.route('https://raw.githubusercontent.com/**', rota); await cartao(p, sd(NV)); await aba(p, 'capas'); await p.click('#buscar'); await tem(p, '#andamento-texto', 'pausa'); await tem(p, '#feito', '8 imagens', timeout=40000)
async def t_sem_gravacao(nav):
    d = tempfile.mkdtemp() + '/sd'
    for a, b in sd(OR).items(): os.makedirs(os.path.dirname(d + '/' + a), exist_ok=True); open(d + '/' + a, 'wb').write(b)
    p = await pagina(nav, 'delete window.showDirectoryPicker'); await p.set_input_files('#pasta', d); await p.wait_for_selector('#instalar'); await p.check('#copia'); await p.click('#instalar'); await tem(p, '#feito', 'preparado')
    await aba(p, 'temas'); await p.click('#temas button:has-text("Hedgehog")'); await tem(p, '#feito', 'Hedgehog'); await aba(p, 'capas'); await p.click('#buscar'); await tem(p, '#feito', 'prontos', timeout=60000); await p.click('#avancar'); await p.click('#avancar'); await foto(p, 'baixar')
    async with p.expect_download() as e: await p.click('#baixar-lista a:has-text("MEGAOS")')
    assert rd(await (await e.value).path()) == NV and await p.locator('#baixar-lista a').count() == 5; assert not p.erros, p.erros
async def publicada(nav, serv, extra=FALSO, **k):      # a pagina no endereco publicado, servida desta pasta, com um contador de mentira; o resto da internet fica fechado
    import mimetypes; c = await nav.new_context(viewport={'width': k.pop('larg', 1200), 'height': 900}); p = await c.new_page(); p.erros = []; p.on('pageerror', lambda e: p.erros.append(str(e))); p.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
    async def rota(r):
        u = r.request.url.split('?')[0].split('#')[0]; base = 'https://ftbraian.github.io/MegaX7Plus/'; conta = 'https://abacus.jasoncameron.dev/'
        if u.startswith(base):
            a = R + '/docs/' + u[len(base):]; a += 'index.html' * a.endswith('/'); return await r.fulfill(body=rd(a), content_type=mimetypes.guess_type(a)[0] or 'text/plain') if os.path.isfile(a) else await r.fulfill(status=404)
        if not u.startswith(conta): return await r.abort()
        que, chave = u[len(conta):].split('/', 1); assert chave == 'ftbraian-mega-x7-plus/instalacoes' and r.request.method == 'GET' and not r.request.post_data and 'referer' not in r.request.headers and 'cookie' not in r.request.headers, u
        serv['pedidos'].append(que)
        if serv.get('fora') == 'erro': return await r.abort()
        if serv.get('fora') == 'mudo': return                  # nunca responde
        if que == 'hit': serv['n'] += 1
        ok = serv['n'] > 0; await r.fulfill(status=200 if ok else 404, headers={'access-control-allow-origin': '*'}, json={'value': serv['n']} if ok else {'error': 'Key not found'})
    await c.route('**/*', rota); await p.add_init_script(extra); await p.goto('https://ftbraian.github.io/MegaX7Plus/'); await p.wait_for_selector('#versoes-lista li'); return p
async def t_contador(nav):
    s = {'n': 0, 'pedidos': []}; p = await publicada(nav, s); hits = lambda: s['pedidos'].count('hit')
    async def quer(n): await p.wait_for_timeout(300); assert hits() == n, (hits(), n)
    await p.wait_for_timeout(300); assert s['pedidos'] == ['get']; await tem(p, '#conta', '47 instalações feitas')
    await cartao(p, sd(OR)); await p.check('#copia'); await quer(0); await p.click('#instalar'); await tem(p, '#feito', 'instalado'); await quer(1)      # instalacao nova
    await aba(p, 'temas'); await p.click('#temas button:has-text("Kombat")'); await tem(p, '#feito', 'Kombat'); await p.click('#sons'); await tem(p, '#feito', 'Sons'); await quer(1)
    async def outra(t): await aba(p, 'menu'); await p.evaluate("document.getElementById('mais-menu').open = true"); await p.click('#outras li:has-text("%s") button' % t)
    await outra('Versão 1.3'); await tem(p, '#feito', 'Menu 1.3'); await quer(2)                    # troca de versao
    await p.click('#instalar'); await tem(p, '#feito', 'Menu 1.6'); await quer(3)                  # atualizacao
    await outra('original'); await tem(p, '#pronto-titulo', 'original'); await quer(3)             # voltar ao original nao soma
    await aba(p, 'menu'); await p.check('#copia'); await p.click('#instalar'); await tem(p, '#feito', 'instalado'); await quer(4)      # gravar de novo
    from PIL import Image; Image.new('RGB', (300, 420), (0, 200, 0)).save(F + '/conta.png'); await aba(p, 'capas'); await p.click('#grade button >> nth=0'); await p.set_input_files('#trocar-arquivo', F + '/conta.png'); await tem(p, '#trocar-estado', 'Nova capa')
    await p.click('#trocar-ok'); await p.click('#avancar'); await tem(p, '#feito', 'Capas gravadas'); await quer(4)      # so capas
    await p.click('#avancar'); await foto(p, 'concluir'); await p.click('#concluir'); await tem(p, '#conta', '51 instalações feitas'); assert await p.is_visible('#abrir') and await p.is_hidden('#cartao') and await p.is_visible('.so-inicio >> nth=0'); await quer(4)      # concluir volta ao inicio, com o numero novo
    await cartao(p, sd(NV)); await tem(p, '#menu-titulo', 'Menu 1.6')      # e da para abrir outro cartao
    await p.reload(); await tem(p, '#conta', '51 instalações feitas'); assert not p.erros, p.erros
    for n, t in ((1, '48 instalações feitas'), (1234, '1.281 instalações feitas')):
        s['n'] = n; await p.reload(); await tem(p, '#conta', t); assert (await p.inner_text('#conta')).split() == t.split()
    await foto(p, 'contador'); s['n'] = 123; p = await publicada(nav, s, larg=375); await tem(p, '#conta', '170'); assert await p.evaluate('document.documentElement.scrollWidth') <= 375; await foto(p, 'contador-celular')
async def t_contador_baixar(nav):      # soma ao baixar o MEGAOS.bin, uma vez por preparacao
    d = tempfile.mkdtemp() + '/sd'
    for a, b in sd(OR).items(): os.makedirs(os.path.dirname(d + '/' + a), exist_ok=True); open(d + '/' + a, 'wb').write(b)
    s = {'n': 0, 'pedidos': []}; p = await publicada(nav, s, 'delete window.showDirectoryPicker')
    async def baixa(nome, n):
        async with p.expect_download(): await p.click('#baixar-lista a:has-text("%s")' % nome)
        await p.wait_for_timeout(300); assert s['pedidos'].count('hit') == n, (nome, s, n)
    await p.set_input_files('#pasta', d); await p.wait_for_selector('#instalar'); await p.check('#copia'); await p.click('#instalar'); await tem(p, '#feito', 'preparado'); await p.click('#avancar'); await p.click('#avancar'); await p.click('#avancar')
    await baixa('FAVORITO', 0); await baixa('MEGAOS', 1); await baixa('MEGAOS', 1)
    await aba(p, 'temas'); await p.click('#temas button:has-text("Kombat")'); await tem(p, '#feito', 'Kombat'); await p.click('#avancar'); await baixa('MEGAOS', 1)
    async def outra(t): await aba(p, 'menu'); await p.evaluate("document.getElementById('mais-menu').open = true"); await p.click('#outras li:has-text("%s") button' % t)
    await outra('Versão 1.3'); await tem(p, '#feito', 'preparado'); await outra('original'); await tem(p, '#pronto-titulo', 'Falta copiar'); await baixa('MEGAOS', 1); assert not p.erros, p.erros
async def t_concluir_baixando(nav):      # com arquivo por baixar, pergunta antes de voltar ao inicio
    d = tempfile.mkdtemp() + '/sd'
    for a, b in sd(OR).items(): os.makedirs(os.path.dirname(d + '/' + a), exist_ok=True); open(d + '/' + a, 'wb').write(b)
    p = await pagina(nav, 'delete window.showDirectoryPicker; window.confirm = t => { window.pergunta = t; return !!window.aceita }'); await p.set_input_files('#pasta', d); await p.wait_for_selector('#instalar'); await p.check('#copia'); await p.click('#instalar'); await tem(p, '#feito', 'preparado')
    for _ in 'xxx': await p.click('#avancar')
    await tem(p, '#concluir.leve', 'Concluir'); await p.click('#concluir'); assert 'não baixou' in await p.evaluate('pergunta') and await p.is_visible('#pronto-titulo'); await foto(p, 'concluir-baixar')
    for k in range(await p.locator('#baixar-lista a').count()):
        async with p.expect_download(): await p.click('#baixar-lista a >> nth=%d' % k)
    await p.evaluate("window.pergunta = ''"); await tem(p, '#concluir.grande', 'Concluir'); await p.click('#concluir'); assert await p.is_visible('#abrir') and await p.evaluate('pergunta') == ''; assert not p.erros, p.erros
async def t_contador_fora_do_ar(nav):
    for fora in ('erro', 'mudo'):
        s = {'n': 5, 'pedidos': [], 'fora': fora}; p = await publicada(nav, s); await cartao(p, sd(OR)); await p.check('#copia'); await p.click('#instalar'); await tem(p, '#feito', 'Menu 1.6 instalado'); await p.wait_for_timeout(300)
        assert await ler(p, 'MEGAOS.bin') == NV and s['pedidos'] == ['get', 'hit'] and await p.is_hidden('#aviso-cartao') and await p.is_hidden('#erro') and not p.erros, (fora, s, p.erros)
        assert await p.evaluate("document.getElementById('conta').hidden")
async def t_contador_so_no_site(nav):      # neste computador, sem desligar nada, nenhum pedido sai
    p = await pagina(nav, FALSO + '; delete window.contaTeste'); assert await p.evaluate("!('contaTeste' in window)"); vi = []; p.context.on('request', lambda r: vi.append(r.url)); await p.reload(); await cartao(p, sd(OR)); await p.check('#copia'); await p.click('#instalar'); await tem(p, '#feito', 'instalado'); await p.wait_for_timeout(300)
    assert vi and all(u.startswith(U) for u in vi), vi; assert await p.evaluate("document.getElementById('conta').hidden") and not p.erros, p.erros
async def t_demonstracao(nav):      # cada funcao mostra a sua tela; pausa; teclado; sem o arquivo, fica a foto
    import json; d = json.load(open(R + '/docs/site/demo.json')); from PIL import Image
    p = await pagina(nav, FALSO); await p.locator('#demo').scroll_into_view_if_needed(); await p.wait_for_selector('#pe:not([hidden])'); nomes = await p.eval_on_selector_all('#funcoes [role=tab]', 'x => x.map(b => b.dataset.clipe)'); assert nomes == list(d)
    for n in nomes: assert Image.open(R + '/docs/img/demo/%s.png' % n).size == (320, 224 * len(d[n])), n
    await p.click('#pausar'); await tem(p, '#pausar', 'Tocar'); vistos = set()
    for n in nomes: await p.click('#fn-' + n); await tem(p, '#legenda-texto', d[n][0]['txt']); await p.wait_for_timeout(150); vistos.add(await p.evaluate("document.getElementById('visor').toDataURL().slice(-3000)")); assert await p.get_attribute('#fn-' + n, 'aria-selected') == 'true'
    assert len(vistos) >= 3; a = await p.inner_text('#legenda'); await p.wait_for_timeout(2000); assert await p.inner_text('#legenda') == a      # parado mesmo
    await p.click('#fn-busca'); await p.click('#pausar'); await tem(p, '#legenda', 'segure C'); await foto(p, 'demonstracao'); await tem(p, '#legenda', 'Escreva', timeout=4000); await p.focus('#fn-busca'); await p.keyboard.press('ArrowDown'); await tem(p, '#fn-favoritos[aria-selected=true]', 'Favoritos')
    await p.locator('#serve').scroll_into_view_if_needed(); await p.wait_for_timeout(300); assert await p.eval_on_selector_all('.foto img', 'x => x.length === 2 && x.every(i => i.naturalWidth > 0)'); assert not p.erros, p.erros
    c = await nav.new_context(viewport={'width': 1200, 'height': 900}); p = await c.new_page(); await p.add_init_script("window.contaTeste = ''"); await p.route('**/demo.json', lambda r: r.abort()); await p.goto(U); await p.locator('#demo').scroll_into_view_if_needed(); await p.wait_for_timeout(400); assert await p.is_visible('#visor-reserva') and await p.is_hidden('#pe')
async def t_inicio_larguras(nav):
    for w in (375, 800, 1200):
        p = await pagina(nav, FALSO, larg=w); await p.locator('#demo').scroll_into_view_if_needed(); await p.wait_for_selector('#pe:not([hidden])'); await p.locator('#serve').scroll_into_view_if_needed(); await p.wait_for_timeout(500); l, b = [await p.locator(q).bounding_box() for q in ('#legenda-texto', '#pausar')]; assert l['x'] + l['width'] <= b['x'] or l['y'] >= b['y'] + b['height'], (w, 'legenda por baixo do botao'); assert await p.evaluate('document.documentElement.scrollWidth') <= w, w; await foto(p, 'inicio-%d' % w, full_page=True)
async def t_passo_a_passo(nav):      # navegacao, ids, links e mensagens iguais as do codigo
    import re; p = await pagina(nav, FALSO); await p.wait_for_selector('#versoes-lista li'); n = await p.locator('.guia [role=tab]').count(); vis = lambda: p.eval_on_selector_all('.ip', 'x => x.map((e, i) => e.hidden ? 0 : i + 1).filter(Boolean)')
    assert n == 7 and await vis() == [1] and await p.is_disabled('#ip-volta')
    for k in range(2, n + 1): await p.click('#ip-segue'); assert await vis() == [k] and await p.get_attribute('#in%d' % k, 'aria-selected') == 'true' and ('Passo %d de %d' % (k, n)) in await p.inner_text('#ip%d .qual-passo' % k)
    assert await p.is_disabled('#ip-segue') and await p.is_enabled('#ip-volta'); await p.click('#ip-volta'); assert await vis() == [n - 1]
    await p.focus('#in%d' % (n - 1)); await p.keyboard.press('ArrowDown'); assert await vis() == [n]; await p.keyboard.press('ArrowRight'); assert await vis() == [1]; await p.keyboard.press('ArrowUp'); assert await vis() == [n]; await p.click('#in1'); assert await vis() == [1]
    await p.click('#fn-busca'); await tem(p, '#fn-busca[aria-selected=true]', 'Busca'); assert await vis() == [1]; await p.click('#in4'); assert await p.get_attribute('#fn-busca', 'aria-selected') == 'true'; await p.click('#in1')
    await cartao(p, {'jogos/a.bin': b'x'}, True); assert await p.is_disabled('#ip-volta')      # um erro ao abrir nao acende o botao
    for u in (U, U + 'ajuda/'): await p.goto(u); ids = await p.eval_on_selector_all('[id]', 'x => x.map(e => e.id)'); assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    assert not p.erros, p.erros
def codigo(en):      # os textos do programa como aparecem em um idioma: T('a', 'b') vira 'a' ou 'b'
    import re; return re.sub(r"\bT\((['`])((?:(?!\1)[^\\\n])*)\1, (['`])((?:(?!\3)[^\\\n])*)\3\)", lambda m: m[3] + m[4] + m[3] if en else m[1] + m[2] + m[1], ''.join(open(R + '/docs/site/' + f).read() for f in ('app.js', 'nucleo.js')))
async def t_mensagens_do_passo_a_passo(nav):      # nos dois idiomas, a secao so cita mensagens que existem e explica todas as de erro
    import re; n = []
    for en, inicio, ajuda in ((False, 'index.html', 'ajuda'), (True, 'en/index.html', 'help')):
        aj = open(R + '/docs/' + inicio.replace('index', ajuda + '/index')).read(); ini = open(R + '/docs/' + inicio).read(); guia = ini[ini.index('id="como-instalar"'):ini.index('class="lembra"')]
        for a in re.findall(r'href="%s/#([^"]+)"' % ajuda, ini): assert 'id="%s"' % a in aj or a[:8] == 'relatar-' and 'value="%s"' % a[8:] in aj, a
        for a in re.findall(r'href="\.\./#([^"]+)"', aj) + re.findall(r'href="#([^"]+)"', ini): assert 'id="%s"' % a in ini, a
        for a in re.findall(r'href="#([^"]+)"', aj): assert 'id="%s"' % a in aj or a[:8] == 'relatar-' and 'value="%s"' % a[8:] in aj, a
        limpa = lambda t: re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', t)); cod = codigo(en); tudo = cod + limpa(ini.replace(guia, '')); txt = limpa(guia)
        for dt in re.findall('<dt>(.*?)</dt>', guia):
            for q in re.findall('“([^”]*)”', dt):
                if q not in ('volume removível', 'removable volume'): assert all(x.strip(' .') in tudo for x in q.split('…')), ('mensagem que o site nao mostra', q)
        msgs = re.findall(r"new Error\(['`]([^'`$]+)", cod) + re.findall(r"\? '([^']{20,})'\n", cod[:cod.index('function ocupar')]) + re.findall(r"confirm\('([^']+)", cod) + re.findall(r"avisar\('erro', ['`]([^'`$]+)", cod)
        fora = ('Este não é o MEGAOS.bin original da versão compatível.', 'This is not the original MEGAOS.bin of the compatible version.')      # nao chega a tela: identificar() ja recusou antes
        falta = [m for m in msgs if m not in fora and not (m.startswith(('O ', 'The ')) and len(m) < 12) and m.split('.')[0].split(':')[0].split('?')[0][:44].strip() not in txt]; assert len(msgs) > 14 and not falta, falta; n.append(len(msgs))
        for i in re.findall(r'src="(?:\.\./)?(img/(?:en/)?instalar/[^"]+)" width="1064" height="868" loading="lazy" alt="[^"]+"', guia): assert os.path.exists(R + '/docs/' + i), i
        assert guia.count('<img') == 5 and all(('img/en/' in i) == en for i in re.findall(r'<img src="([^"]+)"', guia))
        for b in ('Abrir o microSD', 'Open the microSD')[en:en + 1] + ('Instalar o menu', 'Install the menu')[en:en + 1]: assert b in tudo
    assert n[0] == n[1], n
async def t_paginas_iguais(nav):      # as paginas em ingles tem as mesmas partes das em portugues; rodape com os projetos em todas; todo texto do programa nos dois idiomas
    import re
    from html.parser import HTMLParser
    class P(HTMLParser):
        def __init__(s, t): super().__init__(); s.p = []; s.feed(t)
        def handle_starttag(s, t, a): a = dict(a); s.p.append((t, a.get('id'), a.get('class') if t != 'a' or a.get('class') != 'lingua' else 'lingua', a.get('role'), a.get('hidden', 0), a.get('width'))) if t not in ('b', 'i', 'code') else None
    le = lambda a: open(R + '/docs/' + a).read()
    for a, b in (('index.html', 'en/index.html'), ('ajuda/index.html', 'en/help/index.html')):
        x, y = P(le(a)).p, P(le(b)).p; dif = [(m, n) for m, n in zip(x, y) if m != n]; assert not dif and len(x) == len(y), (b, dif[:3], len(x), len(y))
        for f in (a, b): t = le(f); assert t.count('href="https://retroscene.com.br/@ftbraian"') == 1 and t.index('<footer>') < t.index('retroscene'); assert t.count('hreflang="pt-BR" href="https://ftbraian.github.io/MegaX7Plus/%s"' % a.replace('index.html', '')) == 1 and t.count('hreflang="en" href="https://ftbraian.github.io/MegaX7Plus/%s"' % b.replace('index.html', '')) == 1, f
    js = ''.join(le('site/' + f) for f in ('app.js', 'nucleo.js', 'ajuda.js', 'demo.js', 'tv.js', 'relatar.js', 'copiar.js')); js = re.sub(r'//.*', '', js).replace('áàâãéêíóôõúçÁÂÃÉÊÍÓÔÕÚÇ', ''); so = re.sub(r"\bT\((['`])(?:(?!\1)[^\n])*\1, (['`])(?:(?!\2)[^\n])*\2\)", '', js)
    assert not re.findall(r"['`][^'`\n;]*[áâãéêíóõúç][^'`\n;]*['`]", so), re.findall(r"['`][^'`\n;]*[áâãéêíóõúç][^'`\n;]*['`]", so)
    import json; v = json.load(open(R + '/docs/site/versoes.json'))['versoes']; assert all(len(x['novidades']) == len(x['novidades_en']) for x in v)
PT = r'[ãõçáéíóúâêô]|\b(jogos?|cartão|capas?|fichas?|trapaças?|baixar|gravad[oa]s?|voltar|avançar|terminei|concluir|buscar|escolha|abrir|instalar|pronto|menu principal|sem|para|você|tema|sons|versão|de|não|que)\b'
async def t_site_em_ingles(nav):      # do comeco ao fim: nada em portugues, menu ja em ingles na primeira instalacao, idioma muda sem mexer no resto
    import re; p = await pagina(nav, FALSO); await p.click('nav .lingua'); await p.wait_for_url('**/en/'); await p.wait_for_selector('#versoes-lista li')
    async def limpo(q='body'):
        for l in (await p.inner_text(q)).split('\n'):
            if re.search(r'\((USA|World|Europe|Japan|Brazil)', l): continue      # nome de jogo
            l = re.sub(r'Português|Tema e som|Menu principal|FAVORITO\.DAT|Jogo Inexistente', '', l); assert not re.search(PT, l, re.I), l
    await limpo(); assert await p.eval_on_selector_all('img', 'x => Promise.all(x.map(i => { i.loading = "eager"; return i.decode().then(() => 1, () => i.src); }))') == [1] * await p.locator('img').count(); await foto(p, 'en-inicio', full_page=True)
    await p.locator('#demo').scroll_into_view_if_needed(); await p.wait_for_selector('#pe:not([hidden])'); await limpo('#demo'); await p.click('#fn-temas'); await tem(p, '#legenda-texto', 'C opens the menu'); await foto(p, 'en-demo')
    await cartao(p, sd(OR)); await limpo(); assert await p.is_hidden('nav .lingua'); await foto(p, 'en-menu'); await p.check('#copia'); await p.click('#instalar'); await tem(p, '#feito', 'Menu 1.6 installed'); await limpo(); assert await ler(p, 'MEGAOS.bin') == NV
    f = await ler(p, 'FAVORITO.DAT'); open(F + '/FAVORITO-en.DAT', 'wb').write(f); assert f[24:28] == b'\0\0\0\1' and f[8:12] == bytes(4) and f[16:24] == bytes(8) and f[4:8] == b'\0\0\0\1'
    await p.click('#avancar'); await tem(p, '#capas-titulo', 'Get covers, game info and cheats for your games'); await limpo('#cartao'); await foto(p, 'en-capas'); await p.click('#buscar'); await tem(p, '#feito', 'all saved to the card', timeout=60000); await limpo('#cartao'); await p.click('#grade button >> nth=0'); await limpo('#trocar'); await foto(p, 'en-trocar'); await p.keyboard.press('Escape')
    await p.click('#avancar'); assert await p.input_value('#idioma') == '1'; await foto(p, 'en-temas'); await limpo('#cartao'); await p.select_option('#idioma', '0'); await tem(p, '#feito', 'Portuguese'); g = await ler(p, 'FAVORITO.DAT'); assert g[4096 + 24:4096 + 28] == bytes(4)
    await p.click('#temas button:has-text("Kombat")'); await tem(p, '#feito', 'Kombat theme: saved'); await p.click('#avancar'); await tem(p, '#pronto-titulo', 'Ready to play'); await limpo(); await foto(p, 'en-pronto'); await p.click('#concluir'); assert await p.is_visible('#abrir') and await p.is_visible('nav .lingua')
    fav = fav_real(); await cartao(p, sd(NV, FAVORITO_DAT=fav)); await aba(p, 'temas'); assert await p.input_value('#idioma') == '0' and await ler(p, 'FAVORITO.DAT') == fav      # quem ja tem o menu nao e mudado sem pedir
    await p.select_option('#idioma', '1'); await tem(p, '#feito', 'Menu in English'); a = await ler(p, 'FAVORITO.DAT'); assert a[4096:] == fav[4096:] and a[8:12] == fav[4104:4108] and a[16:24] == fav[4112:4120] and a[24:28] == b'\0\0\0\1' and a[28:4096] == fav[4124:]
    await p.click('#temas button:has-text("Kombat")'); await tem(p, '#feito', 'Kombat'); assert (await ler(p, 'FAVORITO.DAT'))[4096 + 24:4096 + 28] == b'\0\0\0\1'      # trocar o tema nao muda o idioma
    await cartao_de_novo(p, sd(publicado('1.3'), FAVORITO_DAT=fav)); await aba(p, 'temas'); assert await p.is_hidden('#linha-idioma'); await cartao_de_novo(p, sd(b'z' * len(OR))); await limpo(); assert not p.erros, p.erros
    p = await pagina(nav, FALSO); await p.goto(U + 'en/'); await p.route('**/fichas.json', lambda r: r.abort()); await cartao(p, sd(OR), True); assert 'Could not load' in await p.inner_text('#aviso-cartao')
async def t_ajuda_em_ingles(nav):
    p = await pagina(nav, FALSO); await p.goto(U + 'ajuda/#favoritos'); await p.wait_for_selector('#favoritos[open]'); await p.click('.lingua'); await p.wait_for_url('**/en/help/#favoritos'); await p.wait_for_selector('#favoritos[open]'); await foto(p, 'en-ajuda')      # a mesma pergunta, no outro idioma
    await p.fill('#procurar', 'button'); await tem(p, '#achadas', 'found'); await p.fill('#procurar', 'xyzw'); await tem(p, '#achadas', 'No question'); assert 'All ' in await p.inner_text('#assuntos')
    for u in ('en/', 'en/help/', 'ajuda/', ''):
        await p.goto(U + u)
        for a in await p.eval_on_selector_all('a[href]', 'x => x.map(a => a.href)'):
            if a.startswith(U): assert (await p.request.get(a)).ok, a
    await p.goto(U + 'en/'); await cartao(p, sd(NV)); assert await p.get_attribute('nav a:has-text("Help")', 'target') == '_blank'; assert not p.erros, p.erros
async def t_ingles_larguras(nav):
    async def um(w):
        p = await pagina(nav, FALSO, larg=w); larg = lambda: p.evaluate('document.documentElement.scrollWidth')
        for u in ('', 'ajuda/', 'en/', 'en/help/'):
            await p.goto(U + u); await p.wait_for_timeout(200); assert await larg() <= w, (w, u); assert await p.eval_on_selector_all('.topo .logo, .topo a', 'x => x.every(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; })'), (w, u, 'topo cortado'); await foto(p, 'nav-%d%s' % (w, u.replace('/', '-')))
        await p.goto(U + 'en/')
        for k in range(1, 8): await p.click('#in%d' % k); await p.eval_on_selector_all('#ip%d details' % k, 'x => x.forEach(d => d.open = true)'); assert await larg() <= w, (w, k)
        await cartao(p, sd(NV))
        for n in ('menu', 'capas', 'temas'): await aba(p, n); assert await larg() <= w, (w, n)
        await foto(p, 'en-temas-%d' % w); assert not p.erros, p.erros
    await asyncio.gather(*[um(w) for w in (360, 800, 1280)])
async def t_topo(nav):      # botao a vista em tela baixa; aviso de erro logo abaixo dele; demonstracao com pausa; quem pede menos movimento ve a foto; link com imagem
    import re; from PIL import Image
    for u in ('', 'en/'):
        for w, h in ((1366, 650), (1280, 720), (1280, 800)):
            p = await pagina(nav, FALSO, larg=w); await p.set_viewport_size({'width': w, 'height': h}); await p.goto(U + u); b = await p.locator('#abrir').bounding_box(); assert b['y'] + b['height'] <= h, (u, w, h, b)
            if w == 1366: await foto(p, 'topo' + u[:2])
            await cartao(p, {'jogos/a.bin': b'x'}, True); await p.wait_for_timeout(150); a = await p.locator('#aviso-cartao').bounding_box(); b = await p.locator('#abrir').bounding_box(); assert a['y'] >= 0 and a['y'] + a['height'] <= h and 0 < a['y'] - b['y'] - b['height'] < 40, (u, w, h, a, b)
        await foto(p, 'topo-erro' + u[:2])
        await p.goto(U + u); await p.wait_for_selector('#tv-tela:not([hidden])'); q = lambda: p.evaluate("document.getElementById('tv-tela').toDataURL()"); x = await q(); await p.wait_for_timeout(1700); assert await q() != x; await p.click('#tv-pausar'); x = await q(); await p.wait_for_timeout(1700); assert await q() == x and 'o' in await p.get_attribute('#tv-pausar', 'aria-label'); await p.click('#tv-pausar'); await p.wait_for_timeout(1700); assert await q() != x; assert not p.erros, p.erros
    p = await pagina(nav, FALSO, reduced_motion='reduce'); await p.wait_for_timeout(500); assert await p.is_hidden('#tv-tela') and await p.is_visible('#tv-foto'); await p.click('#tv-pausar'); await p.wait_for_selector('#tv-tela:not([hidden])')
    for f in ('index.html', 'ajuda/index.html', 'en/index.html', 'en/help/index.html'):
        t = open(R + '/docs/' + f).read(); i = re.search(r'og:image" content="https://ftbraian.github.io/MegaX7Plus/([^"]+)"', t)[1]; assert Image.open(R + '/docs/' + i).size == (1200, 630) and ('en/' in i) == f.startswith('en') and 'twitter:card' in t
async def t_teclado_nos_temas(nav):
    p = await pagina(nav, FALSO); await cartao(p, sd(NV)); await aba(p, 'temas'); foco = lambda: p.evaluate("document.activeElement.textContent || document.activeElement.id"); await p.focus('#temas [aria-checked=true]'); await p.keyboard.press('ArrowRight'); assert await foco() == 'Hedgehog'; await p.keyboard.press('Enter'); await tem(p, '#feito', 'Hedgehog'); assert await foco() == 'Hedgehog'
    await p.keyboard.press('ArrowLeft'); await p.keyboard.press('ArrowLeft'); assert await foco() == 'Kombat'; assert await p.locator('#temas [tabindex="0"]').count() == 1; await p.focus('#sons'); await p.keyboard.press('Space'); await tem(p, '#feito', 'Sons'); assert await foco() == 'sons'
    for w, h in ((1280, 800), (390, 800)): await p.set_viewport_size({'width': w, 'height': h}); await p.evaluate('scrollTo(0, 0)'); await foto(p, 'temas-%d' % w); b = await p.locator('#linha-idioma').bounding_box(); q = await p.locator('#passo').bounding_box(); assert b['y'] + b['height'] <= q['y'], (w, b, q)      # sons e idioma antes da barra de Terminei
    assert not p.erros, p.erros
async def t_relatar(nav):      # do cartao incompativel ate a mensagem pronta; nada e enviado
    import urllib.parse as up; z = b'z' * len(OR)
    for u, aj, o in (('', 'ajuda/', 'Copie'), ('en/', 'en/help/', 'Copy')):
        p = await pagina(nav, FALSO + "; Object.defineProperty(navigator, 'clipboard', {value: {writeText: async t => { window.copiado = t; }}})", larg=390); await p.goto(U + u); await cartao(p, sd(z)); b = await p.locator('#codigo').bounding_box(); assert await p.inner_text('#codigo') == sha(z) and b['x'] + b['width'] <= 390 and await p.evaluate("(e => e.scrollWidth <= e.clientWidth)(document.getElementById('codigo'))")
        await p.click('#copiar-codigo'); await p.wait_for_function('window.copiado'); assert await p.evaluate('copiado') == sha(z); await foto(p, 'incompativel' + u[:2]); h = await p.get_attribute('#contar-codigo', 'href'); assert await p.get_attribute('#contar-codigo', 'target') == '_blank'; pedidos = []; p.on('request', lambda r: pedidos.append((r.method, r.url)))
        await p.goto(U + u + h); await p.wait_for_selector('#rl-campos:not([hidden])'); assert await p.input_value('#rl-codigo') == sha(z) and sha(z) in await p.input_value('#rl-msg') and await p.is_checked('[value=cartucho]')
        await p.click('#relato label:has([value=jogo])'); assert await p.is_hidden('#rl-campos') and await p.locator('#rl-solucao [data-para]:visible').count() == 1; await p.click('#rl-nao'); assert sha(z) not in await p.input_value('#rl-msg'); await p.click('#rl-copiar'); assert await p.inner_text('#rl-estado'); assert await p.evaluate('typeof copiado') == 'undefined'      # sem texto, nao copia
        await p.wait_for_selector('#rl-versao option >> nth=6', state='attached'); await p.select_option('#rl-versao', '1.5'); await p.fill('#rl-texto', 'Olá & <b>teste</b> #1'); await p.click('#rl-copiar'); await p.wait_for_function('window.copiado'); m = await p.evaluate('copiado'); assert '1.5' in m and 'Chrome' in m and 'Olá & <b>teste</b> #1' in m and m == await p.input_value('#rl-msg')
        q = up.parse_qs(up.urlparse(await p.get_attribute('#rl-github', 'href')).query); assert q['title'][0] + '\n\n' + q['body'][0] == m; assert all(k == 'GET' and x.startswith(U) for k, x in pedidos), pedidos; await foto(p, 'relatar' + u[:2], full_page=True); assert await p.evaluate('document.documentElement.scrollWidth') <= 390; await p.goto(U + aj + '#relatar-ideia'); await p.wait_for_selector('#rl-campos:not([hidden])'); assert not p.erros, p.erros
    p = await pagina(nav, FALSO); await p.goto(U + 'ajuda/#relatar-tela'); await p.wait_for_selector('#rl-solucao:not([hidden])'); await foto(p, 'relatar-largo')
async def t_inicio_organizado(nav):
    p = await pagina(nav, FALSO, larg=390); await p.wait_for_selector('#versoes-lista details'); assert await p.locator('.so-inicio:visible').count() == 0 and await p.is_visible('nav .lingua'); await foto(p, 'celular-topo'); await p.click('#abre-menu'); assert await p.locator('nav a:visible').count() == 6 and await p.get_attribute('#abre-menu', 'aria-expanded') == 'true'; await foto(p, 'celular-menu')
    await p.keyboard.press('Escape'); assert await p.locator('nav a:visible').count() == 1 and await p.evaluate('document.activeElement.id') == 'abre-menu'; await p.keyboard.press('Enter'); await p.click('.so-inicio >> nth=1'); await p.wait_for_timeout(700); assert abs((await p.locator('#funcoes').bounding_box())['y']) < 60 and await p.locator('nav a:visible').count() == 1
    for u, n in (('ajuda/', 4), ('en/help/', 4), ('en/', 6)): await p.goto(U + u); await p.click('#abre-menu'); assert await p.locator('nav a:visible').count() == n and await p.evaluate('document.documentElement.scrollWidth') <= 390; await foto(p, 'celular-menu-' + u.replace('/', '-'))
    await p.set_viewport_size({'width': 1200, 'height': 900}); assert await p.is_hidden('#abre-menu') and await p.locator('nav a:visible').count() == 6; await p.set_viewport_size({'width': 390, 'height': 800}); await p.goto(U); await p.wait_for_selector('#versoes-lista details')
    assert await p.locator('.versao:visible').count() == 1; await p.click('#versoes-lista summary'); assert await p.locator('#versoes-lista .versao:visible').count() == 7; a, b = [(await p.locator(x).bounding_box())['y'] for x in ('#ajuda', '#versoes')]; assert a < b
    await cartao(p, sd(OR)); await p.click('#abre-menu'); assert await p.locator('nav a:visible').count() == 2; await foto(p, 'celular-menu-cartao'); await p.click('#abre-menu'); assert await p.is_hidden('#versoes') and await p.locator('#novidades li').count() == 7; await foto(p, 'ganhos'); assert not p.erros, p.erros
async def t_contador_em_ingles(nav):
    s = {'n': 1234, 'pedidos': []}; p = await publicada(nav, s); await p.goto('https://ftbraian.github.io/MegaX7Plus/en/'); await tem(p, '#conta', '1,281 installations so far'); await cartao(p, sd(OR)); await p.check('#copia'); await p.click('#instalar'); await tem(p, '#feito', 'installed'); await p.wait_for_timeout(300); assert s['pedidos'] == ['get', 'get', 'hit'] and not p.erros, (s, p.erros)
async def t_passo_a_passo_larguras(nav):
    for w in (1280, 800, 390):
        p = await pagina(nav, FALSO, larg=w)
        for k in range(1, 8): await p.click('#in%d' % k); await p.wait_for_timeout(120); assert await p.evaluate('document.documentElement.scrollWidth') <= w, (w, k); await p.eval_on_selector_all('#ip%d details' % k, 'x => x.forEach(d => d.open = true)'); assert await p.evaluate('document.documentElement.scrollWidth') <= w, (w, k)
        await p.click('#in4'); await p.eval_on_selector_all('.ip details', 'x => x.forEach(d => d.open = false)'); await p.wait_for_timeout(300); await p.locator('#como-instalar').screenshot(path=F + '/guia-%d.png' % w)
        l, b = await p.locator('.passos').bounding_box(), await p.locator('.painel').bounding_box(); assert (b['x'] > l['x'] + l['width'] - 1) if w == 1280 else (b['y'] + b['height'] <= l['y']); assert await p.is_visible('#ip4 .faz') == (w < 1280)
async def t_erros_do_cartao(nav):      # cartao travado, sem permissao, sem espaco e internet que caiu: aviso em portugues e nada pela metade
    for nome, quer in (('NoModificationAllowedError', 'não aceita gravação'), ('NotAllowedError', 'não teve permissão'), ('QuotaExceededError', 'Falta espaço'), ('NotFoundError', 'não foi encontrado')):
        p = await pagina(nav, FALSO); await cartao(p, sd(OR)); await p.evaluate("n => { FileSystemFileHandle.prototype.createWritable = async () => { throw new DOMException('text', n); }; }", nome); await p.check('#copia'); await p.click('#instalar'); await tem(p, '#erro', quer); assert await ler(p, 'MEGAOS.bin') == OR and await p.is_hidden('#feito')
    p = await pagina(nav, FALSO); await p.route('**/fichas.json', lambda r: r.abort()); await cartao(p, sd(OR), True); assert 'Não consegui carregar os dados do site' in await p.inner_text('#aviso-cartao')
async def t_ajuda(nav):
    p = await pagina(nav, FALSO); await foto(p, 'inicio-ajuda', full_page=True); await p.click('nav a:has-text("Ajuda")'); await p.wait_for_url('**/ajuda/'); await p.wait_for_selector('#assuntos button'); await foto(p, 'ajuda')
    vis = lambda: p.locator('.assunto details:visible').count(); n = await vis(); assert n == await p.locator('.assunto details').count() > 25 and f'Todas {n}' in await p.inner_text('#assuntos')
    await p.click('#assuntos button:has-text("Capas")'); k = await vis(); assert 0 < k < n and await p.locator('[data-assunto]:visible').count() == 1; await p.click('#assuntos button:has-text("Todas")')
    await p.fill('#procurar', 'cartao sessao'); await tem(p, '#achadas', 'Nenhuma'); assert await vis() == 0; await p.fill('#procurar', 'BOTAO'); await tem(p, '#achadas', 'encontrad'); assert 0 < await vis() < n
    await p.fill('#procurar', ''); await p.click('#favoritos summary'); assert p.url.endswith('/ajuda/#favoritos'); assert await p.is_visible('#favoritos div'); await p.click('.logo'); await p.wait_for_selector('#abrir')
    await p.click('#ajuda a:has-text("botões")'); await p.wait_for_selector('#botoes[open] table'); await p.wait_for_timeout(300); assert 0 <= (await p.locator('#botoes').bounding_box())['y'] < 200; await foto(p, 'ajuda-link')
    for a in await p.eval_on_selector_all('a[href]', 'x => x.map(a => a.href)'):                              # links internos existem
        if a.startswith(U): assert (await p.request.get(a)).ok, a
    await p.goto(U); await cartao(p, sd(NV)); assert await p.get_attribute('nav a:has-text("Ajuda")', 'target') == '_blank'; assert not p.erros, p.erros
    p = await pagina(nav, FALSO, larg=375); await p.goto(U + 'ajuda/#botoes'); await p.wait_for_selector('#botoes[open] table'); assert await p.evaluate('document.documentElement.scrollWidth') <= 375; assert (await p.locator('.logo img').bounding_box())['x'] >= 0; await foto(p, 'ajuda-celular'); assert not p.erros, p.erros
async def t_celular(nav):
    p = await pagina(nav, FALSO, larg=375); larg = lambda: p.evaluate('document.documentElement.scrollWidth'); assert await larg() <= 375; await foto(p, 'celular0', full_page=True); await cartao(p, sd(NV)); await foto(p, 'celular1')
    for n in ('menu', 'capas', 'temas'): await aba(p, n); assert await larg() <= 375, n
    await foto(p, 'celular2'); assert not p.erros, p.erros
LER_RAIZ = LER.replace("await (await r.getDirectoryHandle('sd')).getDirectoryHandle('MEGA')", "await r.getDirectoryHandle('sd')")
async def t_meu_tema(nav):      # imagem -> previa -> TEMA.DAT valido, escolhido e mantido; cancelar nao grava; menu 1.5 nao oferece
    from PIL import Image; import struct; i = Image.new('RGB', (900, 500)); i.putdata([(x * 255 // 900, y * 255 // 500, (x * 7 + y * 3) % 256) for y in range(500) for x in range(900)]); i.save(F + '/foto.png'); fav = fav_real()
    p = await pagina(nav, FALSO); await cartao(p, sd(NV, FAVORITO_DAT=fav)); await aba(p, 'temas'); assert await p.locator('#temas button').count() == 3; await p.set_input_files('#tema-arquivo', F + '/foto.png'); await p.wait_for_selector('#ver-tema[open]'); await foto(p, 'meu-tema-previa')
    await p.click('#tema-cancelar'); assert await ler(p, 'TEMA.DAT') is None and await ler(p, 'FAVORITO.DAT') == fav; await p.set_input_files('#tema-arquivo', F + '/foto.png'); await p.wait_for_selector('#ver-tema[open]'); await p.click('#tema-usar'); await tem(p, '#feito', 'sua imagem')
    b = await ler(p, 'TEMA.DAT'); open(F + '/TEMA.DAT', 'wb').write(b); n, bar = struct.unpack('>2H', b[512:516]); w = struct.unpack('>1145H', b[512:2802]); assert b[:6] == b'MDTM\0\1' and len(b) % 512 == 0 and len(b) <= 64 * 512 and 300 < n <= 880 and len(b) >= 2802 + n * 32 and all(0x190 <= (x & 0x7FF) < 0x190 + n and x >> 13 == 2 for x in w[1:6] + w[25:]), n; assert not any(x & ~0xEEE for x in w[6:25])
    f = await ler(p, 'FAVORITO.DAT'); assert f[16:20] == b'\0\0\0\3' and f[24:4096] == fav[4096 + 24:]; await p.wait_for_selector('#temas [aria-checked=true]:has-text("Minha imagem")'); await foto(p, 'meu-tema')
    await p.reload(); await cartao(p, sd(NV, FAVORITO_DAT=f, TEMA_DAT=b)); await aba(p, 'temas'); await p.wait_for_selector('#temas [aria-checked=true]:has-text("Minha imagem")'); await p.click('#temas button:has-text("Kombat")'); await tem(p, '#feito', 'Kombat'); assert await ler(p, 'TEMA.DAT') == b and await p.locator('#temas button').count() == 4
    await p.set_input_files('#tema-arquivo', {'name': 'x.png', 'mimeType': 'image/png', 'buffer': b'nada'}); await tem(p, '#erro', 'Tente outra')
    await p.reload(); await cartao(p, sd(NV, FAVORITO_DAT=f, TEMA_DAT=b[:900])); await aba(p, 'temas'); await p.wait_for_selector('#temas [aria-checked=true]:has-text("MEGA X7")')      # estragado: o menu usa o primeiro
    await p.reload(); await cartao(p, sd(publicado('1.5'), FAVORITO_DAT=fav)); await aba(p, 'temas'); assert await p.is_hidden('#meu-tema'); assert not p.erros, p.erros
async def t_caixas(nav):      # estilo: refaz as que existem sem baixar; voltar para a frente baixa; a imagem da pessoa fica
    from PIL import Image; Image.new('RGB', (300, 420), (0, 200, 0)).save(F + '/verde.png'); p = await pagina(nav, FALSO); urls = []; vermelha = __import__('io').BytesIO(); Image.new('RGB', (300, 420), (220, 0, 0)).save(vermelha, 'PNG')
    async def rota(r): urls.append(r.request.url); await r.fulfill(body=vermelha.getvalue(), content_type='image/png', headers={'access-control-allow-origin': '*'})
    await p.context.route('https://raw.githubusercontent.com/**', rota); await cartao(p, sd(NV)); await aba(p, 'capas'); assert await p.is_hidden('#aplicar'); await p.click('#buscar'); await tem(p, '#feito', 'tudo gravado', timeout=40000); q = F + '/c.dat'
    async def le(): open(q, 'wb').write(await ler(p, 'COVERS.DAT')); return capas.unpack(q)
    a = await le(); assert len(a) == 4 and not any(c[60] or c[61] for c in a.values()); await p.select_option('#quais', 'sem'); await p.click('#grade button'); await p.set_input_files('#trocar-arquivo', F + '/verde.png'); await tem(p, '#trocar-estado', 'Nova capa'); await p.click('#trocar-ok'); await p.select_option('#quais', 'todos')
    k = len(urls); await p.select_option('#estilo', 'caixa'); await tem(p, '#aplicar', 'Passar 5 capas para caixa 3D'); await p.click('#aplicar'); await tem(p, '#feito', 'Capas gravadas'); await foto(p, 'caixas'); b = await le(); assert len(urls) == k and len(b) == 5 and all(c[60] == 1 for c in b.values()) and sum(c[61] for c in b.values()) == 1 and await p.is_hidden('#aplicar')
    await p.reload(); await cartao(p, sd(NV, COVERS_DAT=rd(q), FICHAS_DAT=await ler(p, 'FICHAS.DAT'), TRAPACAS_DAT=await ler(p, 'TRAPACAS.DAT'))); await aba(p, 'capas'); assert await p.input_value('#estilo') == 'caixa' and await p.is_hidden('#aplicar'); await p.select_option('#estilo', 'frente'); await tem(p, '#aplicar', 'Baixar 4 capas só com a frente')
    await p.click('#aplicar'); await tem(p, '#feito', 'tudo gravado', timeout=40000); c = await le(); assert {k: c[k] for k in a} == a and sum(x[60] for x in c.values()) == 1 and len(urls) == k + 4 and await p.is_hidden('#aplicar'); assert not p.erros, p.erros
async def t_suas_trapacas(nav):      # por, conferir erros, gravar, continuar depois de refazer o arquivo, tirar; o acervo fica igual
    import json, re, trapacas; d = json.load(open(R + '/docs/site/trapacas.json')); sonic = 'Sonic The Hedgehog (USA, Europe)'; it = next(i for i in d['itens'] if i[0] == sonic); cs = lambda h: [(int(h[i:i + 6], 16), int(h[i + 6:i + 10], 16)) for i in range(0, len(h), 10)]
    so = {'MEGA/MEGAOS.bin': NV, 'j/%s.bin' % sonic: b'x', 'j/Jogo Raro (Brazil).bin': b'x', 'j/Alex Kidd in Miracle World (USA, Europe).sms': b'x'}; p = await pagina(nav, FALSO); await p.context.route('https://raw.githubusercontent.com/**', lambda r: r.fulfill(status=404)); await cartao(p, so); await aba(p, 'capas')
    async def abre(n): await p.click('#grade button:has-text("%s")' % n); await p.click('#trocar-trapacas'); await p.wait_for_selector('#suas[open]')
    async def poe(n, c): await p.fill('#sua-nome', n); await p.fill('#sua-codigo', c); await p.click('#suas-por button')
    def le(b, nome):
        n, s = int.from_bytes(b[6:8], 'big'), int.from_bytes(b[10:12], 'big'); ks = [int.from_bytes(b[512 + 4 * i:516 + 4 * i], 'big') for i in range(n)]; i = ks.index(capas.fnv(nome)); t = 512 * (1 + s); o = 512 * (1 + s + -(-n * 2 // 512)) + 512 * int.from_bytes(b[t + 2 * i:t + 2 * i + 2], 'big'); m = int.from_bytes(b[o:o + 2], 'big'); r = []
        for j in range(m):
            e = o + 8 + 84 * j; c = int.from_bytes(b[e + 2:e + 4], 'big'); q = o + 8 + 84 * m + 6 * c; r.append((b[e + 1], b[e + 4:e + 84].split(b'\0')[0], [(int.from_bytes(b[q + 6 * x:q + 6 * x + 4], 'big'), int.from_bytes(b[q + 6 * x + 4:q + 6 * x + 6], 'big')) for x in range(b[e])]))
        return r
    await p.click('#grade button:has-text("Alex")'); assert await p.is_hidden('#trocar-trapacas'); await p.keyboard.press('Escape'); await abre('Raro'); await tem(p, '#suas', 'não tem trapaças')
    for n, c, erro in (('', '000300:4E71', 'nome'), ('x', '', 'Digite'), ('x', 'FF0010:0001', 'memória'), ('x', '000301:0001', 'ímpar'), ('x', 'OI!', 'Não entendi'), ('x', ' '.join('%06X:0001' % (2 * k) for k in range(17)), 'até 16')): await poe(n, c); await tem(p, '#suas-aviso', erro)
    await poe('Vidas sem fim, não acaba', '000300:4e71 + 0200FE4E75'); await tem(p, '#suas-lista', '0200FE:4E75'); await foto(p, 'suas'); await p.fill('#sua-nome', 'Outra'); await p.fill('#sua-codigo', 'SCRA-BJX0'); await p.click('#suas-gravar'); await tem(p, '#feito', 'Trapaças gravadas')      # a que ficou escrita entra tambem
    b = await ler(p, 'TRAPACAS.DAT'); from textos import cod; r = le(b, 'Jogo Raro (Brazil)'); import importlib.util; fonte = open(R + '/tools/site.py', encoding='utf-8').read(); z = {'re': re}; exec(fonte[fonte.index("GG = 'ABC"):fonte.index('def trapacas()')], z); assert r == [(1, cod('Vidas sem fim, não acaba'), [(0x300, 0x4E71), (0x200FE, 0x4E75)]), (1, cod('Outra'), [z['codigo']('SCRA-BJX0')])], r
    assert [x[2] for x in le(b, sonic)] == [cs(h) for h in it[3::2]] and not any(x[0] for x in le(b, sonic)); await abre('Sonic'); await poe('Minha', '000400:0001'); await p.click('#suas-gravar'); await p.wait_for_selector('#suas', state='hidden'); await p.wait_for_timeout(400); c = await ler(p, 'TRAPACAS.DAT'); assert le(c, sonic)[0] == (1, b'Minha', [(0x400, 1)]) and le(c, 'Jogo Raro (Brazil)') == r and len(le(c, sonic)) == len(it[2::2]) + 1
    await p.reload(); await cartao(p, {**so, 'j/Streets of Rage 2 (USA).bin': b'x', 'MEGA/TRAPACAS.DAT': c}); await aba(p, 'capas'); await p.click('#buscar'); await tem(p, '#feito', 'trapaças', timeout=40000); e = await ler(p, 'TRAPACAS.DAT'); assert le(e, sonic) == le(c, sonic) and le(e, 'Jogo Raro (Brazil)') == r and len(e) > len(c), 'buscar de novo perdeu as da pessoa'
    await p.click('#grade button:has-text("Raro")'); await tem(p, '#trocar-trapacas', '2 suas'); await p.click('#trocar-trapacas'); await p.click('#suas-lista button >> nth=0'); await p.click('#suas-cancelar'); assert await ler(p, 'TRAPACAS.DAT') == e; await abre('Raro'); await p.click('#suas-lista button >> nth=0'); await p.click('#suas-lista button >> nth=0'); await p.click('#suas-gravar'); await tem(p, '#feito', 'Trapaças gravadas'); await p.wait_for_timeout(300); g = await ler(p, 'TRAPACAS.DAT'); assert capas.fnv('Jogo Raro (Brazil)').to_bytes(4, 'big') not in g[512:1024] and le(g, sonic) == le(e, sonic); assert not p.erros, p.erros
async def t_teste_de_controle(nav):      # vai para a raiz, nao conta como jogo; sem gravacao, baixa
    p = await pagina(nav, FALSO); await cartao(p, sd(OR)); assert await p.is_hidden('#teste'); await p.reload(); await cartao(p, sd(NV)); await foto(p, 'teste-de-controle'); await p.click('#teste-por'); await tem(p, '#feito', 'Teste de controle gravado'); b = await p.evaluate(LER_RAIZ, 'Teste de controle.bin'); b = base64.b64decode(b); assert b == rd(R + '/docs/site/controle/pt.bin') and await p.inner_text('#teste-por') == 'Gravar de novo'
    import fichas; k = capas.fnv('Teste de controle'); le = lambda x, n: (open(F + '/tc.dat', 'wb').write(x), dict((int.from_bytes(x[512 + 4 * i:516 + 4 * i], 'big'), x[512 * (1 + int.from_bytes(x[10:12], 'big') + i * n):][:512 * n]) for i in range(int.from_bytes(x[6:8], 'big'))))[1]; c, f = le(await ler(p, 'COVERS.DAT'), 22), le(await ler(p, 'FICHAS.DAT'), 19); assert list(c) == list(f) == [k] and c[k][61] == 1 and f[k][58] == 1 and f[k][344:348] == b'2027' and b'ftbraian' in f[k][344:504]
    c0 = await ler(p, 'COVERS.DAT'); await p.reload(); await cartao(p, {**sd(NV, COVERS_DAT=b'estragado' * 99), 'Teste de controle.bin': b'x'}); await p.click('#teste-por'); await tem(p, '#feito', 'Teste de controle gravado'); assert await ler(p, 'COVERS.DAT') == b'estragado' * 99, 'um arquivo de capas que nao deu para ler fica como esta'
    await p.reload(); await cartao(p, {**sd(NV), 'Teste de controle.bin': b}); await tem(p, '#qual', '5 jogos'); await tem(p, '#teste-estado', 'Já está no cartão'); d = tempfile.mkdtemp() + '/sd'
    for a, c in sd(NV).items(): os.makedirs(os.path.dirname(d + '/' + a), exist_ok=True); open(d + '/' + a, 'wb').write(c)
    p = await pagina(nav, 'delete window.showDirectoryPicker'); await p.set_input_files('#pasta', d); await tem(p, '#teste-estado', 'raiz do cartão')
    async with p.expect_download() as e: await p.click('#teste-por')
    x = await e.value; assert rd(await x.path()) == b and x.suggested_filename == 'Teste de controle.bin'; assert not p.erros, p.erros
async def main():
    async with async_playwright() as pw:
        # segunda trava: o endereco do contador de verdade nem e encontrado
        nav = await pw.chromium.launch(channel='chrome', args=['--host-resolver-rules=MAP abacus.jasoncameron.dev ~NOTFOUND']); ts = [(n, f) for n, f in globals().items() if n.startswith('t_')]; vez = asyncio.Semaphore(5); so = sys.argv[2:]; ts = [t for t in ts if not so or t[0] in so]
        async def um(n, f):
            async with vez:
                try: await asyncio.wait_for(f(nav), 110); print('ok   ', n); return 0
                except BaseException as e: print('FALHA', n, repr(e)[:600], [x.lineno for x in __import__('traceback').extract_tb(e.__traceback__)]); return 1
        ruim = sum(await asyncio.gather(*[um(*t) for t in ts])); print(len(ts) - ruim, 'ok,', ruim, 'falhas', flush=True)
        try: await asyncio.wait_for(nav.close(), 10)
        except asyncio.TimeoutError: print('o navegador nao fechou', flush=True); os._exit(ruim > 0)
        return ruim
if __name__ == '__main__': sys.exit(asyncio.run(main()) > 0)
