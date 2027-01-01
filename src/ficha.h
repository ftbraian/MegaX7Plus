/* Ficha do jogo: foto, nome completo e dados, em /MEGA/FICHAS.DAT. Nos arquivos que
 * nao sao jogos, A abre a janela original. Formato em docs/sistema.md. */
#define FW 20
#define FH 14
#define FSECT 19
#define FTXT 344                            /* 5 textos de 32 bytes */
#define GO_HEX  0
#define GO_OPEN 0x2BB20                     /* item 0 da janela: abre o jogo */
#define GO_EXIT 0x2BB4A                     /* fecha a janela e volta para a lista */
static u16 game(const u8*s){                /* pela extensao */
    const u8*dot=0; u16 i,k; u8 c;
    for(;*s;s++) if(*s=='.') dot=s;
    if(!dot) return 0;
    for(k=0;k<7;k++){
        for(s=dot+1,i=0;i<3;i++){ c=*s?*s++:' '; if(c>='a'&&c<='z') c-=32; if(c!=(u8)ext3[k][i]) break; }
        if(i==3&&!*s) return 1;
    }
    return 0;
}
static u16 cheats(const u8*s);
#define TMAX 128
#define T_N   (((const u16*)BUF)[0])
static u32 tsec=0;                          /* onde estao as trapacas do jogo */
/* o FICHAS.DAT vem em portugues: em ingles, troca o genero e "ate 2". O que nao esta aqui e igual nos dois idiomas */
static const char*const gen[]={T("A\253\243o","Action"),T("Esportes","Sports"),T("Plataforma","Platform"),T("Corrida","Racing"),T("Tiro","Shooter"),T("Navinha","Shoot 'em up"),T("Estrat\244gia","Strategy"),T("Aventura","Adventure"),T("Luta","Fighting"),T("Briga de rua","Beat 'em up"),T("Quebra-cabe\253a","Puzzle"),T("Simula\253\243o","Simulation"),T("Tabuleiro","Board game"),T("Colet\242nea","Compilation"),T("Educativo","Educational"),T("Variado","Various"),T("Tiro com pistola","Light gun"),T("Cassino","Casino"),T("Ca\253a e pesca","Hunting and fishing"),T("Perguntas","Quiz"),T("M\252sica e dan\253a","Music and dance")};
static void campo(u16 i,const char*s,u16 y){
    u16 k,n;
    if(ling&&i==1) for(k=0;k<sizeof(gen)/sizeof(*gen);k++){ for(n=0;s[n]&&s[n]==gen[k][n+1];n++); if(s[n]==gen[k][n+1]){ s=gen[k]; break; } }
    if(ling&&i==2&&*s=='a'){ texto("up to",12,y,0); texto(s+3,17,y,0); return; }
    texto(s,12,y,0);
}
/* A em um jogo abre a ficha, com as acoes a esquerda e a foto a direita. A de novo, ou START, joga. */
#define FX 19
#define FY 4
static u16 fav_at_row(const u8*row){ return fav_find(*(u32*)(row+8),*(u16*)(row+12))!=0xFFFF; }
static u16 ton_n(u32 h);
u32 trapaca_c(const u8*row);
static VELHO void acoes(const u8*row,u16 sel,u16 nt){
    u16 i; char b[6], *p; const u16*m=tm->map+4*40;
    os_hold(1);
    for(i=0;i<FX-1;i++){ u16 y; for(y=3;y<10;y++) PLANE_B[y*64+i]=tema==3?tm->map[0]:(m-40)[(y-3)*40+i]; }
    barra(8+sel*4,FX-1);
    os_fill(0,0,4,FX-1,5);
    text(T("Jogar","Play"),2,4,sel?0:2);
    text(T("Favorito:","Favorite:"),2,6,sel==1?2:0); text(fav_at_row(row)?T("SIM","YES"):T("N\256O","NO"),12,6,1);
    if(nt){
        text(T("Trapa\253as:","Cheats:"),2,8,sel==2?2:0);
        number(ton_n(hash(row+14)),b); for(p=b;*p==' ';p++); text(p,12,8,1); for(i=12;*p;p++) i++;
        text("/",i,8,1); number(nt,b); for(p=b;*p==' ';p++); text(p,i+1,8,1);
    }
    os_hold(0); DIRTY=1;
}
VELHO u32 ficha_c(const u8*row){
    static const char*const lab[]={T("Ano","Year"),T("G\245nero","Genre"),T("Jogadores","Players"),T("Produtora","Developer"),T("Editora","Publisher")};
    u16 i,x,y,k,sel=0,nt,lido; const u8*s=row+14; volatile u16*d; const u16*t; u32 r;
    if(!game(s)) return GO_HEX;
de_novo:
    backdrop(0); os_hold(1); V16(0xF2D32)=0xC000; os_fill(0,0,0,40,28);
    text(T("Ficha","Info"),1,1,2); rodape((const char*)s,1);
    legenda(T("A escolhe|B volta|START joga","A select|B back|START play"),1,2);
    os_hold(0); acoes(row,sel,0);
    while(PAD);
    novo=0; lido=0;                         /* os toques feitos durante a leitura do cartao nao se perdem: vint_c os anota em novo */
    state=0;                                /* a foto ocupa o lugar da capa na memoria de video: a lista le as capas de novo */
    nt=0; if(cheats(s)&&!rd(tsec,BUF,1)) nt=T_N;
    if(nt) acoes(row,sel,nt);
    for(;;){
        if(!novo&&!lido){
            lido=1; want=hash(s); cur=want+1; tmap[0]=0; t=tmap;
            k=dat("/MEGA/FICHAS.DAT",0x4D444649UL,FSECT)?0xFFFF:pick();
            if(k!=0xFFFF&&image(k,FSECT,FH,FW)) k=0xFFFF;
            os_hold(1);
            if(k==0xFFFF){ text(T("Este jogo ainda n\243o tem ficha.","This game has no info yet."),2,13,0); text(T("Busque as fichas no site do menu.","Get the info on the menu website."),2,15,0); }
            else {
                if(BUF[58]){ for(d=PLANE_B+FY*64+FX,y=0;y<FH;y++,d+=64-FW) for(x=0;x<FW;x++) *d++=*t++; DIRTY=1; }
                else text(T("Sem foto","No photo"),25,10,0);
                for(i=0;i<5;i++) if(BUF[FTXT+i*32]){ static const u8 fy[]={23,37,26,40,43}; texto(lab[i],2,fy[i],1); campo(i,(const char*)BUF+FTXT+i*32,fy[i]); }
            }
            os_hold(0);
            tmap[0]=0;
        }
        while(!(k=novo)) gira();
        novo=0;
        if(k&B_S){ r=GO_OPEN; break; }
        if(k&B_B){ r=GO_EXIT; break; }
        x=nt?2:1;
        if(k&B_U) sel=sel?sel-1:x;
        else if(k&B_D) sel=sel<x?sel+1:0;
        else if(k&B_A){
            if(!sel){ r=GO_OPEN; break; }
            if(sel==2){ if(trapaca_c(row)==GO_OPEN) return GO_OPEN; goto de_novo; }
            if(!favok) message(nofile);
            else if(fav_toggle(row)) message(T("Limite de 252 favoritos","Limit of 252 favorites"));
            else if(fav_save()) message(badsave);
            else goto mostra;
            goto de_novo;
        } else continue;
mostra:
        acoes(row,sel,nt);
    }
    while(PAD);
    return r;
}
