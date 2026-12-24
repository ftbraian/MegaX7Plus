"""Testes do site no Chrome, com um cartao de mentira. Uso: tests/site.py [pasta para as fotos]
Precisa de "pip install playwright" (usa o Chrome instalado), de original/MEGAOS.bin e de internet para poucas capas."""
import asyncio, functools, hashlib, http.server, os, sys, tempfile, threading
from playwright.async_api import async_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools'); import capas
F = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); rd = lambda p: open(p, 'rb').read(); sha = lambda b: hashlib.sha256(b).hexdigest()
OR, NV = rd(R + '/original/MEGAOS.bin'), rd(R + '/dist/MEGA/MEGAOS.bin')
JOGOS = ['01 USA/Columns (World).bin', '01 USA/Castle of Illusion Starring Mickey Mouse (USA, Europe).bin', '01 USA/sub/Doom (Japan, USA).32x', 'Master/Alex Kidd in Miracle World (USA, Europe).sms', '01 USA/Jogo Inexistente (Brazil).bin', '01 USA/leia.txt']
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
    if extra: await p.add_init_script(extra)
    await p.goto(U); return p
async def cartao(p, arqs, erro=False):
    await p.evaluate(POR, [[a, b64(b)] for a, b in arqs.items()]); await p.evaluate("document.getElementById('menu').inert = true; document.getElementById('aviso-cartao').hidden = true"); await p.click('#abrir')   # nao confundir com o cartao anterior
    await p.wait_for_selector('#aviso-cartao:not([hidden])' if erro else '#menu:not([inert])')
async def ler(p, n): x = await p.evaluate(LER, n); return x and base64.b64decode(x)
sd = lambda os_, **k: {'MEGA/MEGAOS.bin': os_, **{j: b'x' for j in JOGOS}, **{'MEGA/' + a.replace('_', '.'): b for a, b in k.items()}}

async def t_instala_e_volta(nav):
    p = await pagina(nav, FALSO); await cartao(p, sd(OR)); assert await p.is_disabled('#instalar'); await p.check('#copia'); await p.click('#instalar'); await p.wait_for_selector('#menu-aviso:has-text("conferido")')
    assert await ler(p, 'MEGAOS.bin') == NV and await ler(p, 'MEGAOS-original.bak') == OR and await ler(p, 'FAVORITO.DAT') == rd(R + '/dist/MEGA/FAVORITO.DAT'); await p.screenshot(path=F + '/instalado.png', full_page=True)
    await p.click('#restaurar'); await p.wait_for_selector('#menu-aviso:has-text("original voltou")'); assert await ler(p, 'MEGAOS.bin') == OR; assert not p.erros, p.erros
async def t_atualiza_sem_tocar_favoritos(nav):
    velho = bytearray(NV); velho[0x3FFF0] ^= 1; fav = b'MDFV' + b'\7' * 8188
    p = await pagina(nav, FALSO); await cartao(p, sd(bytes(velho), FAVORITO_DAT=fav)); assert await p.is_hidden('#instalar')
    await p.set_input_files('#original', {'name': 'x.bin', 'mimeType': '', 'buffer': NV}); await p.wait_for_selector('#menu-aviso.erro'); assert await p.is_hidden('#instalar')
    await p.set_input_files('#original', {'name': 'x.bin', 'mimeType': '', 'buffer': OR}); await p.click('#instalar'); await p.wait_for_selector('#menu-aviso:has-text("conferido")')
    assert await ler(p, 'MEGAOS.bin') == NV and await ler(p, 'FAVORITO.DAT') == fav and await ler(p, 'MEGAOS-original.bak') == OR; assert not p.erros, p.erros
async def t_recusa(nav):
    p = await pagina(nav, FALSO); await cartao(p, sd(b'z' * len(OR))); assert await p.is_hidden('#instalar') and await p.is_hidden('#restaurar') and sha(b'z' * len(OR)) in await p.inner_text('#menu-texto')
    outro = bytearray(NV); outro[0x100] ^= 1; await cartao(p, sd(bytes(outro))); assert await p.is_hidden('#instalar') and 'não é da versão' in await p.inner_text('#menu-texto')
    await cartao(p, {'jogos/a.bin': b'x'}, True); assert 'microSD inteiro' in await p.inner_text('#aviso-cartao'); assert not p.erros, p.erros
async def t_capas(nav):
    velha = {capas.fnv('Outro Jogo (USA)'): bytes(22 * 512)}; q = F + '/velho.dat'; capas.pack(velha, q)
    p = await pagina(nav, FALSO); await cartao(p, sd(OR, COVERS_DAT=rd(q))); await p.click('#buscar'); await p.wait_for_selector('#capas-aviso:has-text("pronta")', timeout=60000)
    # imagem propria para o jogo que nao esta no acervo
    from PIL import Image; Image.new('RGB', (300, 420), (0, 200, 0)).save(F + '/minha.png'); await p.select_option('#quais', 'sem'); assert await p.locator('#grade li').count() == 1
    await p.click('#grade button'); await p.set_input_files('#trocar-arquivo', F + '/minha.png'); await p.wait_for_selector('#trocar-aviso:has-text("trocada")'); await p.fill('#trocar-busca', 'sonic'); await p.screenshot(path=F + '/trocar.png'); await p.click('.fechar')
    await p.select_option('#quais', 'todos'); await p.screenshot(path=F + '/capas.png', full_page=True); await p.click('#gravar'); await p.wait_for_selector('#capas-aviso:has-text("conferidas")')
    open(F + '/COVERS.DAT', 'wb').write(await ler(p, 'COVERS.DAT')); it = capas.unpack(F + '/COVERS.DAT')
    quer = {capas.fnv(os.path.splitext(os.path.basename(j))[0]) ^ {'.sms': 0x534D5321, '.32x': 0x33325821}.get(j[-4:], 0) for j in JOGOS[:5]} | set(velha); assert set(it) == quer, (len(it), len(quer)); assert await ler(p, 'MEGAOS.bin') == OR; assert not p.erros, p.erros
async def t_pausa_do_acervo(nav):
    p = await pagina(nav, FALSO); n = []
    async def rota(r): n.append(1); await (r.fulfill(status=429, headers={'retry-after': '2', 'access-control-allow-origin': '*', 'access-control-expose-headers': 'retry-after'}) if len(n) <= 2 else r.continue_())
    await p.context.route('https://raw.githubusercontent.com/**', rota); await cartao(p, sd(OR)); await p.click('#buscar'); await p.wait_for_selector('#andamento-texto:has-text("pausa")'); await p.wait_for_selector('#capas-aviso:has-text("4 imagens")', timeout=90000)
async def t_sem_gravacao(nav):
    d = tempfile.mkdtemp() + '/sd'
    for a, b in sd(OR).items(): os.makedirs(os.path.dirname(d + '/' + a), exist_ok=True); open(d + '/' + a, 'wb').write(b)
    p = await pagina(nav, 'delete window.showDirectoryPicker'); await p.set_input_files('#pasta', d); await p.wait_for_selector('#menu:not([inert])'); await p.check('#copia'); await p.click('#instalar')
    async with p.expect_download() as e: await p.click('#menu-baixar a:has-text("MEGAOS")')
    assert rd(await (await e.value).path()) == NV and await p.locator('#menu-baixar a').count() == 2; assert not p.erros, p.erros
async def t_celular(nav):
    p = await pagina(nav, FALSO, larg=375); await cartao(p, sd(OR)); assert await p.evaluate('document.documentElement.scrollWidth') <= 375; await p.screenshot(path=F + '/celular.png', full_page=True); assert not p.erros, p.erros
async def main():
    async with async_playwright() as pw:
        nav = await pw.chromium.launch(channel='chrome'); ts = [(n, f) for n, f in globals().items() if n.startswith('t_')]; vez = asyncio.Semaphore(3)
        async def um(n, f):
            async with vez:
                try: await asyncio.wait_for(f(nav), 110); print('ok   ', n); return 0
                except BaseException as e: print('FALHA', n, repr(e)[:600]); return 1
        ruim = sum(await asyncio.gather(*[um(*t) for t in ts])); await nav.close(); print(len(ts) - ruim, 'ok,', ruim, 'falhas'); return ruim
sys.exit(asyncio.run(main()) > 0)
