/* Menu principal > Tema, sons e idioma: cima/baixo experimenta o tema na hora, A guarda no FAVORITO.DAT, B desiste.
 * Na linha dos sons, A liga e desliga; na do idioma, troca entre portugues e ingles. */
static const char*const tn[]={"MEGA X7 PLUS","Hedgehog","Kombat",T("Minha imagem","My picture")};
static u16 NT;                              /* 3, ou 4 com o TEMA.DAT no cartao */
static void theme_show(u16 n){              /* n = linha; NT = sons e NT+1 = idioma, que mantem o tema a mostra */
    u16 i,y; u32 t;
    if(n<NT&&n!=tema){ V16(VDPC)=0x8124; theme_init(n); }   /* apaga a tela durante a troca */
    os_hold(1); V16(0xF2D32)=0xC000; os_fill(0,0,0,40,28); backdrop(40); barra(L0+n*4+(n>=NT)*3,X0);
    text(T("Temas","Theme"),1,1,2);
    for(i=0;i<NT;i++) text(tn[i],2,4+i*2,i==n?2:0);
    y=L0+3+NT*4;
    texto(T("Sons:","Sounds:"),2,y,n==NT?2:0); texto(son?T("SIM","ON"):T("N\256O","OFF"),12,y,n==NT?2:1);
    texto(T("Idioma:","Language:"),2,y+4,n>NT?2:0); texto(T("Portugu\245s","English"),12,y+4,n>NT?2:1);
    rodape(n<NT?T("O desenho e as cores do menu.","Picture and colors of the menu."):n==NT?T("Sons ao mexer no menu.","Sounds when you move in the menu."):"Portugu\245s / English",0);
    legenda(n>=NT?T("A muda|B volta","A change|B back"):T("A usar este|B desistir","A use this|B cancel"),1,2);
    os_hold(0);
    for(t=FRAMES;FRAMES-t<3;);
    V16(VDPC)=0x8164;
}
static void keep(void){ if(!favok) message(nofile); else if(fav_save()) message(badsave); }
u16 theme_c(void){                          /* 1 = trocou: o menu fecha e a lista e desenhada de novo */
    u16 was=tema, n=was, k, antes=ling;
    NT=lookup("/MEGA/TEMA.DAT")?3:4;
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
