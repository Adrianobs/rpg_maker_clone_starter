# Spec Delta 005

## ADDED Requirements

### Requirement: Watchdogs de segurança no runtime
O sistema MUST monitorar loops infinitos em eventos, travamentos de renderização e corrupção de estado das variáveis em `runtime/`, levantando `WatchdogViolation` quando um limite for violado.

#### Scenario: Detecção de loop infinito em evento
- **WHEN** a execução de um evento ultrapassa o limite máximo de passos configurado no watchdog
- **THEN** o watchdog interrompe a execução e levanta `WatchdogViolation`

#### Scenario: Detecção de travamento de renderização
- **WHEN** o tempo decorrido desde o último quadro excede `max_frame_stall_seconds`
- **THEN** o watchdog de renderização detecta o travamento e levanta `WatchdogViolation`

#### Scenario: Detecção de corrupção de estado das variáveis
- **WHEN** o estado das variáveis tipadas contém um valor incompatível com o tipo declarado ou fora do schema
- **THEN** o watchdog de integridade levanta `WatchdogViolation`

### Requirement: Modo de teste rápido em subprocesso isolado
O sistema MUST permitir acionar o teste rápido no `editor/`, salvando o mapa e as variáveis atuais em JSON UTF-8 e iniciando `runtime/` em subprocesso isolado.

#### Scenario: Disparo do teste rápido a partir do editor
- **WHEN** o usuário aciona a ação **Teste Rápido** na barra de ferramentas
- **THEN** o mapa e as variáveis atuais são salvos em JSON UTF-8 e o runtime é iniciado em subprocesso isolado apontando para os arquivos salvos
