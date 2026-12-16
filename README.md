# Museu Bit a Bit

Exposição interativa e responsiva do **Eixo Temático: Hardware (1804–2020)**, com 10 oficinas jogáveis, fichas históricas com recorte brasileiro, passaporte de selos, certificado imprimível em PDF e **registro estruturado de interações em SQLite para projetos de Analytics**.

---

## Sumário

- [Visão geral das 10 salas](#visão-geral-das-10-salas)
- [Vídeos das salas](#vídeos-das-salas)
- [Arquitetura e boas práticas aplicadas](#arquitetura-e-boas-práticas-aplicadas)
- [Como executar](#como-executar)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Endpoints da API](#endpoints-da-api)
- [Modelo de dados para Analytics](#modelo-de-dados-para-analytics)
- [Exemplos de consultas SQL para Analytics](#exemplos-de-consultas-sql-para-analytics)
- [Testes automatizados](#testes-automatizados)
- [Acessibilidade e responsividade](#acessibilidade-e-responsividade)

---

## Visão geral das 10 salas

Todas as salas pertencem ao **Eixo Temático: Hardware**, divididas em 10 períodos históricos e seus respectivos subtemas. Cada sala combina um desafio prático, tela de resultado, ficha histórica com linha do tempo e carimbo no passaporte:

| Sala | Período | Subtema (Eixo Hardware) | Oficina | Destaque histórico / Brasil |
| :---: | :---: | :--- | :--- | :--- |
| 01 | 1804 | Mecanização e Algoritmos | Tear de Cartões | Cartões perfurados de Jacquard e uso no censo brasileiro de 1920 |
| 02 | 1945 | Eletrônica a Válvulas | Operador do ENIAC | Válvulas, programação com cabos e uso de mainframes pelo IBGE (1960) |
| 03 | 1947 | Miniaturização e Silício | Encolhe-Máquina | Troca térmica de válvulas por transistores, silício e circuito integrado |
| 04 | 1961 | Computação Brasileira | Painel binário do Zezinho | Computador didático construído por alunos do ITA |
| 05 | 1972 | Computação Brasileira | Memória do Patinho Feio | Primeiro computador projetado e construído no Brasil (Poli-USP) |
| 06 | 1977 | Computação Pessoal | Monte seu Micro | Montagem na placa-mãe e chegada dos micros (TK90X, MSX) ao Brasil |
| 07 | 1990 | Redes e Conectividade | Rota dos roteadores | Roteamento de pacotes e backbone da RNP (1992) |
| 08 | 1996 | Computação Brasileira | Urna do Museu | Terminal de votação eletrônica brasileiro e conferência do boletim |
| 09 | 2007 | Computação Móvel e Sensores | Por dentro do Smartphone | Bateria, câmera, acelerômetro e memória flash |
| 10 | 2020 | Robótica e Automação | Rota do Robô | Navegação autônoma por fila de comandos e Olimpíada Brasileira de Robótica (OBR) |

## Vídeos das salas

Cada clipe mostra a entrada da sala, as ações para resolver o puzzle e a ficha histórica. Os vídeos individuais duram de 13 a 41 segundos. A compilação MP4 reúne as dez salas em um vídeo de cerca de 3 minutos e 42 segundos, pronto para upload no YouTube.

**Compilação completa para upload no YouTube:** [baixar o MP4 (3min42s)](assets/videos/museu-bit-a-bit-completo.mp4). Os previews individuais abaixo usam os MP4 hospedados no Imgur.

| Sala | Preview no Imgur | Cópia local |
| :--- | :--- | :--- |
| 01 · 1804 — Tear de Cartões | <video controls preload="none" width="420" src="https://i.imgur.com/wyYFV3U.mp4"></video><br>[Abrir MP4](https://i.imgur.com/wyYFV3U.mp4) | [WebM](assets/videos/sala-01.webm) |
| 02 · 1945 — Operador do ENIAC | <video controls preload="none" width="420" src="https://i.imgur.com/tNkPQLy.mp4"></video><br>[Abrir MP4](https://i.imgur.com/tNkPQLy.mp4) | [WebM](assets/videos/sala-02.webm) |
| 03 · 1947 — Encolhe-Máquina | <video controls preload="none" width="420" src="https://i.imgur.com/b2AnLOh.mp4"></video><br>[Abrir MP4](https://i.imgur.com/b2AnLOh.mp4) | [WebM](assets/videos/sala-03.webm) |
| 04 · 1961 — Painel binário do Zezinho | <video controls preload="none" width="420" src="https://i.imgur.com/Kfdyg8N.mp4"></video><br>[Abrir MP4](https://i.imgur.com/Kfdyg8N.mp4) | [WebM](assets/videos/sala-04.webm) |
| 05 · 1972 — Memória do Patinho Feio | <video controls preload="none" width="420" src="https://i.imgur.com/s5gJYMi.mp4"></video><br>[Abrir MP4](https://i.imgur.com/s5gJYMi.mp4) | [WebM](assets/videos/sala-05.webm) |
| 06 · 1977 — Monte seu Micro | <video controls preload="none" width="420" src="https://i.imgur.com/emZq353.mp4"></video><br>[Abrir MP4](https://i.imgur.com/emZq353.mp4) | [WebM](assets/videos/sala-06.webm) |
| 07 · 1990 — Rota dos roteadores | <video controls preload="none" width="420" src="https://i.imgur.com/I9BF9ic.mp4"></video><br>[Abrir MP4](https://i.imgur.com/I9BF9ic.mp4) | [WebM](assets/videos/sala-07.webm) |
| 08 · 1996 — Urna do Museu | <video controls preload="none" width="420" src="https://i.imgur.com/LZnsS78.mp4"></video><br>[Abrir MP4](https://i.imgur.com/LZnsS78.mp4) | [WebM](assets/videos/sala-08.webm) |
| 09 · 2007 — Por dentro do Smartphone | <video controls preload="none" width="420" src="https://i.imgur.com/PiB28PG.mp4"></video><br>[Abrir MP4](https://i.imgur.com/PiB28PG.mp4) | [WebM](assets/videos/sala-09.webm) |
| 10 · 2020 — Rota do Robô | <video controls preload="none" width="420" src="https://i.imgur.com/cG13b4q.mp4"></video><br>[Abrir MP4](https://i.imgur.com/cG13b4q.mp4) | [WebM](assets/videos/sala-10.webm) |

---

## Arquitetura e boas práticas aplicadas

O código foi estruturado seguindo **Clean Architecture** em quatro camadas independentes, utilizando apenas a biblioteca padrão do Python e JavaScript puro:

- **Orientação a Objetos (classes, herança, abstração e polimorfismo):**
  - `Exhibit(ABC)` em `game/domain/base.py` define o contrato abstrato das oficinas, implementado por 10 subclasses polimórficas em `game/domain/exhibits.py` (`LoomExhibit`, `EniacExhibit`, `ShrinkExhibit`, `ZezinhoExhibit`, `PatinhoFeioExhibit`, `MicroExhibit`, `NetworkExhibit`, `UrnaExhibit`, `SmartphoneExhibit`, `RobotExhibit`), registradas em `ExhibitRegistry`.
  - `VisitRepository(ABC)` e `AnalyticsRepository(ABC)` em `game/infrastructure/sqlite_store.py` isolam o acesso a dados, concretizados por `SQLiteMuseumStore`.
  - `ExhibitBoardRenderer(ABC)` e suas 10 subclasses em `game/presentation/boards.py` despacham polimorficamente a renderização de cada oficina.
- **Encapsulamento e imutabilidade (Programação Funcional):**
  - Objetos de valor imutáveis (`@dataclass(frozen=True)`) em `RoomSpec`, `PlayOutcome` e `CommandExecution`.
  - `VisitSession` encapsula seu estado interno (`_data`) com propriedades somente leitura e transições puras (`apply(command) -> VisitSession` retorna uma nova instância sem mutar a anterior).
  - Funções puras para cálculos de domínio e classificação analítica (`binary_value`, `network_ports`, `network_trace`, `migrate_visit_data`, `classify_visit_events`, `detect_device`).
- **Widgets declarativos e reutilizáveis:**
  - Hierarquia de componentes a partir de `Widget(ABC)` em `game/presentation/widgets.py` (`Element`, `Fragment`, `Text`, `Raw`, `Tag`, `Sprite`, `RoomArtwork`, `ActionButton`, `StationCard`, `ProgressBar`, `RoomStepper`, `DialogBox`, `PhotoFigure`) e `CorridorWidget` em `game/presentation/views.py`.
- **Streams e estado reativo:**
  - **Backend (Stream SSE):** `EventBus` (Pub/Sub thread-safe em `game/infrastructure/event_stream.py`) publica cada interação salva para o endpoint `GET /api/analytics/stream` (`text/event-stream`).
  - **Frontend (Observable Store + Serviços de API):** `assets/web/state/store.js` implementa um store reativo com snapshots imutáveis (`Object.freeze`) e assinaturas por chave (`subscribeKey`), incluindo estados de `loading`, `error` e `lastCommand` (com botão **Tentar novamente**), enquanto `assets/web/services/api.js` isola o acesso HTTP com timeout via `AbortController` e contratos documentados em JSDoc.

---

## Como executar

A aplicação usa **apenas a biblioteca padrão do Python** (`http.server`, `sqlite3`, `json`), sem dependências externas.

### Windows 64 bits (pacote portátil)

1. Extraia todos os arquivos do projeto mantendo juntas as pastas `runtime`, `game` e `assets`.
2. Execute **`INICIAR_WINDOWS.bat`** (usa o Python 3.12 embutido em `runtime/win64/python.exe`).
3. O navegador abrirá automaticamente em `http://127.0.0.1:8765/`.
4. Para encerrar, pressione `Ctrl+C` na janela do terminal.

### Linux e macOS (ou Windows com Python 3.9+ instalado)

```bash
python3 main.py
```

Opções de linha de comando:

```bash
python3 main.py --host 127.0.0.1 --port 8765
python3 main.py --port 8766 --no-browser
```

### Acessar pelo celular ou tablet (rede local)

```bash
# Linux / macOS
python3 main.py --host 0.0.0.0

# Windows (Python embutido)
runtime\win64\python.exe main.py --host 0.0.0.0
```

No celular ou tablet conectado à mesma rede Wi-Fi, acesse `http://IP-DO-COMPUTADOR:8765`. Por segurança, o painel `/analytics` e os endpoints de leitura/exportação de dados analíticos permanecem restritos ao computador anfitrião (`127.0.0.1` / `::1`); se desejar liberá-los na rede local, inicie com `--public-analytics`.

> **Local do banco de dados:** por padrão, o SQLite fica salvo em `~/.museu_bit_a_bit/museu.sqlite3`. Você pode definir outro diretório com a variável de ambiente `MUSEU_BIT_A_BIT_DATA`.

---

## Estrutura do projeto

```text
museu-bit-a-bit/
├── main.py                           # Ponto de entrada da aplicação
├── INICIAR_WINDOWS.bat               # Inicializador portátil para Windows 64 bits
├── iniciar.sh                        # Inicializador para Linux/macOS
├── README.md                         # Documentação técnica (arquitetura, API e Analytics)
├── LEIA_ME.md                        # Guia rápido para visitantes
├── game/                             # Clean Architecture em 4 camadas
│   ├── domain/                       # Camada de Domínio (regras puras e contratos)
│   │   ├── base.py                   # RoomSpec, PlayOutcome (frozen) e Exhibit(ABC)
│   │   ├── catalog.py                # Catálogo imutável das 10 salas, eixos e história
│   │   ├── exhibits.py               # 10 subclasses polimórficas de Exhibit + ExhibitRegistry
│   │   └── visit.py                  # Entidade encapsulada VisitSession + migrações puras
│   ├── application/                  # Camada de Aplicação (casos de uso)
│   │   └── museum_service.py         # MuseumService, CommandExecution e classify_visit_events
│   ├── infrastructure/               # Camada de Infraestrutura (I/O, banco, HTTP, stream)
│   │   ├── sqlite_store.py           # VisitRepository(ABC), AnalyticsRepository(ABC) e SQLiteMuseumStore
│   │   ├── event_stream.py           # EventBus (Pub/Sub thread-safe para stream em tempo real)
│   │   └── server.py                 # MuseumHTTPServer, MuseumHandler, API REST e SSE
│   └── presentation/                 # Camada de Apresentação (UI declarativa)
│       ├── widgets.py                # Widget(ABC) e componentes HTML reutilizáveis
│       ├── boards.py                 # ExhibitBoardRenderer(ABC) + 10 renderizadores polimórficos
│       └── views.py                  # CorridorWidget e MuseumView
├── assets/
│   ├── web/                          # Interface web modularizada
│   │   ├── index.html                # Página principal da exposição
│   │   ├── analytics.html            # Painel visual de Analytics em tempo real (/analytics)
│   │   ├── audio/                    # Efeito sonoro local de abertura de porta (door-open.mp3)
│   │   ├── styles/                   # CSS responsivo (style.css, pocket.css, museum.css, analytics.css)
│   │   ├── images/                   # Ilustrações das 10 salas, galeria, selfie e SVGs
│   │   ├── state/store.js            # Estado reativo imutável (loading, error, preferences, page)
│   │   ├── services/api.js           # Serviço HTTP dedicado (fetch, AbortController, ApiError)
│   │   ├── services/audio.js         # Motor de áudio 100% offline (Web Audio API: música, SFX e porta)
│   │   ├── components/walk.js        # Componentes de movimentação do visitante e cabos SVG
│   │   └── screens/                  # Controladores das telas (play.js e analytics.js)
│   ├── pocket/                       # Sprites pixel art (visitante, guia, porta, válvula e peças)
│   └── fonts/                        # Fonte DejaVu Sans embutida para uso offline
├── ARTEFATOS/                        # Documentação acadêmica e artefatos do projeto (PDF)
├── runtime/win64/                    # Python 3.12 embarcado para execução offline no Windows
├── tests/                            # Suíte automatizada com unittest (stdlib)
│   ├── README.md                     # Guia detalhado de execução e isolamento dos testes
│   ├── domain/                       # Testes das 10 oficinas, normalização e VisitSession
│   │   └── test_domain.py
│   ├── infrastructure/               # Testes de integração HTTP/SSE, SQLite, migração e EventBus
│   │   ├── test_server.py
│   │   └── test_sqlite_store.py
│   └── presentation/                 # Testes de widgets, escape XSS, 10 oficinas e vistas HTML
│       └── test_views.py
└── tools/
    └── build_windows_bundle.py
```

---

## Endpoints da API

### Rotas da exposição

| Método | Rota | Descrição | Status HTTP |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Entrega a interface web principal (`index.html`). | `200` |
| `GET` | `/analytics` | Painel visual de Analytics em tempo real (KPIs, funil, desempenho por sala, sessões, feed ao vivo via SSE e exportação CSV). | `200` |
| `GET` | `/assets/{caminho}` | Serve CSS, JS, áudio, fontes e imagens com proteção contra path traversal. | `200`, `404` |
| `POST` | `/visit` | Executa uma ação da visita (`""`, `"map"`, `"room/0"`, `"pick/2"`, `"stamp"`, etc.), atualiza o estado da sessão e **registra automaticamente os eventos de interação no SQLite**. | `200`, `400` |

### Endpoints REST de catálogo, interações e Analytics

| Método | Rota | Descrição | Status HTTP |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Verifica a saúde do servidor, do banco SQLite e totais básicos. | `200` |
| `GET` | `/api/rooms` | Lista as 10 salas com período, `theme_axis` (`"Hardware"`), `subtheme`, missão, linha do tempo e destaque brasileiro. | `200` |
| `GET` | `/api/rooms/{id}` | Retorna os metadados completos de uma sala (`1` a `10`). | `200`, `404` |
| `GET` | `/api/sessions` | Lista sessões registradas com dispositivo, início, última atividade, selos e percentual de progresso. | `200`, `400` |
| `POST` | `/api/interactions` | Registra uma interação estruturada no banco com validação de campos. | `201`, `400` |
| `GET` | `/api/interactions` | Consulta eventos gravados com filtros opcionais: `session_id`, `event_type`, `room_id`, `theme_axis`, `subtheme`, `limit`. | `200`, `400` |
| `GET` | `/api/interactions/export.csv` | Exporta as interações filtradas em CSV (`UTF-8 BOM`) pronto para Excel, Power BI, Google Sheets ou Pandas. | `200`, `400` |
| `GET` | `/api/analytics/summary` | Retorna métricas agregadas prontas para dashboards (sessões, dispositivos, eventos por tipo, eixo `Hardware`, subtemas, desempenho por sala e funil de conclusão). | `200` |
| `GET` | `/api/analytics/stream` | **Stream em tempo real (Server-Sent Events / SSE)** que transmite cada nova interação gravada (`event: interaction`) com heartbeat keepalive. | `200` |

> Verbos HTTP não suportados nas rotas `/api/*` retornam **`405 Method Not Allowed`** com cabeçalho `Allow`, e rotas inexistentes retornam **`404 Not Found`**.

### Exemplos de uso

#### `POST /api/interactions`

Requisição:

```json
{
  "event_type": "certificate_print",
  "screen": "complete",
  "action_command": "certificate_print",
  "metadata": {
    "has_custom_name": true
  }
}
```

Resposta (`201 Created`):

```json
{
  "id": 42,
  "session_id": "a1b2c3d4...",
  "occurred_at": "2026-12-04T21:10:15.320Z",
  "event_type": "certificate_print",
  "screen": "complete",
  "previous_screen": null,
  "room_id": null,
  "period": null,
  "theme_axis": "Hardware",
  "subtheme": null,
  "action_command": "certificate_print",
  "success": null,
  "stamps_count": 10,
  "metadata": {
    "has_custom_name": true
  }
}
```

#### `GET /api/analytics/summary`

Resposta (`200 OK`):

```json
{
  "theme_axis": "Hardware",
  "totals": {
    "sessions": 12,
    "interactions": 438
  },
  "devices": {
    "desktop": 8,
    "mobile": 3,
    "tablet": 1
  },
  "events_by_type": {
    "challenge_attempt": 215,
    "room_enter": 84,
    "content_open": 62,
    "stamp_earned": 59
  },
  "by_theme_axis": [
    {
      "theme_axis": "Hardware",
      "interactions": 438,
      "unique_sessions": 12
    }
  ],
  "by_subtheme": [
    {
      "subtheme": "Computação Brasileira",
      "interactions": 146,
      "unique_sessions": 10
    }
  ],
  "by_room": [
    {
      "room_id": 1,
      "period": "1804",
      "theme_axis": "Hardware",
      "subtheme": "Mecanização e Algoritmos",
      "game": "Tear de Cartões",
      "enters": 12,
      "attempts": 110,
      "hits": 98,
      "accuracy_pct": 89.1,
      "completions": 11,
      "stamps": 11
    }
  ],
  "progress_funnel": {
    "sessions_started": 12,
    "at_least_1_stamp": 11,
    "at_least_5_stamps": 7,
    "completed_all_10": 4
  }
}
```

---

## Modelo de dados para Analytics

O banco SQLite (`museu.sqlite3`) separa o **estado operacional da visita** (`visits`) das **tabelas analíticas** (`sessions` e `interactions`), garantindo histórico append-only (nenhuma interação sobrescreve a anterior).

```mermaid
erDiagram
    SESSIONS ||--o{ INTERACTIONS : "gera"
    SESSIONS {
        TEXT session_id PK
        TEXT created_at
        TEXT last_seen_at
        TEXT user_agent
        TEXT device_type
    }
    INTERACTIONS {
        INTEGER id PK
        TEXT session_id FK
        TEXT occurred_at
        TEXT event_type
        TEXT screen
        TEXT previous_screen
        INTEGER room_id
        TEXT period
        TEXT theme_axis
        TEXT subtheme
        TEXT action_command
        INTEGER success
        INTEGER stamps_count
        TEXT metadata
    }
    VISITS {
        TEXT token PK
        TEXT state
    }
```

### Dicionário de tabelas

#### `sessions`

| Coluna | Tipo | Descrição |
| :--- | :--- | :--- |
| `session_id` | `TEXT (PK)` | Identificador anônimo de sessão (48 caracteres hexadecimais, armazenado via cookie `HttpOnly`). |
| `created_at` | `TEXT` | Data e hora de início da sessão em UTC (ISO-8601). |
| `last_seen_at` | `TEXT` | Data e hora da última interação registrada. |
| `user_agent` | `TEXT` | User-Agent do navegador (limitado a 240 caracteres). |
| `device_type` | `TEXT` | Classificação derivada do dispositivo: `desktop`, `mobile` ou `tablet`. |

#### `interactions`

| Coluna | Tipo | Descrição |
| :--- | :--- | :--- |
| `id` | `INTEGER (PK)` | Identificador sequencial único da interação. |
| `session_id` | `TEXT (FK)` | Sessão à qual o evento pertence (`sessions.session_id`). |
| `occurred_at` | `TEXT` | Timestamp UTC em ISO-8601 (`YYYY-MM-DDTHH:MM:SS.mmmZ`). |
| `event_type` | `TEXT` | Categoria padronizada do evento (ver taxonomia abaixo). |
| `screen` | `TEXT` | Tela resultante (`home`, `map`, `intro`, `game`, `result`, `learn`, `guide`, `settings`, `reset`, `complete`). |
| `previous_screen` | `TEXT` | Tela imediatamente anterior (permite análise de fluxo e abandono). |
| `room_id` | `INTEGER` | Número da sala (`1` a `10`) ou `NULL` fora das salas. |
| `period` | `TEXT` | Período histórico da sala (`1804`, `1945`, `1947`, `1961`, `1972`, `1977`, `1990`, `1996`, `2007`, `2020`). |
| `theme_axis` | `TEXT` | Eixo temático oficial do projeto (`Hardware`). |
| `subtheme` | `TEXT` | Subtema específico da sala dentro do eixo Hardware (ex.: `Computação Brasileira`, `Redes e Conectividade`). |
| `action_command` | `TEXT` | Comando exato disparado pelo visitante (ex.: `room/4`, `pick/2`, `stamp`, `talk`). |
| `success` | `INTEGER` | `1` (acerto/sucesso), `0` (erro/porta trancada) ou `NULL` (navegação neutra). |
| `stamps_count` | `INTEGER` | Total de selos acumulados (`0` a `10`) no instante do evento. |
| `metadata` | `TEXT` | Objeto JSON com contexto adicional (`choice_index`, `choice_label`, `progress_pct`, nome do desafio, dica exibida, configuração alterada, etc.). |

### Taxonomia de eventos (`event_type`)

- `session_start`: abertura inicial da exposição por uma nova sessão.
- `navigation`: transições gerais (`map`, `settings`, `complete`, retorno).
- `room_enter` / `room_locked`: acesso a uma sala desbloqueada ou tentativa em porta trancada.
- `challenge_start` / `challenge_replay`: início ou repetição de um minigame.
- `challenge_attempt`: cada resposta ou jogada dentro de um desafio (`success = 1` ou `0`).
- `challenge_complete`: conclusão de um desafio.
- `content_open`: leitura da ficha histórica (`historical_sheet`) ou conversa com a guia (`guide_dialog`).
- `stamp_earned` / `passport_complete`: carimbo de sala e fechamento do passaporte (10/10).
- `setting_toggle` / `voice_toggle`: uso de recursos de acessibilidade (texto ampliado, alto contraste, reduzir animações, narração).
- `certificate_print`: solicitação de impressão/PDF do certificado de visita.
- `visit_reset`: reinício manual da visita.

### Índices criados

- `idx_interactions_session` (`session_id`)
- `idx_interactions_occurred_at` (`occurred_at`)
- `idx_interactions_event_type` (`event_type`)
- `idx_interactions_room_id` (`room_id`)
- `idx_interactions_theme_axis` (`theme_axis`)
- `idx_interactions_subtheme` (`subtheme`)

---

## Exemplos de consultas SQL para Analytics

Você pode abrir `~/.museu_bit_a_bit/museu.sqlite3` em qualquer cliente SQLite (ou Python/BI) e executar consultas como:

**1. Taxa de acerto e número médio de tentativas por sala (eixo Hardware):**

```sql
SELECT
    room_id,
    period,
    theme_axis,
    subtheme,
    COUNT(*) AS total_tentativas,
    SUM(success) AS acertos,
    ROUND(100.0 * SUM(success) / COUNT(*), 1) AS taxa_acerto_pct
FROM interactions
WHERE event_type = 'challenge_attempt'
GROUP BY room_id, period, theme_axis, subtheme
ORDER BY room_id;
```

**2. Subtemas de Hardware e períodos com maior engajamento:**

```sql
SELECT
    theme_axis,
    subtheme,
    COUNT(*) AS total_interacoes,
    COUNT(DISTINCT session_id) AS sessoes_unicas
FROM interactions
WHERE subtheme IS NOT NULL
GROUP BY theme_axis, subtheme
ORDER BY total_interacoes DESC;
```

**3. Uso de recursos de acessibilidade por tipo de dispositivo:**

```sql
SELECT
    s.device_type,
    i.action_command AS recurso,
    COUNT(*) AS acionamentos
FROM interactions i
JOIN sessions s ON s.session_id = i.session_id
WHERE i.event_type IN ('setting_toggle', 'voice_toggle')
GROUP BY s.device_type, i.action_command
ORDER BY acionamentos DESC;
```

---

## Testes automatizados

A suíte utiliza apenas `unittest` da biblioteca padrão do Python, com banco SQLite temporário e servidor HTTP em porta efêmera (`port=0`), sem tocar nos dados reais do usuário:

```powershell
# Windows (Python embarcado)
runtime\win64\python.exe -m unittest discover -s tests -v

# Linux / macOS
python3 -m unittest discover -s tests -v
```

- **Domínio (`tests/domain/`):** regras puras, jogadas válidas/inválidas e normalização defensiva das 10 subclasses de `Exhibit`, imutabilidade, desbloqueio progressivo e migrações de `VisitSession`.
- **Infraestrutura (`tests/infrastructure/`):** rotas REST, status `200`/`201`/`400`/`403`/`404`/`405`, proteção do `/analytics` na rede local, validação de JSON malformado, proteção contra *path traversal*, stream SSE `/api/analytics/stream`, cookies `HttpOnly`, rotação de sessão em `erase`, transações atômicas `BEGIN IMMEDIATE`, exportação CSV com neutralização de fórmulas, persistência/migração SQLite e `EventBus`.
- **Apresentação (`tests/presentation/`):** composição e escape HTML/XSS dos widgets, atributos acessíveis, renderização polimórfica de palco e resultado das 10 oficinas e páginas da visita.
- Consulte [tests/README.md](tests/README.md) para comandos por camada e detalhes de isolamento.

---

## Acessibilidade e responsividade

- **Dispositivos e controles:** layout adaptável para smartphone, tablet e computador com suporte a toque, mouse, gamepad e teclado (`←`, `→`, `Espaço`, `A`, `Esc` para voltar e link de salto *Ir para o conteúdo principal*). O cabeçalho exibe de forma discreta os atalhos de interação, `Voltar [Esc]` e o botão rápido de silenciar som, mantendo alvos táteis mínimos de `44×44 px` em telas de toque.
- **Preferências na engrenagem:** texto ampliado, alto contraste, reduzir animações, narração por voz (`pt-BR`), música de fundo e efeitos sonoros, com indicação visual ativa e atributo semântico `aria-pressed`.
- **Áudio interativo offline (Web Audio API):** música ambiente suave sintetizada localmente, passos no corredor e no ENIAC, som real de porta abrindo (`assets/web/audio/door-open.mp3`) ao entrar nas salas destrancadas, voz feminina delicada e contínua da guia enquanto o diálogo está aberto e efeitos sonoros sob medida nas 10 oficinas (como o *"pilililim"* da Urna Eletrônica, os testes de bateria/câmera/acelerômetro do Smartphone e fanfarra de conclusão), com redução automática do volume da música (*ducking*) durante a narração.
- **Feedback visual e celebração:** animação curta da folha da porta abrindo no corredor com interior de sala em pixel art e entrada do visitante sincronizada ao áudio, animação tátil de carimbo no passaporte em tela cheia (incluindo cobertura integral no filtro preto e branco das primeiras eras, com destaque do selo no corredor e retorno direto ao corredor ao revisitar salas já carimbadas após 10/10) e chuva fluida de confetes em `<canvas>` pelo topo e pelas laterais na tela do certificado — tudo respeitando **Reduzir animações** e **Alto contraste**.
- **Guia rápido do visitante:** consulte também [LEIA_ME.md](LEIA_ME.md).
