# Design: 014-redesign-interface-barra-unica

## Arquivos a Criar / Alterar
> Nota de fronteira: conforme `agents/planejador.yaml` (`deny: [core/**, runtime/**, editor/**]`), os nomes abaixo representam os módulos de UI esperados pela especificação viva e convenções do projeto; o agente implementador deve confirmar os nomes exatos ao abrir `editor/` e `tests/ui/`.

- `editor/` (módulo da janela principal, ex.: `editor/main_window.py`):
  - Remover o painel/barra lateral direita do `QSplitter` horizontal principal.
  - Consolidar `LayerPanel`, `MinimapWidget` e `EventInspector` em uma única barra lateral esquerda usando um `QSplitter(Qt.Orientation.Vertical)` e widgets de seção colapsável.
  - Manter o espaço/placeholder leve para a futura Árvore de Mapas (item `015`) entre a Paleta de Tileset e Camadas.
  - Substituir botões de texto longo na `QToolBar` por ícones (`QIcon`) + `toolTip` descritivo e modo `ToolButtonIconOnly` para ferramentas.
  - Conectar eventos de seleção/desseleção de evento e troca de camada/modo à visibilidade contextual (`setVisible(True/False)`) da seção do `EventInspector`.
- `editor/` (novo utilitário de ícones, ex.: `editor/icons.py`):
  - Gerar `QIcon` vetoriais/programáticos via `QPainter` (ex.: pincel, borracha, balde, retângulo, círculo, triângulo, polígono, seleção, desfazer, refazer, grade, autotile, eventos, colisão) com fallback via `QStyle`, sem depender de arquivos externos faltantes.
- `editor/` (novo widget reutilizável, ex.: `editor/collapsible_section.py`):
  - Componente `CollapsibleSection(title, content_widget)` com botão/cabeçalho clicável para expandir/minimizar o conteúdo (`setVisible`) e indicador visual de estado (seta expandido/colapsado).
- `tests/ui/test_redesign_barra_unica.py` (novo):
  - Testes automatizados com `pytest-qt` instanciando `EditorMainWindow()` real.
  - Verificam: ícones e tooltips na toolbar, ausência de barra lateral direita, presença e colapso/expansão dos painéis na barra esquerda, visibilidade contextual do `EventInspector` ao selecionar/desselecionar evento e ao trocar de camada, e sincronização de referências (`canvas`, `minimap`, `layer_panel`, `event_inspector`).

## Contratos e Schemas
- **Schemas:** nenhum arquivo em `schemas/` é alterado.
- **Fronteiras de camada:** apenas `editor/` e `tests/ui/` são tocados. `core/` e `runtime/` permanecem inalterados.
- **Persistência UTF-8:** nenhum formato JSON de mapa, evento ou variável é alterado.

## Riscos e Regressão
- **Sincronização de referências:** ao mover `LayerPanel`, `MinimapWidget` e `EventInspector` para a barra lateral esquerda, garantir que todos continuem apontando para a mesma referência de `map_data` e que redimensionamentos/edições de camada continuem sincronizando `canvas`, `minimap`, `layer_panel` e `event_inspector`.
- **Testes de UI existentes:** testes antigos em `tests/ui/` podem assumir a presença ou visibilidade inicial do `EventInspector` (antes desabilitado, agora oculto quando nenhum evento está selecionado) ou a posição dos painéis. Atualizar apenas o estritamente necessário sem enfraquecer asserts.
- **Altura mínima na barra esquerda:** em telas menores (ex.: 1280×720), muitas seções verticais simultâneas podem ficar comprimidas. O uso de `QSplitter` vertical + seções colapsáveis + rolagem onde aplicável evita que o layout quebre.
- **Independência de assets:** gerar ícones via `QPainter`/`QStyle` elimina risco de caminhos relativos quebrados ou ícones nulos em ambientes headless/CI.
