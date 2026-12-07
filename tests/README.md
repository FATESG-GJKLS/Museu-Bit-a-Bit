# Guia de testes — Museu Bit a Bit

A suíte atual cobre as camadas `domain`, `infrastructure` e `presentation`, usando apenas
a biblioteca padrão do Python (`unittest`).

## Estrutura

```text
tests/
├── domain/
│   └── test_domain.py       # Regras das 10 oficinas, normalização e VisitSession
├── infrastructure/
│   ├── test_server.py       # API HTTP, proteção LAN, páginas estáticas, validação e status
│   └── test_sqlite_store.py # Transações atômicas, CSV seguro, migração SQLite e EventBus
└── presentation/
    └── test_views.py        # Widgets, dez oficinas e páginas da visita
```

## Como executar

Na raiz do repositório:

```powershell
# Todos os testes
runtime\win64\python.exe -m unittest discover -s tests -v

# Apenas domínio
runtime\win64\python.exe -m unittest discover -s tests\domain -t . -v

# Apenas infraestrutura
runtime\win64\python.exe -m unittest discover -s tests\infrastructure -t . -v

# Apenas apresentação
runtime\win64\python.exe -m unittest discover -s tests\presentation -t . -v
```

Também é possível usar `python3` no lugar de `runtime\win64\python.exe` quando
o Python estiver instalado no `PATH`.

## Cobertura e isolamento

- **Infrastructure:** rotas de saúde e salas, páginas e assets, proteção contra
  path traversal, registro e consulta de interações, exportação CSV, analytics,
  stream SSE em tempo real (`/api/analytics/stream`), validação de métodos HTTP e
  payloads JSON (incluindo JSON malformado), persistência de visitas, migração de
  esquema legado, classificação de dispositivo e publicação no EventBus.
- **Presentation:** escape e composição de widgets, atributos acessíveis,
  imagens com fallback, renderização de palco e resultado das dez oficinas,
  páginas da visita e comportamento da mensagem de dica.
- **SQLite:** use `tempfile.TemporaryDirectory()` nos testes; não grave no banco
  real do usuário.
- **Servidor HTTP:** inicie `create_server` com `port=0` e um banco temporário.
  Encerre-o com `stop_event.set()`, `shutdown()` e `server_close()` para evitar
  threads e arquivos abertos, especialmente no Windows.

Os casos de teste e classes usam docstrings para descrever o comportamento
verificado.
