"""Berichte aus echten Messwerten, ohne externe Dateien oder Netzaufrufe."""
from .agent import BLOCK
from .hidden_exam import DOORS, OFFSETS, PAIRS
from .hidden_lab import PHASES
from .observer import MEMORY, MODES
from .report import dec, pct, stat, bar, page

CHANNELS = {"raw":"Aktion und Erfolg", "signed":"Richtige Seite abgeleitet",
            "gated":"Sensoren mit Vorzeichen"}


def precise(value):
    return dec(value*100, 2)+" %"


def point(value):
    return dec(100*value, 2).replace("-", "−")


def interval(item):
    return f"{point(item['lo'])} bis {point(item['hi'])}"


def cards(*items):
    return '<section class="cards">' + "".join(items) + '</section>'


def table(head, rows):
    columns = "".join(f'<th scope="col">{x}</th>' for x in head)
    lines = "".join("<tr>"+"".join(f"<td>{x}</td>" for x in row)+"</tr>" for row in rows)
    return (f'<div class="table" tabindex="0"><table><thead><tr>{columns}</tr></thead>'
            f'<tbody>{lines}</tbody></table></div>')


def dropout(values):
    parts = '<section><h2>Dieselben Lampen, entgegengesetzte Antworten</h2>'
    parts += """<p>In Routine zählt nur A. In Kombination zählt A × B. Bei A = +1 und B = −1
    braucht das Netz also einmal +1 und einmal −1. Es bekommt in beiden Räumen alle
    Lampen in derselben Reihenfolge, aber nicht immer dieselbe Rückmeldung.</p>"""
    for key, title in (("door_20", "Echte Vorgeschichte"), ("reset", "8 Zahlen auf null"),
                       ("swap", "Zustände vertauscht")):
        parts += bar(title, values[key], precise(values[key]), "teal" if key == "door_20" else "muted")
    parts += f"""<p>Bei den Paaren mit gegensätzlichen Zielen waren in <b>{precise(values["conflict"])}</b>
    beide Antworten korrekt. Ohne unterscheidbare Vorgeschichte wäre das unmöglich.</p>
    <details><summary>Warum liegt die Obergrenze ohne Erinnerung bei 75 %?</summary>
    <p>Bei B = +1 ist dieselbe Antwort in beiden Räumen möglich. Bei B = −1 trifft
    ein Netz ohne Kontext höchstens eine der zwei Antworten. Beide Fälle kommen an
    Tür 20 gleich häufig vor. Deshalb gilt ½ × 100 % + ½ × 50 % = 75 %.
    Das ist keine allgemeine Zufallsquote. Der echte Zufallsraum wird getrennt geprüft.</p>
    <p>Wir löschen nur die acht Aktivierungen unmittelbar vor der letzten Wahl.
    Die Gewichte und Testaufgaben bleiben unverändert. Beim Vertauschen behält jede
    Welt ihre Regel, aber das Netz bekommt den Zustand aus der gepaarten anderen Geschichte.</p>
    </details></section>"""
    return parts


def switches(v):
    content = """<section><h2>Was passiert, wenn der Raum heimlich wechselt?</h2>
    <p>Im selben Besuch springt die Regel einmal von Routine zu Kombination oder umgekehrt.
    Es gibt weder einen Hinweis noch einen Neustart. Die Gewichte bleiben fest.</p>"""
    for k in OFFSETS:
        value = v[f"change_{k}"]
        name = f"{-k} davor" if k < 0 else ("Erste danach" if k == 0 else f"{k+1}. danach")
        content += bar(name, value, pct(value), "c2" if k == 0 else "teal")
    content += """<details><summary>Welche Tür zeigt den Widerspruch?</summary>
    <p>Bei B = +1 passt die alte Tür weiterhin. Erst wenn B = −1 ist, unterscheiden sich
    die richtigen Aktionen. Hier zählen wir ausschließlich solche Türen nach dem Wechsel.
    Datensätze ohne ein zweites oder drittes solches Ereignis gehen nicht in dessen Wert ein.</p>"""
    content += table(["Widerspruch", "Trefferquote", "Paare je Start (Ø)"],
                     [[f"{i}. Hinweis", pct(v[f"evidence_{i}"]), dec(v[f"pairs_{i}"], 1)]
                      for i in (1, 2, 3)])
    content += """<p>Die Entscheidung am ersten Widerspruch fällt vor dessen Rückmeldung.
    Wer die bisherige Regel sehr gut nutzt, kann gerade hier besonders stark scheitern.
    An der nächsten aussagekräftigen Tür kann der erste Fehler schon helfen.</p></details>
    <p class="note">Der Wechsel erfolgt nach 5 bis 14 Türen. Die erste Position danach
    umfasst auch Fälle, bei denen die Regeln übereinstimmen. Das ist eine andere Messung
    als die erste widersprüchliche Tür.</p></section>"""
    return content


def confidence(v):
    return f"""<section><h2>Kündigen sich eigene Fehler an?</h2>
    <p>Aus dem Ausgabewert lässt sich bereits <b>vor</b> der Rückmeldung eine
    geschätzte Erfolgschance berechnen. Sortiert man die Entscheidungen danach,
    ergeben sich zwei unterschiedlich schwere Gruppen.</p>
    {bar("Unsicherstes Viertel", v["least_sure"], pct(v["least_sure"]), "c0")}
    {bar("Sicherstes Viertel", v["most_sure"], pct(v["most_sure"]))}
    <p>Das Netz erwartete im Mittel {pct(v["expected"])} Treffer; tatsächlich waren es
    {pct(v["hit_rate"])}. Es ist möglich, gerade bei einem unangekündigten Wechsel mit
    hoher Zuversicht die falsche Tür zu wählen.</p>
    <details><summary>Wie wird die Prognose bewertet?</summary>
    <p>Gemessen wird der mittlere quadratische Abstand zwischen prognostizierter
    Erfolgschance und Ausgang (0 oder 1). Je kleiner dieser Brier-Wert, desto besser.
    Modell: {dec(v["brier"],4)}. Konstante Trefferquote aus einer separaten
    Referenzstichprobe: {dec(v["constant_brier"],4)}. Hier kommen alle drei Räume
    und verdeckte Wechsel vor. Aus der Ausgabe lässt sich eine Prognose ableiten;
    das ist kein Nachweis eines bewussten Urteils oder eines eigenen Selbstmodells.</p>
    </details></section>"""


def diagnostic(info, stats):
    body = """<section><h2>Kann man die Regel aus acht Zahlen ablesen?</h2>
    <p>Ein externer Prüfer sieht vor der Wahl allein die acht Aktivierungen. Er kennt aus
    separaten Beispielen den mittleren Zustand für jeden der drei Räume. Den nächsten
    unbekannten Zustand ordnet er dem nächstgelegenen Mittelwert zu.</p>"""
    body += table(["Vor Tür", "Trainiertes Netz", "Untrainiertes Netz", "Namen gemischt"],
                  [[str(k), *[pct(stats[name+str(k)]["mean"]) for name in
                              ("normal_", "initial_", "shuffled_")]] for k in DOORS])
    body += f"""<p>Vor der ersten Tür ist der Zustand immer gleich. An Tür 20 erkannte der
    externe Prüfer die richtige Regel in <b>{precise(stats["normal_20"]["mean"])}</b>
    der Fälle. Bei drei gleich häufigen Möglichkeiten liegt die Rate mit starrer
    Antwort bei 33,3 %.</p>
    <p class="note">Zusatzanalyse nach dem Hauptversuch, nicht dessen vorab festgelegter
    Endpunkt. Je Start und Raum {info["pairs"]} Besuche zur Kalibrierung und ebenso
    viele andere zur Prüfung. Keine Weltwechsel in diesem Test. Der Prüfer kennt die
    Raumetiketten nur zur Kalibrierung und Auswertung. Nichts fließt an Genesis zurück.
    Gute Ablesbarkeit allein beweist keine bewusste Repräsentation.</p></section>"""
    return body


def retention(stats):
    last = stats[str(PHASES[-1])]
    body = """<section><h2>Was bleibt, wenn Genesis das Gegenteil übt?</h2>
    <p>Für den zweiten Versuch drehen wir beide Regeln um. Jetzt gibt es echte
    Gewichtsänderungen. Zwei Kopien starten mit identischen Gewichten und identischem
    Optimierer. Beide sehen dieselben vier neuen Besuche pro Update. Eine übt zwei davon
    nochmals, die andere wiederholt stattdessen zwei Besuche aus dem alten Training.</p>"""
    body += table(["Nach 200 Updates", "Alte Welt A", "Neue Welt B", "Mittel A/B"],
                  [[title, *[precise(last[mode+"_"+k]["mean"]) for k in ("old", "new", "balanced")]]
                   for mode,title in (("repeat","Nur Neues"), ("replay","Auch alte Übungen"))])
    d = last["gain_balanced"]
    body += f"""<p>Mit alten Beispielen ändert sich die Leistung an Tür 20 in der alten Welt
    um <b>{point(last['gain_old']['mean'])} Prozentpunkte</b>, in der neuen um
    <b>{point(last['gain_new']['mean'])} Prozentpunkte</b>. Gewichten wir beide gleich,
    beträgt die Differenz {point(d["mean"])} Prozentpunkte (ungefähres 95-%-Intervall
    {interval(d)}).</p>
    <details><summary>Verlauf und Zugriff auf alte Aufgaben</summary>"""
    body += table(["Updates", "Nur neu · A", "Nur neu · B", "Wiederholung · A", "Wiederholung · B"],
                  [[str(k), *[pct(stats[str(k)][v]["mean"]) for v in
                    ("repeat_old", "repeat_new", "replay_old", "replay_new")]] for k in PHASES])
    body += """<p>Die Kopien trainieren mit je 800 neuen und 400 wiederholten Besuchen.
    Die alten Erfahrungen rekonstruiert das Versuchsskript aus dem Simulator.
    Beim Test wird nichts abgerufen. Der Lernaufwand ist gleich, die Vielfalt der
    wiederholten Beispiele nicht. Die Testwelten geben vor ihrer ersten Entscheidung
    keinen Hinweis, ob die Regeln umgekehrt wurden.</p></details>
    <p class="note">Die Tabelle zeigt Tür 20, nicht den Besuchsdurchschnitt.
    Die CSV enthält zusätzlich die Werte über alle Türen. Der Vergleich untersucht
    Wiederholung mit Zugriff auf alte Erfahrungen, keine autonome Konsolidierung.</p></section>"""
    return body


def comparison(path, info, results, diagnostics):
    summary = results["blind"]
    grouped = summary["gated"]
    v = {k:e["mean"] for k, e in grouped.items()}
    difference = grouped["delta"]
    n, pairs = info["trials"], info["pairs"]
    blocks, seed = info["blocks"], info["seed"]
    body = cards(stat("Beim Eintritt", precise(v["door_1"]), "erste Entscheidung, Zustand null"),
                 stat("An Tür 20", precise(v["door_20"]), "in den zwei stabilen Regelräumen"),
                 stat("Ohne Zwischenzustand", precise(v["reset"]), "identische letzte Aufgabe"))
    body += f"""<section><h2>Wie schnell wird die Vorgeschichte nützlich?</h2>
    <p>Wir ziehen die Regel verdeckt. Das Netz erfährt erst nach der Wahl,
    ob sie richtig war. Acht Zahlen verbinden die Vergangenheit mit der nächsten
    Entscheidung. Im Test lernt es innerhalb eines Besuchs nur über diese Zahlen,
    die Gewichte bleiben eingefroren.</p>"""
    for position in DOORS:
        a = v["door_"+str(position)]
        body += bar(f"Tür {position}", a, precise(a))
    body += f"""<p>Über <b>alle 20 Türen</b> beider Regelräume: {precise(v['all_doors'])}.
    Im separaten Raum mit unabhängigen Zufallsantworten: {precise(v['noise'])} (erwartet 50 %).</p>
    <p class="note">Gepaarter Unterschied an Tür 20 gegenüber Löschen: {point(difference['mean'])}
    Prozentpunkte. Näherungsweises 95-%-Intervall: {interval(difference)}
    Prozentpunkte. Am Eintritt gibt es keine Aktionskopie und keine Raum-ID.</p></section>"""
    body += dropout(v)
    body += f"""<section><h2>Was haben wir vorgegeben?</h2>
    <p>Wir haben drei Netze pro Start mit denselben Anfangsgewichten und Aufgaben
    trainiert. Sie unterscheiden sich darin, wie sie <b>nach</b> der Wahl ihre eigene
    Handlung und das Ergebnis verarbeiten. Keine Variante bekommt den Raumnamen.</p>"""
    body += table(["Rückmeldung", "Tür 1", "Tür 20", "Widerspruchspaare gelöst"],
                  [[CHANNELS[m], *(precise(summary[m][k]["mean"]) for k in
                    ("door_1","door_20","conflict"))] for m in MODES])
    body += """<p>Alle folgenden Abschnitte verwenden die dritte Variante. Bei nur zwei
    Türen ergibt die eigene Wahl mal Erfolg (+1) oder Misserfolg (−1) die richtige
    Seite der <b>vergangenen</b> Tür. Die zweite Variante bekommt diese Seite
    vorgerechnet. In der dritten multiplizieren wir jeden vergangenen Sensor mit
    diesem Vorzeichen. Das ist eine programmierte Lernhilfe. Die Regel für die
    nächste Tür lernt das Netz aus den Folgen.</p></section>"""
    body += switches(v) + diagnostic(info, diagnostics) + confidence(v) + retention(results["transfer"])
    body += f"""<section><h2>Wie wurden die Werte erhoben?</h2>
    <p>Startwerte {seed}–{seed+n-1} · {n} gepaarte Initialisierungen je Variante.
    Je Start {blocks} Besuche mit 20 Entscheidungen, sechs Besuche pro Gewichtsupdate.
    Im Training sind alle drei Räume möglich; pro Schritt kann die Regel mit
    5 % Wahrscheinlichkeit wechseln. Die Regel bei Eintritt ist gleichverteilt.</p>
    <p>Für die Hauptmessung je Start {pairs} Paare mit identischen Lampen pro Raum und
    Prüfposition. Routine und Kombination haben hier stabile Regeln. Der Wechseltest,
    die Zufallsprüfungen, die Fehlerprognose und die Prüfung neuer Gewichte sind
    getrennte Aufgaben. Es wird nicht nach dem besten Prüfwert ausgewählt.</p>
    <p>Die Auswertung mittelt über Starts. Differenzen verwenden Partner mit gleichem Seed.
    Intervalle sind Normalnäherungen über Starts, nicht über einzelne Türen. Bei
    widersprüchlichen Türen nach einem Wechsel variiert die Zahl verfügbarer Fälle.
    Alle Ergebnisse sind explorativ und gelten nur für diese kleine Simulation.</p>
    <details><summary>Was der Versuch offenlässt</summary>
    <p>Der Speicher kann gut zwischen wenigen bekannten Regeln unterscheiden. Ob das Netz
    unbekannte Ursachen modelliert oder sein eigenes Innenleben beurteilt, folgt daraus
    nicht. Selbst der untrainierte Zustand kann bereits Information über frühere
    Eingaben enthalten. Gut auslesbare Information und tatsächliche Nutzung wurden getrennt
    geprüft. Die Trainingshilfe wurde nach Vorversuchen an anderen Starts gewählt.</p>
    <p>Im Projektordner stehen der Messplan, Einzelwerte als CSV, Konfiguration,
    Quellhashes und maschinenlesbare Mittelwerte. Die Namen der Regeln nutzt allein
    die Simulation bzw. Auswertung.</p></details></section>"""
    page(path, seed, "Wozu braucht Genesis seine Erinnerung?",
         f"{n} Starts, drei Lernvarianten und ein gemeinsames Türnetz pro Modell. "
         "Beim Eintritt sieht Genesis keine Raumwahl. Nur vergangene Folgen können die nächste Antwort verändern.",
         body)


def session(path, data):
    v, before = data["after"], data["before"]
    body = cards(stat("An Tür 20", precise(v["door_20"]), "Routine und Kombination"),
                 stat("Ohne Zustand", precise(v["reset"]), "Gewichte unverändert"),
                 stat("Zufallsraum", precise(v["noise"]), "erwartet 50 %"))
    body += '<section><h2>Vor und nach der Übung</h2>'
    body += table(["Position", "Vorher", "Danach"],
                  [[f"Tür {j}", pct(before[f"door_{j}"]), pct(v[f"door_{j}"])] for j in DOORS])
    body += f"""<p class="note">Ein einzelner Lernstand. Dieselben separaten Testlampen
    vorher und nachher, kein Gewichtsupdate durch die Prüfung. Öffne <b>labor.html</b>
    im selben Ordner, um den Raum selbst zu wechseln.</p></section>"""
    body += dropout(v) + switches(v) + confidence(v)
    body += f"""<section><h2>Was bleibt nach dem Schließen?</h2>
    <p><code>{data["checkpoint"]}</code> speichert Gewichte und Optimierer nach
    {data["steps"]} Updates. Nach erneutem Laden stimmten diese Werte und die Testergebnisse
    überein. Für die Türprüfung reichten die puren Gewichte und die feste Modellvariante.</p>
    <p>Die acht Aktivierungen werden dagegen beim nächsten Besuch wieder null.
    Dieses Training benutzt keine Zugangsdaten, APIs oder externe Aktionen.</p>
    <details><summary>Übungsprotokoll nach Abschnitten</summary>"""
    body += table(["Bis Besuch", "Entscheidungen im Abschnitt", "Treffer beim Üben"],
                  [[row["visits"], row["decisions"], pct(row["correct"]/row["decisions"])]
                   for row in data["curve"]])
    body += "</details></section>"
    page(path, data["seed"], "Lernen ohne Raumhinweis",
         f'Besuche {data["start"]+1}–{data["end"]} · {CHANNELS[data["mode"]]} · '
         'Nach jeder Entscheidung sieht das Netz nur, ob die Tür aufging. '
         'Die Gewichte ändern sich nach jeweils sechs Besuchen.', body)
