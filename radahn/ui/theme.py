"""Identidade visual: paleta e CSS (minimalista, inspirado no estilo Apple).

Sem requisições externas: a fonte usa a pilha do sistema (SF Pro no macOS/iOS,
Segoe UI no Windows); se "Inter" estiver instalada, ela tem prioridade."""
from __future__ import annotations

FONT = ('Inter, -apple-system, BlinkMacSystemFont, "SF Pro Text", "SF Pro Display", '
        '"Segoe UI Variable Text", "Segoe UI", Roboto, Helvetica, Arial, sans-serif')

TEXT, MUTED, FAINT = "#1D1D1F", "#6E6E73", "#86868B"
BLUE, RED, ORANGE, GREEN, GRAY = "#0071E3", "#FF3B30", "#FF9F0A", "#34C759", "#AEAEB2"
HAIRLINE = "rgba(0,0,0,0.08)"
GRID = "rgba(0,0,0,0.06)"

CSS = """
:root{--bg:#F5F5F7;--card:#FFFFFF;--line:rgba(0,0,0,.08);--text:#1D1D1F;--muted:#6E6E73;--faint:#86868B;
--blue:#0071E3;--red:#FF3B30;--orange:#FF9F0A;--green:#34C759;--gray:#AEAEB2;--font:__FONT__}
.stApp{background:var(--bg);color:var(--text);-webkit-font-smoothing:antialiased}
.stApp,.stApp :is(h1,h2,h3,h4,p,label,li,button,input,textarea,table,th,td,small,[data-baseweb="select"] div,[data-baseweb="tab"]){font-family:var(--font)}
#MainMenu,footer,[data-testid="stDecoration"],[data-testid="stToolbar"]{display:none!important}
header[data-testid="stHeader"]{background:transparent}
.block-container,[data-testid="stMainBlockContainer"]{max-width:1120px;padding-top:3.2rem;padding-bottom:4rem}
[data-testid="stSidebar"]{background:#FBFBFD;border-right:1px solid var(--line)}
[data-testid="stSidebar"] .block-container,[data-testid="stSidebarUserContent"]{padding-top:2.2rem}
/* tipografia */
.hero{margin-bottom:1.6rem}
.app-title{font-size:44px;font-weight:700;letter-spacing:-.03em;line-height:1.05}
.app-sub{font-size:17px;color:var(--muted);margin-top:6px}
.brand{font-size:20px;font-weight:700;letter-spacing:-.02em}
.brand-sub{font-size:13px;color:var(--faint);margin:2px 0 1.4rem}
.fine{font-size:12px;color:var(--faint);line-height:1.5}
.sec{margin:1.8rem 0 .6rem}
.sec-t{font-size:20px;font-weight:600;letter-spacing:-.015em}
.sec-s{font-size:13px;color:var(--faint);margin-top:2px}
/* cards */
.status,.kpi,.tbl-wrap,.note,[data-testid="stPlotlyChart"]{background:var(--card);border-radius:18px;box-shadow:0 0 0 1px var(--line)}
[data-testid="stPlotlyChart"]{padding:14px 10px 6px}
.status{display:flex;align-items:center;gap:16px;padding:20px 24px}
.status .t{font-size:18px;font-weight:600;letter-spacing:-.015em}
.status .s{font-size:14px;color:var(--muted);margin-top:2px}
.status .r{margin-left:auto;font-size:13px;color:var(--faint);text-align:right;white-space:nowrap}
.kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin:12px 0 4px}
.kpi{padding:18px 20px}
.kpi .l{font-size:12px;font-weight:500;color:var(--muted)}
.kpi .v{font-size:30px;font-weight:600;letter-spacing:-.025em;margin-top:6px;font-variant-numeric:tabular-nums}
.kpi .v.red{color:var(--red)}.kpi .v.orange{color:var(--orange)}
.note{padding:16px 20px;font-size:14px;color:var(--muted);line-height:1.55;margin:14px 0 10px}
.note b{color:var(--text);font-weight:600}
@media (max-width:900px){.kpis{grid-template-columns:repeat(2,1fr)}.status{flex-wrap:wrap}}
/* indicador de status */
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--gray);flex:none;margin-right:8px;vertical-align:middle}
.status .dot{width:11px;height:11px;margin:0}
.dot.red{background:var(--red);box-shadow:0 0 0 4px rgba(255,59,48,.16)}
.dot.orange{background:var(--orange);box-shadow:0 0 0 4px rgba(255,159,10,.18)}
.dot.green{background:var(--green);box-shadow:0 0 0 4px rgba(52,199,89,.16)}
/* tabelas */
.tbl-wrap{overflow-x:auto}
.stApp table.tbl{width:100%;border-collapse:collapse;font-size:14px;margin:0}
.stApp table.tbl th,.stApp table.tbl td{border:0;border-bottom:1px solid rgba(0,0,0,.05);padding:14px 18px;text-align:left;white-space:nowrap;vertical-align:middle;background:transparent}
.stApp table.tbl th{font-size:12px;font-weight:500;color:var(--faint);padding-top:16px;border-bottom:1px solid var(--line)}
.stApp table.tbl tr:last-child td{border-bottom:0}
.stApp table.tbl .num{text-align:right;font-variant-numeric:tabular-nums}
.stApp table.tbl .sub{display:block;font-size:12px;color:var(--faint);margin-top:2px}
.stApp table.tbl tr.flag td{background:rgba(255,59,48,.045)}
.stApp table.tbl .wrap{white-space:normal;min-width:260px;color:var(--muted)}
/* abas */
.stTabs [data-baseweb="tab-list"]{gap:28px;border-bottom:1px solid var(--line)}
.stTabs [data-baseweb="tab"]{padding:12px 0;background:none;color:var(--muted);font-weight:500}
.stTabs [aria-selected="true"]{color:var(--text)}
.stTabs [data-baseweb="tab-highlight"]{background:var(--text);height:2px}
.stTabs [data-baseweb="tab-border"]{display:none}
/* botões (pílula) */
.stButton>button,.stDownloadButton>button{border:0;border-radius:980px;background:#fff;color:var(--text);box-shadow:0 0 0 1px var(--line);font-weight:500;padding:.45rem 1.25rem;transition:box-shadow .15s,background .15s}
.stButton>button:hover,.stDownloadButton>button:hover{box-shadow:0 0 0 1px rgba(0,0,0,.22);color:var(--text);background:#fff}
.stButton>button[kind="primary"],.stButton>button[data-testid="stBaseButton-primary"]{background:var(--blue);color:#fff;box-shadow:none}
.stButton>button[kind="primary"]:hover,.stButton>button[data-testid="stBaseButton-primary"]:hover{background:#0077ED;color:#fff;box-shadow:none}
/* campos */
[data-baseweb="select"]>div,[data-baseweb="input"]>div{background:#fff;border-radius:12px;border-color:var(--line)}
[data-baseweb="tag"]{background:#EDEDF0!important;color:var(--text)!important;border-radius:8px!important}
[data-testid="stExpander"] details{border:0;border-radius:14px;background:#fff;box-shadow:0 0 0 1px var(--line)}
[data-testid="stExpander"] summary{font-weight:500}
""".replace("__FONT__", FONT)
