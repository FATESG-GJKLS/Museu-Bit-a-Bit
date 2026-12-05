# Guia de Testes — Museu Bit a Bit

Esta pasta espelha as 4 camadas da **Clean Architecture** do diretório `game/` para facilitar a escrita e organização dos testes unitários e de integração usando apenas a biblioteca padrão do Python (`unittest`), sem precisar instalar nada.

## Estrutura

```text
tests/
├── domain/
│   ├── test_exhibits.py         # 10 subclasses polimórficas de Exhibit + funções puras
│   └── test_visit.py            # VisitSession (transições puras, bloqueio, migrações)
├── application/
│   └── test_museum_service.py   # MuseumService e classify_visit_events (com mocks/fakes)
├── infrastructure/
│   ├── test_sqlite_store.py     # SQLiteMuseumStore, EventBus, CSV, detect_device
│   └── test_server.py           # Endpoints HTTP/REST/SSE e validação de status (200/201/400/404/405)
└── presentation/
    └── test_views.py            # Widgets declarativos, BoardRendererRegistry e MuseumView
```

## Como executar os testes

Na raiz do repositório:

```bash
# Windows (usando o Python 3.12 embutido no projeto — não precisa instalar Python!)
runtime\win64\python.exe -m unittest discover -s tests -v

# Linux / macOS / Windows com Python instalado no PATH
python3 -m unittest discover -s tests -v
```

Para rodar apenas um arquivo específico:

```bash
runtime\win64\python.exe -m unittest tests.domain.test_exhibits -v
```

## Boas práticas importantes

- **Isolamento do banco de dados:** nunca escreva no banco real (`~/.museu_bit_a_bit/museu.sqlite3`). Use sempre `tempfile.TemporaryDirectory()` (já deixado pronto em `test_sqlite_store.py`) e passe `database_path` para `SQLiteMuseumStore(...)` ou `create_server(port=0, database_path=...)`.
- **Fechamento no Windows:** ao testar `create_server`, lembre-se de chamar `server.stop_event.set()`, `server.shutdown()` e `server.server_close()` no `tearDown` ou `finally`.
- **Mocks na camada de aplicação:** como `MuseumService` depende das interfaces abstratas `VisitRepository` e `AnalyticsRepository`, você pode passar implementações falsas em memória ou `unittest.mock.Mock` sem tocar em disco.
- **Imutabilidade:** aproveite para testar que `VisitSession.apply(...)` e `exhibit.apply_move(...)` não modificam o estado anterior.
