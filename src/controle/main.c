/* Teste de controle do MEGA X7 Plus. Mostra os dois controles; cada botao fica vermelho apertado e verde depois de funcionar.
 * Desenhos, letras e textos: tools/controle.py. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned long u32;
#include "dados.h"
#define VDPC (*(volatile u16*)0xC00004)
#define VDPL (*(volatile u32*)0xC00004)
#define VDPD (*(volatile u16*)0xC00000)
#define VRAM(a) (0x40000000UL|((u32)((a)&0x3FFF)<<16)|((a)>>14))
#define PLANO 0xC000
static void espera(u16 n){ while(n--) asm volatile("nop"); }
static void quadro(void){ while(VDPC&8); while(!(VDPC&8)); }
static void poe(const u16*t,u16 x,u16 y,u16 pal){ VDPL=VRAM((u32)PLANO+(y*64+x)*2); for(;*t!=0xFFFF;t++) VDPD=*t|pal; }
/* 8 leituras alternando TH. Devolve 0 = vazia, 1 = 3 botoes, 2 = 6 botoes; em b, 1 = apertado, na ordem U D L R B C A S Z Y X M */
static u16 le(volatile u8*d,u16*b){
    u8 r[8]; u16 i, v;
    d[6]=0x40;
    for(i=0;i<8;i++){ *d=i&1?0:0x40; espera(8); r[i]=*d; }
    *d=0x40;
    *b=0;
    if(r[1]&0x0C) return 0;                  /* com TH baixo, todo controle puxa estas duas linhas */
    v=(r[0]&0x3F)|(r[1]&0x30)<<2;
    if((r[5]&15)) { *b=~v&0xFF; return 1; }  /* na sexta leitura, so o de 6 botoes responde 0 */
    *b=~(v|(r[6]&15)<<8)&0xFFF; return 2;
}
/* leitura simples, de 3 botoes. Com baixo e START apertados so se usa esta: o cartucho observa as leituras para abrir o menu dentro do
 * jogo, e a parte extra do controle de 6 botoes mostra baixo como solto */
static u16 le3(volatile u8*d){ u16 a; *d=0; espera(8); a=(*d&0x30)<<2; *d=0x40; espera(8); return ~(a|(*d&0x3F))&0xFF; }
static u16 foi[2], era[2], tipo[2], cand[2], conta[2];
static void desenha(u16 p,u16 b){
    u16 x,y,i=0,t=tipo[p], k=t==2?3:0, pal=t?0x2000:0x4000;
    for(y=0;y<AL;y++){
        VDPL=VRAM((u32)PLANO+((y+8)*64+(p?21:0))*2);
        for(x=0;x<LA;x++,i++){ u16 o=dono[i], e=o<12?b>>o&1?1:foi[p]>>o&1?2:0:0; VDPD=mapas[k+e][i]|pal; }
    }
}
static void situacao(u16 p){
    u16 x=p?26:5, t=tipo[p], f=~foi[p]&(t==2?0xFFF:0xFF), n=0;
    poe(t==2?t_N2:t?t_N1:t_N0,x,6,0);
    for(;f;f>>=1) n+=f&1;
    if(!t) poe(t_NADA,x,20,0);
    else if(!n) poe(t_OK,x,20,0x6000);
    else { poe(t_FALTA,x,20,0); VDPL=VRAM((u32)PLANO+(20*64+x+7)*2); if(n>9) VDPD=DIG0+1; VDPD=DIG0+(n>9?n-10:n); if(n<10) VDPD=0; }
}
void principal(void){
    static const u8 r[]={4,0x04,PLANO>>10,0,7,0x78,0,0,0,0,0xFF,0,0x81,0x3C,0,2,1,0,0};
    u16 i,j,p,b,t;
    for(i=0;i<sizeof r;i++) VDPC=0x8000|i<<8|r[i];
    VDPL=VRAM(0); for(i=0;i<32768U;i++) VDPD=0;
    VDPL=0x40000010UL; VDPD=0; VDPD=0;
    VDPL=VRAM(0); for(i=0;i<NB;i++) for(j=0;j<8;j++){ VDPD=blocos[i][j]>>16; VDPD=blocos[i][j]; }
    VDPL=0xC0000000UL; for(i=0;i<64;i++) VDPD=cores[i];
    poe(t_TIT,(40-L_TIT)/2,2,0x6000); poe(t_P1,5,4,0x6000); poe(t_P2,26,4,0x6000);
    poe(t_AJ1,(40-L_AJ1)/2,22,0); poe(t_AJ2,2,24,0); poe(t_AJ3,38-L_AJ3,24,0); poe(t_SAI,(40-L_SAI)/2,26,0x6000);
    for(p=0;p<2;p++){ desenha(p,0); situacao(p); }
    VDPC=0x8164;                             /* imagem e interrupcao de video: o cartucho abre o menu dentro do jogo por ela */
    asm volatile("move.w #0x2500,%sr");
    for(;;){
        quadro();
        for(p=0;p<2;p++) if(era[p]&0x8000){ era[p]&=0x7FFF; desenha(p,era[p]); situacao(p); }
        espera(4000);                        /* o menu dentro do jogo tambem le o controle neste quadro: espera o de 6 botoes recomecar a conta */
        for(p=0;p<2;p++){
            if((era[p]&0x82)==0x82){ t=tipo[p]; b=le3((volatile u8*)(p?0xA10005:0xA10003)); }
            else t=le((volatile u8*)(p?0xA10005:0xA10003),&b);
            if(t!=tipo[p]){                  /* so troca depois de 10 leituras iguais */
                if(t!=cand[p]){ cand[p]=t; conta[p]=0; }
                if(++conta[p]<10) continue;
                tipo[p]=t; foi[p]=0; era[p]=0x8000;
                continue;
            }
            conta[p]=0;
            if(b!=(era[p]&0x7FFF)){ foi[p]|=b; era[p]=b|0x8000; }
        }
    }
}
