"""Genesis 0.4 · Rohdaten nachrechnen und einen gemeinsamen Bericht schreiben."""
import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .checks import estimate
from .hidden_exam import summary
from .hidden_lab import transfer_stats, PHASES
from .hidden_reports import precise, table, comparison, interval
from .hidden_session import verify_design
from .observer import MODES
from .report import bar
from .trace_exam import GAPS, summarise


def contents(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows_for(path, keys, expected):
    rows = []
    with path.open(encoding="utf-8-sig", newline="") as src:
        for record in csv.DictReader(src):
            for k, v in record.items():
                if k in ("seed", "gap", "steps"):
                    record[k] = int(v)
                elif k not in ("mode","branch"):
                    record[k] = float(v)
            rows.append(record)
    found = {tuple(row[k] for k in keys) for row in rows}
    if found != expected or len(found) != len(rows):
        raise ValueError(f"{path}: fehlende, fremde oder doppelte Zeilen")
    return rows


def check(lab, trace):
    config = verify_design(lab)
    other = contents(trace/"design.json")
    for k in ("seed","trials","pairs"):
        if config[k] != other[k]:
            raise ValueError("Keine gepaarten Startwerte oder verschiedene Paarzahl")
    if other["visits"] != config["blocks"] or list(GAPS) != other["gaps"]:
        raise ValueError("Unterschiedliche Trainingsdauer oder Prüfzeitpunkte")
    seeds = range(config["seed"], config["seed"]+config["trials"])
    main = rows_for(lab/"tuerwahl.csv", ("seed","mode"), {(s,m) for s in seeds for m in MODES})
    branches = rows_for(lab/"regelwechsel.csv", ("seed","branch","steps"),
                        {(s,b,t) for s in seeds for b in ("repeat","replay") for t in PHASES})
    raw = rows_for(lab/"zustand.csv", ("seed",), {(s,) for s in seeds})
    memory = rows_for(trace/"erinnerung.csv", ("seed","gap"), {(s,k) for s in seeds for k in GAPS})
    scores = dict(blind=summary(main), transfer=transfer_stats(branches))
    probes = {k:estimate([r[k] for r in raw]) for k in raw[0] if k != "seed"}
    retention = summarise(memory)
    for result, file in [(scores,lab/"ergebnisse.json"),(probes,lab/"auslese.json"),
                         (retention,trace/"ergebnisse.json")]:
        if contents(file) != result:
            raise ValueError(f"CSV stimmt nicht mit {file} überein")
    return config, scores, probes, retention


def one_clue(stats):
    html = """<section id="g5"><h2>Wie lange wirkt eine einzige Erfahrung?</h2>
    <p>Wir testen zwei Besuche mit exakt denselben Lampen. In einem gilt Routine,
    im anderen Kombination. Die allererste Tür braucht in den beiden Räumen entgegengesetzte
    Antworten. Nur das Ergebnis dieser Wahl unterscheidet die beiden Vorgeschichten von außen.</p>
    <p>Dann kommen Türen, bei denen beide Regeln dieselbe Lösung verlangen.
    Sie liefern keine neue Information darüber, welcher Raum es ist. Erst im Test
    widersprechen sich die Regeln wieder. Wir zählen nur diese letzte Antwort.</p>"""
    for gap in GAPS:
        p = stats[str(gap)]["correct"]["mean"]
        label = "Direkt danach" if gap == 0 else ("1 Zwischentür" if gap == 1 else f"{gap} Zwischentüren")
        html += bar(label, p, precise(p))
    html += """<p>Was passiert, wenn wir nur die acht Werte unmittelbar vor der letzten Wahl
    löschen? Ohne eine unterschiedliche Vorgeschichte trifft dieselbe Entscheidung
    in jedem Paar genau einmal. Das ergibt 50 %, unabhängig von der Wahlstrategie.</p>"""
    html += table(["Dazwischen","Trainiert","Gelöscht","Untrainiert","Erstes Signal falsch"],
                  [[str(k), *[precise(stats[str(k)][v]["mean"]) for v in
                    ("correct","reset","untrained","inverted")]] for k in GAPS])
    html += f"""<p>Nach 18 Zwischentüren liegt das ungefähre 95-%-Intervall über die
    Startwerte bei {interval(stats['18']['correct'])} %. Die Gewichte bleiben im Test
    unverändert. Wir messen ein vorübergehendes Gedächtnis für eine bekannte Regel,
    keine dauerhafte Einprägung einer neuen Regel nach einem Beispiel.</p>
    <details><summary>Warum ist das falsche Signal keine unabhängige Bestätigung?</summary>
    <p>Drehen wir ausschließlich die erste Rückmeldung um, bekommt Genesis exakt die
    Geschichte des Partnerraums. Da die letzte Lösung entgegengesetzt ist,
    ergänzen sich die beiden Quoten zwangsläufig zu 100 %. Der Code prüft diese
    Symmetrie für jeden Start. Die erste und letzte Lampe A sind unabhängig ausbalanciert.
    Die Zwischentüren verlangen B = +1. Die künstlich gleichförmige Folge ist ein
    gezielter Belastungstest, kein typischer Besuch.</p></details>
    <p class="note">G5 ist ein nach G3 formulierter Zusatzversuch mit denselben
    Startwerten und neuen Lampenfolgen. Er gehört nicht zum ursprünglichen Messplan.
    Beide Raumregeln wurden schon im Training geübt.</p></section>"""
    return html


def report(target, config, scores, probes, retention):
    # Die ursprünglichen Berichte und Messdaten bleiben unangetastet.
    with TemporaryDirectory() as name:
        page = Path(name)/"g34.html"
        comparison(page, config, scores, probes)
        source = page.read_text(encoding="utf-8")
    a,b = source.split("</section>",1)
    target.write_text(a+"</section>"+one_clue(retention)+b, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    data = check(args.lab, args.trace)
    print("G3-G5: Alle Einzelstarts vorhanden. Alle Mittelwerte und Intervalle stimmen.")
    if args.report is not None:
        if args.report.exists():
            parser.error("Bitte einen neuen Dateinamen wählen.")
        report(args.report, *data)
        print(args.report.resolve())


if __name__ == "__main__":
    main()
