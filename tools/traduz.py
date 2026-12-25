"""Traduz as descricoes mais comuns das trapacas. O que nao segue um destes modelos fica em ingles, como na fonte."""
import re
# ingles: (portugues no plural ou incontavel, singular, infinito/infinita/infinitos/infinitas)
N = {'lives': ('vidas', 'vida', 'infinitas'), 'energy': ('energia', 'energia', 'infinita'), 'health': ('energia', 'energia', 'infinita'), 'time': ('tempo', 'tempo', 'infinito'), 'continues': ('continues', 'continue', 'infinitos'),
 'credits': ('créditos', 'crédito', 'infinitos'), 'bombs': ('bombas', 'bomba', 'infinitas'), 'ammo': ('munição', 'munição', 'infinita'), 'hp': ('HP', 'HP', 'infinito'), 'mp': ('MP', 'MP', 'infinito'), 'magic': ('magia', 'magia', 'infinita'),
 'gold': ('ouro', 'ouro', 'infinito'), 'money': ('dinheiro', 'dinheiro', 'infinito'), 'fuel': ('combustível', 'combustível', 'infinito'), 'jump': ('pulo', 'pulo', 'infinito'), 'weapons': ('armas', 'arma', 'infinitas'), 'keys': ('chaves', 'chave', 'infinitas'),
 'balls': ('bolas', 'bola', 'infinitas'), 'special': ('especial', 'especial', 'infinito'), 'specials': ('especiais', 'especial', 'infinitos'), 'power': ('força', 'força', 'infinita'), 'missiles': ('mísseis', 'míssil', 'infinitos'), 'grenades': ('granadas', 'granada', 'infinitas'),
 'items': ('itens', 'item', 'infinitos'), 'coins': ('moedas', 'moeda', 'infinitas'), 'armor': ('armadura', 'armadura', 'infinita'), 'rings': ('anéis', 'anel', 'infinitos'), 'shields': ('escudos', 'escudo', 'infinitos'), 'shield': ('escudo', 'escudo', 'infinito'),
 'air': ('ar', 'ar', 'infinito'), 'oxygen': ('oxigênio', 'oxigênio', 'infinito'), 'arrows': ('flechas', 'flecha', 'infinitas'), 'knives': ('facas', 'faca', 'infinitas'), 'potions': ('poções', 'poção', 'infinitas'), 'rockets': ('foguetes', 'foguete', 'infinitos'),
 'timeouts': ('pedidos de tempo', 'pedido de tempo', 'infinitos'), 'points': ('pontos', 'ponto', 'infinitos'), 'hit points': ('pontos de energia', 'ponto de energia', 'infinitos'), 'bullets': ('balas', 'bala', 'infinitas'), 'magic points': ('pontos de magia', 'ponto de magia', 'infinitos'),
 'turbo': ('turbo', 'turbo', 'infinito'), 'nitro': ('nitro', 'nitro', 'infinito'), 'nitros': ('nitros', 'nitro', 'infinitos'), 'runs': ('corridas', 'corrida', 'infinitas'), 'smart bombs': ('bombas especiais', 'bomba especial', 'infinitas'), 'ships': ('naves', 'nave', 'infinitas'),
 'invincibility': ('invencibilidade', 'invencibilidade', 'infinita'), 'shots': ('tiros', 'tiro', 'infinitos'), 'jumps': ('pulos', 'pulo', 'infinitos'), 'stars': ('estrelas', 'estrela', 'infinitas'), 'smoke bombs': ('bombas de fumaça', 'bomba de fumaça', 'infinitas'), 'cash': ('dinheiro', 'dinheiro', 'infinito')}
N.update({a: N[b] for a, b in {'life': 'lives', 'continue': 'continues', 'credit': 'credits', 'weapon': 'weapons', 'item': 'items', 'granades': 'grenades', 'bomb': 'bombs', 'ammunition': 'ammo', 'vitality': 'energy', 'ball': 'balls', 'point': 'points', 'missile': 'missiles', 'grenade': 'grenades', 'key': 'keys', 'coin': 'coins', 'ring': 'rings', 'run': 'runs',
 'health points': 'hit points', 'arrow': 'arrows', 'rocket': 'rockets', 'timeout': 'timeouts', 'hit point': 'hit points', 'jumping': 'jump', 'ship': 'ships', 'magics': 'magic', 'armour': 'armor', 'special weapons': 'weapons', 'special attack': 'special', 'shot': 'shots', 'potion': 'potions'}.items()})
L = {'level': 'na fase', 'stage': 'na fase', 'round': 'no round', 'world': 'no mundo', 'mission': 'na missão', 'chapter': 'no capítulo', 'area': 'na área', 'episode': 'no episódio', 'match': 'na luta', 'act': 'no ato', 'zone': 'na zona', 'district': 'no distrito', 'scene': 'na cena', 'scenario': 'no cenário', 'phase': 'na fase', 'race': 'na corrida', 'field': 'no campo', 'section': 'na seção', 'floor': 'no andar', 'part': 'na parte', 'game': 'no jogo'}
FIXO = {'invincibility': 'Invencível', 'invincible': 'Invencível', 'invulnerability': 'Invencível', 'almost invincible': 'Quase invencível', 'untouchable': 'Intocável', 'freeze time': 'Tempo parado', 'freeze time continue': 'Tempo do continue parado', 'freeze timer': 'Tempo parado', 'invincibility (disable hit detection)': 'Invencível (nada acerta você)',
 'stop time': 'Tempo parado', 'stop timer': 'Tempo parado', 'jump higher': 'Pula mais alto', 'high jump': 'Pula mais alto', 'jump much higher': 'Pula muito mais alto', 'super jump': 'Superpulo', 'super high jump': 'Superpulo', 'mega-jump': 'Megapulo', 'mega jump': 'Megapulo', 'hit anywhere': 'Acerta de qualquer lugar', 'hit anywhere both players': 'Acerta de qualquer lugar, os dois jogadores',
 'regional lockout bypass': 'Tira a trava de região', 'regional lockout bypass code': 'Tira a trava de região', 'regional lockout bypass (european and japanese systems)': 'Tira a trava de região (consoles da Europa e do Japão)', "regional lockout bypass code. it doesn't require a master code": 'Tira a trava de região', 'regional lockout bypass code. master code is necessary': 'Tira a trava de região',
 'walk thru walls': 'Atravessa paredes', 'walk through walls': 'Atravessa paredes', 'no enemies': 'Sem inimigos', 'no music': 'Sem música', 'fast music': 'Música rápida', 'level select': 'Escolha de fase', 'stage select': 'Escolha de fase', 'enable level select': 'Escolha de fase', 'enabled cheat code level select': 'Escolha de fase', 'skip intro screens': 'Pula as telas de abertura', 'skip intro': 'Pula a abertura',
 'invulnerability (walk thru enemies)': 'Invencível (atravessa os inimigos)', 'jump in midair': 'Pula no ar', 'jump in mid-air': 'Pula no ar', "don't fall when you walk off ledges (walk on air)": 'Não cai das beiradas (anda no ar)', 'walk on air': 'Anda no ar', 'controllable jump': 'Pulo controlável no ar', 'infinite controllable jump': 'Pulo infinito e controlável', 'jump on any height': 'Pula até qualquer altura',
 'walk faster': 'Anda mais rápido', 'run faster': 'Corre mais rápido', 'move faster': 'Anda mais rápido', 'super speed': 'Supervelocidade', 'clock runs slower': 'O relógio anda mais devagar', 'clock runs faster': 'O relógio anda mais rápido', 'timer runs slower': 'O relógio anda mais devagar', 'timer runs faster': 'O relógio anda mais rápido', 'cpu never scores': 'O computador nunca marca', 'autofire': 'Tiro automático', 'auto-fire': 'Tiro automático', 'auto fire': 'Tiro automático', 'rapid fire': 'Tiro rápido',
 'one hit kills': 'Mata com 1 golpe', 'one hit kill': 'Mata com 1 golpe', 'one hit kills enemies': 'Mata inimigos com 1 golpe', 'one hit kills bosses': 'Mata chefes com 1 golpe', 'extra life': 'Vida extra', 'moon jump': 'Pulo lunar', 'boot into region info screen': 'Abre na tela de informação da região', 'both players invincible': 'Os dois jogadores invencíveis', "don't lose lives": 'Não perde vidas', 'never lose lives': 'Não perde vidas'}
num = r"\$?\d[\d,.]*%?(?:-\d+)?"
um = lambda n: re.sub(r'\D', '', n) == '1'
def qtd(n, w):
    if w not in N: return None
    if w == 'energy' and not n.endswith('%'): return None
    return '%s de %s' % (n, N[w][0]) if n.endswith('%') or N[w][0] == N[w][1] and w not in ('hp', 'mp') else '%s %s' % (n, N[w][1 if um(n) else 0])
def onde(s):       # "level 3, area 2" -> "na fase 3, área 2"
    p = []
    for x in re.split(r',\s*', s):
        m = re.fullmatch(r'([a-z]+) (%s)' % num, x)
        if not m or m[1] not in L: return None
        p.append((L[m[1]] if not p else L[m[1]].split(' ')[1]) + ' ' + m[2])
    return ', '.join(p)
def base(s):
    if s in FIXO: return FIXO[s]
    m = re.fullmatch(r'(infinite|unlimited) (.+)', s)
    if m and m[2] in N: a = N[m[2]]; return '%s %s' % ((a[1] if a[2][-1] != 's' else a[0]).capitalize() if a[0] not in ('HP', 'MP') else a[0], a[2])
    m = re.fullmatch(r'start (?:a new game )?(?:with|w/) (%s|\?\?) (.+?)(?: instead of (%s))?' % (num, num), s)
    if m: q = qtd(m[1], m[2]) if m[1] != '??' else m[2] in N and '?? ' + N[m[2]][0]; return q and 'Começa com ' + q + (' em vez de ' + m[3] if m[3] else '')
    m = re.fullmatch(r'player (\d|[ab]) starts with (%s) (.+)' % num, s)
    if m: q = qtd(m[2], m[3]); return q and 'Jogador %s começa com %s' % (m[1].upper(), q)
    m = re.fullmatch(r'player (\d|[ab]) starts (?:on|at|in) (.+)', s)
    if m: q = onde(m[2]); return q and 'Jogador %s começa %s' % (m[1].upper(), q)
    m = re.fullmatch(r'start (?:a new game |new game |game )?(?:on|at|in) (.+?)\.?', s)
    if m: q = onde(m[1]); return q and 'Começa ' + q
    m = re.fullmatch(r'(%s) (.+?)( after continue)?' % num, s)
    if m and m[2] in N and N[m[2]][0] != N[m[2]][1]: return qtd(m[1], m[2]) + (' depois do continue' if m[3] else '')
    m = re.fullmatch(r'(\d+|one) (?:hit|shot) kills?( enemies| bosses| enemies/bosses)?', s)
    if m: n = m[1].replace('one', '1'); return 'Mata%s com %s %s' % ({None: '', ' enemies': ' inimigos', ' bosses': ' chefes', ' enemies/bosses': ' inimigos e chefes'}[m[2]], n, 'golpe' if n == '1' else 'golpes')
    m = re.fullmatch(r'music (\d+)', s)
    if m: return 'Música ' + m[1]
    m = re.fullmatch(r'rings (?:are )?worth (\d+)', s)
    if m: return 'Cada anel vale ' + m[1]
    m = re.fullmatch(r'(extra points?|field goals?|safety|safeties|touchdowns?) (?:are |is )?worth (\d+) points?', s)
    if m: return '%s: vale %s %s' % ({'e': 'Ponto extra', 'f': 'Field goal', 's': 'Safety', 't': 'Touchdown'}[m[1][0]], m[2], 'ponto' if m[2] == '1' else 'pontos')
    m = re.fullmatch(r'each quarter (?:is|lasts) (\d+) minutes?', s)
    if m: return 'Cada quarto dura %s min' % m[1]
SUF = {'both players': 'os dois jogadores', 'first time': 'primeira vez', 'after continue': 'depois do continue', 'in-game timer': 'relógio do jogo', 'extra': 'extra', 'easy': 'fácil', 'normal': 'normal', 'hard': 'difícil'}
def traduz(d):
    s = d.lower().strip().rstrip('.'); r = base(s)
    if r: return r
    m = re.fullmatch(r'(.+?)[ -]+\(?(?:p(\d)|player (\d)|(%s))\)?' % '|'.join(map(re.escape, SUF)), s)
    if m: r = base(m[1]); x = m[2] or m[3]; return r and '%s (%s)' % (r, 'jogador ' + x if x else SUF[m[4]])
