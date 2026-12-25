"""Simulador do Mega X7: 68000 (machine68k), video, microSD por SPI e os registradores 0xA130xx que o sistema usa.

Nao simula Z80, som, 32X, Mega CD nem a execucao real dos jogos. Tempo de CPU aproximado.
O nucleo do machine68k e global: crie UM Emu por vez em cada processo.
O cartao e aberto em copia privada: gravacoes do sistema nao mudam a imagem."""
import machine68k as mk, struct, sys, collections, mmap
from PIL import Image
BTN=dict(U=1,D=2,L=4,R=8,B=0x10,C=0x20,A=0x40,S=0x80)
class Emu:
    def __init__(s,osbin,img,log=False):
        s.m=mk.Machine(mk.CPUType.M68000,16384); s.c=s.m.cpu; s.r=s.m.mem
        s.ph=bytearray(16<<20); s.fd=open(img,'rb'); s.img=mmap.mmap(s.fd.fileno(),0,access=mmap.ACCESS_COPY); s.log=log
        o=open(osbin,'rb').read(); s.map=0x321F; s.ph[15<<20:(15<<20)+len(o)]=o
        for w in range(4): s.r.w_block(w<<20,bytes(s.bank(w)))
        s.vram=bytearray(65536); s.cram=[0]*64; s.vs=[0]*40; s.reg=[0]*32; s.pend=None; s.code=0; s.adr=0
        s.ctl=0; s.latch=0xffff; s.dst=0; s.q=collections.deque(); s.cmd=[]; s.multi=None; s.wr=None; s.pad=0; s.th=0x40
        s.io=collections.Counter(); s.vb=0; s.frames=0; s.app=False; s.fill=False; s.dma=0; s.regs=[]; s.booted=[]; s.flash=0; s.echo=0; s.sd_reads=0; s.wrote=[]; s.psg=[]
        for p in (0xA10000,): 
            s.r.set_special_range_read_funcs(p,1,s.ior8,s.ior16,lambda a:(s.ior16(a)<<16)|s.ior16(a+2)); s.r.set_special_range_write_funcs(p,1,s.iow8,s.iow16,lambda a,v:(s.iow16(a,v>>16),s.iow16(a+2,v&0xffff)))
        z=lambda a:0
        s.r.set_special_range_read_funcs(0xA00000,1,z,z,z)
        p=0xC00000
        s.r.set_special_range_read_funcs(p,1,lambda a:(s.vr(a&~1)>>(0 if a&1 else 8))&255,s.vr,lambda a:(s.vr(a)<<16)|s.vr(a)); 
        s.r.set_special_range_write_funcs(p,1,s.vw8,s.vw,lambda a,v:(s.vw(a,v>>16),s.vw(a+2,v&0xffff)))
        s.c.pulse_reset(); s.c.w_pc(struct.unpack('>I',o[4:8])[0]); s.c.w_sp(0x1000000-4); s.c.w_sr(0x2700)
    def bank(s,w):
        b=(s.map>>(4*w))&15; return s.ph[b<<20:(b+1)<<20]
    def setmap(s,v):
        antes={}; lido={}                  # duas janelas podem mostrar o mesmo banco: vale a que foi alterada
        for w in range(4):
            o=(s.map>>(4*w))&15; n=(v>>(4*w))&15; a=antes.setdefault(o,bytes(s.ph[o<<20:(o+1)<<20])); d=lido[w]=bytes(s.r.r_block(w<<20,1<<20))
            if d!=a: s.ph[o<<20:(o+1)<<20]=d
        s.map=v
        for w in range(4):
            b=bytes(s.bank(w))
            if b!=lido[w]: s.r.w_block(w<<20,b)
    # --- sd spi
    def spi(s,b):
        if s.wr is not None and not s.q:
            st,lba,buf,mul=s.wr
            if st==0:
                if b in(0xFE,0xFC): s.wr=[1,lba,bytearray(),mul]
                elif b==0xFD or b==0xff and not mul: 
                    if b==0xFD: s.wr=None; s.q.extend([0xff,0,0xff])
                return 0xff
            buf.append(b)
            if len(buf)==514:
                s.img[lba*512:lba*512+512]=buf[:512]; s.wrote.append((lba,bytes(buf[:512]))); s.q.extend([5,0,0xff]); s.wr=[0,lba+1,None,mul] if mul else None
            return 0xff
        if s.cmd or (b&0xC0)==0x40:
            s.cmd.append(b)
            if len(s.cmd)==6: c=s.cmd; s.cmd=[]; s.q.clear(); s.docmd(c[0]&63,int.from_bytes(bytes(c[1:5]),'big'))
            return 0xff
        if s.q: return s.q.popleft()
        if s.multi is not None:
            l=s.multi; s.multi=l+1; s.q.extend(b'\xff\xfe'+s.img[l*512:l*512+512]+b'\xff\xff'); s.sd_reads+=1; return 0xff
        return 0xff
    def docmd(s,c,a):
        q=s.q; q.append(0xff)
        if c==0: q.append(1); s.app=False; s.multi=None
        elif c==8: q.extend([1,0,0,1,0xaa])
        elif c==55: q.append(1 if not s.app else 0)
        elif c==41: s.app=True; q.append(0)
        elif c==58: q.extend([0,0xC0,0xff,0x80,0])
        elif c in(9,10): q.extend(b'\0\xff\xfe'+b'\x40\x0e\x00\x32\x5b\x59\0'+struct.pack('>H',len(s.img)//524288-1)+b'\x7f\x80\x0a\x40\0\1'+b'\0\0')
        elif c==17: q.extend(b'\0\xff\xfe'+s.img[a*512:a*512+512]+b'\xff\xff'); s.sd_reads+=1
        elif c==18: q.append(0); s.multi=a
        elif c==12: s.multi=None; q.extend([0xff,0,0xff])
        elif c==24: q.append(0); s.wr=[0,a,None,False]
        elif c==25: q.append(0); s.wr=[0,a,None,True]
        else: q.append(0)
        if s.log: print('CMD',c,hex(a))
    def xch(s,v):
        if s.ctl&4: h=s.spi(v>>8); l=s.spi(v&255); return h<<8|l
        return s.spi(v&255)
    def ior16(s,a):
        a&=0xffffff; 
        if a>>8!=0xA130:
            if a==0xA11100: return 0
            return s.ior8(a|1)*257
        x=a&0xff; s.io['r%02x'%x]+=1
        if x==0:
            v=s.latch
            if s.ctl&8: s.latch=s.xch(0xffff)
            return v
        if x==2: return s.ctl
        if x==6: return s.map
        if x==0xc: return 0x4009
        if x==8: return 8
        if x==0x1c: return s.echo
        return 0xffff
    def ior8(s,a):
        a&=0xffffff
        if a==0xA10001: return 0xA0
        if a==0xA10003:
            p=s.pad
            if s.th&0x40: return 0x40|(~p&0x3f)
            return (~(p&3|((p>>2)&0x30))&0x33)
        if a==0xA10005: return 0x7f
        if a>>8==0xA130: return s.ior16(a&~1)>>(0 if a&1 else 8)&255
        return 0
    def iow8(s,a,v):
        a&=0xffffff
        if a==0xA10003: s.th=v&0x40
        elif a>>8==0xA130: s.iow16(a&~1,v)
    def iow16(s,a,v):
        a&=0xffffff
        if a>>8!=0xA130:
            if a in(0xA10002,): s.th=v&0x40
            return
        x=a&0xff; s.io['w%02x'%x]+=1
        if x not in(0,2): s.regs.append((s.c.r_pc(),x,v))
        if x==0: s.latch=s.xch(v)
        elif x==2: s.ctl=v
        elif x==6: s.setmap(v)
        elif x==0x12: s.flash=v
        elif x==0x1c: s.echo=v
        elif x==0x14: s.dst=v
        elif x==0x1a:
            n=512*v if v else 0
            # token already consumed; n sectors
            d=bytearray()
            for _ in range(256):
                l=s.latch; s.latch=s.xch(0xffff); d+=bytes((l>>8,l&255))
            d=bytes(d); p=(s.dst<<9)&0xffffff
            s.ph[p:p+512]=d
            for w in range(4):
                if (s.map>>(4*w))&15==p>>20: s.r.w_block((w<<20)|(p&0xfffff),d)
            s.dst+=1
        elif x==0x40: s.booted.append((v,s.map)); s.m.abort_execute()
    # --- vdp
    def vr(s,a):
        a&=0x1f
        if a>=8: return 0
        if a>=4: s.pend=None; return 0x3600|(8 if s.vb else 0)
        t=s.code&0xf; v=0
        if t==0: v=s.vram[s.adr&0xfffe]<<8|s.vram[s.adr&0xfffe|1]
        elif t==8: v=s.cram[(s.adr>>1)&63]
        elif t==4: v=s.vs[(s.adr>>1)%40]
        s.adr=(s.adr+s.reg[15])&0xffff; return v
    def put(s,v):
        t=s.code&0xf; a=s.adr
        if t==1:
            if a&1: v=(v>>8)|(v&255)<<8
            s.vram[a&0xfffe]=v>>8; s.vram[a&0xfffe|1]=v&255
        elif t==3: s.cram[(a>>1)&63]=v&0xeee
        elif t==5: s.vs[(a>>1)%40]=v
        s.adr=(a+s.reg[15])&0xffff
    def vw8(s,a,v):
        if a&0xffffff==0xC00011: s.psg.append((s.frames,v&255))
        else: s.vw(a&~1,(v&255)*257)
    def vw(s,a,v):
        a&=0x1f; v&=0xffff
        if a>=8: return
        if a<4:
            s.pend=None
            if s.fill:
                s.fill=False; n=(s.reg[19]|s.reg[20]<<8) or 65536; s.put(v); inc=s.reg[15]; ad=s.adr
                for _ in range(n): s.vram[ad^1]=v>>8; ad=(ad+inc)&0xffff
                s.adr=ad; return
            s.put(v); return
        if s.pend is None:
            if v&0xE000==0x8000 or v&0xC000==0x8000: s.reg[(v>>8)&31]=v&255; s.code&=0x3c; return
            s.pend=v; s.code=s.code&0x3c|v>>14; s.adr=s.adr&0xC000|v&0x3fff; return
        s.adr=(s.pend&0x3fff)|(v&3)<<14; s.code=(s.pend>>14)|((v>>2)&0x3c); s.pend=None
        if s.code&0x20 and s.reg[1]&0x10:
            n=(s.reg[19]|s.reg[20]<<8) or 65536; mode=s.reg[23]>>6
            if mode==2: s.fill=True; return
            if mode==3:
                src=s.reg[21]|s.reg[22]<<8
                for i in range(n): s.vram[s.adr]=s.vram[(src+i)&0xffff]; s.adr=(s.adr+s.reg[15])&0xffff
                return
            src=(s.reg[21]|s.reg[22]<<8|(s.reg[23]&0x7f)<<16)<<1; d=s.r.r_block(src,n*2) if src+n*2<=0x1000000 else b'\0'*(n*2)
            for i in range(0,n*2,2): s.put(d[i]<<8|d[i+1])
    def frame(s,n=1,cyc=128000):
        for _ in range(n):
            s.vb=1; s.m.execute(cyc//7); s.vb=0; s.booted or s.m.execute(cyc*6//7); s.vb=1; s.frames+=1
            if s.booted: return
            sr=s.c.r_sr()
            if s.reg[1]&0x20 and (sr>>8)&7<6:
                sp=s.c.r_sp()-6; s.r.w16(sp&0xffffff,sr); s.r.w32((sp+2)&0xffffff,s.c.r_pc()); s.c.w_sp(sp); s.c.w_sr(0x2600|sr&0x1f); s.c.w_pc(s.r.r32(0x78))
    def press(s,k,hold=4,after=20):
        s.pad=sum(BTN[x] for x in k); s.frame(hold); s.pad=0; s.frame(after)
    def shot(s,fn,scale=2):
        W=40 if s.reg[12]&1 else 32; im=Image.new('RGB',(W*8,224)); px=im.load()
        c=lambda i:tuple(int(((s.cram[i]>>k)&7)*36.4) for k in(1,5,9))
        pal=[c(i) for i in range(64)]; bg=pal[s.reg[7]&63]; buf=[[0]*(W*8) for _ in range(224)]; pr=[[0]*(W*8) for _ in range(224)]
        sz={0:32,1:64,3:128}; hw=sz.get(s.reg[16]&3,32); vh=sz.get((s.reg[16]>>4)&3,32); hb=(s.reg[13]&0x3f)<<10
        def cell(e,x0,y0,spr=False):
            t=(e&0x7ff)*32; p=((e>>13)&3)*16; hi=e>>15
            for y in range(8):
                Y=y0+y
                if not 0<=Y<224: continue
                ty=7-y if e&0x1000 else y
                for x in range(8):
                    X=x0+x
                    if not 0<=X<W*8: continue
                    tx=7-x if e&0x800 else x; b=s.vram[(t+ty*4+tx//2)&0xffff]; v=b&15 if tx&1 else b>>4
                    if v and hi>=pr[Y][X]: buf[Y][X]=p+v; pr[Y][X]=hi
        for pl,base in((1,(s.reg[4]&7)<<13),(0,(s.reg[2]&0x38)<<10)):
            hs=struct.unpack('>H',s.vram[hb+pl*2:hb+pl*2+2])[0]; vs=s.vs[pl]
            for cy in range(-1,29):
                for cx in range(-1,W+1):
                    X=cx*8+(hs&7); Y=cy*8-(vs&7); mx=((X-hs)>>3)%hw; my=((Y+vs)>>3)%vh; o=(base+(my*hw+mx)*2)&0xffff
                    cell(s.vram[o]<<8|s.vram[o+1],X,Y)
        for y in range(224):
            for x in range(W*8): px[x,y]=pal[buf[y][x]] if buf[y][x] else bg
        im.resize((W*8*scale,224*scale),0).save(fn)
