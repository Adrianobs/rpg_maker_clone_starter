# Tasks: 016-ux-eventos-context-menu

- [ ] **1. Ajustar criação e seleção de eventos no canvas (`editor/canvas.py`)**
  - Alterar clique simples (botão esquerdo) em célula vazia no modo eventos para apenas limpar a seleção atual e ocultar o inspetor (sem criar evento).
  - Implementar `mouseDoubleClickEvent` no modo eventos para criar evento explícito em célula vazia.
  - Verificar com: `<PYTHON_VENV> scripts/verify_all.py`

- [ ] **2. Implementar clipboard interno, geração de ID único e ações de menu de contexto (`editor/main_window.py` e `editor/canvas.py`)**
  - Adicionar clipboard interno em memória (`copy.deepcopy`) para eventos.
  - Implementar ações públicas/handlers para: `Novo Evento`, `Editar`, `Copiar`, `Colar` (habilitado somente com clipboard preenchido), `Duplicar` (célula adjacente livre com novo ID único) e `Deletar`.
  - No modo eventos, botão direito no canvas abre o menu de contexto correspondente (evento existente ou célula vazia) sem acionar o conta-gotas de tiles.
  - Verificar com: `<PYTHON_VENV> scripts/verify_all.py`

- [ ] **3. Implementar deleção pela tecla `Delete` (`editor/canvas.py` e `editor/main_window.py`)**
  - Permitir deletar o evento selecionado ao pressionar `Delete` quando o foco estiver no canvas/janela principal, sem interferir em campos de texto editáveis do `EventInspector`.
  - Após deletar, limpar a seleção, ocultar o `EventInspector` e manter `canvas`/`minimap` sincronizados.
  - Verificar com: `<PYTHON_VENV> scripts/verify_all.py`

- [ ] **4. Criar testes reais de UI (`tests/ui/test_event_context_menu.py`)**
  - Instanciar `EditorMainWindow()` com `pytest-qt` e validar:
    - Clique simples em célula vazia não cria evento e oculta o inspetor;
    - Duplo clique em célula vazia cria evento e exibe o inspetor;
    - Deleção via tecla `Delete` remove o evento e oculta o inspetor;
    - Ações de `Copiar`/`Colar`, `Duplicar` e `Deletar` pelo menu de contexto funcionam e mantêm IDs únicos (com `Colar` desabilitado quando o clipboard está vazio).
  - Verificar com: `<PYTHON_VENV> scripts/verify_all.py`

- [ ] **5. Atualizar spec viva e validar tudo**
  - Incorporar o delta de `changes/016-ux-eventos-context-menu/spec_delta.md` em `specs/capacidades/editor_interface/spec.md`.
  - Executar validação final: `<PYTHON_VENV> scripts/verify_all.py`.
