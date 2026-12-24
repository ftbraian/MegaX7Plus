"""Monta o FICHAS.DAT (foto e dados do jogo). Usado pelos testes; quem usa o site recebe o arquivo feito por docs/site/nucleo.js,
que espelha este formato. Ficha: 29 cores; no byte 58, 1 se ha foto; no 64, a paleta de cada um dos 280 blocos; no 344, cinco textos
de 32 bytes (ano, genero, jogadores, produtora, editora) nos codigos de letra do menu; no 512, os blocos (20 x 14)."""
import struct
from PIL import Image
import capas
from textos import cod
SECT = 19
def ficha(im, dados):       # im = imagem ou None
    b = bytearray(capas.encode(im, 20, 14, lambda x: x.convert('RGB').resize((160, 112), Image.LANCZOS)) if im else bytes(512)).ljust(SECT * 512, b'\0'); b[58] = im is not None
    b[344:504] = b''.join(cod(t)[:28].ljust(32, b'\0') for t in dados); return bytes(b)
def pack(itens, out):       # {chave: ficha}
    v = sorted(itens.items()); n = len(v); s = (4 * n + 511) // 512
    with open(out, 'wb') as f:
        f.write((b'MDFI' + struct.pack('>HHHH', 1, n, SECT, s)).ljust(512, b'\0') + b''.join(struct.pack('>I', h) for h, _ in v).ljust(s * 512, b'\xff'))
        for _, c in v: f.write(c)
