    .section .text.start,"ax"
    .globl draw_stub, idle_stub, held_stub, launch_stub, about_stub, theme_stub, root_stub, vint_stub, opt_stub, back_stub, opcoes_stub, ficha_stub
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
    .org 0x50
/* 0x34050: menu principal > Sobre */
about_stub:
    jmp about_c
    .org 0x60
/* 0x34060: menu principal, itens 3 (sistema, original), 4 (jogos recentes) e 5 (tema) */
theme_stub:
    cmp.w #4,%d3
    bhi.s 1f
    beq.s 3f
    jmp 0x2b07e
1:  jmp tema_menu
3:  jmp recentes_menu
    .org 0x80
/* 0x34080: abertura da pasta inicial */
root_stub:
    jmp root_c
    .org 0x88
/* 0x34088: B na lista, volta para a pasta de cima */
back_stub:
    jmp back_c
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
/* 0x340B0: janela do arquivo (a2 = linha escolhida), textos das opcoes */
opcoes_stub:
    move.l %a2,-(%sp)
    jsr opcoes_c
    addq.l #4,%sp
    move.l %d0,-10(%fp)
    move.w opn,%d0
    move.b %d0,-2(%fp)
    clr.b %d3
    rts
    .org 0xD0
/* 0x340D0: terceira opcao da janela (d0 = 4): ficha do jogo; nos outros arquivos, ver em hexa. Quarta (d0 = 6): trapacas */
ficha_stub:
    move.l 4(%sp),-(%sp)
    cmp.w #6,%d0
    beq.s 3f
    jsr ficha_c
2:
    addq.l #4,%sp
    tst.l %d0
    beq.s 1f
    addq.l #8,%sp                  /* o endereco de volta e a linha */
    move.l %d0,%a0
    jmp (%a0)
1:  jmp 0x2b824
3:  jsr trapaca_c
    bra.s 2b
/* o gcc troca copias por esta funcao: memcpy(destino, origem, n) */
    .globl memcpy
    .text
tema_menu:
    jsr theme_c
    tst.w %d0
    beq.s 2f
    move.l #0x2bc90,(%sp)          /* fecha o menu */
2:  rts
recentes_menu:
    jsr recentes_c
    move.l #0x2bc90,(%sp)          /* fecha o menu */
    rts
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
