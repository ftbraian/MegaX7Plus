# make         compila src/ e gera dist/MEGA/{MEGAOS.bin,COVERS.DAT}
# make patch   igual, mas usa src/hook.prebuilt.bin (nao precisa do gcc 68000)
# make test    roda os testes no simulador
# make ferramentas  baixa e prepara mtools, mkfs.fat e Python 3.12 dentro do projeto
# make site    poe o menu de dist/MEGA no site, como a versao mais nova de tools/site.py
# make controle   compila o Teste de controle (docs/site/controle)
# make temas   redesenha src/temas.bin
# make compilador   compila o gcc do 68000 dentro do projeto (alguns minutos)
# make tela K=_,A,D,D   aperta botoes no simulador e grava build/tela.png
# mtools e mkfs.fat locais, se existirem (make ferramentas)
export PATH := $(CURDIR)/.ferramentas/bin:$(PATH)
PY  ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
GCC := $(shell PATH="$(CURDIR)/.ferramentas/bin:$$PATH"; command -v m68k-elf-gcc || command -v m68k-linux-gnu-gcc)
PRE := $(patsubst %gcc,%,$(GCC))
# -fno-strict-aliasing: o codigo le a mesma memoria como u8, u16 e u32
# -fno-auto-inc-dec: o gcc 15 gera codigo errado sem ele (veja tools/conferir.py)
CF  := -m68000 -Os -fno-auto-inc-dec -fno-strict-aliasing -ffreestanding -fno-builtin -fno-pic -fno-zero-initialized-in-bss -fomit-frame-pointer -fno-stack-protector -Wall -nostdlib -static
K   ?= _,A,D,D

all: build/hook.bin src/temas.bin
	$(PY) tools/patch.py build/hook.bin
build/hook.bin: src/hook.s src/hook.c src/idioma.h src/busca.h src/favoritos.h src/tema.h src/sobre.h src/troca.h src/som.h src/volta.h src/ordem.h src/ficha.h src/trapaca.h src/menu.h src/link.ld
	@test -n "$(GCC)" || { echo "falta o compilador: make compilador (ou use make patch)"; exit 1; }
	@mkdir -p build
	$(GCC) $(CF) -Wl,--build-id=none,--no-warn-rwx-segments -T src/link.ld src/hook.s src/hook.c -o build/hook.elf
	$(PY) tools/conferir.py $(PRE)objdump build/hook.elf
	$(PRE)objcopy -O binary -j .text -j .data build/hook.elf build/hook.bin
	$(PRE)objcopy -O binary -j .velho build/hook.elf build/velho.bin
	cp build/hook.bin src/hook.prebuilt.bin
	cp build/velho.bin src/velho.prebuilt.bin
patch:
	$(PY) tools/patch.py src/hook.prebuilt.bin
test:
	$(PY) tests/run.py
	$(PY) tests/controle.py
	$(PY) tests/sair.py
controle:
	$(PY) tools/controle.py
tela:
	$(PY) sim/tela.py $(K)
ferramentas:
	tools/ferramentas.sh
temas:
	$(PY) tools/temas.py
site:
	$(PY) tools/site.py menu
compilador:
	tools/compilador.sh
clean:
	rm -rf build dist
.PHONY: controle site all patch test tela ferramentas compilador temas clean
