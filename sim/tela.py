"""Aperta botoes e junta as telas em build/tela.png. Uso: tela.py _,A,D,D [--original]
U D L R B C A S sao os botoes; _ so espera."""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/sim')
from PIL import Image
import cartao
from emu import Emu
orig = '--original' in sys.argv; modo = 'original' if orig else 'completo'
os.makedirs(R + '/build', exist_ok=True); sd = R + '/build/%s.img' % modo; so = R + ('/original' if orig else '/dist/MEGA') + '/MEGAOS.bin'
if not os.path.exists(sd) or os.path.getmtime(sd) < os.path.getmtime(so): cartao.criar(sd, modo)
e = Emu(so, sd); e.frame(150); fs = []
for i, k in enumerate(sys.argv[1].split(',')):
    e.press(k.replace('_', ''), 4, 30); p = R + '/build/k%02d.png' % i; e.shot(p, 1); fs.append(Image.open(p).convert('RGB'))
n = min(4, len(fs)); o = Image.new('RGB', (n * 328, -(-len(fs) // n) * 232), '#444')
for i, f in enumerate(fs): o.paste(f, (i % n * 328 + 4, i // n * 232 + 4))
o.save(R + '/build/tela.png'); print('build/tela.png')
