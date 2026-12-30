"""Fotos da secao "Como instalar" do site: docs/img/instalar/*.webp, e docs/img/en/instalar/*.webp em ingles. Uso: fotos_site.py   (precisa de playwright e do Chrome, como tests/site.py)
Usa o proprio site com um cartao de mentira; o botao a clicar ganha um contorno. Refaca quando mudar uma tela do instalador."""
import asyncio, importlib.util, io, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = importlib.util.spec_from_file_location('teste_site', R + '/tests/site.py'); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
from PIL import Image
NOME = 'MEGA X7'; FALSO = T.FALSO.replace("'sd'", "'%s'" % NOME); POR = T.POR.replace("'sd'", "'%s'" % NOME)
JOGOS = ['Castle of Illusion Starring Mickey Mouse (USA, Europe)', 'Columns (World)', 'Sonic The Hedgehog (USA, Europe)', 'Streets of Rage 2 (USA)', 'Golden Axe (World)', 'Altered Beast (USA, Europe)', 'Comix Zone (USA)', 'Gunstar Heroes (USA)', 'Ristar (USA, Europe)', 'Vectorman (USA, Europe)']
async def main(en):
    D = R + ('/docs/img/en/instalar/' if en else '/docs/img/instalar/'); W = (lambda a, b: b) if en else lambda a, b: a; os.makedirs(D, exist_ok=True)
    async with T.async_playwright() as pw:
        nav = await pw.chromium.launch(channel='chrome', args=['--host-resolver-rules=MAP abacus.jasoncameron.dev ~NOTFOUND']); c = await nav.new_context(viewport={'width': 760, 'height': 620}, device_scale_factor=1.4, reduced_motion='reduce'); p = await c.new_page()
        p.on('dialog', lambda d: asyncio.ensure_future(d.accept())); await p.add_init_script("window.contaTeste = ''"); await p.add_init_script(FALSO); await p.goto(T.U + W('', 'en/')); await p.wait_for_selector('#versoes-lista li')
        async def foto(nome, *alvos):
            for a in alvos: await p.eval_on_selector(a, "e => { e.style.outline = '4px solid #ffd23e'; e.style.outlineOffset = '5px'; }")
            for a in alvos[:1]:      # rola ate o botao aparecer inteiro, sem ficar por baixo da barra de Avancar
                await p.evaluate("""a => { const e = document.querySelector(a), b = document.getElementById('passo'), h = b.hidden || b.contains(e) ? innerHeight : b.getBoundingClientRect().top, r = e.getBoundingClientRect(); if (r.bottom + 24 > h) scrollBy({ top: r.bottom + 24 - h, behavior: 'instant' }); }""", a)
            await p.mouse.move(0, 0); await p.wait_for_timeout(350)
            for a in alvos: r = await p.locator(a).bounding_box(); assert r['y'] >= 0 and r['y'] + r['height'] <= 620, (nome, a, r)
            im = Image.open(io.BytesIO(await p.screenshot())).convert('RGB'); assert im.size == (1064, 868), im.size; im.save(D + nome + '.webp', quality=86, method=6)
            for a in alvos: await p.eval_on_selector(a, "e => { e.style.outline = ''; }")
        await foto('abrir', '#abrir')
        await p.evaluate(POR, [[a, T.b64(b)] for a, b in {'MEGA/MEGAOS.bin': T.OR, **{'Jogos/%s.bin' % j: b'x' for j in JOGOS}}.items()]); await p.click('#abrir'); await T.tem(p, '#menu-titulo', W('Instalar o menu', 'Install menu'))
        await p.check('#copia'); await foto('menu', '#instalar'); await p.click('#instalar'); await T.tem(p, '#feito', W('instalado', 'installed')); await p.click('#avancar'); await T.tem(p, '#buscar', W('Buscar', 'Get')); await foto('capas', '#buscar')
        await p.click('#avancar'); await T.tem(p, '#avancar', W('Terminei', 'Finish')); await p.wait_for_timeout(300); await foto('tema', '#temas button:nth-child(2)'); await p.click('#avancar'); await T.tem(p, '#pronto-titulo', W('Pronto', 'Ready')); await foto('pronto', '#concluir'); await nav.close(); print({x: os.path.getsize(D + x) >> 10 for x in sorted(os.listdir(D))}, 'KB')
async def tudo(): await asyncio.gather(main(False), main(True))
asyncio.run(tudo())
