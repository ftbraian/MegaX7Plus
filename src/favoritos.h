/* Favoritos e jogados recentemente, em /MEGA/FAVORITO.DAT.
 * O arquivo ja existe no cartao, com 16 setores marcados com "MDFV": nada e criado nem muda de tamanho.
 * Sao duas copias de 8 setores, gravadas alternadamente; vale a de numero maior com a soma certa.
 * Setor 0 da copia: marca, numero, favoritos, recentes, soma, tema, sem som, ingles. Setor 1: recentes. Setores 2 a 7: favoritos. */
#define os_write ((u32(*)(u32,const void*))0x24424)            /* grava UM setor */
#define TAG    0x4D444656UL
#define PERS   42                     /* jogos por setor */
#define MAXF   252
#define MAXR   21                     /* uma pagina */
struct item { u32 lba; u16 idx, zero; u32 key; };              /* onde esta o jogo + nome resumido, para conferir */
#define F ((u32*)0xD0000)              /* memoria livre, zerada ao ligar */
#define F_SEQ  F[1]
#define F_NF   (((u16*)F)[4])
#define F_NR   (((u16*)F)[5])
#define F_SUM  F[3]
#define F_MUDO F[5]                   /* 1 = sons do menu desligados */
#define F_LING F[6]                   /* 1 = menu em ingles; 0 tambem nos arquivos de antes da 1.5 */
#define F_TEMA F[4]                   /* 0 = MEGA X7 PLUS, tambem nos arquivos de antes dos temas */
static u16 again, cand;
static u32 flba[16]; static u16 favok=0, slot=0, ver=0;

static struct item*rec_at(u16 i){ return (struct item*)(F+129)+i; }
static struct item*fav_at(u16 i){ return (struct item*)(F+257+(u32)(i/PERS)*128)+i%PERS; }
static u32 nkey(const u8*s){                /* resumo do nome sem extensao; serve tambem para os nomes do indice */
    const u8*p,*dot=0; u32 h=0x811C9DC5UL; u8 c;
    for(p=s;*p;p++) if(*p=='.') dot=p;
    if(!dot) dot=p;
    for(;s<dot;s++) if((c=norm(*s))){ h^=c; h=(h<<24)+(h<<8)+(h<<7)+(h<<4)+(h<<1)+h; }
    return h;
}
static u32 fsum(void){
    u32 s=0x4D37,keep=F_SUM; u16 i; F_SUM=0;
    for(i=0;i<1024;i++) s=(s<<1)+(s>>31)+F[i];
    F_SUM=keep; return s;
}
static void fclear(void){ u16 i; for(i=0;i<1024;i++) F[i]=i&127?0:TAG; }
static u16 fread(u16 n){                    /* 1 = copia n valida em F */
    u16 i,k; u32*d=F;
    for(i=0;i<8;i++){                       /* os_disk so aceita destino multiplo de 512, e F nao e */
        if((u8)os_disk(flba[n*8+i],BUF,1)||*(u32*)BUF!=TAG) return 0;
        for(k=0;k<128;k++) *d++=((u32*)BUF)[k];
    }
    return F_SUM==fsum()&&F_NF<=MAXF&&F_NR<=MAXR;
}
/* o arquivo acabou de ser aberto pelo sistema: guarda onde esta cada setor e le a copia mais nova */
static void fav_open(void){
    u32 st=V32(0xF0196), c=V32(st+4), a; u16 s=0,k,spc=V16(V32(0xF019E)+30); u32 n0;
    if(V32(st+8)!=16) return;
    while(s<16){
        if(c<2) return;
        a=clba(c); for(k=0;k<spc&&s<16;k++) flba[s++]=a+k;
        c=fatnext(c);
    }
    for(s=0;s<16;s++) if((u8)os_disk(flba[s],BUF,1)||*(u32*)BUF!=TAG) return;
    n0=fread(0)?F_SEQ:0; slot=0;
    if(fread(1)&&F_SEQ>n0) slot=1;
    else if(!n0||!fread(0)){ fclear(); slot=1; }
    favok=1; ver++;
}
static u16 fav_save(void){                  /* 0 = gravado e conferido */
    u16 n=slot^1, i, k, s; const u32*b=(const u32*)BUF;
    if(!favok) return 1;
    for(i=0;i<8;i++) if(F[i*128]!=TAG) return 1;            /* memoria estragada: nao grava */
    F_SEQ++; F_SUM=fsum();
    for(i=1;i<=8;i++){                      /* o setor 0, que valida a copia, vai por ultimo */
        u32 a; s=i&7; a=flba[n*8+s];
        if((u8)os_disk(a,BUF,1)||b[0]!=TAG) goto erro;          /* so grava em cima de um setor nosso */
        if((u8)os_write(a,F+s*128)||(u8)os_disk(a,BUF,1)) goto erro;
        for(k=0;k<128;k++) if(b[k]!=F[s*128+k]) goto erro;
    }
    slot=n; return 0;
erro:
    return 1;
}
static u16 fav_find(u32 lba,u16 idx){       /* posicao, ou 0xFFFF */
    u16 i;
    for(i=0;i<F_NF;i++){ struct item*p=fav_at(i); if(p->lba==lba&&p->idx==idx) return i; }
    return 0xFFFF;
}
static u16 fav_toggle(const u8*row){
    u16 i=fav_find(*(u32*)(row+8),*(u16*)(row+12)), n=F_NF; struct item*p;
    if(i!=0xFFFF){ for(;i+1<n;i++) *fav_at(i)=*fav_at(i+1); p=fav_at(n-1); p->lba=p->key=0; p->idx=0; F_NF=n-1; }
    else {
        if(n>=MAXF) return 1;
        p=fav_at(n); p->lba=*(u32*)(row+8); p->idx=*(u16*)(row+12); p->zero=0; p->key=nkey(row+14); F_NF=n+1;
    }
    ver++; return 0;
}
static void tapply(const u8*name);
/* chamado quando um jogo vai ser aberto: vai para o topo dos recentes */
void launch_c(void){
    const u8*row=(const u8*)V32(0xF3D1C)+0x7C; u32 lba=*(u32*)(row+8), key; u16 idx=*(u16*)(row+12), i, n=F_NR;
    snd_off(); again=cand; tapply(row+14);
    if(!favok||!lba||!row[14]) return;
    key=nkey(row+14);
    for(i=0;i<n;i++) if(rec_at(i)->lba==lba&&rec_at(i)->idx==idx) break;
    if(!i&&n&&rec_at(0)->key==key) return;                      /* ja e o ultimo: nao precisa gravar */
    if(i==n){ if(n<MAXR) F_NR=n+1; else i=n-1; }
    for(;i;i--) *rec_at(i)=*rec_at(i-1);
    rec_at(0)->lba=lba; rec_at(0)->idx=idx; rec_at(0)->zero=0; rec_at(0)->key=key;
    fav_save();
}
static void legend(u16 longo){              /* letras dos botoes em amarelo */
    static const char*const t[2][4]={{T("A Abrir","A Open"),T("B Volta","B Back"),"C Menu",T("START \265ltimo","START Last")},{"A *",T("B Favoritos","B Favorites"),T("C Busca","C Search"),"ST Rec."}};
    u16 i,x=1; const char*s; char k[8]; u16 n;
    os_fill(0,0,26,40,1);
    if(longo){ text(T("Segure","Hold"),1,26,2); x=8; }
    for(i=0;i<4;i++){
        s=tr(t[longo][i]);
        for(n=0;s[n]!=' ';n++) k[n]=s[n];
        k[n]=0; text(k,x,26,1); text(s+n,x+n,26,0);
        while(s[n]) n++;
        x+=n+(longo?1:2);
    }
}
/* icones, asterisco dos favoritos (coluna 22), titulo das listas especiais e legenda */
static void marks(void){
    static u32 olba=0, bits=0; static u16 oidx=0, over=0, on=0;
    const u8*l=(const u8*)V32(0xF01A2),*r=(const u8*)0xF3E2A,*p; u16 n=V16(l), pos=V16(0xF0008), i, k; volatile u16*d=(volatile u16*)0xF2E38+3*64;
    if(n&&!V32(V32(l+0x6012)+4)&&title) text(title,30,1,2);
    legend(0);
    pos-=pos%21; n= n>pos?n-pos:0; if(n>21) n=21;
    if(n&&(*(u32*)(r+8)!=olba||*(u16*)(r+12)!=oidx||ver!=over||n!=on)){
        olba=*(u32*)(r+8); oidx=*(u16*)(r+12); over=ver; on=n; bits=0;
        if(favok) for(i=0,p=r;i<n;i++,p+=272) if(!*(u16*)(p+270)&&fav_find(*(u32*)(p+8),*(u16*)(p+12))!=0xFFFF) bits|=1UL<<i;
    }
    for(i=0;i<n;i++,d+=64,r+=272){
        k=1;
        if(*(u16*)(r+270)) k=0;
        else { const u8*e=0; for(p=r+14;*p;p++) if(*p=='.') e=p+1; if(e){ if((e[0]|32)=='s') k=2; else if(e[0]=='3') k=3; } }
        d[1]=tm->icon[k]; d[22]=bits>>i&1?0x2000+0x4E0+'*':0;
    }
    DIRTY=1;
}
static void message(const char*s){          /* aviso no rodape, por 2 segundos ou ate apertar um botao */
    u32 t;
    os_hold(1); os_fill(0,0,24,40,3); text(s,1,25,1); os_hold(0);
    while(PAD);
    for(t=FRAMES;FRAMES-t<120&&!PAD;);
    while(PAD);
}
static const char nofile[]=T("Falta o arquivo MEGA/FAVORITO.DAT","Missing file: MEGA/FAVORITO.DAT");
static const char badsave[]=T("Erro ao gravar os favoritos","Could not save the favorites");
static u16 item_ok(const struct item*p){
    u32 e[3]; e[0]=p->lba; e[1]=0; e[2]=(u32)p->idx<<16;
    return !(u8)os_entry(e,BUF)&&nkey(BUF+14)==p->key;
}
/* procura no indice da busca um jogo que mudou de lugar */
static u16 item_fix(struct item*p){
    u16 i;
    for(i=0;i<ng;i++) if(nkey((const u8*)REC[i].name)==p->key){ p->lba=REC[i].lba; p->idx=REC[i].idx; return 1; }
    return 0;
}
static void show_items(u16 favs){
    u16 i, k=0, n=favs?F_NF:F_NR, bad=0, r=0; static u8 lost[MAXF];
    if(!favok){ message(nofile); return; }
    if(!n){ message(favs?T("Sem favoritos. Segure A em um jogo.","No favorites. Hold A on a game."):T("Nenhum jogo aberto ainda.","No games opened yet.")); return; }
    for(i=0;i<n;i++){ lost[i]=!item_ok(favs?fav_at(i):rec_at(i)); bad+=lost[i]; }
    if(bad){                                /* o cartao mudou: acha de novo pelo nome */
        backdrop(0xFFFF,0); os_hold(1); os_fill(0,0,0,40,28); text(T("Procurando jogos que mudaram de lugar","Looking for games that were moved"),1,12,1); os_hold(0);
        while(PAD);                         /* B aberto ainda pode estar apertado, e B cancela a leitura */
        r=indexed();
        if(!r){
            for(i=0;i<n;i++) if(lost[i]&&item_fix(favs?fav_at(i):rec_at(i))) lost[i]=0;
            if(!full){                      /* leitura completa: o que nao apareceu nao esta mais no cartao */
                for(i=0;i<n;i++) if(!lost[i]){ if(k!=i){ if(favs) *fav_at(k)=*fav_at(i); else *rec_at(k)=*rec_at(i); } k++; }
                for(i=k;i<n;i++){ struct item*p=favs?fav_at(i):rec_at(i); p->lba=p->key=0; p->idx=0; lost[i]=0; }
                for(i=0;i<k;i++) lost[i]=0;
                n=k; if(favs) F_NF=n; else F_NR=n;
            }
            ver++; if(fav_save()) message(badsave);
        }
        V16(0xF547E)=0xFFFF;
    }
    push_list();
    for(i=k=0;i<n;i++) if(!lost[i]){ const struct item*p=favs?fav_at(i):rec_at(i); put_list(k++,p->lba,p->idx); }
    end_list(k); title=favs?T("Favoritos","Favorites"):T("Recentes","Recent");
    if(!k) message(r?T("Leitura do cart\243o n\243o terminou.","Card reading was not finished."):T("Esses jogos n\243o est\243o mais no cart\243o.","These games are no longer on the card."));
}
void recentes_c(void){ if(V16(0xF000A)<60) show_items(0); }      /* menu principal > Jogos recentes */
