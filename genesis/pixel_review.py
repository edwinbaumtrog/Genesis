"""Baue ein einzelnes Offline-Labor mit G6 und der unabhängigen Folgemessung G6b."""
from pathlib import Path
import argparse

from . import pixel_endurance as endurance
from .pixel_report import study_html


def percentage(value):
    return f"{100 * value:.2f}".replace(".", ",") + " %"


def comparison(curve):
    rows = []
    for phase in range(2, endurance.COUNT + 1):
        data = curve[str(phase * endurance.PERIOD)]
        previous = "Blau" if phase % 2 == 0 else "Orange"
        cells = "".join(
            f"<td>{percentage(data[metric][variant]['mean'])}</td>"
            for metric in ("other", "active") for variant in endurance.VARIANTS)
        rows.append(f"<tr><td>{phase - 1} · {previous}</td>{cells}</tr>")
    return f"""
<section>
<h2>Was passiert, wenn die alte Regel wiederkommt?</h2>
<p class="sub">Für den zweiten Versuch haben wir mit {endurance.TRIALS} neuen Startwerten
von vorne begonnen. Nach jeweils 2.400 Schritten wechseln sich dieselben beiden Regeln ab.
Orange wird als zweite Regel gelernt. Danach kommt Blau zurück, dann wieder Orange.</p>
<p>Lies die erste Zeile so: Gerade wurde Orange trainiert. Wie gut beherrscht das Netz
noch Blau? Die letzten beiden Spalten zeigen, wie gut es jetzt Orange vorhersagt.
„Ohne“ und „mit“ beziehen sich auf die Wiederholung älterer Beispiele ab dem ersten Wechsel.</p>
<div class="scroll"><table>
<thead><tr><th>Wechsel · alte Regel</th><th>Alt · ohne</th><th>Alt · mit</th>
<th>Aktuell · ohne</th><th>Aktuell · mit</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p>Am Anfang bewahrt die Wiederholung viel von der ersten Regel. Nach neun Wechseln
treffen beide Netze bei beiden Regeln mehr als 99 von 100 Vorhersagen. Das Netz ohne
Wiederholung konnte die alte Regel bei ihrer Rückkehr erneut üben.
Wir haben damit nicht gezeigt, dass es beliebig viele neue Regeln behalten kann.</p>
<p class="hint">G6b · 24.000 Schritte pro Lauf · Startwerte {endurance.SEED} bis
{endurance.SEED + endurance.TRIALS - 1} · Mittelwerte aus getrennten Tests nur mit den
Gewichten. Die Kamera oben zeigt weiterhin das erste Beispiel aus G6.</p>
</section>
"""


def build(first, followup):
    table = comparison(endurance.check(followup))
    html = study_html(first)
    boundary = "<section>\n<h2>Was Genesis wirklich lernt</h2>"
    if html.count(boundary) != 1:
        raise ValueError("Abschnitt für die Folgemessung nicht eindeutig")
    return html.replace(boundary, table + boundary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("g6", type=Path)
    parser.add_argument("g6b", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    page = build(args.g6, args.g6b)
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        out.write(page)
    print(args.out)
