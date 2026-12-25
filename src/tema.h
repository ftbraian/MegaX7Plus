/* Fundo, barra, icones e legenda. src/temas.bin fica em 0x39800 (TEMAS em tools/patch.py) no MEGAOS.bin e e usado ali mesmo:
 * essa area continua intacta quando o menu volta de um jogo. */
#define T_FILE ((const u32*)0x39800)
#define T_TILE 0x190
struct tema { u16 tiles, bar, icon[4], c0, c1, pal[14], win[3], map[28*40]; };
static const struct tema*tm=0;
static u16 barw=0, bary=0, tema=0;

static void vram(u32 cmd,const u16*s,u16 n);
static void theme_init(u16 n){
    u16 i; const u16*p;
    if(n>=*(const u16*)T_FILE) n=0;
    tema=n; tm=(const struct tema*)((u32)T_FILE+T_FILE[1+n]);
    p=(const u16*)(tm+1);
    for(i=0;i<tm->tiles;i++,p+=16){ u32 a=(u32)(T_TILE+i)*32; vram(0x40000000UL|(a&0x3FFF)<<16|a>>14,p,16); }
    p=(const u16*)(T_FILE+1+*(const u16*)T_FILE);              /* letras com acento: 0xA0 em diante */
    for(i=0;i<((const u16*)T_FILE)[1];i++,p+=16) vram(0x70000002UL+((u32)i*32<<16),p,16);
    vram(0xC0020000UL,tm->win,1); vram(0xC0060000UL,tm->win+1,2);  /* janelas: corpo; titulo e borda */
    vram(0xC0420000UL,tm->pal,14);                             /* paleta 2, cores 1 a 14 */
    vram(0xC01E0000UL,&tm->c0,1); vram(0xC03E0000UL,&tm->c1,1);/* textos cinza e amarelo */
}
static u16 back(u16 x,u16 y){ return y==bary&&x<barw?tm->bar:tm->map[y*40+x]; }
/* repoe o fundo inteiro; bar = linha da lista com a barra (0xFFFF = nenhuma), w = largura dela.
 * w = 0: tela so de texto; o desenho da direita da lugar a uma copia do lado esquerdo */
static void backdrop(u16 bar,u16 w){
    volatile u16*d=PLANE_B; const u16*s=tm->map; u16 x,y;
    bary=bar+Y0; barw=bar==0xFFFF?0:w;
    for(y=0;y<28;y++,d+=24,s+=40) for(x=0;x<40;x++) *d++=s[w||x<20||y<Y0||y>23?x:x<36?x-16:x-32];
    if(barw) for(d=PLANE_B+bary*64,x=0;x<barw;x++) *d++=tm->bar;
    DIRTY=1;
}
