/* Fundo, barra, icones e legenda. src/temas.bin fica em 0x39800 (TEMAS em tools/patch.py) no MEGAOS.bin e e usado ali mesmo:
 * essa area continua intacta quando o menu volta de um jogo. */
#define T_FILE ((const u32*)0x39800)
#define T_TILE 0x190
struct tema { u16 tiles, bar, icon[4], c0, c1, pal[14], win[3], map[28*40]; };
static const struct tema*tm=0;
static u16 tema=0;
/* Posicao vertical em meios blocos (y2): linhas de 12 pontos = 3 meios. Nas posicoes impares, cada letra usa dois blocos, o de cima
 * e o de baixo, feitos por theme_init a partir de MEIA. A barra da linha escolhida tem 12 pontos; onde ela cobre so parte de um
 * bloco, barra() desenha um bloco novo, com o fundo que estava ali. */
#define PAG  13                             /* linhas por pagina: o mesmo numero em tools/patch.py */
#define MEIA 0x410                          /* 120 letras x 2 */
#define BARRA 0x3C0                         /* 80 blocos, em rodizio */
#define ICO  0x20                           /* 4 icones x 2 */
#define PLANE_A ((volatile u16*)0xF2E38)
#define T_MAX (BARRA-T_TILE)                /* blocos de um tema */

static void vram(u32 cmd,const u16*s,u16 n);
/* tema com a imagem da pessoa, feito pelo site: /MEGA/TEMA.DAT = "MDTM", u16 1 e um tema no formato dos outros a partir do byte 512 */
#define T_MEU ((u8*)0xD4000)               /* ate 64 setores */
static u16 meu(void);
static void sobe(u16 t,const u16*s,u16 n){ u32 a=(u32)t*32; vram(0x40000000UL|(a&0x3FFF)<<16|a>>14,s,n); }
static void meia(u16 t,const u32*g){        /* um bloco, meio bloco abaixo */
    u32 b[16]; u16 i; for(i=0;i<16;i++) b[i]=i>3&&i<12?g[i-4]:0;
    sobe(t,(const u16*)b,32);
}
static void peca(u16 m,u32*o){              /* bloco do tema, com os espelhamentos do mapa */
    const u32*s=(const u32*)(tm+1)+(u32)((m&0x7FF)-T_TILE)*8; u16 i,k; u32 v,r;
    for(i=0;i<8;i++){
        v=s[m&0x1000?7-i:i];
        if(m&0x800){ for(r=0,k=0;k<8;k++){ r=r<<4|(v&15); v>>=4; } v=r; }
        o[i]=v;
    }
}
static void theme_init(u16 n){
    u16 i; const u16*p; u32 g[8];
    if(n>3||(n==3&&meu())) n=0;
    tema=n; tm=n==3?(const struct tema*)(T_MEU+512):(const struct tema*)((u32)T_FILE+T_FILE[1+n]);
    p=(const u16*)(tm+1);
    for(i=0;i<tm->tiles;i++,p+=16) sobe(T_TILE+i,p,16);
    p=(const u16*)(T_FILE+1+*(const u16*)T_FILE);              /* letras com acento: 0xA0 em diante */
    for(i=0;i<((const u16*)T_FILE)[1];i++,p+=16){ sobe(0x580+i,p,16); meia(MEIA+192+i*2,(const u32*)p); }
    for(i=0;i<96;i++) meia(MEIA+i*2,(const u32*)0x20690+i*8);
    for(i=0;i<4;i++){ peca(tm->icon[i],g); meia(ICO+i*2,g); }
    vram(0xC0020000UL,tm->win,1); vram(0xC0060000UL,tm->win+1,2);  /* janelas: corpo; titulo e borda */
    vram(0xC0420000UL,tm->pal,14);                             /* paleta 2, cores 1 a 14 */
    vram(0xC01E0000UL,&tm->c0,1); vram(0xC03E0000UL,&tm->c1,1);/* textos cinza e amarelo */
}
/* repoe o fundo inteiro. w = 0: tela so de texto; o desenho da direita da lugar a uma copia do lado esquerdo, ou a cor lisa
 * do alto no tema com a imagem da pessoa */
static void backdrop(u16 w){
    volatile u16*d=PLANE_B; const u16*s=tm->map; u16 x,y;
    for(y=0;y<28;y++,d+=64,s+=40){
        if(w||y<Y0||y>23){ volatile u32*e=(volatile u32*)d; const u32*f=(const u32*)s; for(x=4;x;x--){ *e++=*f++; *e++=*f++; *e++=*f++; *e++=*f++; *e++=*f++; } }
        else for(x=0;x<40;x++) d[x]=tema==3?tm->map[0]:s[x<20?x:x<36?x-16:x-32];
    }
    DIRTY=1;
}
static void barra(u16 y2,u16 w){            /* faixa de 12 pontos atras da linha de texto em y2, da esquerda ate a coluna w */
    static u16 vez=0; u16 a=y2*4-2, b=a+12, r, x, i, m, antes, novo_; volatile u16*d; u32 g[8], c[8];
    peca(tm->bar,c);
    for(r=a>>3;r<<3<b;r++){
        d=PLANE_B+r*64; antes=novo_=0;
        for(x=0;x<w;x++,d++){
            if(a<=r<<3&&b>=(r+1)<<3){ *d=tm->bar; continue; }
            m=*d;
            if(m!=antes){
                antes=m; peca(m,g);
                for(i=0;i<8;i++) if((r<<3)+i>=a&&(r<<3)+i<b) g[i]=c[0];
                novo_=0x4000|(BARRA+vez); sobe(BARRA+vez,(const u16*)g,16); if(++vez==80) vez=0;
            }
            *d=novo_;
        }
    }
    DIRTY=1;
}
static void text(const char*s,u16 x,u16 y,u16 color);
static void desce(u16 x,u16 y,u16 n){       /* o texto que acabou de ser escrito na linha y desce meio bloco */
    volatile u16*d=PLANE_A+y*64+x; u16 k,t;
    for(;n--;d++){ t=*d; k=(t&0x7FF)-0x500; if(k>=0x80) k-=0x20; if(k>119) k=0; t=(t&0xF800)+MEIA+k*2; d[0]=t; d[64]=t+1; }
}
static void texto(const char*s,u16 x,u16 y2,u16 color){
    u16 n; s=tr(s); text(s,x,y2>>1,color);
    for(n=0;s[n];n++);
    if(n>40-x) n=40-x;
    if(y2&1) desce(x,y2>>1,n);
}
/* nome para mostrar: sem a extensao (se corta), sem letras que o menu nao tem e com reticencias quando passa de max letras */
static u8 norm(u8 c);
static void curto(const char*s,char*o,u16 max,u16 corta){
    u16 i,n=0; u8 c; for(i=0;s[i];i++) if(corta&&s[i]=='.') n=i;
    if(!n) n=i;
    for(i=0;i<n&&i<max;i++){ c=s[i]; o[i]=!corta||c<126?c:c==126?'-':(c=norm(c))?c:'?'; }
    if(n>max) o[max-1]='\267';
    o[i]=0;
}
/* rodape: o nome inteiro, em uma linha. Se nao couber, gira() mostra um pedaco de cada vez */
#define GB ((char*)0xD1500)
static u16 gp=0; static u32 gt=0;
static void pinta(void){
    char b[40]; u16 n=38;
    if(GB[gp]&&gp) while(GB[gp]==' ') gp++;
    curto(GB+gp,b,38,0);
    if(b[37]=='\267'){ for(n=37;n>20&&GB[gp+n]!=' ';n--); if(n==20) n=37; b[n]='\267'; b[n+1]=0; }
    os_fill(0,0,24,40,2); texto(b,1,49,0);
    gp=b[n]&&n<38?gp+n:0; gt=FRAMES;
}
static void rodape(const char*s,u16 corta){ curto(tr(s),GB,250,corta); gp=0; pinta(); }
static void gira(void){
    u16 n; if(FRAMES-gt<150) return;
    for(n=0;n<39&&GB[n];n++);
    if(n==39){ os_hold(1); pinta(); os_hold(0); }
}
/* "A abre|B volta": o botao em amarelo, o resto em cinza */
static void legenda(const char*s,u16 x,u16 vao){
    char k[24]; u16 n,c=1; s=tr(s); os_fill(0,x,26,40-x,1);
    while(*s){
        for(n=0;*s&&*s!='|'&&(c!=1||*s!=' ');) k[n++]=*s++;
        k[n]=0; text(k,x,26,c); x+=n;
        if(*s=='|'){ s++; x+=vao; c=1; } else c=0;
    }
}
