"""Mostra o estado de um FAVORITO.DAT, sem alterar nada. Uso: ver_favoritos.py ARQUIVO"""
import struct, sys
d = open(sys.argv[1], 'rb').read(); print(len(d), 'bytes')
for n in (0, 1):
    c = d[n * 4096:n * 4096 + 4096]; w = struct.unpack('>1024I', c); s = 0x4D37
    for i, x in enumerate(w): s = ((s << 1) + (s >> 31) + (0 if i == 3 else x)) & 0xFFFFFFFF
    seq, nf, nr = struct.unpack('>IHH', c[4:12]); tag = sum(c[i:i + 4] == b'MDFV' for i in range(0, 4096, 512))
    print('copia', n, '| marcas', tag, 'de 8 | numero', seq, '| favoritos', nf, '| recentes', nr, '| soma', 'certa' if s == w[3] else 'errada')
