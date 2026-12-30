/* Busca em todo o cartao. Segurar C na lista abre o teclado.
 * O resultado vira uma "pasta" comum do menu: rolar, abrir e voltar continuam com o codigo original. */
#define B_U 1
#define B_D 2
#define B_L 4
#define B_R 8
#define B_B 0x10
#define B_C 0x20
#define B_A 0x40
#define B_S 0x80
#define os_entry ((u32(*)(const void*,void*))0x2759A)          /* entrada -> linha de 272 bytes */
#define os_text  ((void(*)(const char*,u32,u32,u32))0x2A0CC)   /* texto, x, y, maximo de letras */
#define os_color ((void(*)(u32))0x2A2EA)
#define os_fill  ((void(*)(u32,u32,u32,u32,u32))0x2A30E)       /* bloco, x, y, largura, altura */
#define os_plane ((void(*)(u32))0x29758)
#define os_hold  ((void(*)(u32))0x2A5D6)

/* area temporaria do sistema (0x41000-0x7FFFF); a soma acusa se outra funcao do menu escrever nela */
struct rec { u32 lba, name; u16 idx, dir; };                   /* igual a entrada do sistema; name = nome simplificado */
#define MAXG   6000
#define HIT    ((u16*)0x41000)        /* achados, em ordem alfabetica */
#define RES    ((u16*)0x44000)        /* achados, primeiro os que comecam com o texto */
#define REC    ((struct rec*)0x47000)
#define ORD    ((u16*)0x59000)        /* todos em ordem alfabetica */
#define NAMES  ((u8*)0x5C000)
#define NAMEND ((u8*)0x7FE00)
#define DIRS   ((u32*)0xA4808)
#define MAXD   256
#define MAXQ   19
#define MAXL   2048                   /* limite de linhas do sistema */
#define SHOW   10

static u16 ng=0, full=0, nhit=0, nres=0, hitok=0, qn=0, held=0;
static u32 gsum=0, rt=0; static u8*nend=0;
static const char*title=0;                   /* nome da lista especial aberta */
static u8 q[MAXQ+2], words[MAXQ+2], flat[MAXQ+2];
static const char keys[]="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
static const char acc[]="aaaaaaaceeeeiiiidnooooo\0ouuuuypy";

/* guarda os toques feitos durante uma conta, para nenhum se perder; devolve quantos esperam */
static u16 fila[8], qh=0, qt=0;
static u16 poll(void){
    u16 p=PAD, n=p&~held; held=p;
    if(n&&(u16)(qt-qh)<8){ fila[qt++&7]=n; rt=FRAMES+15; }
    return qt-qh;
}
static u8 norm(u8 c){
    if(c>='A'&&c<='Z') return c+32;
    if((c>='a'&&c<='z')||(c>='0'&&c<='9')) return c;
    return c>=0xC0?acc[c&31]:0;
}
static void text(const char*s,u16 x,u16 y,u16 color){ os_color(color); os_text(tr(s),x,y,40-x); }
static void number(u16 n,char*b){           /* 5 casas, alinhado a direita */
    u16 i=5; b[5]=0;
    do { b[--i]='0'+n%10; n/=10; } while(n);
    while(i) b[--i]=' ';
}
static void counter(u16 n){ char b[6]; number(n,b); text(b,28,1,2); text(T("jogos","games"),34,1,0); }
static u32 checksum(void){
    const u32*p=(const u32*)REC,*e=(const u32*)nend; u32 s=0x1234;
    while(p<e) s=(s<<1)+(s>>31)+*p++;
    return s;
}
/* le as entradas de um trecho de pasta; 1 = fim da pasta. Antes de e ficam as ultimas 32 entradas do trecho anterior */
#define TAIL 1024
#define TAB ((u8*)0xA4C08)                  /* letra -> letra simplificada, 0 = ignorar, 1 = ponto */
static u16 nd;
static const char ext3[][3]={"BIN","SMS","GEN","32X","MD ","SMD","SG "};       /* extensoes de jogos */
static u16 parse(u32 lba,u16 n,u16 root){
    const u8*e=BUF+TAIL,*l; const u8*tab=TAB; u16 i,k; u8*o,*dot; u8 a,t;
    for(i=0;i<n;i++,e+=32){
        if(!e[0]) return 1;
        a=e[11];
        if(e[0]==0xE5||a==15||(a&10)||e[0]=='.') continue;
        l=e-32; if(l[11]!=15||(l[0]&31)!=1||l[0]==0xE5) l=0;
        if(l&&l[1]=='.') continue;
        if(a&16){
            if(root&&*(const u32*)e==0x4D454741UL&&e[4]==' ') continue;      /* MEGA */
            if(nd<MAXD) DIRS[nd++]=e[26]|(u32)e[27]<<8|(u32)e[20]<<16|(u32)e[21]<<24; else full=1;
            continue;
        }
        for(k=0;k<7;k++) if(e[8]==ext3[k][0]&&e[9]==ext3[k][1]&&e[10]==ext3[k][2]) break;
        if(k==7) continue;
        if(ng>=MAXG||nend+272>NAMEND){ full=1; continue; }
        o=nend; dot=0;
#define L(x) if(!(a=l[x])) break; if((t=tab[a])){ if(t==1) dot=o; else *o++=t; }
        if(l) for(k=0;k<20;k++,l-=32){
            L(1) L(3) L(5) L(7) L(9) L(14) L(16) L(18) L(20) L(22) L(24) L(28) L(30)
            if(l[0]&0x40) break;
        }
        else for(k=0;k<8;k++) if((t=tab[e[k]])>1) *o++=t;
        if(dot) o=dot;
        { struct rec*r=REC+ng; r->lba=lba+(i>>4); r->idx=i&15; r->dir=0; r->name=(u32)nend; }
        ORD[ng]=ng; ng++;
        do *o++=0; while((u32)o&3);         /* completa com zeros: a ordenacao compara 4 letras por vez */
        nend=o;
    }
    return 0;
}
static u16 after(const u32*x,const u32*y){  /* nome x vem depois de y? */
    u32 a,b;
    do { a=*x++; b=*y++; } while(a==b&&(u8)a);
    return a>b;
}
#define NAME(g) ((const u32*)REC[g].name)
static void sort(void){                     /* intercalacao; trechos ja em ordem so sao copiados */
    u16*s=ORD,*d=HIT,*t; u32 w,i,m,e;
    for(w=1;w<ng;w<<=1){
        u16*o=d;
        for(i=0;i<ng;i=e){
            const u16*a,*b,*am,*be; const u32*x,*y;
            m=i+w; if(m>ng) m=ng;
            e=m+w; if(e>ng) e=ng;
            a=s+i; am=b=s+m; be=s+e;
            if(m<e&&after(NAME(am[-1]),NAME(*b))){
                x=NAME(*a); y=NAME(*b);
                for(;;)
                    if(after(x,y)){ *o++=*b++; if(b==be) break; y=NAME(*b); }
                    else { *o++=*a++; if(a==am) break; x=NAME(*a); }
            }
            while(a<am) *o++=*a++;
            while(b<be) *o++=*b++;
        }
        t=s; s=d; d=t;
    }
    if(s!=ORD) for(i=0;i<ng;i++) ORD[i]=s[i];
}
static u16 scan(void){                      /* 0 = pronto, 1 = erro de leitura, 2 = cancelado */
    u32 fs=V32(0xF019E), c, lba; u16 d, left, k, i, shown_n=0xFFFF, end; u32*b=(u32*)BUF;
    for(i=0;i<256;i++) TAB[i]=i=='.'?1:norm(i);
    ng=full=0; nend=NAMES; nd=1; DIRS[0]=0;
    for(d=0;d<nd;d++){
        c=DIRS[d]; end=0; for(i=0;i<TAIL/4;i++) b[i]=0;
        if(!c&&V16(fs+28)==1){ lba=V32(fs+4); left=32; }       /* raiz da FAT16: area fixa */
        else { if(!c) c=2; lba=clba(c); left=V16(fs+30); }
        for(;;){
            while(left&&!end){
                k=left<16?left:16;
                if((u8)os_disk(lba,BUF+TAIL,k)){ ng=0; return 1; }
                end=parse(lba,k<<4,!d);
                { const u32*f=(const u32*)(BUF+((u32)k<<9)); for(i=0;i<TAIL/4;i++) b[i]=f[i]; } lba+=k; left-=k;
                if(ng!=shown_n){ counter(ng); shown_n=ng; }
                if(PAD&B_B){ ng=0; return 2; }
            }
            if(end||!c) break;
            c=fatnext(c); if(c==1){ ng=0; return 1; }
            if(!c) break;
            lba=clba(c); left=V16(fs+30);
        }
    }
    sort();
    gsum=checksum();
    return 0;
}
static u16 has(const u8*n,const u8*w){
    u8 f=*w; const u8*a,*b;
    for(;*n;n++) if(*n==f){ for(a=n+1,b=w+1;*b&&*a==*b;a++,b++); if(!*b) return 1; }
    return 0;
}
/* procura; 0 se outro botao foi apertado antes de terminar */
static u16 find_games(void){
    const u16*src=hitok?HIT:ORD; u16 n=hitok?nhit:ng, i, k=0, nw=0, pass; const u8*w[MAXQ]; const u8*s; u8*p=words,*f=flat; u8 last=0;
    for(s=q;*s;s++){
        if(*s!=' '){ if(!last) w[nw++]=p; *f++=*s; *p++=*s; } else if(last) *p++=0;
        last=*s!=' ';
    }
    *p=0; *f=0; hitok=0; nhit=nres=0;
    if(!nw) return 1;
    for(i=0;i<n;i++){
        u16 g=src[i], j=0; s=(const u8*)REC[g].name;
        while(j<nw&&has(s,w[j])) j++;
        if(j==nw) HIT[k++]=g;
        if(poll()) return 0;
    }
    nhit=k; hitok=1;
    for(pass=0;pass<2;pass++) for(i=0;i<nhit;i++){
        const u8*a=(const u8*)REC[HIT[i]].name,*b=flat;
        while(*b&&*a==*b) a++,b++;
        if((*b!=0)==pass) RES[nres++]=HIT[i];
    }
    return 1;
}
static u16 key(void){                       /* espera um botao; as direcoes repetem */
    for(;;){
        if(poll()) return fila[qh++&7];
        if((held&15)&&(long)(FRAMES-rt)>=0){ rt=FRAMES+4; return held&15; }
    }
}
static void draw_key(u16 k,u16 on){
    char b[4]; b[0]=on?'[':' '; b[1]=keys[k]; b[2]=on?']':' '; b[3]=0;
    text(b,4+(k%10)*3,5+(k/10)*2,on?2:0);
}
static void draw_query(void){
    char b[MAXQ+2]; u16 i;
    for(i=0;i<MAXQ+1;i++) b[i]= i<qn?(q[i]>='a'?q[i]-32:q[i]): i==qn?'_':' ';
    b[i]=0; os_color(2); os_text(b,7,3,MAXQ+1);
}
static u16 draw_results(void){             /* 0 se parou no meio por causa de um botao */
    u16 i; os_hold(1);
    counter(qn?nres:ng); os_fill(0,0,13,40,SHOW);
    for(i=0;i<SHOW&&i<nres&&!poll();i++) if(!(u8)os_entry(REC+RES[i],BUF)) text((const char*)BUF+14,1,13+i,0);
    if(qn&&!nres) text(T("Nenhum jogo encontrado","No games found"),1,13,1);
    else if(!qn&&full) text(T("H\240 jogos demais: alguns ficaram fora","Too many games: some were left out"),1,13,1);
    os_hold(0);
    return i>=SHOW||i>=nres;
}
/* troca a lista do sistema por uma nossa, como se fosse uma pasta: B volta para a pasta de antes */
static void push_list(void){
    u32 l=V32(0xF01A2); u16 d=V16(0xF000A);
    if(V16(l)&&!V32(V32(l+0x6012)+4)) return;                  /* ja estamos em uma lista nossa */
    V32(0xF000C+((u32)d<<2))=V32(l+2);
    V16(0xF010C+((u32)d<<1))=V16(0xF0008);
    V16(0xF000A)=d+1;
}
static void put_list(u16 i,u32 lba,u16 idx){
    u32 l=V32(0xF01A2); struct rec*e=(struct rec*)(l+0x12)+i;
    e->lba=lba; e->name=0; e->idx=idx; e->dir=0; ((u32*)(l+0x6012))[i]=(u32)e;
}
static void end_list(u16 n){ V16(V32(0xF01A2))=n; V16(0xF0008)=0; V16(0xF547E)=0xFFFF; }
static u16 indexed(void){                   /* garante o indice; 0 = pronto */
    if(ng&&checksum()==gsum) return 0;
    text(T("Lendo os jogos do cart\243o...","Reading the games on the card..."),1,13,1); text(T("B cancela","B cancel"),1,25,0);
    return scan();
}
static void busca(void){
    u16 k,pos=0,i,dirty=0,r;
    held=PAD; qh=qt; backdrop(0xFFFF,0); os_plane(0xC000);
    os_hold(1); os_fill(0,0,0,40,28);
    text(T("Busca","Find"),1,3,0); os_hold(0);
    r=indexed();
    if(r==1){ text(T("Erro ao ler o cart\243o. Aperte B       ","Could not read the card. Press B     "),1,13,1); while(key()!=B_B); }
    if(r||!ng) goto fim;
    os_fill(0,0,13,40,1);
    qn=0; q[0]=0; hitok=0; nres=0;
    os_hold(1);
    for(i=0;i<36;i++) draw_key(i,!i);
    draw_query(); text(T("A digita B apaga C espa\253o START lista","A type  B delete  C space  START list"),1,25,0);
    draw_results();
    for(;;){
        if(dirty&&!poll()&&find_games()) dirty=!draw_results();
        k=key(); i=pos;
        if(k&B_S){
            if(dirty){ do qh=qt; while(!find_games()); dirty=0; draw_results(); }
            if(nres&&V16(0xF000A)<60){ push_list(); for(i=0;i<nres&&i<MAXL;i++) put_list(i,REC[RES[i]].lba,REC[RES[i]].idx); end_list(i); title=T("Busca","Search"); break; }
            continue;
        }
        if(k&B_B){
            if(!qn) break;
            q[--qn]=0; hitok=0; dirty=1;
        } else if(k&(B_A|B_C)){
            if(qn<MAXQ&&((k&B_A)||(qn&&q[qn-1]!=' '))){ q[qn++]=k&B_A?norm(keys[pos]):' '; q[qn]=0; dirty=1; }
        } else {
            if(k&B_R) pos= pos==35?30:pos%10==9?pos-9:pos+1;
            if(k&B_L) pos= pos==30?35:pos%10==0?pos+9:pos-1;
            if(k&B_D) pos= pos>=30?pos-30:pos>25?35:pos+10;
            if(k&B_U) pos= pos<6?pos+30:pos<10?35:pos-10;
            if(pos!=i){ os_hold(1); draw_key(i,0); draw_key(pos,1); os_hold(0); }
            continue;
        }
        draw_query();
    }
fim:
    while(PAD);
    os_hold(1); os_fill(0,0,0,40,28);
    V16(0xF547E)=0xFFFF;                    /* obriga o sistema a reler as linhas */
}
