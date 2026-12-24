"""Compara dois menus: os mesmos botoes, ao acaso, tem de dar a mesma tela, as mesmas cores e as mesmas gravacoes no cartao.
Serve para mudancas internas, que nao podem aparecer. Uso: comparar.py ANTIGO.bin [NOVO.bin] [vezes]   (rode make test antes, pelas imagens de cartao)"""
import hashlib, os, random, sys
from concurrent.futures import ProcessPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R + '/sim', R + '/tests']; sys.argv = sys.argv if __name__ == '__main__' else sys.argv[:1]
import run
PASSOS = 45; sha = lambda b: hashlib.sha1(bytes(b)).hexdigest()
def estado(e): return {'video': sha(e.vram), 'cores': tuple(e.cram), 'gravou': sha(repr([(a, bytes(b)) for a, b in e.wrote]).encode()), 'mapa': e.map, 'linha': e.r.r16(0xF0008), 'pasta': e.r.r16(0xF000A), 'texto': tuple(run.tela(e, y) for y in range(28))}
def um(a):      # um menu por processo: dois simuladores juntos se atrapalham
    menu, k = a; r = random.Random(k); e = run.liga(('completo', 'fat16', 'trechos', 'semcapas')[k % 4], so=menu); feito = ''; q = [('', estado(e))]
    for passo in range(PASSOS):
        b = r.choice('DDDDUURLAAABBCS'); longo = r.random() < .22 and b in 'ABCS'
        if b == 'C' and not longo and 'SEMMENU' in os.environ: b = 'D'      # para quando o menu principal mudou de proposito
        if e.map != 0x321F: e.setmap(0x321F); run.reinicia(e); feito += '(volta do jogo)'
        elif passo in (20, 34): run.reinicia(e); feito += '(reinicio)'
        e.press(b, 40 if longo else 4, 170); feito += b.lower() if longo else b; q.append((feito, estado(e)))
    return q
if __name__ == '__main__':
    velho, novo = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else run.NV; n = int(sys.argv[3]) if len(sys.argv) > 3 else 12; ruim = 0; jogos = grav = 0
    with ProcessPoolExecutor(6, max_tasks_per_child=1) as p: v = list(p.map(um, [(m, k) for k in range(n) for m in (velho, novo)]))
    for k in range(n):
        for (f, x), (_, y) in zip(v[2 * k], v[2 * k + 1]):
            d = [c for c in x if x[c] != y[c]]
            if d: print(f'cartao {k}: {", ".join(d)} diferente depois de {f or "ligar"}'); ruim += 1; break
        jogos += v[2 * k][-1][0].count('jogo'); grav += len({x['gravou'] for _, x in v[2 * k]}) - 1
    print(f'{n - ruim} de {n} sequencias iguais, com {PASSOS} botoes cada; {jogos} jogos abertos e {grav} gravacoes no cartao'); sys.exit(ruim > 0)
