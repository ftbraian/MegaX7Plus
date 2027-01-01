/* Teste de controle: vetores, cabecalho e partida. A interrupcao de video fica ligada, sem fazer nada aqui: e por ela (vetor 0x78) que o
 * cartucho abre o menu dentro do jogo. Sem ela nao ha como sair */
    .section .text.start,"ax"
    .long 0xFFFFFC, partida
    .rept 62
    .long parado
    .endr
    .ascii "SEGA MEGA DRIVE "          /* o console exige este texto */
    .ascii "(C)MX7+ 2027.JAN"
    .space 96, ' '                     /* nomes: tools/controle.py preenche */
    .ascii "GM 00000000-00"
    .word 0
    .ascii "J6              "
    .long 0, 0, 0xFF0000, 0xFFFFFF
    .space 12, ' '
    .space 52, ' '
    .ascii "JUE             "
parado:
    rte
partida:
    move.w #0x2700,%sr
    move.b 0xA10001,%d0
    and.b #15,%d0
    beq.s 1f
    move.l #0x53454741,0xA14000        /* libera o video nos consoles mais novos */
1:  move.w #0x100,0xA11100             /* Z80 parado: o programa nao tem som */
    move.w #0x100,0xA11200
    lea 0xFFFFFC,%sp
    lea 0xFF0000,%a0
    move.w #0x3EFF,%d0                 /* limpa a memoria, menos o fim, da pilha */
2:  clr.l (%a0)+
    dbra %d0,2b
    jsr principal
3:  bra.s 3b
