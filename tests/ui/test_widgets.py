from radahn.ui import widgets as w


def test_table_escapes_untrusted_values():
    evil = '<img src=x onerror=alert(1)>'
    html = w.table(["Nome"], [[evil]])
    assert "<img" not in html and "&lt;img" in html


def test_trusted_html_is_not_escaped_but_inner_text_is():
    cell = w.two_line("<b>x</b>", "02:00")
    assert "&lt;b&gt;" in cell and '<span class="sub">' in cell
    assert "<span" in w.table(["a"], [[cell]])


def test_no_blank_lines_in_markup():          # linhas em branco quebrariam o bloco HTML no Markdown
    html = w.status_card("red", "t", "s", "r") + w.kpis([("a", 1, None)]) + w.table(["h"], [["c"]])
    assert "\n" not in html


def test_plural():
    assert w.plural(1, "incidente", "incidentes") == "1 incidente"
    assert w.plural(3, "incidente", "incidentes") == "3 incidentes"
