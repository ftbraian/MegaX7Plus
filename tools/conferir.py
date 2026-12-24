"""Recusa codigo com o defeito do gcc 15 para 68000: o mesmo registrador avanca num lado do move e e base do outro,
como em move.w (a0)+,(a0,d1). O Makefile ja desliga a otimizacao que gera isso (-fno-auto-inc-dec)."""
import re, subprocess, sys
o = subprocess.run([sys.argv[1], '-d', '--no-show-raw-insn', sys.argv[2]], capture_output=True, text=True, check=True).stdout
ruim = [l for l in o.splitlines() if re.search(r'\tmove[bwl]? .*(%\w+)@[+],\1@|\tmove[bwl]? .*(%\w+)@-,\2@', l)]
if ruim: sys.exit('defeito do gcc no codigo gerado:\n' + '\n'.join(ruim))
