# RPG Maker Clone

## Sobre o Projeto

O **RPG Maker Clone** é uma ferramenta para criação e execução de jogos de RPG 2D. Seu objetivo é oferecer um ambiente integrado e acessível no qual desenvolvedores, designers e entusiastas possam construir mapas, configurar eventos e testar suas ideias em um único fluxo de trabalho.

O projeto foi concebido para simplificar o desenvolvimento de RPGs clássicos em grade, reunindo edição visual de cenários, gerenciamento de camadas, lógica baseada em eventos e variáveis globais em uma aplicação desktop.

## O que a Ferramenta Faz

- **Edição de mapas:** criação e personalização de cenários por meio de paleta de tiles e ferramentas de desenho (lápis, borracha, balde de preenchimento, retângulo, círculo, triângulo e polígono), com suporte a desfazer e refazer.
- **Organização por camadas:** controle independente de seleção, visibilidade, opacidade e bloqueio de camadas para facilitar a montagem de cenários complexos.
- **Sistema de eventos:** inserção e edição de eventos diretamente no mapa, com suporte a condições e múltiplas páginas de comportamento.
- **Variáveis globais:** gerenciamento de variáveis tipadas para controlar estados, progressão e interações dentro do jogo.
- **Execução e teste:** motor próprio para movimentação, colisão, renderização em camadas e interpretação de eventos, permitindo validar o projeto de forma isolada por meio do modo de teste rápido.

## Propósito

A proposta do projeto é servir como uma base prática e extensível para a criação de RPGs 2D, priorizando clareza, organização e autonomia para quem deseja projetar mundos, narrativas e mecânicas sem depender de fluxos excessivamente complexos.

## Como Executar

### Verificação e testes

No diretório `rpg_maker_clone`, execute:

```powershell
..\.venv\Scripts\python.exe scripts/verify_all.py
```

### Abrir o editor

No diretório `rpg_maker_clone`, execute:

```powershell
..\.venv\Scripts\python.exe -c "import sys; from PySide6.QtWidgets import QApplication; from editor import EditorMainWindow; app = QApplication(sys.argv); win = EditorMainWindow(); win.show(); sys.exit(app.exec())"
```
