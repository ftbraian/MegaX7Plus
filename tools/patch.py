"""Aplica o hook no MEGAOS.bin original e monta dist/MEGA. Uso: patch.py HOOK.bin [MEGAOS.bin original]

Cada mudanca confere os bytes antigos antes de trocar. Outra versao do sistema e recusada."""
import hashlib, os, shutil, sys
from textos import ACENTOS, INGLES, TEXTOS, cod, letra
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHA = '1d95d26eab1176f83a0591405157ab939a587cf3dcbb59aa5c416b9396552a51'
ORIG = sys.argv[2] if len(sys.argv) > 2 else R + '/original/MEGAOS.bin'
d = bytearray(open(ORIG, 'rb').read())
if hashlib.sha256(d).hexdigest() != SHA: sys.exit('Este MEGAOS.bin nao e da versao suportada. Nada foi criado.\nEsperado (SHA-256): ' + SHA)

def P(a, old, new):
    old, new = bytes.fromhex(old), bytes.fromhex(new)
    assert len(old) == len(new) and d[a:a + len(old)] == old, hex(a)
    d[a:a + len(old)] = new

NOP = '4e71'
for a in (0x31cc8, 0x31e3c): P(a, '48780022', '48780014')      # nome na lista: 34 -> 20 letras
P(0x31fec, '48780001', '48780002')                             # nome na coluna 2; o icone fica na 1
P(0x31d58, '48780019', '48780018')                             # nome completo nas linhas 24 e 25; legenda na 26
P(0x31db6, '4878001a', '48780019')
# janelas: cores do tema MEGA X7 PLUS (as do tema em uso sao trocadas na partida), titulo branco, cantos retos sem sobra preta
P(0x33ada, '0222', '0222'); P(0x33ade, '0c880fff', '00080aaa')
for a in (0x2ad86, 0x2ab7e, 0x2952a): P(a, '48780003', '48780002')
P(0x216b0, '0000000000000000444444444444444433333333333333333333333333333333', '44444444' * 2 + '33333333' * 6)
P(0x21710, '0000000000000000000000440000444400044433004433330443333304433333', '44444444' * 2 + '44333333' * 6)
P(0x21730, '0000000000000000440000004444000033444000333344003333344033333440', '44444444' * 2 + '33333344' * 6)
P(0x21650, '4411111144111111044111110441111100441111000444110000444400000044', '44111111' * 6 + '44444444' * 2)
P(0x21670, '1111114411111144111114401111144011114400114440004444000044000000', '11111144' * 6 + '44444444' * 2)
# traducao; en = [(endereco, bytes em ingles, espaco)] para a troca de idioma
en = []
livre = 0x3FC00; assert not any(d[livre:0x40000])
for a, (velho, novo) in TEXTOS.items():
    v, n = velho.encode() + b'\0', cod(novo) + b'\0'; assert d[a:a + len(v)] == v, (hex(a), velho)
    for i in range(0x20400, 0x34000, 2):                       # o menu usa o fim de alguns textos em outro lugar ('.', 'CD', 'error')
        x = int.from_bytes(d[i:i + 4], 'big')
        if a < x < a + len(velho):
            f = {'error': 'erro', 'error: ': 'erro: '}.get(velho[x - a:], velho[x - a:]).encode() + b'\0'
            d[i:i + 4] = livre.to_bytes(4, 'big'); g = velho[x - a:].encode() + b'\0'; k = max(len(f), len(g)); d[livre:livre + len(f)] = f; en.append((livre, g, k)); livre += k
    g = (INGLES.get(a, velho) if novo else '').encode() + b'\0'; assert len(g) <= max(len(v), len(n))
    if len(n) <= len(v): d[a:a + len(v)] = n.ljust(len(v), b'\0'); en.append((a, g, max(len(n), len(g)))); continue
    p = a.to_bytes(4, 'big'); q = [i for i in range(0x20400, 0x34000, 2) if d[i:i + 4] == p]; assert q, 'ninguem usa ' + velho
    for i in q: d[i:i + 4] = livre.to_bytes(4, 'big')
    d[livre:livre + len(n)] = n; en.append((livre, g, len(n))); livre += len(n)
# menu principal com "Jogos recentes" e "Tema e som" entre "Sistema" e "Sobre"
livre += livre % 2; d[livre:livre + 32] = b'Jogos recentes\0\0Tema e som\0\0\0\0\0\0'; en += [(livre, b'Recent games\0', 15), (livre + 16, b'Theme and sound\0', 16)]
m = [d[0x339fc + i * 4:0x33a00 + i * 4] for i in range(5)]; m[4:4] = [livre.to_bytes(4, 'big'), (livre + 16).to_bytes(4, 'big')]; livre += 32
P(0x2bc26, '000339fc', '%08x' % livre); P(0x2bc2e, '0005', '0007'); d[livre:livre + 28] = b''.join(m); livre += 28
P(0x2bc80, '7004', '7006'); P(0x2bcba, '4eb90002b07e', '4eb900034060')      # item 6 = sobre; 3 a 5 -> theme_stub
# textos em ingles, que src/idioma.h troca com os de cima: comeca em 0x33C00 e continua depois dos textos traduzidos
assert not any(d[0x33B80:0x34000]); partes = [bytearray(4), bytearray()]
for a, g, k in en:
    if d[a:a + k] == g.ljust(k, b'\0'): continue
    x = bytes([k]) + (a - 0x30000).to_bytes(2, 'big') + g.ljust(k, b'\0'); partes[len(partes[0]) + len(x) >= 0x400] += x
partes[0][:4] = livre.to_bytes(4, 'big'); d[0x33C00:0x33C00 + len(partes[0])] = partes[0]; d[livre:livre + len(partes[1])] = partes[1]; livre += len(partes[1]) + 1
assert livre <= 0x40000, 'textos demais'
for a in (0x31cc2, 0x31f12): P(a, '4e91', NOP)                 # nao escreve "DIR"
for a in (0x31e2a, 0x31eba): P(a, '4eb9000299d4', NOP * 3)     # nao escreve o tamanho
for a in (0x31e36, 0x31ec6): P(a, '4e96', NOP)                 # nem a letra K/M
P(0x31d20, '4eb90002a5d6', '4eb900034000')                     # fim do desenho da lista -> draw_stub
P(0x32058, '42433039000f3e2267f8', '4eb900034010' + NOP * 2)   # espera por botao -> idle_stub
P(0x32050, '3839000f3e22660a', '4eb900034030' + NOP)            # lista desenhada com botao apertado -> held_stub
P(0x2d84c, '4eb90002a5d6', '4eb900034040')                     # abrindo um jogo -> launch_stub
P(0x2bcf4, '4eb90002b5be', '4eb900034050')                     # menu principal > Sobre -> about_stub
P(0x31f90, '4eb9000255a0', '4eb900034080')                     # abrir a pasta inicial -> root_stub
P(0x3219e, '4eb9000255a0', '4eb900034088')                     # voltar para a pasta de cima -> back_stub
P(0x2c4c2, '4eb90002dd10', '4eb900034090')                     # fim da rotina de video -> vint_stub
P(0x2cd2a, '3439000f3e22', '4eb9000340a0')                     # opcoes desenhadas, antes de esperar o botao -> opt_stub
P(0x2bab4, '42032d7c000339e4fff6', '4eb9000340b0' + NOP * 2)     # janela do arquivo, textos das opcoes -> opcoes_stub
P(0x2babe, '1d7c0003fffe', NOP * 3)                            # quantas opcoes: opcoes_stub decide
P(0x2bb0c, '0044', '0092')                                     # quarta opcao: mesmo caminho da terceira, separadas em ficha_stub
P(0x2bb9a, '4eb90002b824', '4eb9000340d0')                     # terceira opcao -> ficha_stub
h = open(sys.argv[1], 'rb').read()
TEMAS = 0x39800; assert len(h) <= TEMAS - 0x34000 and not any(d[0x34000:0x3FC00]), 'hook maior que 22 KB invade os temas'
d[0x34000:0x34000 + len(h)] = h
t = bytearray(open(R + '/src/temas.bin', 'rb').read()); i = 4 + 4 * int.from_bytes(t[:2], 'big')
t[i:i + 32 * len(ACENTOS)] = b''.join(letra(c, bytes(d)) for c in ACENTOS)
assert len(t) <= 0x3FC00 - TEMAS and not any(d[TEMAS:0x3FC00]), 'temas grandes demais (26 KB) ou area ocupada'
d[TEMAS:TEMAS + len(t)] = t
os.makedirs(R + '/dist/MEGA', exist_ok=True)
open(R + '/dist/MEGA/MEGAOS.bin', 'wb').write(d)
if os.path.exists(R + '/data/COVERS.DAT'): shutil.copy(R + '/data/COVERS.DAT', R + '/dist/MEGA/COVERS.DAT')
# favoritos vazios: 16 setores marcados. No cartao, NAO copie por cima do arquivo do usuario
open(R + '/dist/MEGA/FAVORITO.DAT', 'wb').write((b'MDFV' + bytes(508)) * 16)
n = int.from_bytes(open(R + '/data/COVERS.DAT', 'rb').read(8)[6:], 'big') if os.path.exists(R + '/data/COVERS.DAT') else 0
assert n <= 16384, 'o indice das capas so comporta 16384'
print('dist/MEGA pronto; hook com', len(h), 'bytes de', TEMAS - 0x34000, '; textos com', livre - 0x3FC00, 'de 1024')
