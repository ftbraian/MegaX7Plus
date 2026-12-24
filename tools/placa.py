"""Desenha docs/site/placa.svg, a placa cromada do site, com a fonte Archivo. Uso, na raiz do projeto: python3 tools/placa.py (precisa de fonttools e brotli)"""
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont as inst
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
D='docs/site/'; f=inst(TTFont(D+'archivo.woff2'),{'wght':900,'wdth':125}); gs=f.getGlyphSet(); cm=f.getBestCmap()
def texto(t,h,cx,y,esp=0,skew=.16):
    x=0; ps=[]
    for c in t: ps.append((cm[ord(c)],x)); x+=gs[cm[ord(c)]].width+esp
    cap=f['OS/2'].sCapHeight; k=h/cap; w=(x-esp)*k; p=SVGPathPen(gs,ntos=lambda v:'%g'%round(v,1))
    for g,gx in ps: gs[g].draw(TransformPen(p,(k,0,k*skew,-k,cx-w/2+gx*k-h*skew/2,y+h)))
    return p.getCommands(),w
W=1760; d,w=texto('MEGA X7 PLUS',104,W/2,48,46); print('largura',w)
ext='M70 8H%dL%d 70V130L%d 192H70L8 130V70Z'%(W-70,W-8,W-70); int_='M80 32H%dL%d 80V120L%d 168H80L32 120V80Z'%(W-80,W-32,W-80)
def grad(i,s): return '<linearGradient id="%s" x2="0" y2="1">%s</linearGradient>'%(i,''.join('<stop offset="%s" stop-color="%s"/>'%q for q in s))
ceu=[(0,'#fdfdff'),(.18,'#b9c0ec'),(.6,'#8d97d6'),(.92,'#eef0ff'),(1,'#fff')]
chao=[(0,'#2b1a0c'),(.16,'#6e4a22'),(.5,'#c89b52'),(.8,'#f3dca4'),(1,'#fff6dc')]
onda=lambda y,a: 'M0 %d C176 %d 308 %d 484 %d S763 %d 939 %d S1261 %d 1408 %d S1643 %d 1760 %d V200 H0Z'%(y,y-a,y-a,y+a//2,y+a,y,y-a,y+a//3,y+a,y-2)
open(D+'placa.svg','w').write('''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1760 200" role="img" aria-label="MEGA X7 PLUS"><!-- desenho proprio; letras a partir da fonte Archivo (SIL OFL 1.1) -->
<defs>%s%s%s<clipPath id="l"><path d="%s"/></clipPath><clipPath id="m"><path clip-rule="evenodd" d="%s%s"/></clipPath></defs>
<path d="%s" fill="#070708"/>
<g clip-path="url(#m)"><path fill="url(#c)" d="M0 0H1760V112H0Z"/><path fill="url(#h)" d="%s"/></g>
<path d="%s" fill="none" stroke="#fff" stroke-width="2.5"/><path d="%s" fill="none" stroke="#5b4630" stroke-width="2.5"/>
<path d="%s" fill="none" stroke="#fff" stroke-width="4.5" stroke-linejoin="round"/>
<g clip-path="url(#l)"><path fill="url(#s)" d="M0 48H1760V114H0Z"/><path fill="url(#h2)" d="%s"/></g>
</svg>
'''%(grad('c',ceu),grad('s',ceu),grad('h',chao)+grad('h2',chao),d,ext,int_,ext,onda(112,16),ext,int_,d,onda(102,10).replace('V200','V152')))
x,_=texto('X7',34,32,15,-20)
open(D+'icone.svg','w').write('''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><defs>%s</defs><path fill="#d8dcf5" d="M10 4H54L62 12V52L54 60H10L2 52V12Z"/><path fill="#0b0b0d" d="M12 8H52L58 14V50L52 56H12L6 50V14Z"/><path fill="url(#g)" d="%s"/></svg>
'''%(grad('g',[(0,'#fff'),(.45,'#8d97d6'),(.52,'#4a2f14'),(.8,'#d9ae62'),(1,'#fff1cc')]),x))
