/* .velho: lugar da tela de codigos (PAR/GG) do menu original, 0x28444 a 0x29755, que ninguem mais chama */
SECTIONS { . = 0x28444; .velho : { *(.velho) } . = 0x34000; .text : { *(.text.start) *(.text*) *(.rodata*) } .data : { *(.data*) *(.bss*) *(COMMON) } }
ASSERT(SIZEOF(.velho) <= 0x29756 - 0x28444, "a area antiga acabou")
ASSERT(draw_stub == 0x34000 && idle_stub == 0x34010 && held_stub == 0x34030 && launch_stub == 0x34040 && menu_stub == 0x34060 && enter_stub == 0x3407A && root_stub == 0x34080 && back_stub == 0x34088 && vint_stub == 0x34090 && opt_stub == 0x340A0 && ficha_stub == 0x340B0, "tools/patch.py usa estes enderecos")
