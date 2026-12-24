SECTIONS { . = 0x34000; .text : { *(.text.start) *(.text*) *(.rodata*) } .data : { *(.data*) *(.bss*) *(COMMON) } }
ASSERT(draw_stub == 0x34000 && idle_stub == 0x34010 && held_stub == 0x34030 && launch_stub == 0x34040 && about_stub == 0x34050 && theme_stub == 0x34060 && root_stub == 0x34080 && vint_stub == 0x34090 && opt_stub == 0x340A0, "tools/patch.py usa estes enderecos")
