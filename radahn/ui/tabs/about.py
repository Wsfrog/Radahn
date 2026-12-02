from .. import widgets as w
from ..components import TabContext, md

ITEMS = [
    ("Só padrão diário", "A regressão linear captura o ciclo de 24h e o fim de semana. Feriados, férias e mudanças de rotina geram falsos positivos."),
    ("Precisa de histórico", "Mínimo de 2 dias por dispositivo. Com poucos dias, o efeito de fim de semana é mal estimado."),
    ("Ataques discretos passam", "Atividade de baixo volume fica dentro da faixa normal."),
    ("Retreino pode ser enganado", "Tráfego malicioso persistente pode virar \"normal\" se entrar no treino."),
    ("Dados simulados", "Em redes reais o ruído e a distribuição serão diferentes; ajuste os limiares."),
    ("Só alerta", "O Radahn é passivo: não bloqueia nada. A decisão é sua."),
]


def render(ctx: TabContext) -> None:
    md(w.section("Limitações do modelo", "O que o Radahn não faz (ainda)"))
    rows = [[w.Html(f"<b>{w.esc(t)}</b>"), d] for t, d in ITEMS]
    md(w.table(["", ""], rows, wrap_cols=(1,)).replace("<thead><tr><th class=\"\"></th><th class=\"\"></th></tr></thead>", ""))
