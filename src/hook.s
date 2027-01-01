    .section .text.start,"ax"
    .globl draw_stub, idle_stub, held_stub, launch_stub, menu_stub, root_stub, vint_stub, opt_stub, back_stub, ficha_stub, enter_stub
/* 0x34000: chamado no fim do desenho da lista (a4 = linha escolhida) */
draw_stub:
    move.l %a4,-(%sp)
    jsr draw_c
    addq.l #4,%sp
    jmp 0x2a5d6
    .org 0x10
/* 0x34010: chamado quando a lista espera um botao */
idle_stub:
    clr.w %d3
    jsr idle_c
go: tst.l %d0
    beq.s 1f
    move.l %d0,(%sp)               /* continua no endereco devolvido */
1:  rts
    .org 0x30
/* 0x34030: chamado logo depois de desenhar a lista */
held_stub:
    jsr held_c
    bra.s go
    .org 0x40
/* 0x34040: chamado quando um jogo vai ser aberto */
launch_stub:
    jsr launch_c
    jmp 0x2a5d6
    .org 0x60
/* 0x34060: menu principal */
menu_stub:
    jmp menu_c
    .org 0x7A
/* 0x3407A: A em uma pasta */
enter_stub:
    jmp enter_c
    .org 0x80
/* 0x34080: abertura da pasta inicial */
root_stub:
    jmp root_c
    .org 0x88
/* 0x34088: B na lista, volta para a pasta de cima */
back_stub:
    jmp enter_c
    .org 0x90
/* 0x34090: fim da rotina de video, a cada quadro */
vint_stub:
    jsr vint_c
    jmp 0x2dd10
    .org 0xA0
/* 0x340A0: tela Opcoes desenhada, a5 = item escolhido */
opt_stub:
    move.l %a5,-(%sp)
    jsr opt_c
    addq.l #4,%sp
    moveq #0,%d2
    rts
    .org 0xB0
/* 0x340B0: A em um arquivo (a2 = linha escolhida), antes da janela. Jogo: abre a ficha e segue para o endereco devolvido */
ficha_stub:
    move.l %a2,-(%sp)
    jsr ficha_c
    addq.l #4,%sp
    tst.l %d0
    beq.s 1f
    move.l %d0,(%sp)
    rts
1:  clr.b %d3                      /* outro arquivo: a janela original */
    move.l #0x339E4,-10(%fp)
    rts
/* o gcc troca copias por esta funcao: memcpy(destino, origem, n) */
    .globl memcpy
    .text
memcpy:
    move.l 4(%sp),%a0
    move.l 8(%sp),%a1
    move.l 12(%sp),%d1
    beq.s 4f
3:  move.b (%a1)+,(%a0)+
    subq.l #1,%d1
    bne.s 3b
4:  move.l 4(%sp),%d0
    move.l %d0,%a0
    rts
