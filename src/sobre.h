/* Menu principal > Como usar: duas paginas. A passa para a outra e, na segunda, mostra a tela original, com os creditos. */
#define os_about ((void(*)(void))0x2B5BE)
struct ajuda { u8 x, y, c; const char*s; };                /* coluna, linha em meios blocos, cor */
static const struct ajuda aj1[]={
    {2,8,2,T("Na lista","In the list")},{13,8,2,T("toque","tap")},{25,8,2,T("segure","hold")},
    {2,12,1,T("Cima/baixo","Up/down")},{13,12,0,T("escolhe","choose")},{25,12,0,T("rola r\240pido","scroll fast")},
    {2,16,1,T("Esq./dir.","Left/right")},{13,16,0,T("p\240gina","page")},
    {2,20,1,"A"},{13,20,0,T("abre","open")},{25,20,0,T("favorito","favorite")},
    {2,24,1,"B"},{13,24,0,T("volta","back")},{25,24,0,T("favoritos","favorites")},
    {2,28,1,"C"},{13,28,0,"menu"},{25,28,0,T("busca","search")},
    {2,32,1,"START"},{13,32,0,T("\252ltimo","last game")},{25,32,0,T("recentes","recent games")},
    {2,39,2,T("No jogo","In a game")},{13,39,0,T("baixo + START: menu","down + START: menu")},{0}
}, aj2[]={
    {2,8,2,T("Na busca","In the search")},
    {2,12,1,"A"},{13,12,0,T("digita a letra","type the letter")},
    {2,16,1,"B"},{13,16,0,T("apaga; sem letras, sai","delete; if empty, exit")},
    {2,20,1,"C"},{13,20,0,T("espa\253o","space")},
    {2,24,1,"START"},{13,24,0,T("mostra a lista","show the list")},
    {2,31,2,T("Na ficha","Game page")},{13,31,0,T("A de novo joga","A again plays")},
    {2,39,2,T("Idioma","Language")},{13,39,0,T("C > Tema, sons e idioma","C > Theme, sounds, etc.")},{0}
};
VELHO void about_c(void){
    u16 k,p=0; const struct ajuda*a;
    for(;;){
        backdrop(0); os_hold(1); V16(0xF2D32)=0xC000; os_fill(0,0,0,40,28);
        text(T("Como usar","How to use"),1,1,2); text(p?"2/2":"1/2",36,1,0);
        for(a=p?aj2:aj1;a->x;a++) texto(a->s,a->x,a->y,a->c);
        legenda(p?T("A cr\244ditos|B volta","A credits|B back"):T("A mais|B volta","A more|B back"),1,2);
        os_hold(0);
        while(PAD);
        while(!(k=PAD));
        while(PAD);
        if(!(k&B_A)) return;
        if(p){ os_about(); while(PAD); }
        p^=1;
    }
}
