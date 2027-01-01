SECTIONS { . = 0; .text : { *(.text.start) *(.text*) *(.rodata*) } . = 0xFF0000; .bss (NOLOAD) : { *(.data*) *(.bss*) *(COMMON) } }
