/* Sons do menu no PSG. vint_c roda a cada quadro, no fim da rotina de video do sistema: percebe os botoes em qualquer
 * tela do menu e toca as notas. Desligado (son=0) antes de abrir um jogo, para nao mexer no som dele. */
#define PSG (*(volatile u8*)0xC00011)
struct nota { u16 tom; u8 vol, n; };                       /* tom = 111861/Hz; vol 0 = mais alto, 15 = mudo; n = quadros */
static const struct nota s_anda[]={{120,8,1},{120,12,1},{0,0,0}}, s_sim[]={{107,7,2},{80,7,2},{80,11,2},{0,0,0}}, s_nao[]={{80,8,2},{120,8,2},{120,12,2},{0,0,0}};
static const struct nota*volatile sp=0; static volatile u16 son=0; static u16 sn=0, oldp=0; static volatile u16 novo=0;        /* novo = botoes apertados desde que alguem o zerou */
static void snd_off(void){ son=0; sp=0; PSG=0x9F; }
static void play(const struct nota*p){ sn=0; sp=p; }
void vint_c(void){
    u16 p=PAD, n=p&~oldp;
    oldp=p; novo|=n;
    if(!son) return;
    if(n) play(n&15?s_anda:n&0x10?s_nao:s_sim);
    if(!sp) return;
    if(sn){ sn--; return; }
    if(!sp->n){ PSG=0x9F; sp=0; return; }
    PSG=0x80|(sp->tom&15); PSG=sp->tom>>4; PSG=0x90|sp->vol;
    sn=sp->n-1; sp++;
}
