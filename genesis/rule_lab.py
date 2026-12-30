"""Offline-Bericht aus den Läufen und interaktive Miniwelt ohne zweiten JS-Lerner."""
import argparse
from html import escape
from itertools import product
import json
from pathlib import Path

from .rule_core import Learner, space
from .rule_tasks import Door, repair
from .rule_study import audit, study, read_table
from .rule_explorer import Notebook, simulated_sources


def demo_graph():
    """Alle 3^4 = 81 Protokolle (offen/zu/unbekannt). Die Oberfläche wählt nur den Pfad."""
    order = ("00","10","11","01")
    graph = {}
    for record in map("".join, product("-01", repeat=4)):
        learner = Learner(2)
        for state, seen in zip(order, record):
            if seen != "-":
                learner.see(state, seen == "1")
        q = learner.choose(order)
        graph[record] = dict(names=learner.names(), chosen=q.state if q else None,
            questions={s:vars(learner.question(s)) for s in order})
    return dict(graph=graph, order=order, answers={
        "simple":[Door("10").test(s) for s in order],
        "outside":[s[0] != s[1] for s in order]})


def memory_example(folder):
    # Didaktischer Fall, nicht der Mittelwert: A an, B aus, C und D egal.
    rows = read_table(folder/"reparatur.csv")
    row = next(r for r in rows if r["world"]=="10**" and r["removed"]==1)
    retained = row["damaged"]
    mind = Learner(4,retained)
    trace = []
    door = Door(row["world"])
    for pair in row["observations"].split(";"):
        s, v = pair.split(":")
        if door.test(s) != (v == "1"):
            raise ValueError("G7b: Beispiel stimmt nicht mit Beobachtung überein")
        mind.see(s, v=="1")
        trace.append(dict(state=s, prediction=True, result=v=="1", probe=True, left=mind.count))
    if mind.count != row["retain_before"] or trace[-1]["result"]:
        raise ValueError("G7b: falscher Ausgangspunkt")
    for s in filter(None,row["retain_questions"].split(";")):
        q = mind.question(s)
        if q.balance != max(mind.question(u).balance for u in mind.domain.switches):
            raise ValueError("G7b: anderer Versuch gewählt")
        actual = door.test(s)
        mind.see(s,actual)
        trace.append(dict(state=s,yes=q.yes,no=q.no,result=actual,probe=False,left=mind.count))
    if mind.solution != row["world"] or len(trace) != row["retain_total"]:
        raise ValueError("G7b: Beispiel passt nicht zu den Rohdaten")
    return dict(seed=row["seed"], trace=trace, reset=row["reset_total"], kept=len(trace),
                retained=retained, learned=mind.solution)


def journey(seed):
    book = Notebook()
    sources = simulated_sources(seed)
    frames = [describe_book(book)]
    while frames[-1]["choice"]:
        book.advance(sources,1)
        frames.append(describe_book(book))
    return dict(seed=seed, frames=frames, events=book.events)


def describe_book(book):
    snapshot = book.state()
    del snapshot["events"]
    return snapshot


def journal(state, seed):
    report = []
    for item in state["topics"]:
        if item["conflict"]:
            message = "Widerspruch, keine passende Regel."
        elif item["rule"] is not None:
            message = "Regel: "+escape(item["rule"])
        else:
            q = item["next"]
            message = (f'{item["count"]} Erklärungen · nächste Frage: {q["state"]} '
                       f'({q["yes"]} offen, {q["no"]} zu)')
        report.append(f'<p><b>{escape(item["name"])}</b> · {message}</p>')
    rows = []
    for i, e in enumerate(state["events"],1):
        rows.append(f'<tr><td>{i}</td><td>{escape(e["topic"])}</td><td>{e["state"]}</td>'
                    f'<td>{e["yes"]} / {e["no"]}</td><td>{"Offen" if e["result"] else "Zu"}</td>'
                    f'<td>{e["left"]}</td></tr>')
    action = ("Nächste Wahl: " + escape(state["choice"]) if state["choice"]
              else "Keine unterscheidende Frage übrig. Angehalten.")
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Genesis · Mein Lernstand</title><style>
body{{font:16px/1.6 system-ui;color:#172e32;background:#f5f5ee;margin:5% auto;
max-width:860px;padding:0 18px}}section{{padding:16px 22px;background:white;border-radius:20px}}
table{{width:100%;border-collapse:collapse;white-space:nowrap}}th,td{{text-align:left;
border-bottom:1px solid #dfe6e2;padding:8px 10px}}main{{overflow:auto}}b{{color:#08634b}}
</style></head><body>Genesis 0.6 · Startwert {seed}<h1>{len(rows)} eigene Versuche</h1>
<section>{''.join(report)}<b>{action}</b></section>
<p>Von links nach rechts: A bis F. 1 = an, 0 = aus, * = egal. Die Aufteilung zeigt
vor der Frage, wie viele Regeln offen / zu erwarten. Die nächste Wahl bevorzugt eine
möglichst gleichmäßige Aufteilung. Das ist eine vorgegebene Strategie.</p>
<main><table><thead><tr><th>Schritt</th><th>Tür</th><th>Stellung</th><th>Offen / zu</th>
<th>Ist</th><th>Regeln übrig</th></tr></thead><tbody>{''.join(rows)}</tbody></table></main>
<p>Lokale Momentaufnahme. Fortsetzen: denselben Startbefehl und Startwert verwenden.
Die Seite selbst startet kein Training.</p></body></html>"""


def render(folder):
    data = dict(results=audit(folder), demo=demo_graph(), memory=memory_example(folder),
                journey=journey(20261229))
    source = Path(__file__).parent
    template = (source/"rule_lab.html").read_text(encoding="utf-8")
    engine = (source/"rule_lab.js").read_text(encoding="utf-8")
    if template.count("/*MODEL*/")!=1 or template.count("/*ENGINE*/")!=1:
        raise ValueError("Beschädigte Vorlage")
    raw = json.dumps(data, ensure_ascii=True, separators=(",",":"), allow_nan=False)
    return template.replace("/*MODEL*/",raw.replace("<","\\u003c")).replace("/*ENGINE*/",engine)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="mode", required=True)
    compare = cmd.add_parser("compare", help="Neuer vollständiger Vergleich")
    compare.add_argument("--root", type=Path, default=Path("runs"))
    for name in ("verify","report"):
        p = cmd.add_parser(name)
        p.add_argument("folder", type=Path)
        if name == "report":
            p.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    if args.mode == "verify":
        audit(args.folder, replay=True)
        print("Alle Messzeilen stimmen mit der Neuberechnung überein.")
        return
    folder = study(args.root) if args.mode == "compare" else args.folder
    out = folder/"labor.html" if args.mode == "compare" else args.out
    html = render(folder)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print(out.resolve())


if __name__ == "__main__":
    main()
