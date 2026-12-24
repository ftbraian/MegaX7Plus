/* Menu principal > Tema e som: cima/baixo experimenta o tema na hora, A guarda no FAVORITO.DAT, B desiste.
 * Na linha dos sons, A liga e desliga. */
static const char*const tn[]={"MEGA X7 PLUS","Hedgehog","Kombat"};
#define NT (sizeof(tn)/sizeof(*tn))
static void theme_show(u16 n){              /* n = linha; NT = sons, que mantem o tema a mostra */
    u16 i,y; u32 t;
    if(n<NT&&n!=tema){ V16(VDPC)=0x8124; theme_init(n); }   /* apaga a tela durante a troca */
    os_hold(1); V16(0xF2D32)=0xC000; os_fill(0,0,0,40,28); backdrop(n*2+2+(n==NT)*2,40);
    text("Tema e som",1,1,2);
    for(i=0;i<NT;i++){ y=Y0+2+i*2; text(tn[i],3,y,i==n?2:0); }
    text("Sons do menu:",3,Y0+4+NT*2,n==NT?2:0); text(son?"SIM":"N\256O",18,Y0+4+NT*2,n==NT?2:1);
    text("A",1,26,1); text(n==NT?"muda":"usar este",3,26,0); text("B",16,26,1); text(n==NT?"volta":"desistir",18,26,0);
    os_hold(0);
    for(t=FRAMES;FRAMES-t<3;);
    V16(VDPC)=0x8164;
}
static void keep(void){ if(!favok) message(nofile); else if(fav_save()) message(badsave); }
u16 theme_c(void){                          /* 1 = trocou: o menu fecha e a lista e desenhada de novo */
    u16 was=tema, n=was, k;
    for(;;){
        theme_show(n);
        while(PAD);
        while(!(k=PAD));
        if(k&B_U) n=n?n-1:NT;
        else if(k&B_D) n=n<NT?n+1:0;
        else if(k&B_B) break;
        else if(k&B_A){
            if(n<NT) break;
            if(son) snd_off(); else { son=1; play(s_sim); }
            if(favok) F_MUDO=!son;
            keep();
        }
    }
    while(PAD);
    if(k&B_B){ if(tema!=was) theme_show(was); return 0; }
    if(n==was) return 0;
    if(favok) F_TEMA=n;
    keep();
    V16(0xF547E)=0xFFFF;
    return 1;
}
