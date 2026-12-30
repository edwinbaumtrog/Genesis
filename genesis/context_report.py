"""Lesbare Gegenproben mit identischen Eingaben und eingefrorenen Gewichten."""
from .agent import BLOCK, ROOMS
from .context import POSITIONS, TEST_SIZE
from .report import bar, dec, page, pct, stat


def signed(v):
    return f"{v:+.2f}".replace(".", ",").replace("-", "−")


def door(score):
    return "+1" if score > 0 else "−1"


def cards(last, reset, noise):
    return '<section class="cards">' + (
        stat(f"Tür {BLOCK} · mit Zustand", pct(last), "Routine und Kombination")
        + stat("Zustand gelöscht", pct(reset), "gleiche Gewichte, gleiche Lampen")
        + stat("Zufallsraum", pct(noise), "getrennte Kontrolle · erwartet 50 %")
    ) + '</section>'


def example(ex):
    rows = ""
    for i, (h, s) in enumerate(zip(ex["states"], ex["scores"], strict=True)):
        values = "".join(f"<td>{signed(v)}</td>" for v in h)
        rows += (f'<tr><td>{ROOMS[i]}</td>{values}<td>{signed(s)}</td>'
                 f'<td><b>{door(s)}</b></td><td>{("+1", "−1")[i]}</td></tr>')
    msg = ("Das Netz wählte bei denselben Lampen zweimal verschieden."
           if door(ex["scores"][0]) != door(ex["scores"][1]) else
           "Bei diesem Beispiel hat der Zustand die Türwahl nicht umgedreht.")
    return f"""<section><h2>Dieselben Lampen, zwei frühere Handlungen</h2>
    <p>Routine folgt dem ersten Vorzeichen A. In Kombination zählt A × B.
    Hier leuchtet A (+1), B ist aus (−1). In Routine braucht Genesis also
    <b>+1</b>, in Kombination <b>−1</b>.</p>
    <p>Wir spielen denselben Test zweimal durch. Nur beim Eintritt in den Raum ist die
    Aktion verschieden. Ab Tür 2 bleibt die Aktionsleitung stumm. An Tür {BLOCK} sind
    alle fünf Eingabewerte gleich: <code>[1, −1, 0.23, −0.17, 1]</code>.</p>
    <div class="table"><table><tr><th>Eintritt</th><th>h₁</th><th>h₂</th><th>h₃</th>
    <th>h₄</th><th>Ausgabe</th><th>Wahl</th><th>Ziel</th></tr>{rows}</table></div>
    <p class="note">h₁ bis h₄ sind die vier Aktivierungen an Tür {BLOCK}, nicht vier Zeitpunkte.
    Eine positive Ausgabe bedeutet +1, jede andere −1. Die Entscheidung verwendet
    die ungerundeten Werte.</p>
    <p>{msg} Setzen wir alle vier Werte vor der Antwort auf null, liefert das Netz in beiden
    Fällen dieselbe Ausgabe: <b>{signed(ex["reset_score"])}</b> (Wahl {door(ex["reset_score"])}).</p>
    <details><summary>Wo steckt der Raum im Code?</summary>
    <p>Ja, Python hält die Raumnummer im Arbeitsspeicher, um Aufgaben zu erzeugen
    und die Antworten zu prüfen. Anders als in 0.2 wählt diese Nummer aber kein
    spezialisiertes Türnetz mehr aus. Gewichte und Berechnung sind immer dieselben.</p>
    <p>Am Eingang schickt die Raumwahl ihre Aktion einmal als [1, 0, 0], [0, 1, 0] oder [0, 0, 1].
    Die Zuordnung zu den Räumen ist fest. In <code>DoorRNN.visit</code> berechnet
    <code>state = self.advance(previous, pulse)</code> vier neue Zahlen. Danach setzt
    <code>pulse = SILENCE</code> das Signal auf [0, 0, 0]. Das Türnetz kombiniert
    die Lampen mit den vier aktuellen Zahlen, niemals mit einem Raumnamen.</p></details></section>"""


def controls(reset, swapped, conflict):
    return f"""<section><h2>Was beweist der Unterschied?</h2>
    <p><b>Zustand löschen.</b> Alle Lampen, Aufgaben und Gewichte bleiben unverändert.
    Nur die vier Aktivierungen werden vor der letzten Antwort auf null gesetzt.
    Die Trefferquote beträgt dann {pct(reset)}.</p>
    <p><b>Eintritt vertauschen.</b> Wir übermitteln beim Eintritt die jeweils andere
    der beiden Aktionen, behalten die tatsächlichen Türregeln aber bei.
    Ergebnis: {pct(swapped)}.</p>
    <p><b>Widersprüchliche Türen.</b> Wenn B = −1, sind für dieselben Lampen die
    richtigen Antworten entgegengesetzt. Bei {pct(conflict)} dieser Paare löste das Netz
    mit korrektem Eintrittssignal beide Fälle richtig.</p>
    <details><summary>Wieso sind ohne Kontext bis zu 75 % möglich?</summary>
    <p>Bei B = +1 verlangen beide Regeln dieselbe Tür. Hier kann man beide Antworten treffen.
    Bei B = −1 ist ohne Kontext höchstens eine der beiden Antworten richtig.
    Beide Situationen sind im Test gleich häufig. Die Obergrenze ist also
    ½ × 100 % + ½ × 50 % = 75 %. In diesem Test gibt es kein Feedback zwischen Türen.</p></details>
    <p class="note">Geprüft wird das Behalten einer eigenen Aktion. Ihr Zielraum ist
    fest vorgegeben. Genesis hat die Zuordnung zwischen Handlung und Raum also
    nicht selbst entdeckt. Wir haben die Schaltung zum Behalten gebaut; wie das Netz
    ihren Zustand für eine Wahl nutzt, wird trainiert.
    Verstehen, Selbstbewusstsein oder ein Weltmodell folgen aus dem Versuch nicht.</p></section>"""


def session(path, data):
    end = data["after"]
    prior = data["before"]
    last = end[str(BLOCK)]
    body = cards(last["accuracy"], end["reset"]["accuracy"], end["noise"])
    body += example(end["example"])
    body += '<section><h2>Wie lange wirkt die Eintrittsaktion?</h2>'
    body += '<p>Treffer in Routine und Kombination. Während der Prüfung gibt es weder Updates noch Rückmeldung.</p>'
    for position in POSITIONS:
        value = end[str(position)]["accuracy"]
        body += bar(f"Tür {position}", value, pct(value))
    body += f"""<p class="note">Je {TEST_SIZE} separate Testeingaben pro Raum und Position.
    Beide Räume erhalten dieselben Werte. Die Testdaten sind unabhängig von der Übung;
    sie dienen zum Vergleichen verschiedener Lernstände und werden wiederverwendet.</p></section>"""
    body += controls(end["reset"]["accuracy"], end["swap"]["accuracy"], last["conflict"])
    body += '<section><h2>Wie hat Genesis geübt?</h2><div class="table"><table><tr><th>Raum</th><th>Neue Besuche</th><th>Alle</th><th>Vorher · Tür 20</th><th>Nachher</th></tr>'
    for i, name in enumerate(ROOMS):
        key = ("routine", "combination", "noise")[i]
        old = prior[key] if i == 2 else prior[str(BLOCK)][key]
        new = end[key] if i == 2 else last[key]
        visits = sum(e["room"] == i for e in data["trace"])
        body += f'<tr><td>{name}</td><td>{visits}</td><td>{data["counts"][i]}</td><td>{pct(old)}</td><td>{pct(new)}</td></tr>'
    body += f"""</table></div><p class="note">Ein Besuch = {BLOCK} Türentscheidungen.
    Die ersten zwölf Besuche sind ausgeglichen. Danach wählt das Entscheidungsnetz,
    wo es weitergeht. Im Zufallsraum ist die richtige Tür unabhängig von den Lampen.</p>
    <p>Neustart geprüft: <code>{data["checkpoint"]}</code> reproduziert Gewichte, die
    nächste Raumwahl und die Testergebnisse. Die vier Aktivierungen beginnen bei jedem
    Raumwechsel neu. Die Gewichte bleiben über Sitzungen erhalten.</p></section>"""
    page(path, data["seed"], "Woher kennt Genesis den Raum?",
         f"Besuche {data['start']+1} bis {data['end']} · Ein einziges Türnetz für alle drei Räume. "
         "Beim Eintritt erhält es einmal die eigene Wahl. Was bleibt davon bis Tür 20?", body)


def comparison(path, info, stats, rows):
    n, blocks = info["trials"], info["blocks"]
    def avg(key):
        return stats[key]["mean"]
    last = f"door_{BLOCK}"
    delta = stats["paired_delta"]
    body = cards(avg(last), avg("reset"), avg("noise"))
    body += """<section><h2>Vier Varianten an Tür 20</h2>
    <p>Beim Eintritt erhält Genesis eine Kopie der eigenen Aktion. Vier Zahlen werden von
    einer Tür zur nächsten weitergerechnet. Wir prüfen, wie sich die Entscheidungen
    verändern, wenn dieser Zustand fehlt oder von der falschen Aktion stammt.</p>"""
    for key, name in [(last, "Einmaliger Hinweis"), ("reset", "Zustand gelöscht"),
                      ("blind", "Ohne Hinweis trainiert"), ("swapped", "Aktion vertauscht")]:
        body += bar(name, avg(key), pct(avg(key)), "teal" if key == last else "muted")
    body += f"""<p>Der Unterschied zwischen intaktem und gelöschtem Zustand beträgt
    <b>{dec(delta['mean']*100,2)} Prozentpunkte</b>. Näherungsweises gepaartes 95-%-Intervall:
    {dec(delta['lo']*100,2)} bis {dec(delta['hi']*100,2)} Prozentpunkte.</p>
    <p class="note">Gemittelt über {n} unabhängige Initialisierungen, nicht über einzelne Türen.
    Die Kontrolle ohne Hinweis erhält weder beim Training noch beim Test einen Eintrittsimpuls.
    Sie beginnt mit identischen Gewichten und erhält dieselben Aufgaben und dieselbe
    Besuchsreihenfolge wie ihr Partner. Ihre Leistungen steuern die Raumwahl nicht.</p></section>"""
    body += controls(avg("reset"), avg("swapped"), avg("conflict"))
    body += '<section><h2>Wie stabil bleibt die Leistung?</h2>'
    body += '<p>Mittlere Treffer auf identischen Sensorwerten in den zwei regelbasierten Räumen.</p>'
    for position in POSITIONS:
        v = avg(f"door_{position}")
        body += bar(f"Tür {position}", v, pct(v))
    body += f"""<p>Routine an Tür 20: {pct(avg('routine'))}. Kombination: {pct(avg('combination'))}.
    In <b>{sum(r[last] > r["reset"] for r in rows)} von {n}</b> Starts war die Trefferquote
    höher als nach dem Zurücksetzen. Die niedrigste und höchste Trefferquote lagen bei
    {pct(min(r[last] for r in rows))} und {pct(max(r[last] for r in rows))}.</p>
    <details><summary>Alle {n} Starts anzeigen</summary><div class="table"><table>
    <tr><th>Seed</th><th>Mit Zustand</th><th>Gelöscht</th><th>Ohne Signal</th><th>Vertauscht</th><th>Zufall</th></tr>"""
    for r in rows:
        body += f'<tr><td>{r["seed"]}</td>' + "".join(
            f'<td>{pct(r[k])}</td>' for k in (last, "reset", "blind", "swapped", "noise")) + "</tr>"
    body += f"""</table></div></details></section>
    <section><h2>Versuchsaufbau</h2>
    <p>Je Start {blocks} Besuche mit je {BLOCK} Türen, frische Gewichte und eine eigene
    lernende Raumwahl nach zwölf Orientierungsbesuchen. Die Aktivierungen starten pro
    Besuch bei null. Die erste Entscheidung erhält eine Kopie der Eintrittsaktion,
    danach erhält der rekurrente Teil ausschließlich seinen vorherigen Zustand.</p>
    <p>Alle Lampen gehen direkt an das gemeinsame Türnetz, nicht in den Speicher.
    Die einzelnen Türantworten werden erst nach dem Block zum Lernen verwendet.
    Die Welt wechselt hier nicht unbemerkt den Raum. Wir prüfen, ob der Agent die frühere
    Aktion nutzt, nicht ob er einen unbekannten Raum aus Rückmeldungen erschließt.</p>
    <p>Je Start und Prüfposition {TEST_SIZE} getrennte Aufgaben je Raum, alle vier
    Vorzeichenpaare gleich häufig. Die Prüfungen verändern keine Gewichte.
    Der Zufallsraum ist nicht im Hauptwert enthalten.</p>
    <p class="note">Explorativer Versuch. Das Intervall basiert auf Mittelwert ± 1,96
    Standardfehler der gepaarten Differenzen. Keines der Netze wurde mit den
    Prüfergebnissen nachtrainiert. Rohdaten im Versuchsordner.</p></section>"""
    page(path, info["seed"], "Bleibt die Raumwahl bis Tür 20 erhalten?",
         f"{n} unabhängige Starts mit je {blocks} Besuchen. Jedes Netz erhält seine "
         "Eintrittsaktion nur einmal. Wir verändern danach gezielt den Zwischenzustand.", body)
