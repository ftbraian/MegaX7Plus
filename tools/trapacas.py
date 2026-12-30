"""Monta o TRAPACAS.DAT. Usado pelos testes; quem usa o site recebe o arquivo feito por docs/site/nucleo.js, que espelha este formato.
Setor 0: "MDTR", versao 1, quantidade, 1, setores do indice, 1 (tem ingles; 0 nos arquivos de antes da 1.5). Indice: chaves u32 em ordem, como nas capas. Depois, um u16 por jogo: setor
onde comeca, contado do primeiro jogo. Jogo: u16 trapacas, setores, codigos mestres e 0; por trapaca, 84 bytes (u8 codigos, 0, u16
primeiro codigo, texto de ate 77 letras com zero no fim e, se couber nos 80 bytes, o mesmo em ingles, tambem com zero no fim); por codigo, u32 endereco e u16 valor, com os mestres primeiro."""
import struct
from textos import cod
def dois(t, e): return t + '\0' + e if e else t        # portugues e ingles
def jogo(mestre, itens):        # mestre = [(endereco, valor)]; itens = [(texto, [(endereco, valor), ...])]
    cs = list(mestre); e = b''
    for t, c in itens: e += struct.pack('>BBH', len(c), 0, len(cs)) + cod(t)[:79].ljust(80, b'\0'); cs += c
    b = e + b''.join(struct.pack('>IH', *c) for c in cs); s = (len(b) + 8 + 511) // 512; assert len(itens) <= 128 and s <= 32
    return (struct.pack('>HHHH', len(itens), s, len(mestre), 0) + b).ljust(s * 512, b'\0')
def pack(jogos, out):           # {chave: jogo()}
    v = sorted(jogos.items()); n = len(v); s = (4 * n + 511) // 512; o = []; p = 0
    for _, b in v: o.append(p); p += len(b) // 512
    with open(out, 'wb') as f:
        f.write((b'MDTR' + struct.pack('>HHHHH', 1, n, 1, s, 1)).ljust(512, b'\0') + b''.join(struct.pack('>I', h) for h, _ in v).ljust(s * 512, b'\xff'))
        f.write(b''.join(struct.pack('>H', x) for x in o).ljust((n + 255) // 256 * 512, b'\0') + b''.join(b for _, b in v))
