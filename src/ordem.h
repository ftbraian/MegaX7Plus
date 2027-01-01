/* Ordem natural dentro das pastas. O sistema ordena so pelas 4 primeiras letras; aqui vale o nome inteiro, com Road Rash,
 * Road Rash II e Road Rash 3 nessa ordem e o 2 antes do 10. So a lista muda: nada e gravado no cartao.
 * Substitui a leitura de pasta do sistema (os_dir) pela leitura rapida da busca: cada setor e lido uma vez. Na raiz, parse()
 * tambem deixa de fora a pasta MEGA, o nome do cartao (o FAT guarda como um item) e o que esta marcado como oculto ou de sistema. */
#define os_dir ((u32(*)(u32))0x255A0)       /* le uma pasta; 0 = certo */
static u32 ler_dir(u32 c){
    u32 l=V32(0xF01A2), fs=V32(0xF019E), *p=(u32*)(l+0x6012), ne=(u32)nend; u16 f32=V16(fs+28)==2, n, i, g=ng, fu=full, r;
    if(f32&&c==2) c=0;
    V16(l+0x8012)=!c; V32(l+2)=V32(l+14)=c||!f32?c:2; V32(l+10)=0;
    pasta=c?1:2; RB=(struct rec*)(l+0x12); nend=KEYS; ng=0;
    r=walk(c); n=ng;
    if(!r){ sort(OTMP,OTMP+2048,RB,n); for(i=0;i<n;i++) p[i]=(u32)(RB+OTMP[i]); }
    pasta=0; RB=REC; nend=(u8*)ne; ng=g; full=fu;
    if(r||(!n&&!c)) return os_dir(c);        /* erro: o sistema tenta. Raiz nunca vazia: o menu trava com as direcoes numa lista sem nada */
    V16(l)=n;
    return 0;
}
u32 enter_c(u32 c){ return ler_dir(c); }     /* A em uma pasta */
