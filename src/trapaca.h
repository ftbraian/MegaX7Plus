/* Trapacas do jogo, em /MEGA/TRAPACAS.DAT (formato em docs/sistema.md). So codigos que mudam a ROM: e o que o sistema aplica.
 * A escolha fica na memoria e vale para um jogo: launch_c a poe nas 16 vagas depois que o sistema ja gravou o OSCFG.BIN,
 * e abrir outro jogo a esquece. */
#define TPAG PAG
struct tr { u8 n, z; u16 c; char t[80]; };          /* quantos codigos, o primeiro deles, descricao */
struct co { u32 a; u16 v; };
#define T_SEC (((const u16*)BUF)[1])
#define T_M   (((const u16*)BUF)[2])                /* codigos do inicio da lista que acompanham qualquer trapaca (codigo mestre) */
#define T_E   ((const struct tr*)(BUF+8))
#define T_C   ((const struct co*)(T_E+T_N))
static u8 ton[TMAX]; static struct co tcod[16]; static u16 tcn=0; static u32 tkey=0;      /* tkey: jogo da escolha */
static u16 cheats(const u8*s){              /* o jogo tem trapacas? deixa em tsec onde estao */
    u16 lo; u32 k=hash(s);
    state=0;                                /* a lista le as capas de novo */
    if(dat("/MEGA/TRAPACAS.DAT",0x4D445452UL,1)||(lo=find(k))==0xFFFF||rd(1+idxs+(lo>>8),BUF,1)) return 0;
    tsec=1+idxs+((count+255)>>8)+((const u16*)BUF)[lo&255];
    return 1;
}
static u16 ton_n(u32 h){ u16 i,n=0; if(h==tkey) for(i=0;i<TMAX;i++) n+=ton[i]; return n; }
static u16 tcount(void){ u16 i,n=0; for(i=0;i<T_N;i++) if(ton[i]) n+=T_E[i].n; return n?n+T_M:0; }
static void ttoggle(u16 k){
    const struct tr*e=T_E+k,*f; const struct co*c=T_C; u16 i,x,y;
    if(ton[k]){ ton[k]=0; return; }
    for(i=0,f=T_E;i<T_N;i++,f++) if(ton[i])         /* duas trapacas no mesmo lugar do jogo: vale a ultima */
        for(x=0;x<e->n;x++) for(y=0;y<f->n;y++) if(c[e->c+x].a==c[f->c+y].a) ton[i]=0;
    ton[k]=1;
    if(tcount()>16){ ton[k]=0; message(T("Cabem 16 c\247digos por vez.","Only 16 codes fit at a time.")); }
}
static const char*desc(const struct tr*e){  /* depois do texto em portugues pode vir o ingles; sem ele, vale o primeiro */
    const char*s=e->t; if(ling){ while(*s) s++; if(s[1]&&s<e->t+78) return s+1; } return e->t;
}
static VELHO void tshow(u16 k){
    u16 p=k-k%TPAG, i, y=L0; char b[40]; const struct tr*e=T_E+p;
    os_hold(1); V16(0xF2D32)=0xC000; os_fill(0,0,0,40,28); backdrop(0); barra(L0+(k-p)*3,40);
    text(T("Trapa\253as","Cheats"),1,1,2); number(k+1,b); text(b,30,1,0); text("/",35,1,0); number(T_N,b); for(i=0;b[i]==' ';i++); text(b+i,36,1,0);
    for(i=p;i<T_N&&i<p+TPAG;i++,e++,y+=3){ if(ton[i]) texto("*",1,y,1); curto(desc(e),b,35,0); texto(b,3,y,i==k?2:ton[i]?1:0); }
    rodape(desc(T_E+k),0);
    legenda(ton[k]?T("A desliga|B volta|START joga","A turn off|B back|START play"):T("A liga|B volta|START joga","A turn on|B back|START play"),1,2);
    os_hold(0);
}
VELHO u32 trapaca_c(const u8*row){
    const u8*s=row+14; u32 h=hash(s); u16 k=0,i,x,n,b;
    if(!cheats(s)||rd(tsec,BUF,1)||T_N>TMAX||T_SEC>32||rd(tsec,BUF,T_SEC)){ message(T("Erro ao ler as trapa\253as","Could not read the cheats")); return GO_EXIT; }
    if(h!=tkey){ for(i=0;i<TMAX;i++) ton[i]=0; tkey=h; }
    while(PAD);
    held=0; qh=qt; n=T_N;
    do {
        tshow(k);
        b=key();
        if(b&B_A){ ttoggle(k); while(PAD); }
        else if(b&B_D) k=k+1<n?k+1:0;
        else if(b&B_U) k=k?k-1:n-1;
        else if(b&B_R) k=k+TPAG<n?k+TPAG:n-1;
        else if(b&B_L) k=k>TPAG?k-TPAG:0;
    } while(!(b&(B_B|B_S)));
    for(tcn=0;tcount()&&tcn<T_M;tcn++) tcod[tcn]=T_C[tcn];
    for(i=0;i<n;i++) if(ton[i]) for(x=0;x<T_E[i].n;x++) tcod[tcn++]=T_C[T_E[i].c+x];
    while(PAD);
    return b&B_S?GO_OPEN:GO_EXIT;
}
/* um jogo vai abrir: so o dono da escolha recebe os codigos */
static void tapply(const u8*name){
    u32 g=V32(0xF3D1C); u16 i;              /* sem escolha, as vagas ficam desligadas: a tela de codigos do menu original nao existe mais */
    if(tcn&&hash(name)!=tkey) tcn=0;
    if(!tcn) tkey=0;
    for(i=0;i<16;i++){
        V32(g+0x0C+((u32)i<<2))=i<tcn?tcod[i].a:0; V16(g+0x4C+((u32)i<<1))=i<tcn?tcod[i].v:0; ((u8*)g)[0x6C+i]=i<tcn;
    }
}
