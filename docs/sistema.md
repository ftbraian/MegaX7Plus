# O que se sabe do sistema

Obtido por desmontagem do `MEGAOS.bin` (SHA-256 1d95d26e...6552a51, 1 MB) e por execução no simulador. "Provável" = deduzido, não confirmado.

## Partida
1. O carregador (cópia em 0x200 a 0x2FFF do arquivo) vai para a RAM, configura a FPGA e lê `/MEGA/MEGAOS.bin` inteiro do cartão para a PSRAM.
2. Salta para o vetor em 0x4 (0x20400). O laço principal começa em 0x2C2A6.

O carregador gravado no cartucho pode diferir da cópia do arquivo; testamos a cópia.

## Memória
| Endereço | Uso |
|---|---|
| 0x00000-0x203FF | carregador e dados da FPGA. Não mexer |
| 0x20400-0x33BFF | código e dados do menu |
| 0x33C00-0x33FFF | **textos em inglês** (`src/idioma.h`); continuam depois dos traduzidos, em 0x3FC00 |
| 0x34000-0x397FF | **nosso hook** (até 22 KB) |
| 0x39800-0x3FBFF | **temas** (`src/temas.bin`, até 26 KB), usados ali mesmo |
| 0x3FC00-0x3FFFF | **textos traduzidos** que não cabem no lugar do original |
| 0x40000-0x7FFFF | áreas temporárias do sistema (trapaças, áudio etc.). Só navegando, ele usa apenas o primeiro 1 KB |
| 0x41000-0x7FFFF | **índice da busca**, protegido por soma: se algo escrever ali, é refeito |
| 0x80000-0x88FFF | alocações do sistema (lista de arquivos, setores da FAT) |
| 0x90000-0x9FFFF | **índice das capas** (até 16384) |
| 0xA0000-0xA2BFF | **capa lida do cartão**; também pastas, durante a leitura da busca |
| 0xA4000-0xA4FFF | **trechos do COVERS.DAT** {setor, LBA}; fila de pastas, tabela de letras e setor da FAT |
| 0xD0000-0xD0FFF | **favoritos em uso** |
| 0xD1000 | marca "a memória não foi zerada" (`ALIVE`) |
| 0xD1100-0xD139F | mapa da capa na tela (`tmap`) |
| 0xD1400-0xD143F | onde está cada setor do `FAVORITO.DAT` (`flba`) |
| 0xA3000-0xA327F, 0xA5000-0xCFFFF, 0xD2000-0xD3FFF | ordem da lista e texto da busca |
| resto de 0x89000-0xEFFFF | livre. O sistema zera 0x80000-0xFFFFF ao ligar **e ao voltar de um jogo**; o que está abaixo continua como estava |
| 0xF0000-0xFFFFF | variáveis do sistema |

O espaço 0x000000-0x3FFFFF são 4 janelas de 1 MB sobre 16 MB de PSRAM. Cada 4 bits de 0xA13006 escolhem o banco (bits 0-3 = janela 0). No menu o valor é 0x321F: o menu mora no banco 15. Ao abrir jogo, 0x3210.

## Registradores (0xA130xx)
| Reg | Uso |
|---|---|
| 00 | dados SPI do microSD |
| 02 | controle: bit 0 seleção do cartão (1 = solto), bit 1 velocidade (provável), bit 2 modo 16 bits, bit 3 leitura automática |
| 06 | bancos |
| 0A / 0C | USB / estado (bit 0 SPI pronto, bit 2 USB tem dado, bit 3 cópia pronta) |
| 12 | controle de escrita, flash inclusive |
| 14, 18, 1A | cópia direta do cartão para a PSRAM (destino >> 9; prepara; dispara) |
| 1C | eco usado para saber se a FPGA subiu |
| 20 | relógio ou memória serial (provável) |
| 40 | troca entre menu e jogo |

## Variáveis
| Endereço | Conteúdo |
|---|---|
| 0xF0008 | índice da linha escolhida na pasta (13 por página desde a 1.6; eram 21) |
| 0xF000A, 0xF000C, 0xF010C | profundidade e pilha de pastas e posições |
| 0xF0196 | ponteiro para o arquivo aberto: +0 LBA, +4 cluster, +8 setores restantes |
| 0xF019E | ponteiro para a FAT: +8 LBA da tabela, +12 LBA dos dados, +28 tipo (1 = FAT16, 2 = FAT32), +30 setores por cluster |
| 0xF01A2 | ponteiro para a lista: +0 quantidade, +2 cluster da pasta, +0x12 entradas de 12 bytes {LBA do setor, 4 letras, posição no setor, é pasta} (até 2048), +0x6012 ponteiros para as entradas, em ordem |
| 0xF547E | página já desenhada; 0xFFFF obriga a reler as linhas |
| 0xF1030 | mapa do plano B (0xE000 na VRAM), 64 x 28 palavras |
| 0xF2E38 | mapa do plano A (0xC000), onde fica o texto |
| 0xF2D34 / 0xF2D36 | 0xAA55 = pode enviar / 1 = há mudança. O VBlank copia os mapas |
| 0xF3D18 | contador de quadros |
| 0xF3E22 | botões: U1 D2 L4 R8 B10 C20 A40 S80 (hex) |
| 0xF3E2A | linhas visíveis, 272 bytes cada: +0 cluster, +4 tamanho, +14 nome, +270 é pasta |

## Rotinas (convenção C, argumentos na pilha em 32 bits; preservam d2-d7/a2-a6)
| Endereço | Função |
|---|---|
| 0x28146 | (nome, 0) abre arquivo. **Troca a pasta atual do menu**: salve e devolva o início da lista, como em `setup()` |
| 0x243A6 | (LBA, destino, n) lê setores. **Destino múltiplo de 512**, senão devolve erro |
| 0x24424 | (LBA, origem) grava um setor |
| 0x2759A | (entrada, linha) monta a linha de 272 bytes: +8 LBA e +12 posição da entrada, +14 nome |
| 0x2673A | (destino, n) lê do arquivo aberto |
| 0x27256 | (info, n) abre. n **não** é posição: é tamanho para gravar |
| 0x2A5D6 | (0) libera o envio da tela; (1) segura |
| 0x2A63E | (texto) escreve uma linha |
| 0x3081A | espera o VBlank |
| 0x31AE8 | desenha a lista |
| 0x31F32 | laço da lista |
| 0x2D80E | abre o jogo (provável) |
| 0x2E378 | grava na flash. Não usar |

## Ganchos
- 0x31D20, fim do desenho da lista -> `draw_c(linha)`: calcula a chave do nome e limpa ou mostra a capa.
- 0x31F90 e 0x3219E, abertura da raiz e volta para a pasta de cima -> `root_c()` e `enter_c()`; 0x322A4, A em uma pasta -> `enter_c()`. As três usam `ler_dir()` (`src/ordem.h`) no lugar de 0x255A0.
- 0x32058, espera por botão -> `idle_c()`: após 5 quadros parado, lê e mostra a capa. Devolve 0 (segue o original) ou o endereço para onde ir. A (em jogo), B, C e START agem ao soltar; segurar 25 quadros faz a função longa. Em pasta, A entra na hora.
- 0x32050, lista desenhada com botão ainda apertado -> `held_c()`: só as direções repetem.
- 0x2D84C, abrindo um jogo -> `launch_c()`: registra nos recentes.

## Favoritos (`src/favoritos.h`)
- `/MEGA/FAVORITO.DAT`: 16 setores, todos começando com "MDFV"; duas cópias de 8, gravadas alternadamente. O formato está no começo do arquivo-fonte.
- Cada gravação lê o setor antes (precisa ter a marca), grava, relê e compara. O setor que valida a cópia vai por último.
- Guarda onde está o jogo e um resumo do nome. Se não conferir, procura pelo nome no índice da busca; o que não existe mais sai da lista.
- 0xF3D1C aponta para a configuração (`OSCFG.BIN`); em +0x7C fica a linha do último jogo.

## Busca (`src/busca.h`)
- Segurar C por 25 quadros abre; toque curto abre o menu principal ao soltar.
- Lê todas as pastas (menos `/MEGA` e itens ocultos) na primeira vez depois de ligar: 5,6 s para 3.927 jogos no simulador. Limite: 6000 jogos.
- O resultado troca as entradas da lista e empilha a pasta atual, então B volta para ela. As "4 letras" zeradas marcam uma lista de resultado.
- O menu original lê cortado o nome que cai na divisa entre dois clusters da pasta. Isso vale também nos resultados.

## Ordem da lista (`src/ordem.h`, desde a 1.6)
- O original ordena só pelas 4 primeiras letras. `ler_dir()` lê a pasta com a leitura rápida da busca (`walk`, `parse`), monta uma chave por nome (`chave`) e ordena: pastas antes, número como número, II a IX como número, o nome sem parêntese antes do com. Compara até umas 70 letras.
- Na raiz, `parse` também deixa de fora a pasta MEGA, o nome do cartão (item 8 do FAT, que o original mostra como arquivo) e itens ocultos ou de sistema. Raiz vazia: volta à rotina original, porque o menu trava com as direções numa lista sem nada.
- Memória: chaves em 0xA5000-0xCFFFF, duas ordens em 0xD2000-0xD3FFF, nome em montagem em 0xA3000. A busca usa 0xA3200-0xA327F, e `show_items`, 0xD2000.
- No simulador, 459 jogos abrem em 0,87 s (1.5: 0,55 s), com 188 setores lidos (1.5: 296).

## Teste de controle (`src/controle`, `tools/controle.py`)
Programa à parte, 32 KB, sem nada do menu: abre como um jogo. `make controle` gera `docs/site/controle/{pt,en}.bin`. Lê cada porta 8 vezes por quadro, uns 8 ms depois do VBlank, para o menu dentro do jogo não atrapalhar a contagem do controle de 6 botões. Testes: `tests/controle.py`.

**Menu dentro do jogo:** ao abrir um jogo com "Menu no jogo" ligado, o sistema (0x2DCBC) põe 0x23B26 no vetor 0x78 do banco 15, guarda o vetor do jogo em 0x23B22 e copia a saída para 0x104. O cartucho vê baixo + START nas leituras do controle e, na interrupção de vídeo seguinte, troca o jogo pelo banco 15. **Programa sem a interrupção de vídeo ligada não tem saída** (foi o defeito da primeira versão do teste). Na saída, 0x55AA em 0xA13040 continua o jogo e 0xABCD volta ao menu. `tests/sair.py` imita essa troca; a leitura do controle pelo cartucho é dedução. Com baixo e START apertados, o teste faz só a leitura simples, de 3 botões.

O site grava também a capa e a ficha do teste (`{pt,en}-capa.png` e `{pt,en}-foto.png`, feitas por `tools/controle.py`).

## Compilador
O gcc 15 gera `move (a0)+,(a0,d1)`, que o 68000 executa errado. `-fno-strict-aliasing` é necessário porque o código lê a mesma memória em tamanhos diferentes. `-fno-auto-inc-dec` evita o defeito, e `tools/conferir.py` recusa o código se aparecer.

## Vídeo
- 320x224. Livre na VRAM: blocos 0x20 a 0x4FF (0x0400-0x9FFF). A capa usa 0x40-0x18F e o tema, de 0x190 em diante (até 560).
- Paletas: 0 e a cor 15 das outras são do sistema. A capa usa as cores 1-14 da paleta 1 e 1-15 da 3; o tema, 1-14 da 2.
- Fundo (`src/tema.h`): `draw_c` repõe o plano B inteiro a cada desenho da lista, então nenhuma tela do menu o estraga de vez.
- Ao escrever no VDP, desligue interrupções em trechos curtos: o VBlank do sistema também o usa.

## Espaços entre as linhas (`src/tema.h`, desde a 1.6)
- Posições verticais em meios blocos (`y2`). As listas andam de 3 em 3 (12 pontos); os menus, de 4 em 4. Em `y2` ímpar, cada letra usa dois blocos, feitos por `theme_init` a partir da fonte: `MEIA`, 0x410 a 0x4FF.
- `barra()` desenha a faixa de 12 pontos. Onde ela cobre só parte de um bloco, cria outro com o fundo que estava ali: `BARRA`, 0x3C0 a 0x40F, em rodízio. Ícones a meio bloco: 0x20 a 0x27. Um tema tem até 560 blocos.
- 13 linhas por página (`PAG`, em `src/tema.h` e `tools/patch.py`). O sistema divide por multiplicação: 0x3B14 e deslocamento de 3 no lugar de 0x8619 e 4. Cima e baixo dão a volta dentro da página, como no original.
- O desenho das linhas do sistema é pulado em 0x31C66; quem as escreve é `marks()`. Rolagem medida no simulador: 5 quadros por linha, como antes; 5 a 6 no Hedgehog.
- `rodape()` mostra um texto em uma linha; se não couber, `gira()` troca o pedaço a cada 2,5 segundos. `curto()` corta com "…" (caractere 0xB7) e troca letras que o menu não tem.
- `0xD1500-0xD15FF`: texto do rodapé (`GB`).

## COVERS.DAT (big-endian)
- Setor 0: "MDCV", versão 1, quantidade, setores por capa (22), setores do índice. Todos u16.
- Índice: chaves u32 em ordem crescente, uma por capa, na ordem das capas.
- Capa: 14 + 15 cores, no byte 64 uma paleta (0/1) por bloco, e no setor seguinte 336 blocos (16 x 21) de 32 bytes.
- Chave: FNV-1a do nome sem extensão, só a-z e 0-9 em minúsculas. `.sms` faz XOR com 0x534D5321 e `.32x` com 0x33325821; se não achar, vale a chave simples.

## FICHAS.DAT (big-endian)
- Setor 0 e índice iguais aos do COVERS.DAT, com a marca "MDFI" e 19 setores por ficha. A chave é a mesma.
- Ficha: 14 + 15 cores; byte 58 = 1 se há foto; no byte 64, uma paleta (0/1) para cada um dos 280 blocos (20 x 14); no 344, cinco textos de 32 bytes terminados em zero (ano, gênero, jogadores, produtora, editora), nas letras do menu; no 512, os blocos.
- `ficha_c` usa o índice, a tabela de trechos e os blocos de vídeo das capas; ao sair, `state=0` faz a lista ler as capas de novo.

## TRAPACAS.DAT (big-endian)
- Setor 0 e índice iguais aos do COVERS.DAT, com a marca "MDTR" e 1 no lugar dos setores por item. Depois do índice, um u16 por jogo: setor onde ele começa, contado do primeiro jogo.
- Jogo: u16 trapaças (até 128), setores (até 32), códigos mestres e 0. Por trapaça, 84 bytes: u8 quantos códigos, 0, u16 primeiro código, texto de até 77 letras com zero no fim. Por código, u32 endereço e u16 valor, com os mestres no começo.
- `trapaca_c` guarda a escolha em variáveis do hook, que resistem à volta do jogo. `tapply`, chamada por `launch_c`, põe os códigos nas 16 vagas da configuração (ponteiro em 0xF3D1C: endereço em +0x0C, valor em +0x4C, ligado em +0x6C) **depois** que o sistema gravou o OSCFG.BIN: nada fica no cartão. Quem os escreve no jogo é o sistema (0x2D9E0), que ignora endereços acima de 0x3FFFFF.
- Sem escolha para o jogo, as vagas ficam como o usuário as deixou na tela Trapaças original.

## Ficha com as opções (A em um arquivo, desde a 1.6)
- `0x2BA90(linha)` é a janela original. No começo dela, 0x2BAB4 chama `ficha_stub` (0x340B0). Em um jogo, `ficha_c` abre a ficha e devolve para onde seguir: 0x2BB20 abre o jogo e 0x2BB4A volta à lista. Nos outros arquivos devolve 0, e a janela original segue como era (três opções, com "Ver em hexa" em 0x2B824).
- A ficha desenha o texto antes de ler a foto. `vint_c` anota em `novo` os botões apertados, então A duas vezes seguidas joga sem esperar o cartão.
- Abrir `FICHAS.DAT` troca o arquivo aberto: `trapaca_c` chama `cheats()` de novo antes de ler.
- `tapply` zera as 16 vagas quando não há trapaça escolhida: a tela original de digitar códigos não existe mais, e um código antigo do `OSCFG.BIN` valeria sem ninguém ver.

## Menu principal (`src/menu.h`, desde a 1.6)
- 0x2BC10, o menu original, virou um salto para `menu_stub` (0x34060). `menu_c` desenha a tela e chama as do sistema: 0x2CA80 opções, 0x2B07E dados (não devolve nada útil em d0), 0x2D926 CD (só com 0xF3D2C diferente de 0xFFFF).
- Favoritos, recentes, busca e último jogo: `menu_c` deixa o botão em `pend`, e `idle_c` age quando a lista volta, como no atalho.

## Área antiga (0x28444 a 0x29755)
Era a tela de códigos PAR/GG do original, chamada só pelo menu principal antigo. `tools/patch.py` a zera e põe ali as funções marcadas com `VELHO` (seção `.velho` de `src/link.ld`), em `src/velho.prebuilt.bin`.

## Jogos por pasta
Com uma pasta escolhida e 12 quadros sem botão, `conta()` (`src/busca.h`) percorre a pasta e as de dentro com `walk`, no modo 3, e escreve o número no alto. Um botão interrompe.

## TEMA.DAT (big-endian, até 64 setores)
Feito pelo site (`docs/site/tema.js`) com a imagem da pessoa. Setor 0: "MDTM", u16 1. Do byte 512 em diante, um tema no formato de `tools/temas.py`, com até 560 blocos. `meu()` o lê para 0xD4000; é o tema 3 no `FAVORITO.DAT`. Ausente ou inválido, vale o tema 0. Essa memória se perde ao abrir um jogo, e `cold()` lê de novo.

## Marcas do site
O menu não lê estes bytes: em cada capa, 60 = em caixa 3D, 61 = imagem da pessoa; em cada trapaça, o segundo byte = 1 se foi a pessoa que pôs.

## Idioma (`src/idioma.h`)
- Português é o padrão; a escolha fica na palavra 6 do setor 0 do `FAVORITO.DAT` (1 = inglês). `cold()` a aplica antes do tema.
- Textos do hook: `T("volta","back")` guarda os dois juntos, com um byte 1 na frente. `text()` e `message()` escolhem; texto que vai direto para o sistema passa por `tr()`. Até 39 letras, sem acento no inglês.
- Textos do sistema: `patch.py` monta uma tabela {tamanho, u16 endereço - 0x30000, bytes} em 0x33C00, e a primeira palavra longa aponta para a segunda parte. `idioma()` troca os bytes da tabela com os do lugar; repetir a troca devolve o português. Nenhum ponteiro muda. As mensagens de partida saem em português ao ligar.
- FICHAS.DAT continua em português: `campo()` traduz o gênero e "até 2". Gênero novo em `tools/site.py`: ponha também em `gen`, em `src/ficha.h`.
- TRAPACAS.DAT: depois do texto em português, nos mesmos 80 bytes, vem o inglês, se for diferente. O menu 1.4 lê o arquivo novo, e o 1.5 lê o antigo (tudo em português). No setor 0, o u16 em 12 vale 1 quando há inglês; sem ele, o site oferece refazer.

## Simulador
Dois simuladores no mesmo processo se atrapalham: um de cada vez.
Cobre CPU, vídeo, microSD e registradores. Não cobre som, Z80, 32X, Mega CD, tempos exatos nem o jogo rodando. Os jogos de teste são arquivos falsos.

## Janelas e textos
- Cores iniciais em 0x33AD8 (4 paletas de 32 bytes), fonte em 0x20690 (blocos 0x500 em diante), peças da janela em 0x215F0 (blocos 0x10-0x1A). `0x2CECC` carrega tudo, também para o menu dentro do jogo.
- Janela: cor 1 corpo, 3 título, 4 borda, na paleta 0. O título usava a cor 15 da paleta 3, que as capas trocam; agora usa a paleta 2 (branco).
- Letras com acento: caracteres 0xA0 em diante, nos blocos 0x580-0x597, carregadas por `theme_init`. Não existem no menu dentro do jogo nem nas mensagens de partida.

## Pastas e quadro de vídeo
- Pasta atual: cluster em `lista+2` e 0xF018C; profundidade 0xF000A; pilha de clusters em 0xF000C (u32) e de posições em 0xF010C (u16); posição 0xF0008. `0x255A0(cluster)` lê uma pasta (0 = raiz). 0xF547E = página já lida; 0xFFFF obriga a reler.
- Ao abrir um jogo, o sistema troca a pasta atual por `/MEGA` antes de chegar em 0x2D84C.
- `0x2C48A` roda a cada quadro (lê os botões e conta em 0xF3D18); no fim chama `0x2DD10`, que é onde os sons entram. Dentro do jogo os sons ficam desligados (`son=0`).
