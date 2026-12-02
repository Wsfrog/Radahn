"""Blocos de HTML do dashboard (funções puras: devolvem string, não dependem do Streamlit).

SEGURANÇA: hostnames, IPs e mensagens vêm da rede (não são confiáveis). Todo texto
passa por `esc()`; só o que for marcado como `Html` (gerado aqui) escapa do escape.
As strings não têm quebra de linha em branco, para o Markdown não quebrar o bloco.
"""
from __future__ import annotations

import html as _html
from typing import Iterable, Sequence

from ..domain.models import Severity


class Html(str):
    """Marca um trecho como HTML confiável (gerado por este módulo)."""


def esc(v) -> str:
    return v if isinstance(v, Html) else _html.escape(str(v), quote=True)


TONE = {Severity.NORMAL: "green", Severity.ATTENTION: "orange", Severity.CRITICAL: "red"}


def tone_of(sev_rank: int) -> str:
    return TONE[Severity(int(sev_rank))]


def status(tone: str, label: str) -> Html:
    return Html(f'<span class="dot {esc(tone)}"></span>{esc(label)}')


def two_line(title: str, subtitle: str) -> Html:
    return Html(f'{esc(title)}<span class="sub">{esc(subtitle)}</span>')


def table(headers: Sequence[str], rows: Iterable[Sequence], num_cols: Iterable[int] = (),
          flags: Sequence[bool] | None = None, wrap_cols: Iterable[int] = ()) -> str:
    num, wrap = set(num_cols), set(wrap_cols)

    def cls(i):
        return " ".join(c for c, on in (("num", i in num), ("wrap", i in wrap)) if on)

    head = "".join(f'<th class="{cls(i)}">{esc(h)}</th>' for i, h in enumerate(headers))
    body = []
    for r, row in enumerate(rows):
        tr = ' class="flag"' if flags and flags[r] else ""
        cells = "".join(f'<td class="{cls(i)}">{esc(c)}</td>' for i, c in enumerate(row))
        body.append(f"<tr{tr}>{cells}</tr>")
    return (f'<div class="tbl-wrap"><table class="tbl"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def kpis(items: Sequence[tuple]) -> str:
    """items: (rótulo, valor, tom|None)."""
    cards = "".join(f'<div class="kpi"><div class="l">{esc(l)}</div>'
                    f'<div class="v {esc(t or "")}">{esc(v)}</div></div>' for l, v, t in items)
    return f'<div class="kpis">{cards}</div>'


def status_card(tone: str, title: str, subtitle: str, right: str = "") -> str:
    return (f'<div class="status"><span class="dot {esc(tone)}"></span><div><div class="t">{esc(title)}</div>'
            f'<div class="s">{esc(subtitle)}</div></div><div class="r">{esc(right)}</div></div>')


def section(title: str, subtitle: str = "") -> str:
    sub = f'<div class="sec-s">{esc(subtitle)}</div>' if subtitle else ""
    return f'<div class="sec"><div class="sec-t">{esc(title)}</div>{sub}</div>'


def note(text_html: str) -> str:
    """`text_html` deve ser HTML já confiável (use esc() nos trechos dinâmicos)."""
    return f'<div class="note">{text_html}</div>'


def hero(title: str, subtitle: str) -> str:
    return f'<div class="hero"><div class="app-title">{esc(title)}</div><div class="app-sub">{esc(subtitle)}</div></div>'


def plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"
