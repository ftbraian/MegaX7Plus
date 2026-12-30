"""Traducao do menu. Cada texto: endereco -> (original, novo). Se o novo nao cabe no lugar do antigo, patch.py
o guarda em 0x3FC00 e troca todos os ponteiros. Acentos (ACENTOS, em ordem, viram 0xA0, 0xA1...) so existem depois
que a lista aparece: mensagens de partida, erros do sistema e o menu dentro do jogo ficam sem acento.
O menu em ingles usa o texto original, menos os de INGLES e os que a traducao apagou."""
ACENTOS = 'áàâãéêíóôõúçÁÂÃÉÊÍÓÔÕÚÇ'
def cod(s): return bytes(0xA0 + ACENTOS.index(c) if c in ACENTOS else ord(c) for c in s)
def letra(c, o):    # a fonte do menu (original, a partir do espaco) com o acento desenhado por cima
    b, m = {**{x: ('a', y) for x, y in zip('áàâã', '/\\^~')}, 'é': ('e', '/'), 'ê': ('e', '^'), 'í': ('i', '/'), 'ó': ('o', '/'), 'ô': ('o', '^'), 'õ': ('o', '~'), 'ú': ('u', '/'), 'ç': ('c', ',')}[c.lower()]
    G = lambda ch: [list(o[(a := 0x20690 + (ord(ch) - 32) * 32) + y * 4:a + y * 4 + 4].hex()) for y in range(8)]
    g = G(b.upper() if c.isupper() else b); L = lambda s: ['f' if k == '#' else '0' for k in s]
    if m == ',': g[7] = L('...##...'); return bytes.fromhex(''.join(map(''.join, g)))
    A = {'/': ('....##..', '...##...'), '\\': ('..##....', '...##...'), '^': ('...##...', '..#..#..'), '~': ('..##..#.', '.#..##..')}[m]
    if c.isupper(): g = [L(A[0]), L(A[1])] + g[1:3] + g[4:]          # a maiuscula perde uma linha para caber o acento
    else: g[0], g[1] = L(A[0]), L(A[1])
    return bytes.fromhex(''.join(map(''.join, g)))
TEXTOS = {
 0x33677: ('Main Menu', 'Menu principal'), 0x3364f: ('Options', 'Opções'), 0x33657: ('Cheats', 'Trapaças'), 0x3365e: ('Run CD', 'Rodar CD'),
 0x33665: ('System Info', 'Sistema'), 0x33671: ('About', 'Sobre'),
 0x33787: ('Game Region:', 'Região:'), 0x33794: ('Megakey State:', 'Megakey:'), 0x337a3: ('In-game Menu:', 'Menu no jogo:'), 0x337b9: ('Reset To Game:', 'Reset p/ jogo:'),
 0x337c8: ('MULTI', 'TODAS'), 0x337ce: ('OFF', 'NÃO'), 0x337d2: ('ON', 'SIM'),
 0x33452: ('Par code', 'Código PAR'), 0x3345b: ('GG code', 'Código GG'), 0x33463: ('Cheats Menu', 'Trapaças'),
 0x33476: ('System Information', 'Informações do sistema'), 0x33489: ('Firm. Version: ', 'Versão firm.:'), 0x33499: ('OS Version: ', 'Versão do OS:'),
 0x334a6: ('MegaKey Mode: ', 'Modo MegaKey:'), 0x334be: ('System Type: ', 'Console:'), 0x334d5: ('Build Marker : ', 'Montagem:'), 0x334e5: ('KY Identifer : ', 'Código KY:'),
 # as instrucoes de uso da tela Sobre agora estao em src/sobre.h
 0x3353a: ('Support:', 'Suporte:'), 0x33555: ('Desgin by KY cart', 'Projeto: KY cart'), 0x33567: ('Control:', 'MEGA X7 Plus:'),
 0x33570: ('LEFT/RIGHT - switch page', 'ftbraian'), 0x33589: ('START - reload last game', ''),
 0x335a2: ('A - file menu or start game', ''), 0x335be: ('B - back', ''), 0x335c7: ('C - main menu', ''),
 0x335fb: ('Select and start', 'Abrir o jogo'), 0x3360c: ('Select only', 'Só carregar'), 0x33618: ('Hex view', 'Ver em hexa'), 0x33621: ('Preview', 'Prévia'),
 0x33629: ('Load game', 'Abrir o jogo'), 0x33633: ('File menu', 'Arquivo'), 0x33645: ('file menu', 'Arquivo'), 0x33771: ('File Menu', 'Arquivo'), 0x3363d: ('wait...', 'aguarde...'),
 0x33681: ('CD add-on is not detected', 'Sega CD não encontrado'), 0x3369b: ('Warning', 'Aviso'), 0x33757: ('ROM file must be unzipped', 'Descompacte o arquivo ZIP'),
 0x336a3: ('fat error: ', 'erro na FAT: '), 0x336af: ('disk init error: ', 'erro no cartao: '), 0x336c1: ('warning: vint is off', 'aviso: vint parado'),
 0x336d6: ('disk write error: ', 'erro ao gravar: '), 0x336e9: ('disk read error: ', 'erro ao ler: '), 0x336fb: ('file not exist: ', 'nao existe: '),
 0x3370c: ('spi timeout: ', 'sem resposta: '), 0x3371a: ('bad dma ddress: ', 'dma invalido: '), 0x3372b: ('file too big: ', 'muito grande: '),
 0x3373a: ('OS init error', 'Erro ao ligar'), 0x33748: ('init done!', 'pronto!'),
 0x33817: ('system init...', 'iniciando...'), 0x33826: ('init SD...', 'cartao...'), 0x33835: ('init root...', 'pastas...'), 0x33842: ('failed: ', 'falhou: '),
 0x3384b: ('init MSD...', 'microSD...'), 0x3385c: ('load config...', 'opcoes...'), 0x3386b: ('save backup...', 'salvando...'), 0x3387a: ('Loading...', 'Abrindo...'), 0x339d3: ('loading...', 'abrindo...'),
 0x338a5: ('save state', 'salvar'), 0x338b0: ('load state', 'carregar'), 0x338bb: ('back to menu', 'sair ao menu'), 0x338c8: ('ingame menu', 'menu jogo'),
 0x338df: ('Burning...', 'Gravando..'), 0x338ea: ('Customization', 'Personalizar'), 0x338f8: ('Done!!', 'Pronto'), 0x338ff: ('Already customized!', 'Ja personalizado!'),
 0x33919: ('Playback...', 'Tocando...'), 0x33925: ('Audio player', 'Tocar musica'), 0x33932: ('save data: ', 'gravando: '),
 0x339c3: ('Page: ', 'Pág. '), 0x339ca: (' of ', '/'),
}
INGLES = {0x339c3: 'Pg. ', 0x339ca: '/', 0x33555: 'Design by KY cart', 0x33567: 'MEGA X7 Plus:', 0x33570: 'ftbraian', 0x334e5: 'KY Identifier: ', 0x3371a: 'bad dma address:'}
