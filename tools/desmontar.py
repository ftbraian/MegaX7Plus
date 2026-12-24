"""Mostra o codigo 68000 do sistema original. Uso: desmontar.py 32058 [bytes, padrao 128]
Ou procura quem usa um endereco: desmontar.py --quem 28146"""
import os, re, shutil, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ['PATH'] = R + '/.ferramentas/bin:' + os.environ['PATH']
O = shutil.which('m68k-elf-objdump') or shutil.which('m68k-linux-gnu-objdump') or sys.exit('falta o objdump: brew install m68k-elf-binutils')
def dis(a, b): return subprocess.run([O, '-D', '-b', 'binary', '-m', 'm68k:68000', '--start-address=%d' % a, '--stop-address=%d' % b, R + '/original/MEGAOS.bin'], capture_output=True, text=True).stdout
if len(sys.argv) < 2: sys.exit(__doc__)
if sys.argv[1] == '--quem':
    x = int(sys.argv[2], 16)
    for l in dis(0x20400, 0x33400).splitlines():
        if re.search(r'\b0x0*%x\b' % x, l) or '#%d,' % x in l: print(l)
else:
    a = int(sys.argv[1], 16); n = int(sys.argv[2], 0) if len(sys.argv) > 2 else 128
    print('\n'.join(dis(a, a + n).splitlines()[7:]))
