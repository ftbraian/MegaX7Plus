/* Portugues e ingles. Os textos do hook levam os dois idiomas juntos: T("volta","back"). tr() escolhe um; text() e message() ja a chamam.
 * Os do sistema trocam de lugar com a tabela em 0x33C00, feita por tools/patch.py: a mesma troca, repetida, os devolve.
 * Tudo isso fica abaixo de 0x80000 e continua como estava na volta de um jogo, junto com ling. */
#define T(p,e) "\1" p "\0" e
#define SISTEMA ((u8*)0x33C00)              /* u32: endereco da 2a parte; depois {tamanho, u16 endereco - 0x30000, bytes} ate tamanho 0 */
static u16 ling=0;                          /* 1 = ingles */
static const char*tr(const char*s){ if(*s==1){ s++; if(ling) while(*s++); } return s; }
static void idioma(u16 n){
    u8*p=SISTEMA+4,*d,c; u16 i,k;
    n=n==1; if(n==ling) return;
    ling=n;
    for(k=0;k<2;k++,p=*(u8**)SISTEMA) while((i=*p)){
        d=(u8*)(0x30000UL+((u16)p[1]<<8|p[2]));
        for(p+=3;i;i--){ c=*d; *d++=*p; *p++=c; }
    }
}
