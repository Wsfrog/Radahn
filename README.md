# 🛡️ Radahn — monitor defensivo de rede doméstica

O Radahn compara o **tráfego real** de cada dispositivo com o **tráfego esperado**,
previsto por **Regressão Linear**, e classifica o que foge do padrão como
**Normal**, **Atenção** ou **Crítico**. Começa com dados simulados e tem um dashboard em Streamlit.

> ⚠️ **Uso ético:** somente para monitoramento defensivo de redes que você administra
> ou tem autorização para monitorar. O Radahn é passivo: não faz varredura, não ataca
> e não bloqueia nada. Ele só lê números que a própria rede já produz.

## Instalação e execução

Requer Python 3.10+.

```bash
cd radahn
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Na primeira execução o banco `data/radahn.db` é criado e populado com ~8 dias de dados
simulados (7 dispositivos conhecidos + 1 intruso). Testes: `python -m pytest -q`.

### Linha de comando (sem dashboard)

```bash
python -m radahn seed-demo                       # recria o banco com histórico simulado
python -m radahn collect --scenario exfiltracao  # ingere +1h simulada com uma anomalia
python -m radahn analyze --window 24             # roda a detecção e imprime o resumo
python -m radahn authorize 02:DE:AD:BE:EF:99     # marca dispositivo como conhecido
python -m radahn purge --days 90                 # retenção
python -m radahn dashboard                       # = streamlit run app.py
```

Configuração por variáveis de ambiente: `RADAHN_DB_PATH`, `RADAHN_MODEL` (`linear`|`ridge`),
`RADAHN_Z_ATTENTION`, `RADAHN_Z_CRITICAL`, `RADAHN_LOOKBACK_DAYS`, `RADAHN_RETENTION_DAYS`,
`RADAHN_COLLECTOR`, `RADAHN_LOG_LEVEL`.

## O que o dashboard mostra

- **Visão geral:** tráfego da rede real x esperado, linha do tempo de severidade por dispositivo, maiores consumidores.
- **Dispositivos:** inventário com status; desconhecidos em vermelho; botão para marcar como conhecido (autorizar).
- **Análise do modelo:** por dispositivo e métrica, real x previsto, faixa normal e z-score.
- **Alertas:** incidentes agrupados (eventos consecutivos viram um só), com export em CSV.
- **Sidebar:** janela de análise, "Avançar simulação" com cenários de anomalia e "Regenerar dados".

## Visual

Tema claro, minimalista, inspirado no estilo Apple: tipografia do sistema (SF Pro no macOS, Segoe UI no Windows; sem
requisições externas), cards com bordas finas, status por pontos coloridos e cor só onde há alerta.
Para ajustar: paleta e CSS em `radahn/ui/theme.py`, cores base em `.streamlit/config.toml`, gráficos em `radahn/ui/charts.py`.
Rode a partir da raiz do projeto (ou use `python -m radahn dashboard`) para o Streamlit ler o `.streamlit/config.toml`.

## Arquitetura

Camadas com portas e adaptadores (detalhes e guia de extensão em [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)):

```
app.py / cli.py        pontos de entrada
radahn/ui/             Streamlit + Plotly (theme.py, widgets.py, charts.py, abas em ui/tabs/)
radahn/application/    serviços, regras plugáveis, incidentes
radahn/domain/         modelos (Sample, Device, Severity) e ports (Protocols)
radahn/ml/             features, LinearBaseline, registry de modelos
radahn/infrastructure/ sqlite/ (migrações, repositórios) e collectors/ (registry, simulated)
radahn/container.py    composition root     radahn/settings.py   configuração tipada
tests/                 unit/ e integration/
```

## Como funciona

1. **Coleta:** a cada 15 min, por dispositivo: bytes enviados, bytes recebidos, conexões e consultas DNS.
2. **Registro:** MAC nunca visto entra no inventário como *não conhecido* (detecção de novo dispositivo).
3. **Baseline:** para cada (dispositivo, métrica), uma `LinearRegression` prevê `log1p(tráfego)` a partir da hora do dia (4 harmônicos de seno/cosseno) e de um flag de fim de semana. O treino usa só dados **anteriores** à janela analisada e descarta outliers (>3σ) em 3 passadas.
4. **Comparação:** `z = (log1p(real) − log1p(previsto)) / σ`, com σ medido nos resíduos do treino.
5. **Classificação (só desvio para cima):** `z ≥ 3` → Atenção; `z ≥ 5` → Crítico; exigindo diferença absoluta mínima (`MIN_ABS_DELTA`) para ignorar ruído em volume baixo.
6. **Dispositivo desconhecido:** sem baseline, então qualquer tráfego é Atenção e limites fixos (`UNKNOWN_CRITICAL`) disparam Crítico.

## Limitações do modelo

- **Só captura sazonalidade diária e fim de semana.** Feriados, férias, visitas e mudanças de rotina geram falsos positivos.
- **Linear na transformada log:** picos muito abruptos podem ficar mal ajustados e aumentar o σ (alertas menos sensíveis).
- **Precisa de histórico:** mínimo de 2 dias por dispositivo; com menos de uma semana o efeito de fim de semana é impreciso. Dispositivo recém-autorizado fica "em aprendizado".
- **Ataques lentos e discretos** (baixo volume) ficam dentro da faixa normal. Contagem de DNS não inspeciona *o que* foi consultado.
- **Envenenamento do baseline:** se o retreino for contínuo, tráfego malicioso persistente pode virar "normal". Por isso o treino exclui a janela atual e remove outliers, mas isso não elimina o risco.
- **Limiares fixos** (3σ/5σ, `min_abs_delta`, `unknown_critical`) foram calibrados nos dados simulados; ajuste em `settings.py` com dados reais.
- **Dados simulados** têm ruído lognormal "bem-comportado"; tráfego real é mais bagunçado.
- **Identificação por MAC** pode ser falsificada (MAC spoofing) e MACs aleatórios de celulares podem aparecer como "novos".
- É um sistema de **alerta**, não de prevenção: nada é bloqueado automaticamente.

## Próximos passos (coleta real, com autorização)

Implemente um coletor (`collect(ts) -> list[Sample]`, registrado com `@register_collector`) que leia fontes do **seu** roteador (lista DHCP/ARP, contadores por dispositivo, NetFlow/IPFIX ou logs de DNS) e devolva `Sample`. Outras ideias: retreino agendado, alerta por e-mail/Telegram, regressão com mais atributos (feriados), detecção de portas/destinos raros.
