/* Menu principal > Sobre: instrucoes de uso. A mostra a tela original, com os creditos e os dados do cartucho. */
#define os_about ((void(*)(void))0x2B5BE)
struct ajuda { u8 y, tipo; const char*k,*d; };             /* tipo 0 = titulo, 1 = botao e explicacao, 2 e 3 = legenda */
static const struct ajuda aj[]={
    {1,0,"Como usar",""},
    {3,0,"Na lista",""},
    {4,1,"Cima/baixo","escolhe; segure para rolar"},
    {5,1,"Esq./dir.","muda a p\240gina"},
    {6,1,"A","abre pasta, jogo ou ficha"},
    {7,1,"B","volta"},
    {8,1,"C","menu principal"},
    {9,1,"START","abre o \252ltimo jogo"},
    {11,0,"Segurando o bot\243o",""},
    {12,1,"A","marca ou tira favorito (*)"},
    {13,1,"B","mostra os favoritos"},
    {14,1,"C","busca em todo o cart\243o"},
    {15,1,"START","lista os \252ltimos 21 jogos"},
    {17,0,"Na busca",""},
    {18,1,"A","digita a letra"},
    {19,1,"B","apaga; sem letras, sai"},
    {20,1,"C","espa\253o"},
    {21,1,"START","mostra a lista"},
    {23,1,"No jogo","L+R+baixo+START abre menu"},
    {26,2,"A","cr\244ditos"},
    {26,3,"B","volta"},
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
