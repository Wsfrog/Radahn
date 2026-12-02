# Arquitetura do Radahn

Arquitetura em camadas com **portas e adaptadores**: o núcleo (domínio + aplicação + ML)
só conhece interfaces; SQLite, coletores e Streamlit são plugados por fora.

```
            ┌────────────────────────── ui/ (Streamlit + Plotly) ──────────────────────────┐
            │ dashboard.py → sidebar.py, tabs/*.py · theme.py (CSS) · widgets.py (HTML)    │
            └───────────────┬──────────────────────────────────────────────────────────────┘
 cli.py ────────────────────┤                    (UI e CLI só chamam serviços)
                            ▼
            ┌──────────────────────── application/ ────────────────────────┐
            │ services.py  IngestionService · DetectionService ·            │
            │              DeviceService · MaintenanceService               │
            │ rules.py     ZScoreRule · UnknownDeviceTrafficRule · NewDevice│
            │ incidents.py agrupa eventos consecutivos                      │
            └───────┬───────────────────────────────────────┬───────────────┘
                    │ usa                                   │ usa
                    ▼                                       ▼
   ┌────────── domain/ ──────────┐                ┌──────── ml/ ────────┐
   │ models.py  Sample, Device,  │                │ features.py         │
   │            Severity, ...    │                │ linear_baseline.py  │
   │ ports.py   Protocols        │◄───implementam─│ __init__ (registry) │
   └──────────────▲──────────────┘                └─────────────────────┘
                  │ implementam
   ┌──────────────┴─────────── infrastructure/ ───────────────────────┐
   │ sqlite/  database.py (WAL, migrações) · repositories.py          │
   │ collectors/  registry.py · simulated.py  (← coletor real aqui)   │
   └───────────────────────────────────────────────────────────────────┘

 container.py = composition root (liga tudo)     settings.py = config tipada (+ RADAHN_*)
```

## Regra de dependência
`domain` ← `application`/`ml` ← `infrastructure`/`ui`. Nada em `domain`, `application` ou
`ml` importa Streamlit, Plotly ou sqlite3 (há um teste manual: `grep -rn "import streamlit\|sqlite3" radahn/{domain,application,ml}`).
Isso permite rodar coleta e detecção sem UI (`python -m radahn ...`) e testar tudo sem banco real.

## Fluxo de uma análise
1. `DetectionService.analyze(janela)` lê **só** o necessário: `train_lookback_days` antes da janela + a janela.
2. Treina o baseline (`BaselineModel`) com dados anteriores à janela dos dispositivos **conhecidos**.
3. `model.score()` devolve real x esperado x z-score.
4. Cada `Rule` transforma o contexto em *achados* (severidade, mensagem, `persist`).
5. Achados com `persist=True` viram eventos no SQLite; o resto só alimenta gráficos.
6. O dashboard guarda o resultado em cache por `db.data_version()` — só recalcula quando os dados mudam.

## Onde mexer (extensões comuns)

| Quero…                         | Faço                                                                                         |
|--------------------------------|----------------------------------------------------------------------------------------------|
| Coletor real (roteador)        | Classe com `collect(ts, **ctx) -> list[Sample]` + `@register_collector("meu")`; `RADAHN_COLLECTOR=meu` |
| Novo modelo                    | Classe com `fit/score/has_baseline`; registrar em `ml/__init__.py`; `RADAHN_MODEL=nome`      |
| Nova regra de detecção         | Classe com `name` e `evaluate(ctx)` → `FINDING_COLUMNS`; adicionar à lista em `container.py` |
| Trocar SQLite por Postgres     | Implementar os 3 repositórios de `domain/ports.py`; trocar no `container.py`                  |
| Nova aba do dashboard          | Criar `ui/tabs/x.py` com `render(ctx)`; incluir em `ui/dashboard.py`                          |
| Mudar esquema do banco         | Adicionar `(versão+1, SQL)` em `infrastructure/sqlite/migrations.py`                          |
| Ajustar limiares               | `settings.py` (`DetectionSettings`) ou variáveis `RADAHN_*`                                   |

## Decisões e trade-offs
- **DataFrames nas séries, dataclasses nas bordas:** vetorizado onde há volume, tipado onde há contrato (`Sample`, `Device`).
- **Regras separadas do modelo:** o modelo só estima o esperado; *o que é alerta* é política, e muda mais que o modelo.
- **Eventos são derivados:** a tabela `events` é recalculada a cada análise; a verdade está em `traffic` + `devices`.
- **Ingestão desacoplada do dashboard:** o coletor pode rodar em outro processo (WAL evita bloqueio).
- **Retenção:** `python -m radahn purge` remove tráfego antigo (padrão 90 dias) para o banco não crescer sem limite.

## Limites de escala atuais (e próximo passo)
- O treino é um laço Python por (dispositivo × métrica): bom para dezenas de dispositivos. Para centenas, paralelizar com `joblib` ou treinar em lote agendado e guardar os coeficientes.
- SQLite atende bem uma casa; para várias redes, trocar o repositório por Postgres/TimescaleDB (a porta já existe).
- Retreino a cada análise é aceitável aqui; em escala, retreinar 1x/dia e só *pontuar* a cada intervalo.

## Camada de UI
- `theme.py` concentra paleta e CSS; `widgets.py` gera HTML por funções puras (testáveis sem Streamlit).
- **Segurança:** hostnames/IPs/mensagens vêm da rede e não são confiáveis. Todo texto passa por `widgets.esc()`; só HTML gerado em `widgets.py` (`Html`) não é escapado. Há teste cobrindo injeção de HTML.
- Gráficos usam fundo transparente e herdam o card do tema; barra de ferramentas do Plotly desativada.
