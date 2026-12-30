# MEGA X7 Plus

Um menu melhor, com capas, ficha dos jogos, trapaças, busca, favoritos, temas e tudo em português, para o cartucho **Mega X7 Ultra Colorful** (KYTECH), um clone do EverDrive X7 para Mega Drive.

O MEGA X7 Plus é um projeto independente, feito por fã: não é um produto da KYTECH nem uma versão oficial do sistema do cartucho.

**[Instalar pelo navegador](https://ftbraian.github.io/MegaX7Plus/)** · [Passo a passo com as telas](https://ftbraian.github.io/MegaX7Plus/#como-instalar) · [Ver o menu funcionando](https://ftbraian.github.io/MegaX7Plus/#funcoes) · [Perguntas frequentes](https://ftbraian.github.io/MegaX7Plus/ajuda/)

**English:** [install from your browser](https://ftbraian.github.io/MegaX7Plus/en/) · [help](https://ftbraian.github.io/MegaX7Plus/en/help/)

![Demonstração do menu](docs/img/demo.gif)

> [!WARNING]
> **Só serve para este clone, e só para uma versão do sistema.** O programa confere o seu `MEGAOS.bin` e se recusa a continuar se ele for diferente. Não use em um EverDrive original da Krikzz nem em outros clones. Projeto não oficial, sem garantia: faça uma cópia do microSD inteiro antes.

## Meu cartucho serve?

| Caixa vermelha | Caixa preta |
|:---:|:---:|
| <img src="docs/img/cartucho-vermelho.webp" width="280" alt="Cartucho vermelho transparente, com a etiqueta Mega X7 Ultra"> | <img src="docs/img/cartucho-preto.webp" width="280" alt="Cartucho preto transparente, com a etiqueta Mega X7 Ultra"> |

A foto só ajuda a reconhecer: o que decide é a versão do `MEGAOS.bin`, que o site confere ao abrir o cartão. Se for outra, ele avisa e não altera nada.

**Este repositório não contém jogos, capas nem o sistema do fabricante.** Você usa o `MEGAOS.bin` que já está no seu cartão, e o programa aplica as mudanças em uma cópia dele.

## O que muda

| | |
|---|---|
| ![Lista com capa](docs/img/lista.png) | **Capas dos jogos**<br>A capa do jogo escolhido aparece ao lado da lista. Também há ícones para pasta, Mega Drive, Master System e 32X, e o nome completo no rodapé. |
| ![Ficha do jogo](docs/img/ficha.png) | **Ficha do jogo**<br>Foto da tela, ano, gênero, jogadores e produtora. [Saiba mais](#ficha-do-jogo). |
| ![Trapaças do jogo](docs/img/trapacas.png) | **Trapaças por jogo**<br>Só as feitas para a versão exata do seu jogo: são 1.092 jogos na lista. [Saiba mais](#trapaças). |
| ![Busca](docs/img/busca.png) | **Busca em todo o cartão**<br>Segure **C** e digite parte do nome. Os resultados aparecem enquanto você digita. |
| ![Favoritos](docs/img/favoritos.png) | **Favoritos e recentes**<br>Segure **A** para marcar um jogo com `*`, **B** para abrir os favoritos e **START** para ver os últimos 21 jogos abertos. Cabem 252 favoritos, e se você mudar um jogo de pasta, o menu o procura pelo nome. |
| ![Tema Hedgehog](docs/img/hedgehog.png) | **Três temas**<br>MEGA X7 PLUS, com a cara do site; Hedgehog, de colinas, looping e anéis; e Kombat, de pedra e fogo. São desenhos originais, sem imagens dos jogos que os inspiraram. A escolha fica guardada no cartão. |
| ![Tema e som](docs/img/tema-e-som.png) | **Troca na hora e sons**<br>Em menu principal > *Tema e som*, cada tema aparece assim que você passa por ele. Ali também se desligam os sons do menu. |
| ![Menu em inglês](docs/img/ingles.png) | **Português ou inglês**<br>O menu vem em português. Para usar em inglês, vá em menu principal > *Tema e som* > *Idioma*. A escolha fica guardada no cartão. |
| ![Opções](docs/img/opcoes.png) | **Tudo explicado**<br>Menus, janelas e avisos em português, com acentos. Cada opção tem uma explicação no rodapé. |
| ![Como usar](docs/img/como-usar.png) | **Ajuda na tela**<br>Menu principal > *Sobre* mostra todos os botões. |

**E ainda:** ao sair de um jogo, o menu volta para a mesma pasta, com o mesmo jogo selecionado.

<details>
<summary>Mais telas</summary>

| | |
|---|---|
| ![Tema MEGA X7 PLUS](docs/img/megax7.png) | ![Tema Kombat](docs/img/kombat.png) |
| ![Menu principal](docs/img/menu.png) | ![Informações do sistema](docs/img/sistema.png) |
| ![Menu do arquivo](docs/img/arquivo.png) | ![Tema Kombat com capa](docs/img/kombat-lista.png) |

</details>

As imagens foram feitas no simulador do projeto, com arquivos de teste no lugar dos jogos.

### O que já foi testado
| Função | Simulador | Cartucho |
|---|:---:|:---:|
| Capas, busca, favoritos e recentes | ✅ | ✅ |
| Tema do menu (com o visual antigo, Noite), menu em português, tela *Como usar* | ✅ | ✅ |
| Primeira tela sem a pasta `MEGA`, o nome do cartão e itens ocultos (1.1) | ✅ | ✅ |
| Temas MEGA X7 PLUS, Hedgehog e Kombat, sons, voltar à pasta do jogo | ✅ | ✅ |
| Ficha do jogo (1.2) | ✅ | ✅ |
| Jogos recentes no menu principal (1.3) | ✅ | ✅ |
| Trapaças por jogo (1.4) | ✅ | ✅ |
| Menu em inglês (1.5) | ✅ | ✅ |
| Explicação das opções no rodapé | ✅ | ainda não |

O site é testado no Chrome com um cartão simulado, e já instalou o menu em um microSD de verdade.

## Botões

| Botão | Toque | Segurando |
|---|---|---|
| Cima / baixo | escolhe | rola rápido |
| Esquerda / direita | muda a página | |
| **A** | abre a pasta; em um jogo, mostra as opções: abrir, só carregar, ficha e trapaças | marca ou tira dos favoritos |
| **B** | volta | mostra os favoritos |
| **C** | menu principal | busca em todo o cartão |
| **START** | abre o último jogo | lista os últimos 21 jogos |

Os jogos recentes também estão em menu principal > *Jogos recentes*.

**Menu dentro do jogo** (*In-game Menu*): durante o jogo, segure **baixo** e aperte **START**. Ele salva e carrega o ponto do jogo e sai para o menu. Precisa de *Menu no jogo: SIM* em menu principal > *Opções*.

Na busca: **A** digita, **B** apaga (ou sai, se não houver letras), **C** põe espaço e **START** mostra a lista.

## Instalar pelo navegador

O jeito mais fácil: **[ftbraian.github.io/MegaX7Plus](https://ftbraian.github.io/MegaX7Plus/)**. O [passo a passo](https://ftbraian.github.io/MegaX7Plus/#como-instalar) mostra cada tela e o que fazer se aparecer alguma mensagem. Depois de abrir o cartão, são três etapas, e você pode pular as que não quiser:

- **Menu:** instalar, atualizar quando sair uma versão nova, trocar de versão ou voltar ao original.
- **Capas, fichas e trapaças:** buscar as que faltam, trocar a de um jogo ou usar uma imagem sua.
- **Temas, sons e idioma:** escolher o tema, ligar ou desligar os sons e deixar o menu em português ou inglês.

Favoritos e saves são mantidos. Os arquivos do cartão não saem do seu computador. Dúvidas? Veja as [perguntas frequentes](https://ftbraian.github.io/MegaX7Plus/ajuda/) ou [relate um problema](https://ftbraian.github.io/MegaX7Plus/ajuda/#relatar): o site monta a mensagem para você.

No Chrome e no Edge para computador, ele grava direto no microSD. Nos outros navegadores, ele prepara os arquivos para você baixar e copiar. No Android, [deve funcionar com um adaptador USB](https://ftbraian.github.io/MegaX7Plus/ajuda/#celular), mas ainda não foi testado. **Copie o microSD inteiro para o computador antes.**

A página inicial mostra quantas instalações já foram feitas. Ao gravar o menu, o site só soma 1 a esse número, guardado em um serviço de fora ([Abacus](https://abacus.jasoncameron.dev/)); nada sobre você, o cartão ou os jogos é enviado. [Como funciona](https://ftbraian.github.io/MegaX7Plus/ajuda/#contador).

## Instalar pelo terminal

Você precisa de um computador (Windows, macOS ou Linux) com [Python](https://www.python.org/downloads/) 3.9 ou mais novo.

1. **Copie o microSD inteiro para o computador.** É assim que você volta atrás se algo der errado.
2. Baixe este projeto (botão verde **Code > Download ZIP**) e extraia.
3. Abra o terminal na pasta do projeto e indique o `MEGAOS.bin` **original** da sua cópia:
   ```
   python3 montar.py CAMINHO/DA/COPIA/MEGA/MEGAOS.bin
   ```
   No Windows, use `py` no lugar de `python3`.
4. Copie para a pasta `MEGA` do cartão:
   - `dist/MEGA/MEGAOS.bin`: substitui o que está lá;
   - `dist/MEGA/FAVORITO.DAT`: **só na primeira instalação**. Copiar de novo apaga seus favoritos;
   - `dist/MEGA/COVERS.DAT`: as capas, se você as criou (veja abaixo).
5. Ejete o cartão com segurança e ligue o console.

**Para voltar ao original**, copie o `MEGAOS.bin` da sua cópia de volta para a pasta `MEGA`. O programa não grava na memória interna do cartucho.

**"Este MEGAOS.bin nao e da versao suportada":** seu cartucho usa outra versão do sistema, ou o arquivo já foi modificado. A versão suportada tem este SHA-256:
```
1d95d26eab1176f83a0591405157ab939a587cf3dcbb59aa5c416b9396552a51
```

## Capas

O menu funciona sem capas. Para criá-las, junte em uma pasta as imagens (`png`, `jpg` ou `webp`) **com o mesmo nome dos jogos**, por exemplo `Meu Jogo (USA).png` para `Meu Jogo (USA).bin`. Maiúsculas, espaços e pontuação não importam.

```
python3 -m pip install pillow numpy
python3 tools/capas.py PASTA_DAS_IMAGENS data/COVERS.DAT
```
Rode o `montar.py` de novo e copie `dist/MEGA/COVERS.DAT` para o cartão. Se rodar o `capas.py` outra vez, as imagens novas se juntam às que já existem. O limite é de 7168 capas.

O projeto [libretro-thumbnails](https://github.com/libretro-thumbnails) reúne capas na pasta `Named_Boxarts` de cada console: [Mega Drive](https://github.com/libretro-thumbnails/Sega_-_Mega_Drive_-_Genesis), [Master System](https://github.com/libretro-thumbnails/Sega_-_Master_System_-_Mark_III) e [32X](https://github.com/libretro-thumbnails/Sega_-_32X).

## Ficha do jogo

Aperte **A** em um jogo e escolha **Ficha do jogo**: aparecem uma foto da tela, o nome completo, o ano, o gênero, o número de jogadores, a produtora e a editora. O que a fonte não informa fica de fora. As fichas são criadas pelo site, no passo **2. Capas**, e ficam em `MEGA/FICHAS.DAT`.

Os dados vêm do [libretro-database](https://github.com/libretro/libretro-database), licença [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.pt-br); `docs/site/fichas.json` é uma adaptação deles, com gêneros traduzidos e lacunas preenchidas com os dados de outra região do mesmo jogo, sob a mesma licença. As fotos vêm da pasta `Named_Snaps` do libretro-thumbnails.

## Trapaças

Aperte **A** em um jogo e escolha **Trapaças** (a opção só aparece nos jogos que têm). Na lista, **A** liga ou desliga, **START** abre o jogo e **B** volta. As ligadas ficam com `*`.

- Valem para um jogo só: ao abrir outro, a escolha é esquecida. Ao desligar o console, também.
- Cabem 16 códigos por vez, e algumas trapaças usam mais de um. O código mestre, quando o jogo precisa, entra sozinho.
- São só as feitas para a **versão exata** do jogo: o nome do arquivo tem de ser o mesmo da fonte. Só Mega Drive, e só códigos que mudam a ROM, os únicos que o cartucho aplica a partir do menu.
- As descrições mais comuns estão em português; as demais, em inglês, como na fonte. Com o menu em inglês, todas aparecem em inglês, desde que o `TRAPACAS.DAT` tenha sido criado para a versão 1.5: o site refaz o arquivo no passo **2. Capas**. Nem todas foram conferidas: se um jogo travar, abra-o de novo sem trapaças.

O arquivo `MEGA/TRAPACAS.DAT` é criado pelo site, no passo **2. Capas**. Os códigos vêm do [libretro-database](https://github.com/libretro/libretro-database), licença [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.pt-br); `docs/site/trapacas.json` é uma adaptação deles, filtrada e com parte das descrições traduzida, sob a mesma licença.

## Limitações
- O nome na lista mostra 20 letras; o nome completo fica no rodapé.
- O menu de dentro do jogo usa sempre as cores do tema MEGA X7 PLUS e não tem acentos.
- Depois de ligar o console, a primeira busca demora um pouco mais, porque lê os nomes de todos os jogos.

## Como funciona
O sistema original não tem código-fonte aberto. `tools/patch.py` altera poucos bytes dele, sempre conferindo os antigos, e acrescenta o nosso código, escrito em C e assembly do 68000. O que descobrimos do sistema está em [docs/sistema.md](docs/sistema.md).

| Pasta | Conteúdo |
|---|---|
| `src/` | código que roda no console, já compilado em `hook.prebuilt.bin` |
| `tools/` | aplicar as mudanças, criar capas, desenhar temas, refazer as imagens, desmontar o original |
| `docs/` | o site, sem servidor nem dependências, e as anotações sobre o sistema |
| `sim/` | simulador do cartucho: 68000, vídeo e microSD |
| `tests/` | testes automáticos do menu, no simulador, e do site, no Chrome |

### Para desenvolver
Feito e testado no macOS. Ponha o seu `MEGAOS.bin` e o seu `OSCFG.BIN` em `original/` e rode:
```
make ferramentas    # mtools, mkfs.fat e Python, dentro do projeto
make compilador     # gcc do 68000 (cerca de 30 minutos, uma vez só)
make                # compila e monta dist/MEGA
make test           # testes no simulador
make temas          # redesenha os temas
```
Para lançar uma versão do menu, acrescente-a em `VERSOES` (`tools/site.py`), rode `make && make test && make site`, envie e crie no GitHub uma *Release* com a etiqueta `v` mais o número. O site passa a oferecer a atualização. O comando `python3 tools/site.py capas` atualiza o índice de capas; com `fichas` ou `trapacas`, atualiza esses dados. O site tem páginas em português (`docs/`) e em inglês (`docs/en/`), com o mesmo programa: mudou um texto em uma, mude na outra. Os testes acusam o que faltar. Eles ficam em `tests/site.py` e precisam do `playwright` e do Chrome.

Quando uma tela mudar, refaça as imagens: `tools/fotos.py` (este README), `tools/clipes.py` (demonstrações da página inicial) e `tools/fotos_site.py` (telas do passo a passo).

Os testes usam também `data/COVERS.DAT` e `data/lista-do-pacote.tsv`, uma lista de nomes de jogos. Nenhum dos dois é distribuído, e os testes esperam nomes de jogos específicos: com outra lista, precisam de ajuste.

## Ideias para o futuro
- Temas a partir de uma imagem

Se você tem este cartucho com **outra versão** do sistema, abra uma *issue* com o SHA-256 do seu `MEGAOS.bin`. Por favor, não anexe o arquivo nem jogos.

## Créditos
- Ideia e testes no cartucho: [ftbraian](https://github.com/ftbraian)
- Fonte do site: [Archivo](https://github.com/Omnibus-Type/Archivo), licença SIL OFL 1.1
- Inspiração: [sd2snes+](https://github.com/ludufre/sd2snes), de ludufre. Nenhum código dele foi usado
- Sistema original do cartucho: KYTECH / KY cart

Licença [GPL-2.0](LICENSE) para o código deste repositório: você pode usar, mudar e distribuir, desde que publique o código das suas mudanças com a mesma licença. Mega Drive, Genesis e os nomes e capas de jogos que aparecem nas imagens pertencem aos seus donos. Projeto sem ligação com a Sega, a Krikzz ou a KYTECH.

---

Todos os projetos de ftbraian: **[retroscene.com.br/@ftbraian](https://retroscene.com.br/@ftbraian)**
