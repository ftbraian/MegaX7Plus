#!/usr/bin/env python3
"""Monta o menu a partir do MEGAOS.bin do SEU cartucho. So precisa do Python 3.9 ou mais novo.

  python3 montar.py CAMINHO/DO/SEU/MEGAOS.bin

O arquivo original nao e alterado. O resultado fica em dist/MEGA/."""
import os, subprocess, sys
R = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) != 2: sys.exit(__doc__)
if not os.path.isfile(sys.argv[1]): sys.exit('Nao achei o arquivo ' + sys.argv[1])
if subprocess.run([sys.executable, R + '/tools/patch.py', R + '/src/hook.prebuilt.bin', os.path.abspath(sys.argv[1])]).returncode: sys.exit(1)
print("""
Pronto. Faca antes uma copia do microSD inteiro. Depois copie para a pasta MEGA do cartao:
  dist/MEGA/MEGAOS.bin     sempre
  dist/MEGA/FAVORITO.DAT   so na primeira vez (de novo, apagaria seus favoritos)""")
if os.path.exists(R + '/dist/MEGA/COVERS.DAT'): print('  dist/MEGA/COVERS.DAT     as capas')
else: print('Sem capas por enquanto: veja "Capas" no README.')
