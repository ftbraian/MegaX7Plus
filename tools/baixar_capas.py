"""Gera data/COVERS.DAT com as capas do libretro-thumbnails para os jogos de data/lista-do-pacote.tsv.

Uso: baixar_capas.py PASTA_DOS_CLONES   (leva uns 2 minutos em 4 nucleos)
A pasta deve ter os clones de github.com/libretro-thumbnails, so com Named_Boxarts:
  sega_-_mega_drive_-_genesis  sega_-_master_system_-_mark_iii  sega_-_32x"""
import sys,os,re,collections,json,multiprocessing as mp
import capas as covers
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
R=(sys.argv[1].rstrip('/')+'/') if len(sys.argv)>1 else sys.exit(__doc__)
REP={'md':'sega_-_mega_drive_-_genesis','sms':'sega_-_master_system_-_mark_iii','32x':'sega_-_32x'}
al=lambda s:''.join(c for c in s.lower().replace('&','_') if c.isalnum())
def title(n): return al(re.sub(r'^\d+\s*[-.]\s*','',re.split(r'\s*[\(\[]',n)[0]))
def reg(n): m=re.search(r'\(([^)]*)\)',n); return set(re.split(r',\s*',m.group(1))) if m else set()
def job(a):
    p,h=a
    try: return h,covers.encode(Image.open(p))
    except Exception as e: return h,None
if __name__=='__main__':
    os.makedirs(ROOT+'/build',exist_ok=True); ex={};ti={}
    for k,r in REP.items():
        d=R+r+'/Named_Boxarts/'; ex[k]={};ti[k]=collections.defaultdict(list)
        for f in os.listdir(d):
            if f.endswith('.png'):
                p=os.path.realpath(d+f)
                if not os.path.exists(p) or os.path.getsize(p)<500: continue
                ex[k][al(f[:-4])]=p; ti[k][title(f[:-4])].append((f[:-4],p))
    job_={};st=collections.Counter();miss=[]
    for l in open(ROOT+'/data/lista-do-pacote.tsv',encoding='utf-8'):
        z,_,p=l.rstrip('\n').split('\t'); n,x=os.path.splitext(os.path.basename(p)); x=x.lower()
        if int(z)==0 or '/MEGA/' in p or '/Tools/' in p or x not in('.bin','.gen','.sms','.32x','.md','.smd'): continue
        k='sms' if x=='.sms' else '32x' if x=='.32x' else 'md'; pic=ex[k].get(al(n)); how='exata'
        if not pic:
            c=ti[k].get(title(n)) or []; how='titulo'
            if not c and '~' in n:
                for q in n.split('~'):
                    c=c or ti[k].get(title(q)) or []
            if c: pic=max(c,key=lambda q:(len(reg(q[0])&reg(n)),'Beta' not in q[0] and 'Proto' not in q[0],-len(q[0])))[1]
        if not pic: st['sem']+=1; miss.append(p[21:]); continue
        st[how]+=1; job_.setdefault(covers.fnv(n)^{'md':0,'sms':0x534D5321,'32x':0x33325821}[k],pic)
    print(st,len(job_)); open(ROOT+'/build/sem-capa.txt','w',encoding='utf-8').write('\n'.join(miss)); print(collections.Counter(m.split('/')[1] if 'Other' in m else m.split('/')[0] for m in miss)); print(miss[::max(1,len(miss)//40)])
    if True:
        pics=collections.defaultdict(list)
        for h,p in job_.items(): pics[p].append(h)
        with mp.Pool() as pool: res=pool.map(job,[(p,p) for p in pics],chunksize=8)
        it={h:c for p,c in res if c for h in pics[p]}
        covers.pack(it,ROOT+'/data/COVERS.DAT'); print(len(it),os.path.getsize(ROOT+'/data/COVERS.DAT')/1e6)
