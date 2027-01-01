/* Menu principal (C na lista), no lugar do original. Favoritos, recentes, busca e ultimo jogo fazem o mesmo que os atalhos da
 * lista: menu_c deixa em pend o botao que a pessoa teria segurado, e idle_c age quando a lista volta. */
#define os_opcoes ((u32(*)(void))0x2CA80)   /* telas do sistema; valor diferente de 0 = erro */
#define os_info   ((void(*)(void))0x2B07E)          /* nao devolve nada */
#define os_cd     ((u32(*)(void))0x2D926)
static const struct { const char*n,*d; } mi[]={
    {T("Favoritos","Favorites"),T("Jogos marcados. Atalho: segure B","Games you marked. Shortcut: hold B")},
    {T("Jogos recentes","Recent games"),T("\265ltimos 21 jogos. Atalho: segure START","Last 21 games. Shortcut: hold START")},
    {T("Buscar jogo","Find a game"),T("Procura pelo nome. Atalho: segure C","Searches by name. Shortcut: hold C")},
    {T("Abrir o \252ltimo jogo","Open the last game"),T("O mais recente. Atalho: START","The most recent. Shortcut: START")},
    {T("Op\253\251es dos jogos","Game options"),T("Regi\243o, menu no jogo e Reset.","Region, in-game menu and Reset.")},
    {T("Tema, sons e idioma","Theme, sounds, etc."),T("A apar\245ncia e a l\246ngua do menu.","Look, sounds and language.")},
    {T("Como usar","How to use"),T("Todos os bot\251es, e os cr\244ditos.","Every button, and the credits.")},
    {T("Dados do cartucho","Cartridge info"),T("Vers\251es do sistema e do console.","System and console versions.")},
    {T("Rodar CD","Run CD"),T("Abre o jogo que est\240 no Sega CD.","Starts the game in the Sega CD.")},
};
VELHO u32 menu_c(void){
    u16 at,i,k,n=V16(0xF3D2C)==0xFFFF?8:9; u32 r;       /* 0xFFFF: sem Sega CD ligado */
    for(at=0;;){
        os_hold(1); V16(0xF2D32)=0xC000; os_fill(0,0,0,40,28); backdrop(40); barra(L0+at*4,X0);
        text("Menu",1,1,2);
        for(i=0;i<n;i++) text(mi[i].n,2,4+i*2,i==at?2:0);
        rodape(mi[at].d,0); legenda(T("A escolhe|B volta","A select|B back"),1,2);
        os_hold(0);
        while(PAD);
        novo=0;
        while(!(k=novo));
        r=0;
        if(k&B_U) at=at?at-1:n-1;
        else if(k&B_D) at=at+1<n?at+1:0;
        else if(k&(B_B|B_C)) break;
        else if(k&B_A){
            while(PAD);
            if(at<4){ pend=at==0?B_B:at==1?B_S:at==2?B_C:B_A; break; }
            if(at==4) r=os_opcoes(); else if(at==5) theme_c(); else if(at==6) about_c(); else if(at==7) os_info(); else r=os_cd();
            if((u16)r) return r;
        }
    }
    while(PAD);
    V16(0xF547E)=0xFFFF;
    return 0;
}
