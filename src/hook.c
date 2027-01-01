/* Capas ao lado da lista de jogos do Mega X7 Ultra (KYTECH, 2024.SEP).
 * Usa as rotinas do proprio sistema para ler o microSD. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned long u32;
#define V16(a) (*(volatile u16*)(a))
#define V32(a) (*(volatile u32*)(a))
#define PAD     V16(0xF3E22)          /* botoes apertados */
#define FRAMES  V32(0xF3D18)          /* contador de quadros */
#define PLANE_B ((volatile u16*)0xF1030)
#define DIRTY   V16(0xF2D36)
#define VDPC    0xC00004
#define VDPD    0xC00000
#define os_lookup ((u32(*)(const char*,u32))0x28146)   /* abre por nome */
#define os_disk   ((u32(*)(u32,void*,u32))0x243A6)     /* le n setores do cartao */
#define MAXEXT 256
#define VELHO __attribute__((section(".velho"),noinline))      /* mora no lugar da tela de codigos do menu original (src/link.ld) */
/* 0x89000-0xEFFFF: o sistema nao usa, mas ZERA ao ligar e tambem ao voltar de um jogo (menu do jogo -> menu principal).
 * As variaveis do hook, abaixo de 0x80000, voltam como estavam: cold() percebe a diferenca e recomeca. */
#define ALIVE   V32(0xD1000)
#define INDEX   ((u32*)0x90000)
#define MAXIDX  128                   /* setores: 16384 capas */
#define BUF     ((u8*)0xA0000)
#define W 16
#define H 21
#define X0 23
#define Y0 3
#define L0 8                          /* primeira linha da lista, em meios blocos */
#define TILE 0x40
#define SECT 22

static u32 want=0, cur=0, plain=0;
struct ext_s { u32 sec, lba; };
#define ext ((struct ext_s*)0xA4000)   /* trechos do COVERS.DAT no cartao */
static u16 next=0;
static u16 state=0, count=0, idxs=0, shown=0;
#define tmap ((u16*)0xD1100)             /* mapa da capa na tela, W*H; fora do arquivo para poupar espaco. cold() zera */

static u32 hash(const u8*s){
    const u8*p=s,*dot=0; u32 h=0x811C9DC5UL;
    for(;*p;p++) if(*p=='.') dot=p;
    if(!dot) dot=p;
    for(;s<dot;s++){ u8 c=*s;
        if(c>='A'&&c<='Z') c+=32;
        if(!((c>='a'&&c<='z')||(c>='0'&&c<='9'))) continue;
        h^=c; h=(h<<24)+(h<<8)+(h<<7)+(h<<4)+(h<<1)+h;   /* FNV-1a, * 0x01000193 */
    }
    h=h?h:1; plain=h;                        /* mesmo nome em consoles diferentes: .sms e .32x tem chave propria */
    if(dot[0]=='.'){
        if((dot[1]|32)=='s'&&(dot[2]|32)=='m'&&(dot[3]|32)=='s') h^=0x534D5321UL;
        else if(dot[1]=='3'&&dot[2]=='2') h^=0x33325821UL;
    }
    return h;
}
#include "idioma.h"
#define os_entry ((u32(*)(const void*,void*))0x2759A)          /* entrada -> linha de 272 bytes */
#define os_text  ((void(*)(const char*,u32,u32,u32))0x2A0CC)   /* texto, x, y, maximo de letras */
#define os_color ((void(*)(u32))0x2A2EA)
#define os_fill  ((void(*)(u32,u32,u32,u32,u32))0x2A30E)       /* bloco, x, y, largura, altura */
#define os_plane ((void(*)(u32))0x29758)
#define os_hold  ((void(*)(u32))0x2A5D6)
#include "tema.h"
#include "som.h"
static void put_map(u16 on){
    u16 x,y; const u16*t=tmap; volatile u16*d=PLANE_B+Y0*64+X0;
    for(y=0;y<H;y++,d+=64-W) for(x=0;x<W;x++) *d++= on?*t++:tm->map[(Y0+y)*40+X0+x];
    shown=on; DIRTY=1;
}
static void marks(void);
static u32 ndir;
static u16 pend=0;                          /* escolhido no menu principal: o mesmo que segurar este botao na lista; B_A = ultimo jogo */
static void cold(void);
void draw_c(u32 row){
    const u8*dir=*(const u8**)0xF01A2;
    if(!*(const u16*)dir) want=0;
    else want=hash((const u8*)(0xF3E38+(u32)(u16)row*272));
    if(ALIVE!=0x56495645UL) cold();
    if(PAD&15&&PAD==oldp&&!sp) play(s_anda);                /* rolando com o botao apertado */
    ndir=want&&V16(0xF3E2A+270+(u32)(u16)row*272)?V32(0xF3E2A+(u32)(u16)row*272):0;
    backdrop(40); if(want) barra(L0+(u16)row*3,X0);
    if(want&&want==cur&&tmap[0]) put_map(1); else shown=0;
    marks();
}
static void vram(u32 cmd,const u16*s,u16 n){
    u16 sr; asm volatile("move.w %%sr,%0\n\tmove.w #0x2700,%%sr":"=d"(sr));
    V16(VDPC)=0x8F02; V32(VDPC)=cmd; while(n--) V16(VDPD)=*s++;
    asm volatile("move.w %0,%%sr"::"d"(sr));
}
static u16 rd(u32 sec,u8*dst,u16 n){
    u16 i=0,k; u32 left;
    while(n){
        while(i<next&&ext[i+1].sec<=sec) i++;
        if(i>=next) return 1;
        left=ext[i+1].sec-sec; k= left<n?(u16)left:n;
        if((u8)os_disk(ext[i].lba+sec-ext[i].sec,dst,k)) return 1;
        sec+=k; dst+=(u32)k<<9; n-=k;
    }
    return 0;
}
/* tabela FAT: proximo pedaco (cluster) de um arquivo ou pasta; 0 = fim, 1 = erro */
#define FATB ((u8*)0xA4E00)
static u32 fatsec=~0UL;
static u32 fatnext(u32 c){
    u32 fs=V32(0xF019E), s; u16 f16=V16(fs+28)==1; const u8*p;
    s=c>>(f16?8:7);
    if(s!=fatsec){ fatsec=~0UL; if((u8)os_disk(V32(fs+8)+s,FATB,1)) return 1; fatsec=s; }
    if(f16){ p=FATB+((c&255)<<1); c=p[0]|(u32)p[1]<<8; return c>=0xFFF0UL?0:c; }
    p=FATB+((c&127)<<2); c=p[0]|(u32)p[1]<<8|(u32)p[2]<<16|(u32)(p[3]&15)<<24;
    return c>=0x0FFFFFF0UL?0:c;
}
static u32 clba(u32 c){
    u32 fs=V32(0xF019E), a=V32(fs+12), s=c-2; u16 k;
    for(k=V16(fs+30);k;k>>=1){ if(k&1) a+=s; s<<=1; }
    return a;
}
/* segue a tabela FAT uma vez e guarda onde cada trecho do arquivo esta */
static u16 chain(u32 c,u32 total){
    u32 sec=0, prev=0; u16 spc=V16(V32(0xF019E)+30);
    next=0;
    while(sec<total){
        if(c<2) return 1;
        if(!next||c!=prev+1){
            if(next>=MAXEXT) return 1;
            ext[next].sec=sec; ext[next].lba=clba(c); next++;
        }
        prev=c; sec+=spc; c=fatnext(c);
    }
    ext[next].sec=sec;
    return 0;
}
static u16 lookup(const char*name){         /* abrir por nome troca a pasta atual do menu: guarda e devolve */
    u32 keep[6]; volatile u32*d=*(volatile u32**)0xF01A2; u16 i,k2=V16((u32)d+0x8012); u8 err;
    for(i=0;i<6;i++) keep[i]=d[i];
    err=(u8)os_lookup(name,0);
    for(i=0;i<6;i++) d[i]=keep[i];
    V16((u32)d+0x8012)=k2;
    return err;
}
static void fav_open(void);
static u16 favok;
/* abre um arquivo de imagens (capas ou fichas) e le o indice; 0 = pronto */
static u16 dat(const char*name,u32 magic,u16 sect){
    u32 st; const u16*h=(const u16*)BUF;
    if(lookup(name)) return 1;
    st=V32(0xF0196);
    if(chain(V32(st+4),V32(st+8))||rd(0,BUF,1)) return 1;
    if(*(const u32*)BUF!=magic||h[2]!=1||h[4]!=sect) return 1;
    count=h[3]; idxs=h[5];
    return !count||idxs>MAXIDX||rd(1,(u8*)INDEX,idxs);
}
static u16 meu(void){                       /* 0 = o tema da pessoa esta na memoria */
    u32 st; u16 n; const struct tema*m=(const struct tema*)(T_MEU+512);
    if(lookup("/MEGA/TEMA.DAT")) return 1;
    st=V32(0xF0196); n=V32(st+8); state=0;
    return !n||V32(st+8)>64||chain(V32(st+4),n)||rd(0,T_MEU,n)||*(const u32*)T_MEU!=0x4D44544DUL||m->tiles>T_MAX||512+sizeof(struct tema)+(u32)m->tiles*32>(u32)n<<9;
}
static void setup(void){
    state=2;
    if(!favok&&!lookup("/MEGA/FAVORITO.DAT")) fav_open();
    if(!dat("/MEGA/COVERS.DAT",0x4D444356UL,SECT)) state=1;
}
static u16 find(u32 k){
    u16 lo=0,hi=count,m;
    while(lo<hi){ m=(lo+hi)>>1; if(INDEX[m]<k) lo=m+1; else hi=m; }
    return lo<count&&INDEX[lo]==k?lo:0xFFFF;
}
static u16 pick(void){ u16 lo=find(want); return lo==0xFFFF?find(plain):lo; }
/* le o item lo e poe a imagem, de w x h blocos, na memoria de video e em tmap */
static u16 image(u16 lo,u16 sect,u16 h,u16 w){
    u16 i; const u16*p; const u8*pm;
    if(rd(1+idxs+(u32)lo*sect,BUF,sect)) return 1;
    p=(const u16*)BUF;                       /* 14 cores (paleta 1), 15 cores (paleta 3), 336 bytes de paleta */
    for(i=0;i<h;i++) vram(0x40000000UL|((u32)(TILE*32+i*w*32)<<16),(const u16*)(BUF+512+i*w*32),w*16);
    vram(0xC0220000UL,p,14); vram(0xC0620000UL,p+14,15);
    pm=BUF+64;
    for(i=0;i<w*h;i++) tmap[i]=(pm[i]?0x6000:0x2000)|(TILE+i);
    return 0;
}
static void load(void){
    u16 lo;
    tmap[0]=0; cur=want;
    lo=pick();
    if(lo!=0xFFFF&&!image(lo,SECT,H,W)) put_map(1);
}
#include "busca.h"
#include "favoritos.h"
#include "sobre.h"
#include "ficha.h"
#include "trapaca.h"
#include "troca.h"
static void cold(void);
#include "ordem.h"
#include "volta.h"
#include "menu.h"
/* devolve para onde o sistema deve ir: 0 = segue normal; senao, o endereco. Toques curtos agem ao soltar o botao */
#define GO_LIST  0x31FDA                    /* redesenha a lista */
#define GO_START 0x324E4                    /* ultimo jogo */
#define GO_MENU  0x324DA                    /* menu principal */
#define GO_FILE  0x3254E                    /* abre o arquivo escolhido */
#define GO_BACK  0x32138                    /* sobe uma pasta */
static void cold(void){                     /* memoria zerada: le de novo capas, favoritos e tema */
    state=shown=next=favok=0; cur=want+1; tmap[0]=0; fatsec=~0UL; title=0; ver++;
    if(!lookup("/MEGA/FAVORITO.DAT")) fav_open();       /* antes do fundo: o tema escolhido esta la */
    if(favok) idioma((u16)F_LING);
    theme_init(favok?(u16)F_TEMA:tema); ALIVE=0x56495645UL;
}
u32 idle_c(void){
    u32 t=FRAMES; const u8*row; u16 b, n;
    if((b=pend)){ pend=0; if(b!=B_A) goto longo; nav_save(); return GO_START; }
    if(!state){ setup(); if(favok){ marks(); } }
    if(state==1&&want&&want!=cur){
        while(FRAMES-t<5) if(PAD) goto botao;
        load();
    }
    if(ndir){ while(FRAMES-t<12) if(PAD) goto botao; conta(); }
    for(b=0,t=FRAMES;!PAD;gira()) if(FRAMES-t>=240){ t=FRAMES; b^=1; os_hold(1); legend(b); os_hold(0); }   /* alterna a legenda */
botao:
    b=PAD; n=V16(V32(0xF01A2)); row=(const u8*)0xF3E2A+(u32)(V16(0xF0008)%PAG)*272;
    if(b!=B_A&&b!=B_B&&b!=B_C&&b!=B_S) return 0;
    if(b==B_A&&(!n||*(const u16*)(row+270))) return 0;           /* pasta: entra na hora, como antes */
    t=FRAMES;
    while(PAD==b) if(FRAMES-t>=25) goto longo;
    if(b==B_A||b==B_S) nav_save();
    if(b==B_A) return GO_FILE;
    if(b==B_B) return V16(0xF000A)?GO_BACK:GO_LIST;
    return b==B_C?GO_MENU:GO_START;
longo:
    if(b==B_C) busca();
    else if(b==B_A){
        if(!favok) message(nofile);
        else if(fav_toggle(row)) message(T("Limite de 252 favoritos","Limit of 252 favorites"));
        else { marks(); if(fav_save()) message(badsave); }
    }
    else if(V16(0xF000A)<60) show_items(b==B_B);
    while(PAD);
    return GO_LIST;
}
/* a lista acabou de ser desenhada com um botao ainda apertado: so as direcoes repetem; os outros esperam soltar */
u32 held_c(void){
    if(PAD&15) return 0x32062;
    while(PAD);
    return 0;
}
