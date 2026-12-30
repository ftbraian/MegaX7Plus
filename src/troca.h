/* Menu principal > Tema e som: cima/baixo experimenta o tema na hora, A guarda no FAVORITO.DAT, B desiste.
 * Na linha dos sons, A liga e desliga; na do idioma, troca entre portugues e ingles. */
static const char*const tn[]={"MEGA X7 PLUS","Hedgehog","Kombat"};
#define NT (sizeof(tn)/sizeof(*tn))
static void theme_show(u16 n){              /* n = linha; NT = sons e NT+1 = idioma, que mantem o tema a mostra */
    u16 i,y; u32 t;
    if(n<NT&&n!=tema){ V16(VDPC)=0x8124; theme_init(n); }   /* apaga a tela durante a troca */
    os_hold(1); V16(0xF2D32)=0xC000; os_fill(0,0,0,40,28); backdrop(n*2+2+(n>=NT)*2,40);
    text(T("Tema e som","Theme"),1,1,2);
    for(i=0;i<NT;i++){ y=Y0+2+i*2; text(tn[i],3,y,i==n?2:0); }
    y=Y0+4+NT*2;
    text(T("Sons do menu:","Menu sounds:"),3,y,n==NT?2:0); text(son?T("SIM","ON"):T("N\256O","OFF"),20,y,n==NT?2:1);
    text(T("Idioma/Language:","Language/Idioma:"),3,y+2,n>NT?2:0); text(T("Portugu\245s","English"),20,y+2,n>NT?2:1);
    text("A",1,26,1); text(n>=NT?T("muda","change"):T("usar este","use this"),3,26,0); text("B",16,26,1); text(n>=NT?T("volta","back"):T("desistir","cancel"),18,26,0);
    os_hold(0);
    for(t=FRAMES;FRAMES-t<3;);
    V16(VDPC)=0x8164;
}
static void keep(void){ if(!favok) message(nofile); else if(fav_save()) message(badsave); }
u16 theme_c(void){                          /* 1 = trocou: o menu fecha e a lista e desenhada de novo */
    u16 was=tema, n=was, k, antes=ling;
    for(;;){
        theme_show(n);
        while(PAD);
        while(!(k=PAD));
        if(k&B_U) n=n?n-1:NT+1;
        else if(k&B_D) n=n<=NT?n+1:0;
        else if(k&B_B) break;
        else if(k&B_A){
            if(n<NT) break;
            if(n>NT) idioma(!ling);
            else if(son) snd_off(); else { son=1; play(s_sim); }
            if(favok){ F_MUDO=!son; F_LING=ling; }
            keep();
        }
    }
    while(PAD);
    if(k&B_B){ if(tema!=was) theme_show(was); n=was; }
    if(n!=was){ if(favok) F_TEMA=n; keep(); }
    else if(ling==antes) return 0;           /* com outro idioma, o menu aberto por baixo ainda esta no antigo: fecha */
    V16(0xF547E)=0xFFFF;
    return 1;
}
