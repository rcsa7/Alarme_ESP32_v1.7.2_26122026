# Manual Técnico de Programação - Alarme de Setor ESP32

**Firmware documentado:** `v1.7.2_26122026`
**Plataforma:** ESP32 Dev Module  
**Framework:** Arduino  
**Ambiente de desenvolvimento:** Visual Studio Code + PlatformIO  
**Última revisão desta documentação:** 21/12/2026

## 1. Objetivo deste manual

Este manual explica como o sistema foi programado e como suas partes trabalham em conjunto. O projeto possui três componentes principais:

1. O firmware C++ executado no ESP32.
2. O painel web armazenado no SPIFFS e servido pelo ESP32.
3. O aplicativo Android que abre o painel em uma `WebView`.

O documento é destinado à manutenção, diagnóstico e evolução do código. O manual de operação do equipamento continua separado em `MANUAL_FUNCIONAMENTO.md`.

## 2. Visão geral da arquitetura

```mermaid
flowchart LR
    S[Sensores e botões] -->|GPIO| F[Firmware C++ no ESP32]
    F -->|GPIO e PWM| A[Relés e LEDs]
    F -->|I2C| L[LCD 20x4]
    F <-->|JSON no SPIFFS| P[Configurações persistentes]
    F <-->|NTP via UDP| N[Servidor de horário]
    F -->|HTTP porta 80| W[Painel HTML, CSS e JavaScript]
    B[Navegador] <-->|HTTP e API REST| F
    K[Aplicativo Android Kotlin] -->|WebView HTTP| W
    O[PlatformIO ou navegador] -->|OTA| F
```

O ESP32 concentra a lógica de negócio. O painel web e o aplicativo Android são clientes: eles exibem os estados enviados pelo firmware e chamam suas rotas HTTP. Portanto, fechar o navegador ou o aplicativo não interrompe o alarme, a agenda ou a leitura dos sensores.

## 3. Estrutura do projeto

| Caminho | Responsabilidade |
|---|---|
| `platformio.ini` | Define placa, framework, velocidade serial, SPIFFS e dependências C++. |
| `src/main.cpp` | Contém todo o firmware executado pelo ESP32. |
| `data/index.html` | Painel de controle web principal. |
| `data/diag.html` | Página web de diagnóstico e eventos. |
| `android-app/` | Projeto Android nativo usado como cliente do painel. |
| `README.md` | Instruções resumidas de compilação e uso do projeto. |
| `MANUAL_FUNCIONAMENTO.md` | Manual de utilização do equipamento. |
| `MANUAL_TECNICO_PROGRAMACAO.md` | Este manual técnico. |

Os arquivos da pasta `data/` não são compilados dentro do firmware. Eles são enviados separadamente para a partição SPIFFS da placa.

## 4. Linguagens e formatos usados

### 4.1 C++ com framework Arduino

Arquivo principal: `src/main.cpp`.

C++ é a linguagem de programação do firmware. Ela controla GPIOs, relés, sensores, temporizadores, rede, servidor HTTP, LCD, persistência e regras do alarme. O framework Arduino fornece as funções conhecidas `setup()` e `loop()` e APIs como `pinMode()`, `digitalRead()`, `digitalWrite()` e `millis()`.

Recursos de C++ usados no projeto:

- constantes e macros para pinagem;
- tipos inteiros, booleanos, caracteres e `String`;
- vetores para setores e agendas;
- estruturas (`struct`) para agrupar dados;
- funções para dividir responsabilidades;
- objetos de bibliotecas, como `WebServer`, `NTPClient` e `LiquidCrystal_I2C`;
- funções lambda nos eventos do OTA;
- referências, por exemplo `String&`, para alterar um valor recebido.

### 4.2 HTML

Arquivos: `data/index.html` e `data/diag.html`.

HTML é uma linguagem de marcação, não uma linguagem de programação. Ele define a estrutura visual das páginas: títulos, botões, formulários, tabelas, campos de horário e áreas de status.

### 4.3 CSS

O CSS está dentro das tags `<style>` dos arquivos HTML. É uma linguagem de estilos usada para cores, tamanhos, posicionamento, responsividade e indicação visual dos estados normal, armado, violado e ativo.

### 4.4 JavaScript

O JavaScript está dentro das tags `<script>` das páginas. Ele é executado pelo navegador ou pela `WebView` Android e tem as seguintes funções:

- consultar as APIs do ESP32 com `fetch()`;
- atualizar o painel sem recarregar a página;
- montar as tabelas de agenda;
- coletar e enviar formulários;
- enviar autenticação HTTP Basic;
- guardar credenciais no `localStorage`;
- aplicar ações rápidas à agenda.

### 4.5 JSON

JSON é um formato de troca e armazenamento de dados. O firmware o utiliza:

- nas respostas das APIs;
- no corpo de atualização da agenda;
- no arquivo `/config.json` do SPIFFS;
- no arquivo `/auth.json` do SPIFFS.

JSON não executa lógica. Ele somente representa dados em pares de chave e valor, listas e objetos.

### 4.6 Kotlin

Arquivo principal: `android-app/app/src/main/java/br/com/rober/alarmesetor/MainActivity.kt`.

Kotlin é a linguagem de programação do aplicativo Android. O aplicativo não repete a lógica do alarme: ele guarda endereço e credenciais e carrega o painel do ESP32 em uma `WebView`.

### 4.7 XML Android

Os arquivos XML em `android-app/app/src/main/res/` descrevem telas, textos, cores, temas, menus e ícones. O `AndroidManifest.xml` declara a atividade principal, a permissão de internet e a autorização de tráfego HTTP local sem TLS.

### 4.8 Kotlin DSL/Gradle e INI

- Os arquivos `*.gradle.kts` usam Kotlin DSL para configurar a compilação Android e suas dependências.
- `platformio.ini` usa o formato INI para configurar a compilação e o upload do ESP32.

Esses arquivos configuram ferramentas; eles não fazem parte da lógica executada continuamente pelo alarme.

## 5. Plataforma e bibliotecas do firmware

### 5.1 Configuração do PlatformIO

O ambiente `esp32dev` possui:

| Item | Valor |
|---|---|
| Plataforma | `espressif32` |
| Placa | `esp32dev` |
| Framework | `arduino` |
| Monitor serial | 115200 bit/s |
| Upload | 921600 bit/s |
| Sistema de arquivos | SPIFFS |
| Nível de debug do core | 0 |

A plataforma `espressif32` não está fixada em uma versão no arquivo atual. A versão efetiva depende da instalação/resolução feita pelo PlatformIO.

### 5.2 Dependências externas declaradas

| Biblioteca | Versão | Uso |
|---|---:|---|
| WiFiManager | `^2.0.17` | Conexão Wi-Fi e portal de configuração em modo AP. |
| NTPClient | `^3.2.1` | Obtenção da hora pela rede. |
| ArduinoJson | `^6.21.5` | Leitura e geração de JSON. |
| LiquidCrystal_I2C | `^1.1.4` | Controle do display LCD 20x4 via I2C. |

O símbolo `^` permite atualizações compatíveis dentro da mesma versão principal.

### 5.3 Bibliotecas fornecidas pelo framework/core ESP32

| Biblioteca | Uso no projeto |
|---|---|
| `Arduino.h` | API básica Arduino, GPIO, tempo e tipos. |
| `WiFi.h` | Conexão do ESP32 à rede sem fio. |
| `ESPmDNS.h` | Nome local `alarmeesp` e anúncio do serviço HTTP. |
| `WiFiUdp.h` | Transporte UDP utilizado pelo NTP. |
| `ArduinoOTA.h` | Atualização OTA pela rede local. |
| `WebServer.h` | Servidor HTTP e roteamento das APIs. |
| `DNSServer.h` | Suporte usado pelo portal do WiFiManager. |
| `Ticker.h` | Pisca o LED durante conexão/configuração Wi-Fi. |
| `SPIFFS.h` | Sistema de arquivos flash. |
| `HTTPUpdateServer.h` | Página de atualização OTA em `/update`. |
| `Wire.h` | Comunicação I2C com o LCD. |
| `esp_system.h` | Motivo de reset e gerador aleatório do ESP32. |
| `time.h` | Conversão do epoch NTP em dia da semana e do mês. |

## 6. Bibliotecas e configuração Android

O aplicativo usa Android Gradle Plugin `8.7.3`, Kotlin `1.9.24`, Java/JVM 17, `compileSdk 35`, `targetSdk 35` e `minSdk 26`.

| Dependência | Versão | Uso |
|---|---:|---|
| AndroidX Core KTX | `1.15.0` | APIs Android com extensões Kotlin. |
| AppCompat | `1.7.0` | Compatibilidade da atividade e dos componentes. |
| Material Components | `1.12.0` | Barra de ferramentas e interface Material. |
| AndroidX WebKit | `1.12.1` | Suporte à `WebView`. |

## 7. Pinagem e níveis elétricos lógicos

| GPIO | Direção | Função | Estado ativo |
|---:|---|---|---|
| 2 | Saída | LED interno/status Wi-Fi | Conforme rotina de status |
| 27 | Saída | Relé de pulso/teste | `HIGH` |
| 14 | Saída | Relé do alarme/buzina | `HIGH` |
| 12 | Saída | CH3: buzina auxiliar intermitente após cinco minutos e teste manual | `HIGH` |
| 13 | Saída | CH4: agenda semanal independente e teste manual | `HIGH` |
| 19 | Entrada pull-up | Sensor do setor 1 | `LOW` |
| 18 | Entrada pull-up | Sensor do setor 2 | `LOW` |
| 5 | Entrada pull-up | Botão físico ACK | `LOW` |
| 17 | Entrada pull-up | Botão de reset Wi-Fi | `LOW` por 8 segundos |
| 32 | PWM | Vermelho do LED RGB ânodo comum | PWM invertido |
| 33 | PWM | Verde do LED RGB ânodo comum | PWM invertido |
| 16 | PWM | Azul do LED RGB ânodo comum | PWM invertido |
| 21 | I2C | SDA do LCD | Barramento I2C |
| 23 | I2C | SCL do LCD | Barramento I2C |

As entradas usam `INPUT_PULLUP`. O firmware interpreta os sensores em `HIGH` como normais e em `LOW` como violados. Ele não identifica diretamente a posição mecânica do contato: a interface chama `LOW` de `ABERTO/ACIONADO`. Para um botão ligado diretamente entre GPIO e GND, pressionar produz `LOW`. Os relés foram programados com lógica direta: `HIGH` aciona e `LOW` desliga.

O `SW1` da placa é um DIP switch de quatro posições e não é um GPIO de entrada do firmware. Ele seleciona o modo das saídas analógicas multiplexadas `Vo1/Io1` e `Vo2/Io2`, associadas aos GPIO25 e GPIO26: `0-10 V` ou `0-20 mA`. A documentação disponível da placa não informa a combinação exata de `ON/OFF` de cada posição; essa configuração deve ser confirmada pela serigrafia ou pela tabela elétrica do fabricante. O botão de reset Wi-Fi do firmware é outro componente, ligado ao GPIO17.

Exemplo: para ligar um controlador que recebe `0-10 V`, deve-se selecionar a função `Vo` no `SW1` conforme a tabela do fabricante e usar o borne `Vo1` ou `Vo2`. Para um controlador que recebe `0-20 mA`, deve-se selecionar `Io` e usar o borne correspondente. Nunca se deve conectar o mesmo canal a `Vo` e `Io` ao mesmo tempo.

O LED RGB é de ânodo comum, portanto seu PWM é invertido: nível visual 255 é escrito como duty cycle 0, e nível visual 0 como duty cycle 255.

## 8. Estruturas de dados e estados principais

### 8.1 Agenda

```cpp
struct ScheduleSlot {
    bool enabled;
    char arm[9];
    char disarm[9];
};
```

Cada janela informa se está habilitada e guarda horários no formato `HH:MM:SS`. Existem:

- 7 dias na agenda semanal;
- 31 dias na agenda mensal;
- até 3 janelas por dia;
- uma lista temporária com até seis janelas: três do dia atual e até três continuações semanais da véspera.

### 8.2 Registro de eventos

```cpp
struct EventLogEntry {
    unsigned long uptimeMs;
    char timeText[10];
    char message[96];
};
```

O log é um buffer circular em RAM com capacidade para 40 eventos. Ao atingir o limite, os registros mais antigos são substituídos. Ele não é persistido após reinício.

### 8.3 Estados do alarme

| Variável | Significado |
|---|---|
| `alarmSystemArmed` | O sistema está autorizado a disparar. |
| `alarmTriggered` | O latch do alarme foi acionado. |
| `pulseActive` | O relé GPIO27 está em um pulso temporizado. |
| `alarmTestActive` | O teste temporizado do relé GPIO14 está ativo. |
| `relay12ViolationPending` | Há uma violação aguardando reconhecimento ou desarmamento, inclusive após o auto-reset do GPIO14. |
| `relay12AlarmActive` | A buzina auxiliar GPIO12 foi acionada após cinco minutos. |
| `relay12ViolationTime` | Instante da primeira violação pendente; novos disparos não reiniciam a contagem. |
| `relay12CycleTime` / `relay12BlinkState` | Instante e fase do ciclo intermitente independente do CH3. |
| `relay13ScheduledActive` | O relé GPIO13 está dentro de uma janela semanal habilitada. |
| `violatedSector` | Primeiro setor considerado no disparo atual. |
| `sectorViolated[]` | Memória dos setores que violaram durante o disparo. |
| `waitSensorsNormalizationAfterAck` | Bloqueia novo disparo até todos os sensores normalizarem. |
| `scheduleStateInitialized` | Indica que o estado inicial já foi sincronizado com a agenda. |

## 9. Organização dos métodos do firmware

### 9.1 Diagnóstico e eventos

| Método | Responsabilidade |
|---|---|
| `getResetReasonText()` | Converte o motivo de reset do ESP32 em texto. |
| `addEventLog()` | Insere evento no buffer circular e no monitor serial. |
| `handleDiagAPI()` | Gera diagnóstico de memória, rede, reset, agenda e sensores. |
| `handleEventsAPI()` | Entrega os eventos em JSON. |
| `handleDiagPage()` | Serve `diag.html` ou uma página de emergência. |

### 9.2 LED RGB e indicação local

| Método | Responsabilidade |
|---|---|
| `writeRgbCommonAnodeLevels()` | Converte brilho lógico em PWM invertido. |
| `writeRgbCommonAnode()` | Liga ou desliga cada cor em intensidade total. |
| `updateRgbIndicator()` | Escolhe cor e pisca conforme a prioridade de estados. |
| `tick()` | Alterna o LED interno durante a configuração Wi-Fi. |

Prioridade do RGB, da maior para a menor:

| Prioridade | Estado | Cor | Comportamento |
| ---: | --- | --- | --- |
| 1 | Alarme disparado | Vermelho | Pisca a cada 400 ms |
| 2 | Pulso GPIO27 ativo | Verde | Pisca a cada 400 ms |
| 3 | Teste do relé GPIO14 | Violeta | Pisca a cada 400 ms |
| 4 | Sistema armado | Azul | Fixo |
| 5 | Sistema desarmado | Amarelo | Fixo |

A conversão para o hardware usa PWM invertido porque o LED é de ânodo comum. A mistura vermelho + azul gera violeta; a mistura vermelho + verde gera amarelo.

### 9.3 Wi-Fi e credenciais

| Método | Responsabilidade |
|---|---|
| `configModeCallback()` | Registra a entrada no portal Wi-Fi e atualiza LED/LCD. |
| `saveConfigCallback()` | Marca a configuração para persistência. |
| `generateRandomSecret()` | Cria uma senha aleatória com `esp_random()`. |
| `ensureCredentialNotEmpty()` | Preenche uma credencial vazia. |
| `saveAuthConfig()` | Grava `/auth.json`. |
| `loadAuthConfig()` | Carrega credenciais e aplica as regras atuais. |
| `requireControlAuth()` | Exige autenticação HTTP Basic nas ações críticas. |

Na versão documentada, painel e OTA web são forçados para `admin/admin`. A senha do OTA LAN é gerada quando não existe e persistida em `/auth.json`.

### 9.4 Validação e agenda

| Método | Responsabilidade |
|---|---|
| `sanitizeConfigValues()` | Limita durações a intervalos seguros definidos no código. |
| `parseTimeToSeconds()` | Converte `HH:MM` ou `HH:MM:SS` em segundos do dia. |
| `normalizeTimeString()` | Limpa o horário, acrescenta segundos e valida. |
| `setScheduleSlotDefault()` | Inicializa uma janela. |
| `setDayScheduleDefault()` | Inicializa as três janelas de um dia. |
| `initDefaultSchedules()` | Cria agenda semanal padrão e mensal desabilitada. |
| `sanitizeDaySchedule()` | Corrige horários inválidos de um dia. |
| `sanitizeSchedules()` | Valida toda a agenda. |
| `isInsideArmedWindow()` | Testa se um horário pertence a uma janela. |
| `isInsideWeeklyWindow()` | Avalia a janela semanal pelo dia de início ou sua continuação na véspera. |
| `isInsideActiveScheduleWindow()` | Aplica o cálculo semanal isolado ou o cálculo original mensal/base. |
| `dayHasEnabledSlots()` | Verifica se o dia possui alguma janela habilitada. |
| `copyDayToActiveSchedule()` | Copia as janelas habilitadas para a agenda ativa. |
| `setActiveWindowSummary()` | Escolhe o resumo de horários publicado na API e apresentado no painel. |
| `getCurrentDateParts()` | Obtém dia da semana e dia do mês pelo epoch NTP. |
| `selectActiveSchedule()` | Aplica prioridade semanal, mensal e fallback, incluindo continuações semanais. |
| `isInsideAnyArmedWindow()` | Testa as até seis janelas selecionadas. |

Uma janela comum, por exemplo 08:00 a 18:00, usa a condição `agora >= início && agora < fim`. Uma janela que atravessa a meia-noite, por exemplo 22:00 a 06:00, usa `agora >= 22:00 || agora < 06:00`. Horários iguais representam janela desabilitada na prática.

### 9.5 Sensores e violações

| Método | Responsabilidade |
|---|---|
| `gpioBySector()` | Traduz setor 1..2 para seu GPIO. |
| `isAnySectorSensorActive()` | Verifica se algum sensor está em `LOW`. |
| `clearViolationState()` | Limpa a memória do disparo anterior. |
| `registerSectorViolation()` | Registra setor e instante da primeira violação. |
| `getViolatedCount()` | Conta setores violados no ciclo atual. |
| `getViolationOrderText()` | Ordena setores pelo instante de violação. |

`getViolatedCount()` é chamado por `handleStatusAPI()` para publicar `violated_count`. `getViolationOrderText()` existe, mas não é chamado pelas rotas nem pelo ciclo principal.

### 9.6 LCD

| Método | Responsabilidade |
|---|---|
| `lcdPrintLine()` | Escreve uma linha com no máximo 20 caracteres e limpa o restante. |
| `showTemporaryLcdLine3()` | Mostra uma mensagem temporária na quarta linha. |
| `requestLcdBacklight()` | Mantém o backlight ligado por uma duração. |
| `applyLcdBacklightPolicy()` | Liga o backlight em eventos e o desliga fora deles. |
| `updateLcdStatus()` | Exibe versão, IP, hora e estado/violação. |

No `setup()`, o firmware consulta `0x27`, `0x3F` e `0x23`, nessa ordem, usando o primeiro endereço que responder. Somente então cria `LiquidCrystal_I2C` para 20 colunas e 4 linhas. Se nenhum responder, registra a falha e mantém `lcd == nullptr`; as rotinas de escrita e backlight ignoram o LCD ausente. Essa consulta detecta resposta I2C, não confirma visualmente os caracteres.

O backlight acompanha `pulseActive`, `alarmTestActive`, `alarmTriggered`, `wifiConfigPortalActive` e a retenção temporária. `relay12AlarmActive` não integra essa política nem a prioridade do RGB: CH3 sozinho não mantém iluminação nem indicação local exclusiva.

### 9.7 Persistência

| Método | Responsabilidade |
|---|---|
| `loadConfig()` | Lê `/config.json`, inclusive formatos antigos de agenda. |
| `saveConfig()` | Grava parâmetros e agendas quando `shouldSaveConfig` está ativo. |

O suporte ao formato antigo permite carregar um dia com apenas `enabled`, `arm_time` e `disarm_time`. O formato atual usa o vetor `windows` com até três itens.

### 9.8 Controle do alarme

| Método | Responsabilidade |
|---|---|
| `performAlarmAcknowledge()` | Silencia GPIO14, cancela contagem/alarme automático CH3, limpa violações e trata sensores ainda ativos sem desarmar. |
| `startRelay12ViolationTimer()` | Memoriza o início da primeira violação ainda pendente. |
| `updateRelay12Violation()` | Inicia CH3 após 300 s e alterna sua fase usando os tempos do ciclo do GPIO14. |
| `resetRelay12Violation()` | Cancela contagem/alarme automático CH3, preservando um eventual teste manual. |
| `applyAuxRelayOutputs()` | Combina teste manual com a fase automática do CH3 e a agenda do CH4. |
| `handleAuxRelayTest()` | Inicia teste contínuo de um relé auxiliar pelo tempo `pulseDurationMs`. |
| `handleRelay12Test()` / `handleRelay13Test()` | Expõem os testes autenticados de CH3 e CH4. |
| `handleManualPulse()` | Inicia pulso GPIO27 sem alterar o estado armado. |
| `handleSectorTest()` | Lê um setor sob demanda sem disparar o alarme. |
| `handleManualAlarmTest()` | Aciona GPIO14 pela duração configurada do teste, se não houver alarme. |
| `handleAlarmAcknowledge()` | Expõe o reconhecimento pela API autenticada. |

Após o ACK, se algum sensor continuar em `LOW`, o sistema permanece armado, mas não dispara novamente. O bloqueio só é removido quando todos retornam a `HIGH`.

### 9.9 Servidor HTTP

| Método | Responsabilidade |
|---|---|
| `setNoCacheHeaders()` | Impede cache das páginas e respostas dinâmicas. |
| `sendSpiffsFile()` | Transmite um arquivo do SPIFFS. |
| `handleStatusAPI()` | Entrega estados atuais em JSON. |
| `handleConfigAPI()` | Entrega parâmetros e agendas em JSON. |
| `handleScheduleUpdateAPI()` | Valida e salva a agenda recebida. |
| `handleConfigUpdate()` | Valida limites e salva parâmetros básicos. |
| `handleRoot()` | Serve `index.html` ou uma página de emergência. |

As páginas de emergência incorporadas ao C++ permitem diagnosticar um upload SPIFFS ausente. Elas não substituem o painel completo.

## 10. Inicialização em `setup()`

A função `setup()` roda uma única vez após ligar ou reiniciar o ESP32:

1. Inicia a serial em 115200 bit/s e registra o motivo do boot.
2. Inicia I2C em SDA=21/SCL=23 e detecta o LCD 20x4 em `0x27`, `0x3F` ou `0x23`; registra ausência se nenhum responder.
3. Configura sensores e botões como `INPUT_PULLUP`.
4. Configura relés e LEDs como saídas e os coloca em estado seguro.
5. Configura três canais PWM de 5 kHz e 8 bits para o RGB.
6. Monta o SPIFFS; se necessário, tenta formatar e reiniciar.
7. Inicializa agendas padrão e carrega `/config.json` e `/auth.json`.
8. Tenta conectar ao Wi-Fi com WiFiManager, com limite de 15 segundos para a tentativa inicial.
9. Se não houver rede salva, disponibiliza o AP `Alarme_ES32C14_v1.7.2_26122026`.
10. Durante o portal, continua avisando no LCD se algum sensor estiver ativo.
11. Reinicia após 120 segundos sem conseguir conexão.
12. Inicia mDNS, OTA LAN, NTP, OTA web e servidor HTTP.
13. Registra as rotas, inicia o servidor e atualiza LCD/RGB.

A espera pela conexão Wi-Fi é bloqueante durante o boot. A tentativa inicial do WiFiManager é limitada a 15 segundos; sem conexão, o portal é processado em modo não bloqueante durante a espera, enquanto o firmware verifica sensores. A lógica normal do alarme só começa após a conexão.

## 11. Ciclo principal em `loop()`

Após a inicialização, `loop()` roda repetidamente e coordena o sistema:

```mermaid
flowchart TD
    A[Início do loop] --> B[Atender OTA e cliente HTTP]
    B --> C[Verificar botão reset Wi-Fi]
    C --> D[Aplicar debounce e ACK físico]
    D --> F[Encerrar testes temporizados dos reles]
    F --> G[Normalizar sensores após ACK]
    G --> H[Detectar e memorizar violações]
    H --> I[Alternar relé do alarme ou aplicar timeout]
    I --> Aux[Atualizar contagem e intermitencia do CH3]
    Aux --> J{Passou 1 segundo?}
    J -->|Sim| K[Salvar, atualizar NTP, agenda e LCD]
    K --> L[Tratar entrada/saída da janela e pulso]
    J -->|Não| M[Atualizar RGB]
    L --> M
    M --> A
```

O funcionamento normal usa temporização cooperativa com `millis()`. Assim, o processador não fica parado esperando um relé terminar. O pulso, a intermitência, o teste e o backlight guardam o instante inicial e são encerrados em passagens posteriores do `loop()`.

Exceções bloqueantes explícitas:

- espera de conexão Wi-Fi no `setup()`;
- `delay(10)` dentro dessa espera;
- `delay(300)` antes de reiniciar após o reset físico do Wi-Fi.

## 12. Máquina de estados do alarme

```mermaid
stateDiagram-v2
    [*] --> Desarmado
    Desarmado --> Armado: entra na janela agendada
    Armado --> Disparado: sensor em LOW
    Disparado --> AguardandoNormalizacao: ACK com sensor ativo
    Disparado --> Armado: ACK com sensores normais
    Disparado --> Armado: timeout automático
    AguardandoNormalizacao --> Armado: todos os sensores em HIGH
    Armado --> Desarmado: sai da janela agendada
    Disparado --> Desarmado: sai da janela agendada
    AguardandoNormalizacao --> Desarmado: sai da janela agendada
```

Quando ocorre um disparo, `alarmTriggered` funciona como latch: mesmo que o sensor volte ao normal, o alarme continua seu ciclo até ACK ou timeout. O relé GPIO14 alterna entre ligado e desligado usando `cycle_on` e `cycle_off`.

O diagrama representa o alarme principal; o CH3 possui estado independente, que pode continuar após esse timeout. O pulso manual GPIO27 não arma nem desarma o estado lógico.

Limites aplicados pelo firmware:

| Parâmetro | Mínimo | Máximo | Padrão |
|---|---:|---:|---:|
| Pulso GPIO27 | 1 s | 60 s | 5 s |
| GPIO14 e CH3 ligados no ciclo | 100 ms | 5000 ms | 500 ms |
| GPIO14 e CH3 desligados no ciclo | 100 ms | 5000 ms | 500 ms |
| Timeout do disparo real | 10 s | 7200 s | 300 s |
| Teste manual GPIO14 | 1 s | 7200 s | 2 s |

### 12.1 Locais de ajuste dos tempos

Em `src/main.cpp`, os valores iniciais são:

```cpp
long alarmCycleDurationMs = 500;
long alarmCycleIntervalMs = 500;
long alarmTimeoutMs = 300000;
long alarmTestDurationMs = 2000;
const unsigned long RELAY12_ALARM_DELAY_MS = 5UL * 60UL * 1000UL;
```

`alarmTimeoutMs` controla somente o auto-reset do GPIO14. `RELAY12_ALARM_DELAY_MS` controla o atraso do CH3 desde a primeira violação e não é configurável pela web. Os tempos de ciclo são compartilhados, mas cada relé usa seu próprio instante e fase.

`loadConfig()` substitui os valores iniciais pelos persistidos em `/config.json`. O painel envia `alarm_timeout_s` e `timeout_s` em segundos; `cycle_on` e `cycle_off` são enviados em milissegundos. Para alterar um equipamento já configurado, salve os parâmetros pelo painel; recompilar o padrão não substitui os valores persistidos.

## 13. Funcionamento da agenda

A agenda principal do alarme é recalculada uma vez por segundo, após a atualização do NTP. `selectActiveSchedule()` escolhe uma fonte e copia suas janelas para `activeScheduleWindows`; `isInsideAnyArmedWindow()` determina se o resultado combinado mantém o sistema armado.

### 13.1 Hierarquia exata das fontes

A ordem é **semanal > mensal > fallback**. A decisão depende da existência de regras habilitadas para a data, não de uma busca pela janela que esteja ativa naquele instante:

| Nível | Fonte selecionada | Condição no código | Efeito sobre fontes inferiores |
| ---: | --- | --- | --- |
| 1 | Semanal (`weekly`) | Existe ao menos uma janela habilitada para o dia da semana atual, **ou** uma janela noturna habilitada da véspera ainda está em andamento. | Mensal e fallback são ignorados enquanto a fonte semanal for selecionada, inclusive fora das janelas de hoje. |
| 2 | Mensal (`monthly`) | Não foi selecionada a semanal e existe ao menos uma janela habilitada para o dia do mês atual. | Fallback é ignorado nesse dia, inclusive fora dos horários mensais. |
| 3 | Base (`fallback`) | Não há regra semanal aplicável nem janela mensal habilitada para o dia atual; também é o padrão quando a data NTP não está disponível. | Usa `armTime` e `disarmTime`, os horários globais da configuração base. |

**Habilitada não significa ativa agora.** Se houver qualquer janela semanal habilitada para hoje, a semanal controla o dia inteiro. Por exemplo, uma janela semanal 22:00-06:00 deixa o alarme desarmado antes das 22:00, mesmo que a mensal ou o fallback pedisse armamento nesse horário. A regra mensal funciona do mesmo modo: uma janela habilitada para o dia seleciona a fonte mensal o dia inteiro e impede que o fallback seja usado.

Uma janela semanal noturna pertence ao dia em que começa. Na virada, sua continuação da véspera só permanece prioritária quando `arm > disarm` e o horário atual ainda é menor que o horário de desarme. Se também houver regra habilitada para o dia atual, a fonte semanal continua selecionada e as janelas atuais e as continuações válidas da véspera entram no cálculo combinado.

Exemplos:

1. **Semanal bloqueia mensal:** segunda-feira tem janela semanal habilitada para 22:00-06:00 e a mensal do dia também está habilitada para 08:00-18:00. A fonte é semanal o dia inteiro. O sistema fica desarmado antes das 22:00; a janela mensal das 08:00 não é executada.
2. **Mensal bloqueia fallback:** não há regra semanal aplicável e o dia 15 possui janela mensal habilitada para 22:00-06:00. A fonte é mensal durante o dia 15; o fallback não substitui a mensal entre 06:00 e 22:00.
3. **Fallback selecionado:** não há regra semanal para hoje nem janela mensal habilitada para o número do dia. Somente nesse caso os horários base determinam a janela.
4. **Continuação semanal:** domingo tem 22:00-04:00 e segunda não tem regra semanal. A janela de domingo continua sendo a fonte semanal na madrugada de segunda até 04:00. Depois, passa-se à mensal de segunda, se habilitada, ou ao fallback. Se a fonte seguinte também determinar armado, não há pulso intermediário.

`activeScheduleSource` informa a fonte escolhida (`weekly`, `monthly` ou `fallback`) e é publicado em `/api/status` como `schedule_source`. `active_arm_time` e `active_disarm_time` resumem uma janela ativa ou, quando nenhuma está ativa, a primeira janela da fonte selecionada; não descrevem todas as janelas.

### 13.2 Cálculo das janelas e transições

Na fonte semanal, `isInsideWeeklyWindow()` associa cada janela ao dia em que começa: a janela diurna testa `agora >= armar && agora < desarmar`; a janela noturna do próprio dia testa `agora >= armar`; a continuação da véspera testa `agora < desarmar`. O horário de armar é inclusivo, o de desarmar é exclusivo e horários iguais nunca armam.

Mensal e fallback usam `isInsideArmedWindow()`: uma janela diurna usa o intervalo semiaberto; uma noturna usa `agora >= armar || agora < desarmar`. Essas fontes usam a regra selecionada para a data atual e não montam uma continuação separada da data anterior como a semanal.

As até três janelas habilitadas da fonte são combinadas por OU: o alarme fica armado se qualquer janela estiver ativa. Na agenda semanal podem ser avaliadas até três janelas do dia atual e até três continuações da véspera. Janelas sobrepostas ou encostadas não causam pulsos intermediários; uma lacuna em que nenhuma janela esteja ativa gera uma transição para desarmado.

No `loop()`, o resultado atual é comparado com `previousInsideArmedWindow`:

- Na primeira avaliação após o boot, `alarmSystemArmed` sincroniza com a janela vigente **sem pulso no GPIO27**. O estado externo da central deve estar coerente, pois o ESP32 não recebe retorno de confirmação.
- Uma transição de desarmado para armado inicia o pulso GPIO27 e define `alarmSystemArmed = true`.
- Uma transição de armado para desarmado limpa o estado do alarme e inicia o pulso GPIO27 para desarmar.
- Se a prioridade muda de fonte, mas o resultado combinado continua armado (ou continua desarmado), não há transição nem pulso.
- A avaliação ocorre uma vez por segundo; essa é também a cadência de detecção da entrada ou saída da janela.
- O pulso manual GPIO27 não altera `alarmSystemArmed` nem `previousInsideArmedWindow`; não é uma fonte de agenda.

### 13.3 Configuração pela interface web e salvamento

O painel obtém as regras por `GET /api/config`. O JavaScript monta as tabelas semanal, mensal e a tabela independente de GPIO13. Cada dia da agenda do alarme possui até três itens `{enabled, arm_time, disarm_time}`. Os atalhos de preenchimento alteram os campos HTML no navegador, mas não enviam nem salvam as alterações sozinhos.

As tabelas mostram a hora do ESP32 em uma caixa destacada: no J1 de cada dia semanal e mensal, entre **Armar** e **Desarmar**, e em cada dia do CH4/GPIO13, entre **Ligar** e **Desligar**. O JavaScript preenche essas caixas com `current_time` de `/api/status`, atualizado a cada 2,5 segundos enquanto a página está visível. O valor é somente informativo e não faz parte do JSON enviado ao salvar as agendas.

Ao clicar em **Salvar Agendamento Semana e Mes**, `collectSchedules()` monta o JSON e envia `POST /api/schedule` com autenticação de controle. `handleScheduleUpdateAPI()` exige os arrays `weekly`, `monthly` e `relay13_weekly`, valida os horários, sanitiza as regras e grava a configuração em `/config.json` no SPIFFS. O painel só deve considerar a operação concluída após confirmar sucesso; JSON ou horário inválido retorna erro HTTP.

Os horários globais de fallback são editados em **Configuracao Base** e enviados separadamente por `POST /api/config/update`, usando **Salvar Configuracoes**. Salvar a configuração base não substitui as regras semanais/mensais; salvar a agenda não altera os horários globais de fallback.

O indicador **Fonte Agenda** lê `schedule_source` de `/api/status`; ele confirma qual nível da hierarquia está sendo aplicado agora. A página não calcula a prioridade localmente: a decisão pertence ao firmware.

### 13.4 Relés auxiliares

O GPIO12 aciona a buzina auxiliar de forma intermitente cinco minutos após o primeiro disparo por violação, com os mesmos tempos ligado e desligado do GPIO14, mas em ciclo independente. A contagem continua após o auto-reset do GPIO14 e não é reiniciada por novos disparos. O ACK, físico ou pela web, cancela a contagem ou desliga o acionamento automático mesmo após o auto-reset; o desarmamento agendado também o cancela. O teste manual do GPIO12 continua independente.

Com `alarm_timeout_s = 300`, o auto-reset do GPIO14 e o início do CH3 ocorrem 300 s após o primeiro disparo, sem somar os dois tempos. O CH3 não possui timeout automático próprio. Normalizar o sensor não cancela a contagem; mantê-lo em `LOW` pode causar novo disparo do GPIO14 após seu auto-reset.

O estado auxiliar também é limpo na sincronização inicial e em um novo armamento agendado. Reiniciar perde a contagem, pois os estados ficam somente em RAM. Os testes manuais de CH3/CH4 duram `pulseDurationMs`, não iniciam a contagem e mantêm a saída em `HIGH` durante o teste. No CH3, o teste tem prioridade sobre a fase desligada do alarme automático.

`relay13_weekly_schedule` armazena uma janela independente para cada dia da semana, inicialmente desativada. Cada item possui `enabled`, `on_time` e `off_time`. Dentro da janela, o firmware mantém o GPIO13 em `HIGH`; fora dela, mantém `LOW`, exceto durante o teste manual. A agenda combina a janela do dia atual com a continuação noturna da véspera, sem participar da hierarquia do alarme principal.

O offset NTP está fixo em UTC-3 (`BRAZIL_UTC_OFFSET_SECONDS`). O código não aplica automaticamente horário de verão nem configuração de fuso pelo painel.

## 14. Persistência no SPIFFS

### 14.1 `/config.json`

Armazena:

- horários globais de armar e desarmar;
- duração do pulso;
- tempos ligado e desligado do ciclo do alarme;
- timeout do disparo GPIO14 e duração do teste manual GPIO14;
- 7 dias da agenda semanal;
- 31 dias da agenda mensal;
- até 3 janelas em cada dia da agenda do alarme;
- uma janela semanal por dia para o GPIO13 (`relay13_weekly_schedule`).

A contagem e o acionamento do CH3 não são persistidos. Seu atraso é definido pela constante `RELAY12_ALARM_DELAY_MS`, não por uma chave do JSON.

### 14.2 `/auth.json`

Armazena:

- usuário e senha do painel/REST;
- usuário e senha do OTA web;
- senha do OTA LAN.

### 14.3 Arquivos web

`/index.html` e `/diag.html` também ficam no SPIFFS, mas são enviados a partir da pasta `data/` durante `uploadfs`.

## 15. API HTTP do ESP32

O servidor roda na porta 80.

| Método e rota | Autenticação | Função |
|---|---|---|
| `GET /` | Não | Serve o painel principal. |
| `GET /diag` | Não | Serve a página de diagnóstico. |
| `GET /api/status` | Não | Retorna hora, alarme, sensores, relés e agenda ativa. |
| `GET /api/config` | Não | Retorna parâmetros, versão e agendas. |
| `GET /api/diag` | Não | Retorna diagnóstico técnico. |
| `GET /api/events` | Não | Retorna até 40 eventos em RAM. |
| `GET /api/pulse` | Basic | Aciona o pulso GPIO27 sem alterar o armamento. |
| `GET /api/test-sector?sector=1` | Basic | Lê um setor de 1 a 2. |
| `GET /api/alarm-test` | Basic | Testa o relé GPIO14 pela duração configurada em `timeout_s`. |
| `GET /api/relay12-test` | Basic | Testa CH3/GPIO12 pelo tempo `pulse_duration`. |
| `GET /api/relay13-test` | Basic | Testa CH4/GPIO13 pelo tempo `pulse_duration`. |
| `GET /api/ack` | Basic | Reconhece e silencia o alarme. |
| `POST /api/config/update` | Basic | Salva parâmetros em formulário URL encoded. |
| `POST /api/schedule` | Basic | Salva agenda em JSON. |
| `GET/POST /update` | Basic | Interface de atualização OTA web. |

Exemplo resumido de `/api/status`:

```json
{
  "current_time": "22:15:00",
  "alarm_triggered": false,
  "pulse_relay": false,
  "alarm_relay": false,
  "relay12_active": false,
  "relay12_alarm_active": false,
  "relay13_active": false,
  "alarm_armed": true,
  "reed1_active": false,
  "sector1_violated": false,
  "violated_sector": 0,
  "active_arm_time": "22:00:00",
  "active_disarm_time": "06:00:00",
  "schedule_source": "weekly"
}
```

`relay12_active` é a leitura instantânea do nível da saída GPIO12. `relay12_alarm_active` é o estado do alarme auxiliar, que permanece verdadeiro nas pausas do ciclo. Nenhum desses campos confirma fisicamente o contato do relé ou o som da buzina. O estado pendente da contagem anterior aos cinco minutos não é publicado nessa API.

Resultados HTTP relevantes:

- `200`: ação realizada ou consulta atendida;
- `303`: configuração salva e redirecionada;
- `400`: parâmetro, horário ou JSON inválido;
- `401`: autenticação necessária/incorreta;
- `405`: método HTTP não permitido;
- `409`: ação conflita com um estado já ativo;
- `500`: erro interno, como setor sem GPIO correspondente.

## 16. Painel web

### 16.1 Fluxo de atualização

Ao abrir `index.html`, o JavaScript:

1. Consulta `/api/config` e monta formulários e tabelas.
2. Consulta `/api/status` e desenha os estados.
3. Repete `/api/status` a cada 2,5 segundos quando a página está visível.
4. Envia ações críticas com o cabeçalho `Authorization: Basic ...`.
5. Atualiza a interface após cada ação.

A página de diagnóstico consulta `/api/diag` e `/api/events` a cada 3 segundos quando está visível.

Na caixa **Setores**, o indicador `sector-relay12` mostra `CH3 (GPIO 12): ALARME ATIVO` enquanto `relay12_alarm_active` for verdadeiro. Sem alarme automático, mostra `ACIONADO` se `relay12_active` estiver verdadeiro, ou `DESLIGADO` caso contrário. O estado de alarme permanece destacado nas pausas da saída intermitente; o indicador separado de teste mostra apenas a saída instantânea.

### 16.2 Métodos JavaScript principais

| Grupo | Métodos | Função |
|---|---|---|
| Credenciais | `readStoredCredential`, `getControlCredentials`, `toBasicHeader`, `ensureCredentials` | Obtêm e preparam autenticação. |
| Ações | `apiControl`, `apiTestSector` | Chamam ações do firmware. |
| Exibição | `setPill`, `safeTime`, `updateStatus` | Atualizam indicadores e sensores. |
| Agenda | `normalizeWindowItem`, `normalizeDaySchedule`, `scheduleWindowInputs`, `scheduleRow`, `drawSchedules`, `collectSchedules` | Convertem agenda entre JSON e formulário. |
| Atalhos | `getQuickTimes`, `applyWeeklyIndexes`, `applyMonthlyAll` | Aplicam horários em lote. |
| Inicialização | `loadConfig` | Carrega configuração e versão. |

## 17. Aplicativo Android

O aplicativo possui uma única atividade, `MainActivity`.

Fluxo:

1. Lê host, usuário e senha de `SharedPreferences`.
2. Se não houver host, abre o diálogo de conexão.
3. Normaliza o host, acrescentando `http://` quando necessário.
4. Abre a raiz do painel com usuário e senha na query string.
5. O JavaScript guarda esses valores em `localStorage`.
6. Quando a `WebView` recebe desafio HTTP Basic, `onReceivedHttpAuthRequest()` fornece as mesmas credenciais.
7. A barra mostra progresso e o app informa falhas da página principal.

O atalho de AP preenche `http://192.168.4.1`, endereço padrão do portal local do ESP32.

Métodos Kotlin principais:

| Método | Função |
|---|---|
| `onCreate()` | Inicializa tela, menu, `WebView`, autenticação e primeira carga. |
| `onBackPressed()` | Volta no histórico web antes de fechar o app. |
| `loadConfiguredPanel()` | Monta a URL final e carrega o painel. |
| `showError()` | Exibe falha de conexão. |
| `showConnectionDialog()` | Edita e valida host e credenciais. |
| `normalizeHost()` | Garante o protocolo HTTP/HTTPS. |
| `readConfig()` | Lê `SharedPreferences`. |
| `saveConfig()` | Salva `SharedPreferences`. |

### 17.1 Onde encontrar o APK

O APK não fica dentro do firmware do ESP32 nem é criado pelo PlatformIO. Ele é gerado separadamente pelo Gradle, dentro do projeto `android-app`.

Depois da compilação, procure nestes caminhos:

| Tipo | Caminho a partir da raiz do projeto | Uso recomendado |
|---|---|---|
| Debug | `android-app/app/build/outputs/apk/debug/app-debug.apk` | Testes e instalação manual durante o desenvolvimento. |
| Release | `android-app/app/build/outputs/apk/release/app-release.apk` | Distribuição, desde que esteja assinado corretamente. |

O APK pronto para instalação é publicado na área **Releases** do GitHub:

`https://github.com/rcsa7/Alarme_Setor_VsCode_ESP32_v1.6.4_App_08082026_Estavel/releases/tag/v1.6.4_080826`

- Arquivo desta versão: `Alarme_Setor_Android_v1.0.0.apk`
- Tamanho: 4.762.038 bytes
- SHA-256: `24C7B9065DE5583913F67DFD3EBF4DE5159302EF53055C7D48AD4C8A3A66427A`

Os diretórios `build/` são arquivos gerados e não são armazenados no histórico do código. Para baixar o instalador, use o arquivo anexado à Release, e não os pacotes automáticos **Source code**.

Para gerar o APK de debug no Windows:

```powershell
cd android-app
.\gradlew.bat assembleDebug
```

Ao final, confirme a existência de:

```text
android-app/app/build/outputs/apk/debug/app-debug.apk
```

Também é possível abrir a pasta `android-app` no Android Studio, aguardar a sincronização do Gradle e usar **Build > Build APK(s)**.

### 17.2 Como transferir o APK para o celular

O arquivo `app-debug.apk` ou `app-release.apk` pode ser transferido por:

- cabo USB;
- Google Drive, OneDrive ou serviço equivalente;
- e-mail ou aplicativo de mensagens, quando permitido;
- compartilhamento pela rede local.

Não altere a extensão `.apk`. No celular, localize o arquivo pelo aplicativo **Arquivos**, **Meus Arquivos** ou pelo gerenciador de downloads.

### 17.3 Como instalar manualmente no Android

Os nomes das telas podem variar conforme o fabricante e a versão do Android.

1. Toque no arquivo APK no celular.
2. Se o Android bloquear a instalação, abra a opção apresentada para permitir aplicativos dessa fonte.
3. Autorize temporariamente o aplicativo usado para abrir o APK, como **Arquivos**, **Chrome** ou **Drive**.
4. Volte à instalação e toque em **Instalar**.
5. Ao terminar, toque em **Abrir**.
6. Por segurança, a autorização para instalar aplicativos desconhecidos pode ser desativada novamente.

Instale somente APK gerado a partir deste projeto ou recebido de uma fonte confiável. O Android poderá exibir alertas adicionais para APKs de debug ou distribuídos fora da Play Store.

### 17.4 Primeira configuração do aplicativo

1. Conecte o celular à mesma rede Wi-Fi usada pelo ESP32.
2. Abra o aplicativo **Alarme Setor**.
3. Informe o IP mostrado no LCD do equipamento, por exemplo `192.168.1.50`.
4. Informe usuário `admin` e senha `admin`, conforme a configuração atual do firmware.
5. Salve e aguarde o carregamento do painel.

Se o ESP32 estiver no modo de configuração Wi-Fi:

1. Conecte o celular à rede `Alarme_ES32C14_v1.7.2_26122026`.
2. Use no aplicativo o atalho para `http://192.168.4.1`.
3. Após o ESP32 entrar na rede definitiva, atualize o endereço salvo no menu de conexão do aplicativo.

Se o painel não abrir, verifique se o celular e o ESP32 estão na mesma rede, confirme o IP no LCD e desative temporariamente os dados móveis caso o Android esteja desviando o acesso da rede Wi-Fi local.

### 17.5 Atualização ou reinstalação

Para instalar uma versão nova sobre a anterior, o APK precisa usar a mesma assinatura e um `versionCode` superior. Caso o Android informe conflito de pacote ou assinatura, desinstale a versão anterior e instale a nova. A desinstalação apaga o IP e as credenciais salvos pelo aplicativo, que deverão ser informados novamente.

## 18. Segurança e limites conhecidos

Pontos que precisam ser considerados em uma instalação real:

- painel e OTA web usam credenciais fixas `admin/admin`;
- HTTP Basic apenas codifica, mas não criptografa credenciais;
- o tráfego local usa HTTP sem TLS;
- o app envia credenciais na URL na primeira carga;
- o JavaScript armazena credenciais no `localStorage`;
- APIs de status, configuração, diagnóstico e eventos não exigem autenticação;
- a senha do OTA LAN é impressa no monitor serial durante o boot;
- o aplicativo guarda senha em `SharedPreferences` comum;
- o portal AP usa a senha fixa `password`;
- SPIFFS é formatado automaticamente se a montagem inicial falhar;
- o firmware depende de Wi-Fi para terminar o boot e obter a hora.

Por isso, o equipamento deve operar em rede local confiável e isolada. Para maior proteção, recomenda-se trocar credenciais fixas por configuração individual, proteger também as rotas de leitura, evitar credenciais na URL e usar uma camada de rede segura.

## 19. Compilação, upload e monitoramento

Na raiz do projeto, usando o terminal do PlatformIO:

```powershell
pio run
```

Compila o firmware e suas bibliotecas.

```powershell
pio run --target uploadfs
```

Envia uma imagem completa gerada de `data/` ao SPIFFS. É necessário atualizar as páginas quando elas mudarem, mas `uploadfs` pode substituir `/config.json` e `/auth.json` criados em execução. Antes de usá-lo em um equipamento configurado, faça backup da partição e preserve esses arquivos na imagem de atualização, fora do repositório. Verifique agendas, temporizações e autenticação depois.

```powershell
pio run --target upload
```

Envia o firmware compilado ao ESP32.

```powershell
pio device monitor --baud 115200
```

Abre o monitor serial em um terminal interativo. O workspace também possui as tarefas `PIO: Upload FS (SPIFFS)`, `PIO: Upload Firmware` e `PIO: Upload Completo (FS + FW)`. A tarefa completa também substitui o SPIFFS; não é uma atualização incremental. Feche os monitores seriais antes da gravação para liberar a porta COM.

Para compilar o APK de debug no Windows:

```powershell
cd android-app
.\gradlew.bat assembleDebug
```

Saída esperada: `android-app/app/build/outputs/apk/debug/app-debug.apk`.

## 20. Procedimento recomendado para alterar o código

1. Identifique se a mudança pertence ao firmware, painel ou app Android.
2. Preserve a regra elétrica: sensores ativos em `LOW`, relés ativos em `HIGH` e RGB invertido.
3. Evite `delay()` no `loop()`; prefira guardar tempos e comparar `millis()`.
4. Ao criar estado novo, defina como ele termina, é resetado e aparece no diagnóstico.
5. Ao alterar configuração, atualize carregamento, validação, salvamento e API.
6. Ao alterar resposta JSON, ajuste o JavaScript que a consome.
7. Ao alterar `data/*.html`, atualize também o SPIFFS preservando os arquivos de configuração; compilar somente o firmware não atualiza o painel.
8. Teste boot, perda de rede, sensores, ACK, timeout, mudança de agenda, OTA e reinício.
9. Observe o monitor serial e `/diag` para confirmar memória, horário e eventos.
10. Atualize este manual e o manual de funcionamento quando o comportamento mudar.

## 21. Roteiro mínimo de testes técnicos

| Teste | Resultado esperado |
|---|---|
| Boot com Wi-Fi salvo | Conecta, mostra IP, inicia NTP, HTTP e OTA. |
| Boot sem Wi-Fi salvo | Abre AP e portal; reinicia após timeout sem conexão. |
| Cada sensor desarmado | Status muda, mas o relé de alarme não dispara. |
| Cada sensor armado | Latch ativa, setor é memorizado e GPIO14 alterna. |
| ACK com sensor normal | Silencia e permite um novo disparo. |
| ACK com sensor ativo | Silencia e espera todos normalizarem. |
| Timeout GPIO14 | Silencia somente GPIO14, mantendo o sistema armado e a contagem/alarme CH3. |
| Violação única, sensor normalizado e timeout GPIO14 de 300 s | GPIO14 alterna por 300 s; CH3 inicia intermitência aos 300 s do primeiro disparo e continua até ACK/desarmamento. |
| CH3 nas fases ligada e desligada | A caixa Setores mantém `ALARME ATIVO` nas duas fases. |
| ACK antes dos cinco minutos | Cancela a contagem; CH3 não inicia por essa violação. |
| Teste manual CH3/CH4 | Saída ligada por `pulse_duration`, sem iniciar contagem de violação. |
| Entrada na agenda | Arma e gera um único pulso GPIO27. |
| Saída da agenda | Desarma, limpa estados e gera um único pulso. |
| Janela 22:00-06:00 | Permanece ativa através da meia-noite. |
| Regra mensal e semanal juntas | A semanal prevalece, inclusive fora de suas janelas quando habilitada no dia atual. |
| Domingo 22:00-04:00; segunda 22:00-06:00 | Desarma segunda às 04:00 e arma novamente às 22:00. |
| Continuação semanal sem regra no dia seguinte | A continuação prevalece até seu término; depois mensal/base volta a valer. |
| Upload somente do firmware | Lógica muda; páginas SPIFFS permanecem antigas. |
| Upload FS preservando configuração | As páginas novas aparecem após recarregar sem cache; agendas, tempos e credenciais permanecem iguais. |
| Teste GPIO14 durante alarme | API responde conflito e não interfere no alarme. |
| Botão Wi-Fi por 8 s | Apaga rede salva e reinicia. |

## 22. Resumo do projeto

O sistema foi montado em camadas simples:

- C++/Arduino executa toda a automação e proteção no ESP32;
- SPIFFS guarda configurações, credenciais e páginas;
- HTTP/JSON forma o contrato entre firmware e interfaces;
- HTML/CSS apresentam o painel;
- JavaScript consulta e comanda o ESP32;
- Kotlin/XML empacotam o painel como aplicativo Android;
- PlatformIO e Gradle constroem os dois produtos.

A principal característica da implementação é o uso de estados e temporizadores cooperativos no `loop()`. Isso permite que relés, sensores, agenda, servidor web, OTA, LCD e LEDs funcionem de forma coordenada sem depender de várias tarefas explícitas.