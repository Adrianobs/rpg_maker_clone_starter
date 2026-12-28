# Proposta: 018-padrao-64x64-autotile-infinito-e-assets

## Contexto e Motivação
Atualmente o projeto permite `tamanho_tile` entre `[16, 32, 48, 64]`, porém ainda utiliza dimensões menores como padrão prático e não possui separação clara entre o tileset comum e a folha dedicada de autotiles com altura livre na vertical. Além disso, o cálculo de bitmask de autotile precisa ficar isolado por bloco de terreno (evitando que terrenos diferentes se conectem indevidamente ao desenhar linhas ou retângulos) e os assets gerados precisam de canal alfa RGBA real em 64×64 com maior detalhamento visual.

## Objetivos
1. **Padronização para 64×64:** Adotar **64×64 pixels** como `tamanho_tile_padrao` e padrão de criação de mapas, canvas do editor, paleta de tileset, minimapa, runtime e script gerador de assets, mantendo compatibilidade retroativa no schema para leitura de mapas legados (`16`, `32`, `48`, `64`).
2. **Folha de autotile infinita na vertical:** Separar os autotiles dos tiles comuns em uma folha própria (`autotile_path`), com largura horizontal fixa em múltiplos de `64` e altura dinâmica/infinita na vertical (empilhando quantos blocos de terreno forem necessários).
3. **Correção da lógica de autotile por terreno:** Aplicar cálculo de bitmask/bordas exclusivamente entre células pertencentes ao **mesmo bloco de terreno** selecionado, sem puxar tiles vizinhos de outros tipos ao desenhar linhas, pincel contínuo ou retângulos.
4. **PNG RGBA com transparência real:** Garantir que tilesets e folhas de autotile com elementos de sobreposição (árvores, arbustos, montanhas, cercas, telhados, decorações) sejam salvos em PNG RGBA e renderizados com canal alfa tanto no editor (`PySide6`) quanto no runtime (`pygame-ce`).
5. **Gerador de assets 64×64 detalhado:** Atualizar o script gerador para produzir ao menos um tileset temático detalhado e uma folha de autotile dedicada (grama, água com borda orgânica, estrada de terra e parede/telhado) em 64×64 RGBA.

## Fora de Escopo
- Animação de água/tiles por múltiplos quadros (poderá ser tratada em mudança futura).
- Conversão automática em lote de mapas legados antigos de 32×32 para 64×64 com reescala de arte.
- Novo formato de arquivo binário proprietário (mantemos PNG RGBA e JSON UTF-8).

## Riscos e Mitigações
- **Risco:** Quebra de testes antigos que esperam `tamanho_tile = 32` ou `tile_id` de autotile antigo.
  - **Mitigação:** Manter `enum: [16, 32, 48, 64]` em `schemas/project.schema.json` e `schemas/map.schema.json` para compatibilidade retroativa, atualizando apenas o valor padrão para `64` e ajustando os testes de forma explícita.
- **Risco:** Desempenho de renderização no canvas/runtime com tiles 64×64 e canal alfa.
  - **Mitigação:** Usar cache de recortes (`QPixmap` no editor e `Surface.convert_alpha()`/`SRCALPHA` no runtime) fatiados uma única vez no carregamento.
