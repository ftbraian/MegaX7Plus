/* Ao sair de um jogo, o menu reabre a pasta e a linha de onde ele saiu. nav_save roda quando o jogo e escolhido (ao
 * abrir, o sistema ja trocou a pasta atual por /MEGA) e launch_c confirma em again. Estas variaveis sobrevivem a volta do jogo e somem ao desligar. root_c substitui a abertura da pasta inicial. */
#define os_dir ((u32(*)(u32))0x255A0)                      /* le uma pasta; 0 = certo */
#define NIV 16
static u16 again=0, cand=0, vd, vpos, vsel, vidx, vp[NIV]; static u32 vdir, vlba, vc[NIV];    /* again: 1 pasta, 2 favoritos, 3 recentes */
static void nav_save(void){
    u32 l=V32(0xF01A2), e; u16 i, d=V16(0xF000A), n=V16(l);
    cand=0; vsel=V16(0xF0008);
    if(!n) return;
    if(!V32(V32(l+0x6012)+4)){                             /* lista nossa: a pasta de verdade e a de baixo */
        if(!d) return;
        d--; vdir=V32(0xF000C+((u32)d<<2)); vpos=V16(0xF010C+((u32)d<<1)); vlba=0;
        cand=title&&*title=='F'?2:title&&*title=='R'?3:1;
    } else { vdir=V32(l+2); vpos=vsel; e=V32(l+0x6012+((u32)vpos<<2)); vlba=V32(e); vidx=V16(e+8); cand=1; }
    if(d>NIV){ cand=0; return; }
    vd=d; for(i=0;i<d;i++){ vc[i]=V32(0xF000C+((u32)i<<2)); vp[i]=V16(0xF010C+((u32)i<<1)); }
}
u32 root_c(void){
    u32 r=os_dir(0), l=V32(0xF01A2), e; u16 i, k=again;
    again=0;
    if((u8)r) return r;
    if(ALIVE!=0x56495645UL) cold();
    son=!(favok&&F_MUDO);
    if(!k) return r;
    if((u8)os_dir(vdir)) return os_dir(0);
    if(vpos>=V16(l)) vpos=0;
    else if(vlba){ e=V32(l+0x6012+((u32)vpos<<2)); if(V32(e)!=vlba||V16(e+8)!=vidx) vpos=0; }
    for(i=0;i<vd;i++){ V32(0xF000C+((u32)i<<2))=vc[i]; V16(0xF010C+((u32)i<<1))=vp[i]; }
    V16(0xF000A)=vd; V16(0xF0008)=vpos; V32(0xF018C)=V32(l+2); V16(0xF547E)=0xFFFF;
    if(k>1&&favok){ show_items(k==2); if(k==2&&vsel<V16(l)&&!V32(V32(l+0x6012)+4)) V16(0xF0008)=vsel; }
    return 0;
}
/* tela Opcoes: explica o item escolhido e espera soltar o botao */
void opt_c(u32 n){
    static const char*const t[5][2]={
        {"Regi\243o que o jogo enxerga do console.","TODAS: n\243o muda nada."},
        {"Permite trocar a regi\243o do console.","Sem isso, a op\253\243o Regi\243o n\243o vale."},
        {"Menu para salvar e carregar durante o","jogo. N\256O: sem esse menu."},
        {"Tipo de cartucho simulado. MD \244 o","normal; mude s\247 se um jogo falhar."},
        {"SIM: o bot\243o Reset reinicia o jogo.","N\256O: o bot\243o Reset volta ao menu."},
    };
    os_hold(1); V16(0xF2D32)=0xC000; os_fill(0,0,24,40,3);
    if((u16)n<5){ text(t[(u16)n][0],1,24,2); text(t[(u16)n][1],1,25,2); }
    text("A",1,26,1); text("muda",3,26,0); text("B",9,26,1); text("volta",11,26,0);
    os_hold(0);
    while(PAD);
}
