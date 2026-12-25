/* Ficha do jogo: foto, nome completo e dados, em /MEGA/FICHAS.DAT. Fica na janela que A abre, no lugar de "Ver em hexa",
 * que continua valendo para os arquivos que nao sao jogos. Formato em docs/sistema.md. */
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
extern u16 opn;
u32 opcoes_c(const u8*row){                 /* textos da janela; opn = quantos */
    static u32 t[4];
    opn=3;
    if(!game(row+14)) return 0x339E4;
    if(cheats(row+14)){ opn=4; t[3]=(u32)"Trapa\253as"; }
    t[0]=V32(0x339E4); t[1]=V32(0x339E8); t[2]=(u32)"Ficha do jogo";
    return (u32)t;
}
static void fname(const u8*s){              /* nome sem a extensao, em ate 2 linhas de 38 letras, quebrado em um espaco */
    char b[40]; const u8*e=s,*p; u16 i,n,y;
    for(p=s;*p;p++) if(*p=='.') e=p;
    for(y=3;y<5&&s<e;y++){
        n=e-s;
        if(n>38){ n=38; if(y==3) for(i=38;i>12;i--) if(s[i]==' '){ n=i; break; } }
        for(i=0;i<n;i++) b[i]=s[i];
        b[n]=0; text(b,1,y,0);
        s+=n; while(*s==' ') s++;
    }
}
u32 ficha_c(const u8*row){
    static const char*const lab[]={"Ano","G\245nero","Jogadores","Produtora","Editora"};
    u16 i,x,y,k; const u8*s=row+14; volatile u16*d; const u16*t=tmap;
    if(!game(s)) return GO_HEX;
    backdrop(0xFFFF,0); os_hold(1); V16(0xF2D32)=0xC000; os_fill(0,0,0,40,28);
    text("Ficha",1,1,2); fname(s);
    text("A",1,26,1); text("abre o jogo",3,26,0); text("B",16,26,1); text("volta",18,26,0);
    os_hold(0);
    state=0;                                /* a foto ocupa o lugar da capa na memoria de video: a lista le as capas de novo */
    want=hash(s); cur=want+1; tmap[0]=0;
    k=dat("/MEGA/FICHAS.DAT",0x4D444649UL,FSECT)?0xFFFF:pick();
    if(k!=0xFFFF&&image(k,FSECT,FH,FW)) k=0xFFFF;
    os_hold(1);
    if(k==0xFFFF){ text("Este jogo ainda n\243o tem ficha.",4,12,0); text("Busque as fichas no site do menu.",4,14,0); }
    else {
        if(BUF[58]){ for(d=PLANE_B+5*64+10,y=0;y<FH;y++,d+=64-FW) for(x=0;x<FW;x++) *d++=*t++; DIRTY=1; }
        else text("Sem foto",16,11,0);
        for(i=0,y=19;i<5;i++) if(BUF[FTXT+i*32]){ text(lab[i],1,y,1); text((const char*)BUF+FTXT+i*32,12,y,0); y++; }
    }
    os_hold(0);
    tmap[0]=0;
    while(PAD);
    while(!((k=PAD)&(B_A|B_B)));
    while(PAD);
    return k&B_A?GO_OPEN:GO_EXIT;
}
