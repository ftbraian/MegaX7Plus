/* Menu principal > Sobre: instrucoes de uso. A mostra a tela original, com os creditos e os dados do cartucho. */
#define os_about ((void(*)(void))0x2B5BE)
struct ajuda { u8 y, tipo; const char*k,*d; };             /* tipo 0 = titulo, 1 = botao e explicacao, 2 e 3 = legenda */
static const struct ajuda aj[]={
    {1,0,T("Como usar","How to use"),""},
    {3,0,T("Na lista","In the list"),""},
    {4,1,T("Cima/baixo","Up/down"),T("escolhe; segure para rolar","choose; hold to scroll")},
    {5,1,T("Esq./dir.","Left/right"),T("muda a p\240gina","change page")},
    {6,1,"A",T("abre, ficha ou trapa\253as","open, info or cheats")},
    {7,1,"B",T("volta","back")},
    {8,1,"C",T("menu principal","main menu")},
    {9,1,"START",T("abre o \252ltimo jogo","open the last game")},
    {11,0,T("Segurando o bot\243o","Holding the button"),""},
    {12,1,"A",T("marca ou tira favorito (*)","add or remove favorite (*)")},
    {13,1,"B",T("mostra os favoritos","show favorites")},
    {14,1,"C",T("busca em todo o cart\243o","search the whole card")},
    {15,1,"START",T("lista os \252ltimos 21 jogos","list the last 21 games")},
    {17,0,T("Na busca","In the search"),""},
    {18,1,"A",T("digita a letra","type the letter")},
    {19,1,"B",T("apaga; sem letras, sai","delete; if empty, exit")},
    {20,1,"C",T("espa\253o","space")},
    {21,1,"START",T("mostra a lista","show the list")},
    {23,1,T("No jogo","In a game"),T("baixo + START: abre menu","down + START: opens menu")},
    {24,1,T("Idioma","Language"),T("em C > Tema e som","in C > Theme and sound")},
    {26,2,"A",T("cr\244ditos","credits")},
    {26,3,"B",T("volta","back")},
};
void about_c(void){
    static const u8 kx[]={1,2,1,14}, dx[]={0,13,3,16};
    u16 i,k;
    for(;;){
        backdrop(0xFFFF,0); os_hold(1); V16(0xF2D32)=0xC000; os_fill(0,0,0,40,28);
        for(i=0;i<sizeof(aj)/sizeof(*aj);i++){
            const struct ajuda*a=aj+i;
            text(a->k,kx[a->tipo],a->y,a->tipo?1:2);
            if(*a->d) text(a->d,dx[a->tipo],a->y,0);
        }
        os_hold(0);
        while(PAD);
        while(!(k=PAD));
        while(PAD);
        if(!(k&B_A)) return;
        os_about();
        while(PAD);
    }
}
