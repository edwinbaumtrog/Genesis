"""Statischer Offlinebericht. Keine Skripte und keine externen Ressourcen."""
from pathlib import Path
from .agent import BLOCK, ROOMS, POLICIES
from . import __version__
from .selector import PROBES

TITLES = {"progress": "Lernfortschritt", "error": "Höchste Fehlerquote",
          "random": "Zufallsauswahl", "learned": "Lernendes Netz", "frozen": "Eingefrorenes Netz"}


def dec(value, places=3):
    return f"{value:.{places}f}".replace(".", ",")


def pct(value):
    return dec(100 * value, 1) + " %"


def page(path: Path, seed, title, lead, body):
    style = Path(__file__).with_name("style.css").read_text(encoding="utf-8")
    page = f"""<!doctype html><html lang="de"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Genesis · {title}</title><style>{style}</style></head>
    <body><main><header><b><i></i> GENESIS</b><span>Lokales Lernlabor &nbsp; / &nbsp; v{__version__}</span></header>
    <h1>{title}</h1><p class="lead">{lead}</p>{body}
    <footer>Genesis {__version__} &nbsp; · &nbsp; Seed {seed} &nbsp; · &nbsp; CPU &nbsp; · &nbsp;
    Lokale Simulation ohne Netzwerk. Dieser Bericht ist eine Momentaufnahme.</footer></main></body></html>"""
    path.write_text(page, encoding="utf-8")


def stat(label, value, note):
    return f'<article><small>{label}</small><strong>{value}</strong><span>{note}</span></article>'


def bar(name, value, label, color="teal"):
    width = max(0, min(100, 100*value))
    return (f'<div class="bar"><span>{name}</span><div class="track">'
            f'<div class="{color}" style="width:{width:.2f}%"></div></div><b>{label}</b></div>')


def allocation(counts, n):
    segments = "".join(f'<div class="c{i}" style="width:{100*c/n:.3f}%"></div>'
                       for i, c in enumerate(counts))
    return f'<div class="strip">{segments}</div>'


def legend():
    return '<div class="legend">' + "".join(
        f'<span><i class="c{i}"></i>{room}</span>' for i, room in enumerate(ROOMS)) + '</div>'


def decision_example(data):
    """Erstes messbares Update, nicht das größte oder günstigste."""
    events = [e for e in data["trace"] if "probs_after" in e]
    if not events:
        return "<section><h2>Orientierung</h2><p>Erst ab Block 13 bewertet das vierte Netz die Räume.</p></section>"
    example = next((e for e in events if e["probs"] != e["probs_after"]), events[0])
    room = example["room"]
    before = round(example["probe_before"] * PROBES)
    after = round(example["probe_after"] * PROBES)
    rows = ""
    for i, name in enumerate(ROOMS):
        old, new = example["probs"][i], example["probs_after"][i]
        history = " · ".join(str(n) for n in example["history"][i])
        rows += (f'<tr><td>{name}</td><td>{history}</td><td>{dec(old*100,2)} %</td>'
                 f'<td>{dec(new*100,2)} %</td></tr>')
    changed = sum(e["probs"] != e["probs_after"] for e in events)
    log = ""
    for e in events:
        chances = "".join(f'<td>{pct(v)}</td>' for v in e["probs"])
        log += (f'<tr><td>{e["block"]}</td>{chances}<td>{ROOMS[e["room"]]}</td>'
                f'<td>{round(e["reward"]*PROBES):+d}</td></tr>')
    intro = ("Erste Änderung der Wahlchancen in dieser Sitzung." if changed else
             "Erste freie Wahl. Die Chancen blieben in dieser Sitzung unverändert.")
    return f"""<section><h2>Wie verändert eine Übung die Raumwahl?</h2>
    <p><b>Block {example["block"]} · {ROOMS[room]}.</b> {intro}
    Auf denselben {PROBES} Kontrollaufgaben im gewählten Raum löste das Türnetz vor der Übung
    <b>{before}</b> und danach <b>{after}</b> richtig. Die Differenz von
    <b>{after-before:+d} Treffern</b> geteilt durch {PROBES} ist die Rückmeldung an das vierte Netz.</p>
    <div class="table"><table><tr><th>Raum</th><th>Fehler je Block</th><th>Wahl vorher</th><th>Nach Update</th></tr>
    {rows}</table></div>
    <p class="note">Beide Spalten benutzen dieselben vier Fehlerzahlen je Raum.
    Nur die Gewichte des vierten Netzes können sich hier ändern. Für die nächste echte
    Wahl rückt dann auch die Fehlerhistorie um einen Eintrag weiter.</p>
    <details><summary>Alle {len(events)} freien Wahlen · {changed} mit geänderten Chancen</summary>
    <p>Chancen vor der Wahl, gezogener Raum und Änderung der Trefferzahl auf {PROBES} Kontrollaufgaben.</p>
    <div class="table"><table><tr><th>Block</th><th>Routine</th><th>Kombination</th>
    <th>Zufall</th><th>Gewählt</th><th>Δ Treffer</th></tr>{log}</table></div></details></section>"""


def session_report(path, data):
    n = data["end"] - data["start"]
    trace = data["trace"]
    start, end = data["start"], data["end"]
    title = "Weitergelernt" if start else "Erste Lernrunde"
    lead = (f"Blöcke {start+1}–{end} · {n*BLOCK} neue Entscheidungen. "
            "Genesis speichert seine Gewichte und wählt beim nächsten Start wieder einen Raum.")
    if data["flipped"]:
        title = "Die Türregel hat gewechselt"
        lead = (f"Blöcke {start+1}–{end} · Der Kombinationsraum verlangt jetzt die jeweils andere "
                "Handlung. Die Messung vorher findet schon in der veränderten Welt statt. "
                "Der Agent wird über den Wechsel nicht informiert.")
    neural = data["policy"] in ("learned", "frozen")
    rule = {"learned": "Danach berechnet das vierte Netz aus den letzten vier Fehlerzahlen je Raum drei Wahlchancen. Eine gewichtete Ziehung bestimmt den nächsten Raum.",
            "frozen": "Die Gewichte der Raumwahl bleiben unverändert. Jeder Raum hat danach die gleiche Chance.",
            "progress": "Danach bevorzugt die feste Regel sinkende Fehlerzahlen.",
            "random": "Danach sind die drei Räume gleich wahrscheinlich.",
            "error": "Danach bevorzugt die feste Regel hohe Fehlerzahlen."}[data["policy"]]
    detail = decision_example(data) if data["policy"] == "learned" else ""
    extra = " Dazu kommen neun Ausgaben des Entscheidungsnetzes." if neural else ""
    tiles = stat("Entscheidungen gesamt", str(end*BLOCK), "ohne Vortraining") + stat(
        "Kombinationsraum", pct(data["after"][1]), "Trefferquote nach dem Lauf") + stat(
        "Neustart", "57 / 57" if neural else "48 / 48", "Ausgabewerte identisch")
    choices = "".join(f'<div class="c{r["room"]}" title="Block {r["block"]}: '
                      f'{ROOMS[r["room"]]}, {r["errors"]} Fehler"></div>' for r in trace)
    body = f"""<section class="cards">{tiles}</section>
    <section><h2>Welche Räume hat Genesis gewählt?</h2>
    <p>Strategie: <b>{TITLES[data["policy"]]}</b>. Ein Feld steht für {BLOCK} Türen.
    Die ersten zwölf Blöcke sind vorgegeben: vier Besuche pro Raum. {rule}</p>
    <div class="timeline">{choices}</div>{legend()}</section>{detail}
    <section><h2>Prüfung ohne weiteres Lernen</h2><p>128 identische Testfragen je Raum
    vor und nach dieser Sitzung. Die Lösungen fließen nicht in das Training ein.</p>"""
    for i, room in enumerate(ROOMS):
        body += bar(room, data["after"][i], pct(data["after"][i]), f"c{i}")
        body += (f'<p class="note">Vorher {pct(data["before"][i])} · '
                 f'{sum(b["room"] == i for b in trace)} neue Übungsblöcke · '
                 f'{data["counts"][i]} insgesamt</p>')
    body += f"""</section><section><h2>Was wurde gespeichert?</h2>
    <p><code>{data["checkpoint"]}</code> enthält Gewichte, Seed, Besuchszähler und die letzten
    vier Fehlerzahlen je Raum. Keine alten Türen oder Antworten. Beim erneuten Start lädt
    Genesis diesen Stand und erhält neue Aufgaben. Der Neustarttest vergleicht 48 Ausgaben
    mit einem separaten Python-Prozess, der nur Gewichte und Eingaben bekommt.{extra}</p>
    <p>Die drei Türnetze lernen getrennt voneinander. Im Zufallsraum ist die richtige
    Tür unabhängig von den Sensoren. Auch dort kann sich ein einzelner Testwert zufällig
    verbessern. Das Ziel der Übung haben wir vorgegeben.</p></section>"""
    page(path, data["seed"], title, lead, body)


def curve_plot(curve):
    def x(k):
        return 42 + 4.25 * k
    def y(v):
        return 180 - 160 * v
    grid = "".join(f'<path d="M42 {y(t)}H586" stroke="#dce4e4"/>'
                   f'<text x="31" y="{y(t)+4}" text-anchor="end">{dec(t,2)}</text>'
                   for t in (0, 0.25, 0.5, 0.75, 1))
    line = " ".join(f"{x(k)},{y((63/64)**k):.2f}" for k in range(129))
    dots = "".join(f'<circle cx="{x(r["k"])}" cy="{y(r["delta"]["mean"])}" r="5" '
                   f'fill="#08786d" stroke="white" stroke-width="1.5"/>'
                   f'<text x="{x(r["k"])}" y="201" text-anchor="middle">{r["k"]}</text>'
                   for r in curve)
    return f"""<svg role="img" aria-label="Erinnerungseffekt nach weiteren Updates"
    viewBox="0 0 606 212">{grid}<polyline points="{line}" fill="none" stroke="#52658d"
    stroke-width="2.4" stroke-dasharray="5 4"/>{dots}</svg>"""


def lab_report(path, config, g0, g1, pilot):
    curve = g0["curve"]
    mid = next(r for r in curve if r["k"] == 64)
    tiles = stat("Erinnerung nach 64 Updates", dec(mid["delta"]["mean"]), "Einfluss des ersten Updates")
    tiles += stat("Transfer · letzte Schicht", pct(g1["adapter"]["mean"]), "auf bisher ungesehenen Türen")
    tiles += stat("Aktive Übungswahl", pct(pilot["progress"]["final"]["mean"]), "Treffer im Kombinationsraum")
    rows = "".join(f'<tr><td>{r["k"]}</td><td>{dec(r["theory"])}</td>'
                   f'<td>{dec(r["delta"]["mean"])}</td><td>{dec(r["delta"]["lo"])} – '
                   f'{dec(r["delta"]["hi"])}</td></tr>' for r in curve)
    body = f"""<section class="cards">{tiles}</section>
    <section><h2>Was bleibt von der ersten Erfahrung?</h2>
    <p>Wir vergleichen zwei identische Neuronen. Nur eines erlebt die erste Tür.
    Beide lernen danach dieselben neuen Zuordnungen. Die Differenz ihrer signierten
    Antworten nach einem Neustart misst, was die erste Erfahrung noch bewirkt.</p>
    {curve_plot(curve)}
    <div class="legend"><span><i class="teal"></i>Messung</span><span>
    <i class="c0"></i>Theorie (63/64)<sup>k</sup></span><span>k = spätere Updates</span></div>
    <div class="table"><table><tr><th>Updates</th><th>Theorie</th><th>Messung</th><th>95-%-Intervall</th></tr>
    {rows}</table></div><p class="note">{config["streams"]} gepaarte Datenströme · 64 Gewichte ·
    Erinnerungswert, keine Prozentzahl. Bei 63 senkrechten Folgemustern bleibt der Wert
    {dec(g0["orthogonal"])}.</p>
    <details><summary>Die beiden Türen aus unserer ersten Lektion</summary>
    <p>Nach Tür 1 lauten die beiden Ausgaben +1 und +0,5. Nach der Korrektur an Tür 2
    sind es +0,25 und −1. Die erste Antwort bleibt richtig, das Signal ist schwächer.</p>
    </details></section>
    <section><h2>Genügt eine Erfahrung für neue Türen?</h2><p>Je zwei Klone starten mit derselben
    erlernten Grundregel, erleben gegensätzliche Folgen und werden auf 32 neuen Türen
    pro Welt getestet. Weder die ursprüngliche Tür noch ihr Ergebnis gehen an das neu
    gestartete Netz. Die Tabelle ist eine separate Vergleichsbedingung.</p>"""
    names = {"frozen":"Festes Netz", "lookup":"Exakter Abruf", "blind":"Zufallsfeedback",
             "full":"Alle Gewichte", "adapter":"Nur Ausgabe", "oracle":"Bekannte Regeln"}
    for key, label in names.items():
        score = g1[key]["mean"]
        body += bar(label, score, pct(score), "teal" if key in ("adapter","full") else "muted")
    body += f"""<p class="note">{config["pairs"]} Zwillingspaare · Ein Schritt pro Erfahrung.
    Die letzte Zeile ist eine Vergleichsstrategie, die beide Regeln bereits kennt.
    Die Aufgabe misst Übertragung, nicht das Erfinden einer neuen Regel.</p></section>
    """
    body += selection(config, pilot)
    page(path, config["seed"], "Lernen aus Erfahrung",
         "Drei lokale Versuche zu Erinnerung, Übertragung und selbst gewählter Übung.", body)


def selection(config, pilot):
    body = f"""<section><h2>Wie verteilt sich die Übungszeit?</h2>
    <p>Fünf Strategien haben je {config["blocks"]*BLOCK} Entscheidungen pro Lauf.
    Die Routine ist vortrainiert, die Kombination lernbar, der Zufallsraum unberechenbar.
    Balken zeigen die tatsächliche Verteilung der Übungszeit.</p>{legend()}"""
    for p in ORDER:
        d = pilot[p]
        counts = [d[k]["mean"] for k in ("easy_blocks", "learn_blocks", "noise_blocks")]
        body += f'<div class="pair"><b>{TITLES[p]}</b><span>{pct(d["final"]["mean"])} im Kombinationsraum</span></div>'
        body += allocation(counts, config["blocks"])
    body += f"""<p class="note">Jeder Raum wird anfangs viermal besucht. Danach sind
    {config["blocks"]-12} Blöcke frei wählbar. Alle Prozentangaben rechts beziehen
    sich auf separate Tests im Kombinationsraum, nicht auf die Übungszeit.</p></section>
    <section><h2>Was bewirkt das vierte Netz?</h2>
    <p>Wie oft löst Genesis nach dem Training eine neue Kombinationsaufgabe?
    Verglichen werden Läufe mit jeweils gleichem Startzustand der Türnetze.
    Positive Differenzen sprechen für die lernende Raumwahl.</p>
    <div class="table"><table><tr><th>Strategie</th><th>Treffer</th><th>Netz minus Vergleich</th><th>95-%-Intervall</th></tr>"""
    for p in ORDER:
        cells = "<td>Referenz</td><td>–</td>"
        if p != "learned":
            e = pilot["learned_vs_" + p]
            cells = (f'<td>{dec(e["mean"]*100,2)} Pp.</td>'
                     f'<td>{dec(e["lo"]*100,2)} bis {dec(e["hi"]*100,2)}</td>')
        body += f'<tr><td>{TITLES[p]}</td><td>{pct(pilot[p]["final"]["mean"])}</td>{cells}</tr>'
    body += f"""</table></div><p class="note">Pp. = Prozentpunkte. Gepaarte Differenzen über
    {config["seeds"]} Starts, näherungsweise 95-%-Intervalle ohne Korrektur für
    Mehrfachvergleiche. Enthält das Intervall null, ist die Richtung unklar.</p></section>
    <section><h2>Warum der Vergleich mit eingefrorenen Gewichten?</h2>
    <p>Beide Varianten beginnen mit derselben Raumwahl und nutzen pro Block dieselbe
    Zufallszahl. Bei einer Kopie bleiben nur die Gewichte des vierten Netzes fest.
    Die drei Türnetze lernen in beiden Varianten weiter. Im Mittel unterschieden sich
    <b>{dec(pilot["choice_changes"]["mean"],2)} von {config["blocks"]-12} freien Wahlen</b>.
    Anderes Verhalten bedeutet noch keine bessere Leistung.</p>
    <details><summary>Aufbau und Grenzen</summary>
    <p>Alle Strategien erhalten 80 Vorübungen in Routine. Pro Raum und Besuch sind die
    Übungsaufgaben gleich. Nach der Orientierung messen wir vor und nach jedem Block
    die Veränderung auf denselben {PROBES} Hilfsaufgaben. Nur das lernende Netz nutzt diese
    Differenz für ein Update. Die abschließenden 128 Testfragen je Raum sind davon getrennt.</p>
    <p>Die feste Fortschrittsregel bevorzugt sinkende Fehlerzahlen, die Fehlerregel
    hohe Fehlerzahlen. Das neue Netz bekommt pro Raum vier Fehlerzahlen, keine Namen.
    Sein vorgegebenes Ziel ist die kurzfristige Verbesserung im gewählten Raum, nicht
    der spätere Testwert im Kombinationsraum. Die beiden Ziele können auseinanderfallen.</p>
    <p>Die Starts sind unabhängig. Wir trainieren kein einzelnes Entscheidungsnetz über alle
    Starts hinweg. Diese Ergebnisse sind explorativ und kein Test auf Bewusstsein.</p></details></section>"""
    return body


ORDER = ("learned", "frozen", "progress", "error", "random")


def comparison_report(path, config, pilot):
    tiles = stat("Gepaarte Starts", str(config["seeds"]), "je fünf Strategien")
    tiles += stat("Übungsblöcke je Lauf", str(config["blocks"]), f"je {BLOCK} Türen")
    tiles += stat("Lernendes Netz", pct(pilot["learned"]["final"]["mean"]), "Treffer im Kombinationsraum")
    page(path, config["seed"], "Wer wählt die bessere Übung?",
         "Genesis ändert die Gewichte für die Raumwahl. Der Vergleich prüft, ob das nach gleich viel Übung zu mehr richtigen Antworten führt.",
         f'<section class="cards">{tiles}</section>' + selection(config, pilot))
