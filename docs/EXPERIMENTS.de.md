# Genesis 0.10 · Wenn die alte Regel zurückkommt

**Einstieg: `Genesis-Rueckkehr.html` lokal im Browser öffnen.** Es ist eine Offline-Ansicht
der gespeicherten Messung. Beginne mit Lauf 2 bei „Start“. Vergleiche die drei Zeilen.
Gehe zehn Begegnungen weiter. Probiere dann „Nichts ändert sich“ und wechsel zum
Gegenbeispiel. Es werden nur vorhandene Erfahrungen angezeigt. Kein Browsertraining,
kein Internet und kein laufender Hintergrundprozess.

### Was du an einem einzelnen Lauf sehen kannst

Bei Blau lohnt sich anfangs Nachsehen, bei Orange eher nicht. Nach 600 Begegnungen
vertauscht die Welt diese Zuordnung. Nach 1.200 Erfahrungen erhält derselbe
Lernstand drei voneinander unabhängige Fortsetzungen. In einer davon kehrt die
anfängliche Regel zurück. Genesis kennt die Änderung und den Zeitpunkt nicht.

Schau auf Lauf 2 (Start 91001). Im Archiv ist der Wert für Blau positiv und für
Orange negativ. Aktiv ist vor der Rückkehr genau die umgekehrte Empfehlung.
Nach fünf neuen Begegnungen setzt Genesis die alten Werte ein. In der Kontrollwelt,
in der sich gar nichts verändert, benutzt dasselbe Modell die Kopie nach 230
Begegnungen fälschlich. Mit Lauf 1 siehst du einen vorzeitigen Abruf im zweiten
Abschnitt. Es gibt pro Leben nur eine Möglichkeit zur Wiederherstellung.

### Was passiert im Code?

1. `genesis/recall.py`: Lies zuerst `Memory.remember`, dann `ask` und `feedback`.
   Aktuell sind zwei Werte in einer Liste veränderlich. Ein Tupel schützt die
   gespeicherte Kopie vor versehentlichem Überschreiben durch spätere Updates.
   Bei einem Abruf wird daraus eine **neue** Liste, kein Verweis auf dieselbe Liste.
2. **Der Detektor bekommt keine Musterlösung.** Ein bezahlter Test gibt einen
   Nutzen von +0,70 oder −0,30. Genesis prüft, welcher Wert den Nutzen besser
   vorhergesagt hat. Beispiel: Die Kopie sagt +0,4, der aktive Wert −0,2 und die
   Tür ist bereits offen. Die Fehlerquadrate sind 0,09 und 0,81. Der Unterschied
   minus 0,05 ergibt 0,67 Punkte für die Kopie. Bei 1,50 wird sie einmal abgerufen.
   Ohne Prüfung kein Feedback. Bei ausbleibenden Hinweisen fließt kein neues Wissen.
3. `genesis/recall_study.py`: beginnt 32 unabhängige Lernfolgen, speichert nach
   600 und 1.200 Begegnungen die Lernstände und liest sie aus JSON wieder ein.
   Die Simulationsdaten inklusive Zufallszustand gehen nicht an den Lerner.
   Ein lokaler Neulauf startet frisch, nicht automatisch mit dem letzten Archiv.
4. `genesis/recall_report.py` und die gleichnamige HTML-Vorlage erstellen die Ansicht.
   Die Testwerte ändern kein Gewicht. Die gepaarten Rohdaten stehen in `zweige.json`,
   die Zusammenfassung in `ergebnis.json`. Die Zeitpunkte beziehen sich auf den
   dritten Abschnitt. Ein leerer Abrufzeitpunkt bedeutet keinen Abruf in diesem
   Abschnitt. Der Status im zweiten Lernstand trennt frühe und fehlende Abrufe.
5. Die Fachlogik von 0.9 wurde nicht verändert. Alle 32 Ausgangsverläufe der
   Variante ohne Archiv stimmen an beiden Abschnittsenden mit den tatsächlichen
   Messdaten aus 0.9 überein. Das Archiv ist eine programmierte Momentaufnahme,
   kein neuronales Langzeitgedächtnis. Eine fehlende passende Handlung ist kein
   Beweis, dass aus den beiden aktiven Werten gar keine alte Information auslesbar ist.

### Ergebnis des vorher festgelegten G11-Versuchs

Kosten pro Begegnung in den ersten 100 Begegnungen, über 32 Starts, einschließlich
Erkundung. Niedriger ist besser. Die Handlung kostet 1, ein Test 0,30. Ein guter
Test spart die Handlung ein. Die Farben werden pro Tür neu gezogen.

| Verfahren | Alte Regel A kehrt zurück | Regel B bleibt | Beide oft offen |
|---|---:|---:|---:|
| Weiterlernen wie 0.9 | 0,964 | 0,781 | 0,693 |
| Alte Kopie beim Signal | 0,884 | 0,790 | 0,672 |
| Beide Werte beim Signal auf null | 0,916 | 0,783 | 0,685 |
| Werte beim Signal vertauschen | 0,894 | 0,785 | 0,672 |
| Neustart exakt bei 1.200 | 0,838 | 0,834 | 0,660 |

Die Kopie hätte direkt bei Rückkehr in 32 von 32 Fällen die günstige Entscheidung
für beide Farben geliefert. Die aktuellen Werte ohne Archiv in 0 von 32. Das ist
die **getrennte Prüfung der Kopie**, nicht die reale spontane Entscheidung.
In der Rückkehrwelt waren die mittleren Kosten mit Archiv um 8,3 % niedriger
als beim bloßen Weiterlernen (24 günstiger, 8 gleich, 0 teurer), auch niedriger
als bei einem Reset am identischen Signal (20 günstiger, 12 gleich, 0 teurer).
Die Differenz zur Vertauschung ist klein (8 günstiger, 22 gleich, 2 teurer).
Der vorgegebene Neustart zum exakten Zeitpunkt war sogar noch günstiger – er
weiß allerdings, wann er starten muss. Die Kosten der Speicherung selbst sind
nicht im Preis enthalten. Keine statistische Absicherung außerhalb dieser Stichprobe.

**Kritischer Befund:** 23 von 32 Abrufen passierten bereits in Welt B. Genesis
verspielte die einmalige Gelegenheit. Die übrigen neun riefen die Kopie erst bei
Rückkehr ab. In der unveränderten Kontrollwelt taten das acht dieser neun bis zum
Ende der 600 Begegnungen ebenfalls, obwohl dort kein Wechsel stattfand.
Das ist kein zuverlässiges Wiedererkennen. Nach 600 Schritten empfahlen bei
der Rückkehr auch die Varianten ohne Archiv in allen Läufen die richtigen
Aktionen für beide Farben. Der gemessene Vorteil betrifft vor allem die Umstellung.

### Ausführen und prüfen

In PowerShell im entpackten Ordner `Genesis`, idealerweise mit Python 3.13.1
wie in der Messung. Keine externen Pakete. `Start-Genesis-Gedaechtnis.cmd`
startet den neuen Mehrkernversuch. Die bisherigen Starter bleiben erhalten.

```powershell
python -m genesis.recall_study --workers auto
$lauf = Get-ChildItem -Directory runs/g11-rueckkehr-* | Sort-Object LastWriteTime -Descending | Select-Object -First 1
python -m genesis.recall_study --workers 1 --verify $lauf.FullName
python -m genesis.recall_study --workers 4 --verify $lauf.FullName --report Meine-Rueckkehr.html
python -m unittest discover -s tests -q
```

Der Hauptprozess schreibt ausschließlich in neue Laufverzeichnisse. Eine vorhandene
HTML-Datei wird nicht überschrieben. `--verify` wiederholt alle Episoden und vergleicht
die gespeicherten Fachwerte. Die Metadaten über Rechenzeit und Prozesse sind vom
Vergleich ausgenommen. Es gibt drei aufeinanderfolgende Prozesspools, deren
Prozesszahlen man nicht addieren darf. Standard: bis zu acht Prozesse. Ein
einziges Leben bleibt sequentiell, jeder Zweig arbeitet mit einer eigenen Kopie.

Versuchsplan: `VERSUCH-G11.md`, lokal vor der ersten Messung festgelegt. Bei der
Integration wurde die Reihenfolge der Argumente an die alte Türfunktion angepasst;
der erste Anlauf hatte vor der Messung abgebrochen. Später wurden die Darstellung
der Prozesszahl und der JSON-Vergleich (Tupel werden Listen) berichtigt. Alle
erfolgreichen parallel berechneten Messungen liefern identische Dateien für die beiden
Lernstände, die Einzelversuche und die Auswertung. Der ZIP liegt ein vollständiger Lauf
bei. Die alte Codeversion und Datensätze bleiben als früheres Paket erhalten.

### Versionsziel

0.9.0 → **0.10.0**: Die mittlere Zahl wird als ganze Zahl gezählt, nicht als
Nachkommastelle. 1.0 reservieren wir als Vorschlag für eine stabile, dokumentierte
Lernschnittstelle: dasselbe System kann nach einem Neustart weiterlernen,
mehrere Regeln ohne einprogrammierten Wechselzeitpunkt wiederverwenden und
besteht Vergleiche gegen einfachere Strategien auf neuen Umwelten. Selbst dann
wäre die Versionsnummer kein Test auf Bewusstsein.

---

# Genesis 0.9 · Mehrere Prozessoren, getrennte Erfahrungen

**Unter Windows:** ZIP vollständig entpacken, `Genesis-Mehrkern.html` zum Verstehen
öffnen. `Start-Genesis-Mehrkern.cmd` führt G9/G9b und dann G10 lokal neu aus. Das
Fenster zeigt den Fortschritt und die neuen Messordner. Die Ergebnisse der
älteren Versionen bleiben stehen. Keine Installation für die HTML-Seite.
Für den vorbereiteten G9-Vergleich dieselbe Python-Version wie im G8-Messplan
benutzen (hier 3.13.1). Für G10 allein reicht Python 3.10+ ohne Zusatzpakete.

## Was bedeutet „parallel“ hier?

Ein Arbeiter ist ein eigener Python-Prozess, kein fest zugeteilter physischer Kern.
Windows plant die Prozesse ein. G9 verteilt Vorgeschichten von Türen in Blöcken,
G10 vollständige Lernläufe auf die Arbeiter. Der Hauptprozess fügt alles in
fester Eingabereihenfolge zusammen und schreibt die Dateien. Nie zwei Schreiber
auf dieselben Gewichte. Ein einzelnes Leben nutzt weiterhin seine Erfahrungen
nacheinander. G9 und G10 sind zwei Experimente; sie werden nicht zu einer Person
oder einem einzigen trainierten Netz zusammengerechnet.

PowerShell im Ordner Genesis:

```powershell
# Automatik auf dem getesteten Rechner: bis zu 8 Rechenprozesse.
python -m genesis.goal_lab compare --workers auto
# Manuell z.B. 4 oder 8, sofern verfügbar. 1 = ohne Prozesspool.
$ref = Get-ChildItem -Directory runs/g9-ziel-* | Select-Object -First 1
python -m genesis.goal_lab compare --workers 4 --reference $ref.FullName
# Nur neues Lernen, ohne die lange Wiederholung:
python -m genesis.question_study --workers auto
$lauf = Get-ChildItem -Directory runs/g10-fragen-* | Sort-Object LastWriteTime -Descending | Select-Object -First 1
python -m genesis.question_study --verify $lauf.FullName --workers 1
python -m unittest discover -s tests -q
```

`auto` = verfügbare logische Prozessoren minus eins, mindestens 1, höchstens 8.
Manuell 1 bis min(16, verfügbare Prozessoren). Ein kurzes Experiment kann weniger
Arbeiter beschäftigen als vorgesehen. Der Pool arbeitet lokal per Windows-Startart
spawn. Module über `python -m` starten, nicht als Code über die Standardeingabe.
Eigene Aufrufe in Skripten unter `if __name__=="__main__":` stellen.
Bei abweichender Python-Version bricht der alte G8-Quellencheck bewusst ab;
das separate G10 braucht keine früheren Messungen. Ein unterbrochener Lauf ist
ohne vollständige Auswertung nicht verwertbar. Die Automatik reserviert keine
CPU-Kerne exklusiv. Der Einzelbetrieb „Dauer“ und die älteren neuronalen Studien
behalten ihre bisherigen Einstellungen. Kein Hintergrunddienst, keine Cloud.

## G9 · Gleiche Arbeit, andere Verteilung

60.136 Aufgaben je Lauf. Vorwärts und rückwärts je einmal 1, 4, 8, 12, 16 Prozesse.
Gemessen wird der ganze Vergleich ab Vorbereitung der Daten bis zum Schreiben
beider Auswertungen, inkl. Prozessstart, ohne Python-Start und externen Abgleich.
Die fünf fachlichen Dateien stimmen in allen zehn Messläufen byteweise mit 0.8
überein. Laufzeitprotokoll separat, damit es den Vergleich nicht verfälscht.

| Prozesse | Sekunden, Mittel zweier Läufe | Faktor ggü. 1 |
|---:|---:|---:|
| 1 | 15,34 | 1,00 |
| 4 | 5,86 | 2,62 |
| 8 | 4,40 | 3,49 |
| 12 | 4,13 | 3,72 |
| 16 | 4,01 | 3,83 |

Die Messung ist lokal und explorativ. Zwei Messungen je Einstellung sind keine
stabile Rangfolge für jeden PC. Die 32 kurzen G10-Leben sind kein geeigneter
Geschwindigkeitstest. Mehr Prozesse können dort sogar länger brauchen.

## G10 · Das erste Mal selbst lernen, ob sich ein Test lohnt

Eine sichere Öffnung ist einen Schaltvorgang entfernt. Umlegen kostet 1.
Prüfen kostet 0,30. Ist die Tür schon offen, spart die Prüfung einen Schritt
und bringt netto +0,70. Ist sie zu, kostet die Prüfung 0,30 zusätzlich.
Nur wenn Genesis wirklich fragt, gibt es Feedback zum Nutzen der Frage.

Lies `genesis/question_learning.py` zuerst bei `Learner`, dann bei `act`.
Die zwei Werte für Blau und Orange starten bei null. Nach einem Test:

    neuer Wert = alter Wert + 0,05 × (beobachteter Nutzen − alter Wert)

Beispiel: Beim ersten erfolgreichen Test wird aus 0 der Wert 0,035. Bei
positivem Wert fragt Genesis. Sonst legt es direkt um. In 10 % der Trainingsfälle
erzwingen wir einen Test, damit falsche Erwartungen korrigierbar bleiben.
Die beiden trainierbaren Zahlen sind eine sehr kleine lineare Wertfunktion,
kein neu trainiertes tiefes Netz. Rückmeldung, Farbeingabe, Lernrate und mögliche
Aktionen haben wir festgelegt. Die Bedeutung der Farben lernt der Agent.

Nach 600 Begegnungen vertauscht die Simulation die Bedeutung der Farben. Es gibt
keinen Hinweis an den Lerner. Vor dem Wechsel sind in 31 von 32 Läufen die
Entscheidungen für beide Farben vorteilhaft, direkt nachher in keinem. Nach 100
weiteren Erfahrungen erst in 17, nach 600 weiteren in 32 von 32. Die Kosten
im Test steigen von 0,783 auf 1,057 und fallen auf 0,781. Immer fragen: 0,844,
nie fragen: 1. Mit nur einem gemeinsamen Wert ohne Farbunterscheidung am Ende
0,878. Der Lerner passt sich an, behält die frühere Zuordnung aber nicht separat.
Wenn sie zurückkommt, müsste er möglicherweise erneut umlernen.

32 getrennte Zufallsfolgen, 474 Trainingsregeln, 158 getrennte Prüfregeln aus
demselben vorgegebenen Modell. Im Test sind die Gewichte eingefroren; die
Zahlen beziehen sich auf Entscheidungen ohne Erkundung. Die Vergleichsgruppe
sieht dieselben Episoden, kann aber die Farbe nicht verwenden. Die Kosten
im Training inklusive Erkundung stehen gesondert im Ergebnis. Keine
Verallgemeinerung auf unbekannte Umweltklassen oder Bewusstsein.

Messplan: `VERSUCH-G10.md`. Gespeicherte Werte in
`runs/g10-fragen-*/gewichte.json`, Auswertung in `ergebnis.json`, Auslastung
in `prozesse.json`. Nur Zahlenspeicher, keine Ausführung von Modellcode.
Die erfassten Gewichte dienen dem Wiederabspielen und Prüfen; ein neuer
Studienlauf startet wieder bei null. Die HTML-Datei zeigt diesen festen Lauf,
keinen Live-Monitor. G9-Prozesspool: `genesis/cpu_pool.py` und
`genesis/goal_parallel.py`. Tests: `tests/test_multicore.py`.

---

# Genesis 0.8 · Wann weiß ich genug?

**Öffne `Genesis-Zielwahl.html` lokal im Browser.** Keine Installation, kein Internet.
Starte mit „Einfach öffnen“, dann wähle „So wenig wie möglich umlegen“.
Die Schalter sind am Anfang aus. Genesis kennt eine hilfreiche Erfahrung: nur A an
öffnet. Das bedeutet noch nicht, dass A notwendig ist. Mit einer Testfrage
„Öffnet die Tür, wenn beide aus sind?“ unterscheidet es zwei Möglichkeiten:

- Ja → sofort durchgehen. Kein Schalter muss umgelegt werden.
- Nein → A einschalten. Ein Schalter genügt und weniger geht nicht.

In beiden Fällen sind noch vier Türregeln möglich. Welche davon stimmt, ändert
den Plan nicht. Das ist der Unterschied zwischen einer **offenen Wissensfrage**
und einer **offenen Entscheidung**. Wechsle zur zweiten Tür, um die jeweils
andere Antwort mit exakt demselben Vorwissen zu sehen.

## Wo im Code passiert das?

1. `genesis/goal_core.py`: Lies zuerst `Planner.decide`, dann `shared`.
   Die nächste Frage wird bestimmt, bevor die Tür antwortet. Vereinfacht:
   Für jede noch mögliche Regel gibt es eine Menge guter Zielstellungen. Ist
   die Schnittmenge nicht leer, können wir handeln. Für „einfach öffnen“ sind
   alle öffnenden Stellungen gut, für „so wenig wie möglich umlegen“ nur die
   jeweils nächstgelegenen. Bei Gleichständen bleiben alle erhalten.
2. `genesis/goal_followup.py`: `TaskPlanner` bevorzugt beim kürzesten Weg
   einen Test, der für **jede** mögliche Antwort die Entscheidung klärt.
   Gibt es keinen solchen Test, teilt es die Regeln möglichst gleichmäßig.
   Das ist eine Heuristik und keine Optimierung der ganzen Fragenfolge.
3. `genesis/goal_study.py`: Die Welt liefert nur die angefragten Antworten.
   Erst die Auswertung vergleicht den Plan mit der verborgenen Wahrheit.
4. `genesis/goal_lab.py`: Du kannst die Tür im Terminal selbst spielen. HTML
   spielt vorberechnete Schritte ab. Der Planer läuft unabhängig davon in Python.

## Ergebnis G9 und explorativer Nachtest G9b

Gleiche Daten pro Vergleich: nur ungelöste Fälle nach zwei Gegenproben in G8,
ohne Widerlegung der Erstregel. Mit zwei Schaltern blieb kein passender Fall;
die beiden kleinen Türen oben sind Lehrbeispiele. Mit drei Schaltern gab es
1.464 Aufgaben. Bei vier Schaltern ergeben 3.667 Verläufe × 16 Startstellungen
58.672 Aufgaben, keine unabhängigen Versuche. Bereits beobachtete Öffnungen
erklären, warum der Planer für bloßes Durchkommen nie zusätzlich fragen muss.

| Ziel bei vier Schaltern | Weitere Fragen im Mittel | Schalter im Mittel |
|---|---:|---:|
| Einfach öffnen, nur gesicherte Stellungen | 0,00 | 1,35 |
| Kürzester Weg, allgemeine Fragen (G9) | 2,02 | 0,96 |
| Kürzester Weg, gezielte Fragen (G9b) | 1,42 | 0,96 |
| Ganze Regel bestimmen, dann kürzester Weg | 4,42 | 0,96 |

In 23.542 Aufgaben war schon ein kürzester Weg klar, in 15.758 reichte
G9b eine Frage, in 19.372 brauchte es mehrere. Bei 50.030 Aufgaben blieben
nach der Planung mehrere Türregeln möglich. In der Kontrollvariante, die
einfach die vorläufige Regel für wahr hielt, scheiterten 1.294 Öffnungen.
Der gezielte Nachtest kam erst nach Sichtung der Daten zustande. Er spart
hier 34.962 Prüfungen, ist aber keine unabhängige Bestätigung.
Protokolle: `VERSUCH-G9.md`, `VERSUCH-G9b.md` und `runs/g9-ziel-*/`.

**Kosten:** Ein Test in der Simulation lässt die echten Schalter unverändert.
Zählt ein Test so viel wie ein Schaltvorgang, kostet der gezielt ermittelte
kürzeste Schaltweg im Mittel 2,38 statt 1,35 Schritte beim sicheren Öffnen.
Die Ziele sind vorgegeben, die Fragen nicht. Es wird keine eigene Motivation
gelernt. Garantie nur für deterministische Türen der festgelegten Regelklasse
bei korrekter Auskunft. Kein neues neuronales Training. Die gespeicherte
Lichtwelt und die früheren Ergebnisse sind nicht verändert.

## Ausprobieren und nachprüfen

PowerShell im entpackten Ordner `Genesis`, Python 3.11 oder neuer. Keine
zusätzlichen Pakete für G9 nötig. Stellung von links nach rechts A, B, C, D;
1 an, 0 aus. Bei den Antworten bedeutet 1 offen und 0 zu.

```powershell
python -m genesis.goal_lab play --goal pass
python -m genesis.goal_lab play --goal short
python -m genesis.goal_lab play --goal explain
python -m genesis.goal_lab play --goal short --start 0000 --known "0011:1;1011:0;0010:0;0001:1;0101:0;1100:0;0111:0"
python -m unittest discover -s tests -q
$lauf = Get-ChildItem -Directory runs/g9-ziel-* | Select-Object -First 1
python -m genesis.goal_lab verify $lauf.FullName
python -m genesis.goal_lab report $lauf.FullName --out Mein-Labor.html
python -m genesis.goal_lab compare
```

`verify` spielt die Messungen nach, `report` erstellt eine neue Seite,
`compare` legt eine neue Messreihe neben der bestehenden im Ordner runs an.
Das interaktive Terminal fragt nur neue Stellungen ab; q beendet den Versuch.
Im Vier-Schalter-Beispiel „0“ auf die erste Frage antworten. Die Reihenfolge
bei Gleichstand im Terminal kann vom Messlauf mit festem Zufallsstart abweichen.

---

# Genesis 0.7 · Was würde meine Erklärung widerlegen?

**Start ohne Installation:** Öffne `Genesis-Gegenprobe.html` lokal im Browser.
Die Seite braucht JavaScript, aber keine Internetverbindung. Tippe erst selbst:
Sollte die Tür mit A aus und B an aufgehen? Drücke dann **Vorhersage prüfen**.
Vergleiche Tür 1 mit Tür 2. Die alten drei Antworten sind identisch; erst
die selbst ausgewählte Frage trennt die Regeln. Das Labor ist ein Abspieler
echter Python-Protokolle; es aktualisiert keine gespeicherten Gewichte.

**Einen neuen Versuch rechnen:** Das ZIP in einen eigenen Ordner entpacken.
Mit Python 3.10+ (hier 3.13.1), nur Standardbibliothek, im Ordner Genesis:

```powershell
python -m genesis.probe_lab learn --switches 4 --table 70 --seed 4080980
python -m genesis.probe_lab learn --switches 3 --seed 27
```

Der erste Befehl erzeugt den in der Oberfläche ausgesuchten Korrekturfall,
der zweite eine lokale neue Tür. Die optionale Nummer kodiert, wann die Tür
sich öffnet: Sortiere die Schalterstellungen von 0000 bis 1111. Dem ersten
Eintrag gehört das niederwertigste Bit. Die Simulation nutzt diese Nummer, der
Lerner bekommt nur die Antworten. Die Alternative ohne --table wählt eine
darstellbare Tür per Startwert. Nach spätestens 2 hoch n Fragen endet der Lauf.
Die bisherige G7-Sitzung und das Lichtpunktnetz werden nicht benutzt, trainiert
oder überschrieben. Das ist ein begrenzter Versuch, kein Dienst mit Internetzugang.

## Die neue Fähigkeit in vier Schritten

1. **Vermutung:** Bei zwei Schaltern sind 00 (zu), 10 (offen) und 11 (zu) bekannt.
   Das alte Verfahren hält nur noch „A an und B aus“ für möglich.
2. **Gegenprobe:** Eine weitere Möglichkeit ist „A an und B aus ODER A aus und B an“.
   Die Erklärungen widersprechen sich bei 01. Genesis gibt seine Vorhersage vor
   der Beobachtung ab. Weil nur noch diese Frage übrig ist, ist in diesem Beispiel
   keine kluge Auswahl unter mehreren Fragen nötig.
3. **Modellwechsel:** Erst wenn die Vorhersage scheitert, werden zwei alternative
   Öffnungswege zur Lösung zugelassen. Alle Beobachtungen bleiben erhalten.
   Die Fähigkeit zu diesem ODER haben wir vorgegeben. Genesis legt selbst fest,
   welche konkreten Bedingungen zu den Ergebnissen passen, nicht die Regelsprache.
4. **Korrektur:** Gibt es weiter mehrere Möglichkeiten, wählt Genesis erneut eine
   Frage, welche die Kandidaten möglichst gleichmäßig aufteilt. Ein Stern bedeutet
   „egal“. Beispiel mit vier Schaltern: Statt nur 0001 gilt nach einer gescheiterten
   Kontrolle und einer weiteren Frage 0001 ODER 0*10. Der zweite Weg lässt B frei.

Lies zum Einstieg in `genesis/rule_probe.py` zuerst `Investigator.ask`
(Frage ohne die Antwort), dann `see` (Erfahrung und Widerspruch), danach
`status` (vorläufig, Suche, eindeutig im Modell oder Konflikt).
`genesis/probe_study.py` trennt das Fragen vom nachträglichen Volltest.
`genesis/probe_lab.py` und `probe_lab.html` erstellen den Offline-Bericht.
Der Versuch benutzt symbolische Regeln, kein neuronales Training. Die größere
Klasse wird schon zur Auswahl guter Gegenproben mitgeführt, nicht erst nach
einem Fehler erfunden. Ohne eine Idee, womit die eigene Regel konkurriert,
hätte der Lerner in diesem Modell keinen Grund für genau diese Gegenprobe.

## Was haben wir gemessen?

Alle darstellbaren Türfunktionen bei zwei, drei und vier Schaltern; je vier
Prioritätenlisten für die Reihenfolge. Die drei Strategien erhalten für jeden
Vergleich dieselben Ausgangsdaten. Zufall bedeutet: erste informative Stellung
in der vorher zufällig gemischten Reihenfolge. Gezielt bedeutet: diejenige, bei
der die meisten verbleibenden Türfunktionen dem aktuellen Tipp widersprechen.
Bei Gleichstand entscheidet dieselbe Reihenfolge. Das ist keine Garantie für den
besten Test. Keine Strategie kennt die Antworten der ungetesteten Stellungen.

| Schalter | Zuerst falsche Regeln | Zufall erkannt | Gezielt erkannt | Gezielt übersehen |
|---:|---:|---:|---:|---:|
| 2 | 24 | 24 | 24 | 0 |
| 3 | 520 | 387 | 405 | 115 |
| 4 | 7.216 | 2.843 | 3.862 | 3.354 |

Vergleiche betreffen bei vier Schaltern 1.885 Türfunktionen × vier Reihenfolgen,
also 7.540 gepaarte Fälle. In 324 davon war die erste Regel richtig; die
stehen nicht im Nenner der Trefferquoten oben. Bei 1.820 falschen Erstregeln
half nur gezieltes Prüfen, bei 801 nur der Zufallsvergleich. Reparaturen dürfen
nach einem erkannten Fehler weitere Fragen stellen. Einschließlich Erstlernen,
Kontrolle und Korrektur: bei diesen anfangs falschen Fällen durchschnittlich
9,66 Fragen mit gezielter Prüfung gegenüber 9,14 mit Zufall. Mehr Reparaturen
bedeuten hier auch mehr Gesamtarbeit. Bei einer korrekten Erstregel kostete die
gezielte Kontrolle im Schnitt 1,97 Fragen. Die Häufigkeit falscher Erstregeln
in dieser Weltmischung ist künstlich; die Werte sind keine allgemeinen
Fehlerwahrscheinlichkeiten.

**Grenze:** Nach zwei ergebnislosen Kontrollen dürfen Alternativen übrig sein.
Diese Antwort ist nur vorläufig. Stimmen die Daten mit keiner Erklärung überein,
wird ein Widerspruch gemeldet. Im separaten Dreischalter-Grenzfall wird bewusst
jede Stellung geprüft. Der Lerner entdeckt dort keine neue Sprache. Auch eine
Bestätigung ist nur unter der Annahme verlässlich, dass die Tür deterministisch
ist und zur erlaubten Klasse gehört.

## G8 prüfen oder reproduzieren

```powershell
python -m unittest discover -s tests -q
$folder = (Get-Item runs/g8-probe-*).FullName
python -m genesis.probe_lab verify $folder
python -m genesis.probe_lab report $folder --out Gegenprobe-neu.html
python -m genesis.probe_lab compare --root wiederholung
```

Im Paket liegt ein G8-Lauf. Bei mehreren Ordnern einen explizit wählen.
Verwende für die vollständige Reproduktion die im Messplan eingetragene
Python-Version und die mitgelieferten Dateien unverändert. `VERSUCH-G8.md`
enthält den lokalen Plan. Im G8-Ordner: `plan.json` mit Parametern und
Quellprüfsummen, `messungen.csv` mit 24.684 Strategie-Verläufen, `befund.json`
mit abgeleiteten Messwerten und Kontrollfällen. Tabellen als Text importieren,
damit Nullen links erhalten bleiben. Beim ersten Durchlauf fiel im Prüfprogramm
eine unterschiedliche Darstellung von Listen und Tupeln auf. Nach Vereinheitlichung
der Darstellung in den Beispielprotokollen waren die Messdateien und Befunde
bytegleich. Ausgeliefert ist ausschließlich der geprüfte Lauf.

---

# Genesis 0.6 · Welche Frage lohnt sich?

**Öffne zuerst `Genesis-Schalterlabor.html` lokal im Browser.** Das Einführungsbeispiel
beginnt mit zwei Beobachtungen. A aus, B aus: zu. A an, B aus: offen.
Ist A wirklich alles, was zählt? Du kannst beide Schalter ändern und die Tür prüfen.
„Genesis wählt“ stellt nur die Schalter ein. „Tür prüfen“ liefert erst die Beobachtung.
Die Schalter im Browser sind simuliert. Kein Netz, kein Benutzerkonto, kein Server.

- **Tür testen:** Selbst probieren, mögliche Erklärungen vergleichen und einen
  Plan vom Ziel aus Schritt für Schritt ausführen. „Andere Tür testen“ und die
  letzte ungetestete Stellung zeigen die Grenzen einer zunächst eindeutigen Regel.
- **Vergessen:** Ein konkreter, absichtlich ausgewählter Reparaturfall mit vier
  Schaltern. Der Mittelwert über alle Fälle steht unter „Ergebnisse“.
- **Fragen wählen:** Durch den tatsächlichen Python-Lauf mit drei Türen blättern.
  Das ist eine Aufzeichnung, nicht der gespeicherte persönliche Lauf.
- **Ergebnisse:** Die Grundgesamtheit und die Kosten bei 2, 4 und 6 Schaltern.
  Es geht um die Anzahl der Fragen, nicht um Prozentwerte beim Lichtpunkt.

Das Labor ist eigenständig. Der Python-Lerner hat alle 81 möglichen
Beobachtungsprotokolle der zwei Schalter für die Seite ausgewertet. Das sind
vier mögliche Stellungen mit je drei Protokollwerten: nicht ausprobiert,
zu oder offen. Die Schaltflächen wählen daraus den passenden Verlauf. Das
HTML überschreibt keine Lernstände. Es ist kein Hintergrundtraining.

## Genesis selbst weiterforschen lassen

Im entpackten Ordner unter Windows mit **Start-Genesis-Fragen.cmd**. Jeder
Start gibt bis zu fünf weitere Versuche frei und öffnet anschließend den
persönlichen Stand. Das erfordert Python 3.10+ (hier 3.13.1), sonst nichts.
Die Befehle funktionieren auch ohne virtuelle Umgebung. Falls vorhanden,
verwendet das Startskript .venv. Auf macOS/Linux ggf. python3 nutzen.

```powershell
python -m genesis doors --seed 20261229 --steps 5
```

Derselbe Befehl setzt denselben Stand fort, ein anderer Startwert erzeugt
einen eigenen Lauf. Zum Testen ohne Berührung des bestehenden Laufs:
`python -m genesis doors --root eigene-versuche --seed 42 --steps 3`.
Die eigene Kopie beginnt beim ersten Start bei null. Die Regeln hängen vom
Startwert ab. Höchstens 64 lokale Prüffragen pro Start, keine Endlosschleife.
Drei Türen mit zusammen höchstens 4+16+64 verschiedenen Einstellungen sind
vorgegeben. Wenn keine Frage mehr zwischen Regeln unterscheidet, hält der
Versuch an. Kein Internetzugriff, kein Systemzugriff durch die simulierte
Figur. Das Python-Programm schreibt nur wie beschrieben im Ergebnisordner.
Es führt keine fremden Inhalte aus und ändert keinen eigenen Quellcode.

Im Ordner `runs/fragen-20261229/` enthält `stand.json` die Beobachtungen und die
aktuellen Schlussfolgerungen. Beim nächsten Start prüft und rekonstruiert
Genesis aus dem Protokoll die möglichen Regeln. Das ist externes, persistentes
Gedächtnis. Die Prüfsumme entdeckt versehentliche Änderungen, ist aber keine
Authentifizierung. `labor.html` ist dein aktuelles Protokoll, nicht die
interaktive Vergleichsseite. Nach dem Speichern ggf. im Browser neu laden.
Ein abgebrochener Aufruf kann die neuen Versuche seit dem letzten Start verlieren.

## Den Lerner verstehen

1. **Was ist das Gedächtnis?** Lies in `genesis/rule_core.py` zuerst
   `Learner.see`. Eine 1 bedeutet „muss an“, eine 0 „muss aus“ und ein
   Stern „egal“. Für die Tür A an, B aus ist die knappe Regel `10`.
   Die längere Regel `10**` sagt zusätzlich, dass C und D egal sind.
   Es gibt eine Menge noch möglicher Erklärungen. Jedem Kandidaten entspricht
   ein Bit im Integer `possible`. Ein Beispiel schließt genau die Kandidaten aus,
   deren Vorhersage falsch war. Ein leeres Ergebnis ist ein Widerspruch.
2. **Welche Frage?** `Learner.question` zählt Ja- und Nein-Stimmen.
   `Learner.choose` bevorzugt die Frage, die auch im ungünstigeren Fall die
   meisten Regeln ausschließt. Nach zwei Beobachtungen streiten sich `1*` und
   `10` nur bei `11`. Eine Prüfung von `01` würde zwischen ihnen nichts
   entscheiden: beide erwarten „zu“. Diese Vorhersage zu kontrollieren, kann
   trotzdem eine falsche Modellannahme aufdecken.
3. **Welches Thema?** `genesis/rule_explorer.py` wählt pro Tür die beste Frage.
   Weil unterschiedlich viele Regeln möglich sind, vergleicht es die kleinere
   der beiden Gruppen geteilt durch deren Gesamtheit. Bei Gleichstand zuerst
   weniger bisher untersuchte Tür, dann Reihenfolge der Räume. Dieses Ziel
   ist programmiert. Es sagt nichts über Gefühle oder subjektives Interesse aus.
4. **Wie plane ich?** In `plan` wird für jede erforderliche Stellung geprüft,
   ob sie schon stimmt. Start `01`, Ziel `10`: A an, dann B aus. Kein
   Schalter wird zweimal umgelegt. Weil die Schalter unabhängig sind, ist
   der Weg minimal. Wir geben die Planungsmethode vor, nicht die Zielregel.
5. **Wie erkenne ich Wissenslücken?** In `genesis/rule_tasks.py` prüfen wir,
   ob zugesagte Öffnungen wirklich gelingen. Nach dem ersten Gegenbeispiel
   lässt der Lerner weitere notwendige Bedingungen zu. Die erhaltenen
   Bedingungen darf er als richtig behandeln. Ein Eingriff löscht genau eine
   Bedingung, nicht eine unbekannte Anzahl beliebiger falscher Regeln.
6. **Was passiert, wenn die ganze Theorie falsch ist?** Die zweite Tür
   reagiert auf genau einen eingeschalteten Schalter. In unserer Sprache
   ist das nicht ausdrückbar. Ein einziger Kandidat heißt nur „unter meinen
   Annahmen eindeutig“. Die freiwillige Kontrollfrage im Browser bzw. der
   vorgegebene vierte Test in G7c kann diese Erklärung widerlegen. Das normale
   Auswahlverfahren stoppt schon bei einer Regel und sucht kein Gegenbeispiel
   außerhalb seiner Sprache. Noch kein eigenständiges Erfinden neuer Begriffe.

## Ergebnisse und Grenzen

G7 ist ein eigenständiges **symbolisches** Modul. Die Gewichte des bisherigen
Lichtpunktnetzes aus 0.5 wurden nicht angeschlossen. Die möglichen Bedingungen
und ihre UND-Verknüpfung sind vorgegeben, die unbekannte Kombination wird gelernt.
Die Zahl der Kandidaten wächst hier exponentiell mit der Zahl der Schalter:
3 hoch n. Bei sechs Schaltern sind es 729 Kandidaten und 64 Belegungen.
Das ist die Größe der Regelsuche, nicht das Wachstum einer Netzschicht.
Wir begrenzen den Versuch ausdrücklich auf kleine Aufgaben. Ein möglicher
Folgetest wäre, ein kleines Netz Vorschläge priorisieren zu lassen und sie
gegen denselben Prüfer zu testen – ohne die Wirkung vorwegzunehmen.

Bei sechs Schaltern: 729 Regeln × vier Reihenfolgen, jeweils exakt dieselbe
Tür und Reihenfolge für alle drei Strategien. Je kleiner die Zahl, desto
weniger Abfragen. Durchschnittliche Versuche bis zur eindeutigen Regel:

|Schalter|Zufällig ohne Wiederholung|Nur Fragen mit Uneinigkeit|Möglichst gleichmäßig trennen|
|---:|---:|---:|---:|
|2|3,44|3,28|3,25|
|4|11,25|8,22|7,56|
|6|37,79|20,76|16,82|

Bei sechs Schaltern: gezielte Wahl gegen nur strittige Fragen in 1.897 Paaren
schneller, 179 gleich und 840 langsamer. Bei genau einer notwendigen Bedingung
brauchte sie sogar im Mittel 7,33 statt 6 Fragen. Gesamtergebnis und
Teilgruppen beziehen sich nur auf diese Aufgabenmischung. Wir messen keine
Rechenzeitvorteile. Alle Prüfungen nach dem Lernen sind im vorgegebenen
Hypothesenraum und laufen ohne weitere Korrektur. Ein perfekter Abschlusstest
ist in dieser Modellklasse erwartbar und kein Beweis für allgemeines Verstehen.

Für das Vergessen entfallen die vier Läufe der immer offenen Tür. 2.912
gezielte Eingriffe bei sechs Schaltern. Die Fehlersuche beginnt von außen:
Wir starten eine Kontrolle von Stellungen, die das beschädigte Modell für offen
hält. Nach der ersten gescheiterten Öffnung werden zwei Reparaturen verglichen.
Beide bekommen dieselben neuen Kontrollen inklusive Gegenbeispiel. Mit den
übrigen korrekten Bedingungen: 4,33 Prüfungen inkl. Fehlersuche; ohne altes
Regelwissen: 13,70. Der Zeitpunkt der Löschung wird gesteuert, nicht vom
System selbst entdeckt. Die alte Regel ist für den Lerner nicht verfügbar.
Vgl. `VERSUCH-G7.md` (lokaler Plan) und die Rohdaten.

## Reproduktion

```powershell
python -m unittest discover -s tests -q
$g7 = (Get-Item runs/g7-regeln-*).FullName
python -m genesis.rule_lab verify $g7
python -m genesis.rule_lab report $g7 --out Regellabor-neu.html
python -m genesis.rule_lab compare --root wiederholung
```

Im Paket liegt genau ein G7-Messordner. Bei mehreren den beabsichtigten Ordner
explizit angeben. `verify` berechnet alle Messzeilen von Grund auf neu.
`report` erzeugt eine Datei unter einem neuen Namen. `compare` legt bei jeder
Ausführung einen eigenen Ordner an. Für reproduzierbare Zufallsfolgen dieselbe
Python-Version und die mitgelieferten Quelldateien unverändert verwenden.
`lernen.csv`: Welt, Reihenfolge der Tests, Verbrauch und Kontrollmessungen.
`reparatur.csv`: Löschungen, gemeinsame Kontrollversuche und beide Folgestrecken.
`design.json` und `ergebnisse.json`: Prüfsummen, Parameter und Zusammenfassung.
Rohdaten können die Schalterfolgen zeigen: 0 und 1 sind Zeichen, keine
Dezimalzahlen. Führende Nullen beim Import als Text erhalten.

Die folgenden Abschnitte betreffen frühere Versuche und ihre eigenen Startdateien.

---

# Genesis 0.5 · Wo wird das Licht im nächsten Bild sein?

## In einer Minute ausprobieren

1. **Nur anschauen:** `Genesis-Welt.html` lokal im Browser öffnen (alternativ
   `Start-Genesis-Welt.cmd`). Lass die Welt blau und die Kamera auf **Halt**.
   Wechsle zwischen „Nur neue Beispiele“ und „Mit Wiederholung“. Wo landet
   der Ring? Klicke **Vorhersage prüfen**. Du vergleichst verschiedene gelernte
   Gewichte bei denselben Eingaben. Im Browser wird nichts trainiert oder gespeichert.
2. **Lernen:** Unter Windows das Projekt vollständig entpacken. Starte
   `Start-Genesis-Weiterlernen.cmd`: Das eigene Netz läuft **600 weitere**
   Schritte und öffnet sein eigenes Labor. Beim ersten Mal: 4.800 → 5.400.
   Das Vergleichslabor oben bleibt absichtlich unverändert.
3. **Dauerbetrieb nur bei Bedarf:** `Start-Genesis-Dauer.cmd` läuft im Vordergrund,
   bis du im Fenster **Strg+C** drückst. Lass es fertig speichern. Windows kann
   danach zusätzlich fragen, ob die Batchdatei beendet werden soll. Bei hartem
   Abbruch kann der Fortschritt seit der letzten Sicherung verloren gehen.
   Kein Autostart, keine externe Kamera, keine Webverbindung, keine Codeänderung.
   Die Simulation ist nicht die echte Welt und der Trainer kein Systemdienst.

Python 3.10+ (hier 3.13.1), Standardbibliothek, keine GPU oder Paketinstallation.
Im entpackten Projekt bei Bedarf mit `python -m venv .venv` eine lokale Umgebung
einrichten. Verwende für die gespeicherten Läufe möglichst dieselbe Python-Version.
Bei Fragen zu einem neuen Befehl: `python -m genesis world --help`.

## Wo läuft das Lernen?

Lies zuerst in `genesis/pixel_life.py` die Methode `Life.step`. Das ist **ein**
Moment im Leben des Netzes. Nicht das ganze Training auf einmal lesen.

- **Wahrnehmen:** In `pixel_world.py` bewegt sich auf 9 × 9 Feldern ein Licht.
  Es erscheint am gegenüberliegenden Rand wieder. Bei Blau fliegt es geradeaus,
  bei Orange dreht es vor jedem Schritt um 90° nach rechts. Alle 24 Vorhersagen
  kommt ein neuer Punkt. Zwei Anfangsbilder zeigen seine erste Bewegung.
  Die Kamera kann stehen, nach Norden, Osten, Süden oder Westen fahren. Ein
  Zufallsgenerator bestimmt die Befehle im Training, noch keine gelernte Strategie.
- **Vorhersagen:** Ein von uns programmierter Sensor in `pixel_net.py` misst den
  Versatz zwischen zwei Bildern. Das Netz sieht 25 mögliche Versatzmerkmale,
  5 für den letzten und 5 für den geplanten Kamerabefehl, das Vorzeichen der
  Farbe und eine konstante 1. Von 37 Eingaben sind normalerweise fünf ungleich
  null. Es bekommt keine absolute Objektposition und keine wahre Flugrichtung.
  Die Farbe ist ein sichtbarer Hinweis auf die Regel. Wir lernen hier nicht
  das Sehen aus Rohpixeln. Das Netz gibt Wahrscheinlichkeiten für 25 mögliche
  Verschiebungen aus. Der größte Wert ist keine gemessene Trefferquote.
- **Fehler korrigieren:** Erst **nach** dem Tipp bewegt die Simulation Kamera und
  Punkt. Aus dem neuen Bild wird die richtige Verschiebung berechnet. Das Netz
  passt seine Gewichte mit Kreuzentropie, Backpropagation und SGD mit Momentum
  an. Es gibt keine Anweisungen zur richtigen Bewegung oder menschlichen Noten.
  Dies ist selbstüberwachtes Vorhersagen, noch kein frei handelnder Agent.
- **Erfahrungen auswählen:** In der Standardvariante gibt es jede vierte
  Vorhersage ein zweites Update aus höchstens 128 zufällig aufbewahrten
  kompakten Beispielen (Reservoir Sampling). Nicht der gesamte Bildstrom
  wird gespeichert. Das ist ein externer Übungsspeicher. Er hilft beim Lernen;
  im Test ist er abgekoppelt. Zusätzlich gibt es 20 Schritte Anzeigeverlauf.
- **Testen:** `pixel_exam.py` bewertet eine frische Kopie nur mit den Gewichten,
  ohne Optimierer, Verlauf oder Übungsspeicher. Der Test liefert weiterhin die
  nötigen zwei Bilder und Kamerabefehle pro Aufgabe. Je Regel 100 Fälle:
  4 Richtungen × 5 vorherige × 5 aktuelle Befehle. In 16 davon wird zweimal
  in dieselbe Richtung gefahren, was im Training ausgeschlossen ist. Die
  anderen 84 Kombinationen sind erlaubt, nicht zwingend schon oft beobachtet.
  Keine vollständige Prüfung von Verständnis, Kausalität oder Bewusstsein.

## Lernstand und Fortsetzung

`runs/welt-replay-20261229/` enthält den eigenen Lauf, **nicht** das erste
Beispiel aus dem Vergleich. Anfangs: 4.800 Vorhersagen und 6.000 Updates.
`stand-000000004800.json` enthält auch Welt, Kamera, Optimierer und
Übungsspeicher. Begrenzte Läufe erstellen neue Stände. Bei Dauerbetrieb
wird `aktuell.json` alle 240 Schritte und bei regulärem Stopp erneuert.
Der nächste Start prüft und lädt den neuesten gültigen Stand; bei beschädigten
Prüfsummen bricht er ab. `gewichte.json` ist der Export nur der Gewichte.
`labor.html` ist eine Momentaufnahme. Nach dem Speichern im Browser neu laden.
Ein Schreibschutz verhindert zwei gleichzeitige Trainer auf demselben Stand.
Alte Versionen und ihre Läufe bleiben separat erhalten.

Im Projektordner (Python auf dem Suchpfad; bei lokaler Umgebung unter
PowerShell stattdessen `.\\.venv\\Scripts\\python.exe`):

```powershell
python -m genesis world --seed 20261229 --steps 600
python -m genesis world --seed 20261229 --continuous
```

Wähle nur **einen** der beiden Befehle. Für einen unabhängigen Lauf ab null:
`python -m genesis world --seed 99 --steps 4800 --root meine-laeufe`.
Die zwei Regeln wechseln sich alle 2.400 Schritte ab.

## Die Messungen richtig lesen

**G6.** Erst lernen alle vier Hauptvarianten mit Wiederholung die blaue Regel.
Dann verzweigen wir von identischen Gewichten. In Orange verwenden wir gleich
viele Trainingsschritte und gleich viele zusätzliche Korrekturen. Entweder wird
das aktuelle Beispiel ein weiteres Mal oder ein älteres Beispiel trainiert.
Die Tests zeigen den Mittelwert über zwölf gepaarte Starts, keine Garantie
für einen einzelnen Lauf.

| Ende von Orange | Blau · alt | Orange · aktuell |
|---|---:|---:|
| Nur neue Beispiele | 6,25 % | 99,50 % |
| Mit Wiederholung | 81,25 % | 99,25 % |
| Breiteres Netz, nur neue Beispiele | 8,17 % | 99,42 % |
| Breiter + Wiederholung | 83,83 % | 99,33 % |

Vor dem Wechsel trafen die vier Kopien im Mittel 97,25 % bei Blau. Eine
fünfte Variante ohne beide Kamerabefehle erhielt in beiden Phasen Wiederholung.
Sie traf über beide Farben gemittelt 14,38 % statt 90,25 %. Das zeigt den
Nutzen dieser Information in der Simulation, kein Selbstbewusstsein.

**Rechenaufwand:** Bei diesem Netz kommt pro weiterem versteckten Neuron
ein Satz von 37 Eingangs- und 25 Ausgangsgewichten hinzu. Die 25 Biaswerte
am Ausgang bleiben. Also 62 × Breite + 25: 1.017 Parameter bei 16 Neuronen,
1.513 bei 24. Es wurde die Breite verändert, nicht eine neue Schicht
angehängt. Die zusätzliche Breite startet mit derselben Funktion: acht
Neuronen werden kopiert, ihre bisherigen Ausgangsgewichte zu 75:25 geteilt.
Das ist kein universelles Gesetz für Laufzeit, Speicher oder jede Architektur.

**G6b.** Zwölf andere Startwerte, zehn Phasen, neun Wechsel. Nach der ersten
Umstellung: 4,92 % gegenüber 81,17 % für die alte Regel. Nach der neunten:
99,58 % gegenüber 99,83 %. Die alten Regeln kamen immer wieder vor. Das
sagt nichts darüber, wie viele neue Regeln Genesis dauerhaft lernen kann.
Nächster sinnvoller Test: mehrere unterschiedliche Regeln nur einmal zeigen,
die erste später ohne erneutes Üben abfragen und das Speicherbudget festhalten.

## Nachvollziehen

Plan und der fehlgeschlagene Vorversuch stehen in `VERSUCH-G6.md`.
Die Originalmessungen in `runs/g6-vergleich-*/` und `runs/g6b-dauer-*/`
enthalten Versuchsplan, Rohdaten und Auswertung. Das Labor oben verwendet das
erste G6-Beispiel, keine nachträgliche Auswahl des besten Laufs.

```powershell
python -m unittest discover -s tests -q
python -m genesis world --seed 551700 --trials 12 --workers 3 --root wiederholung
python -m genesis.pixel_endurance --workers 3 --root wiederholung
```

Pro Wiederholung entstehen eigene Ordner. Um die mitgelieferten Daten
zu prüfen und die HTML-Datei erneut zu erzeugen (neuer Dateiname nötig):

```powershell
$g6 = (Get-Item runs/g6-vergleich-*).FullName
$g6b = (Get-Item runs/g6b-dauer-*).FullName
python -m genesis.pixel_review $g6 $g6b --out Versuch-neu.html
```

Die Simulation und das Training sind lokal begrenzt. Es laufen keine
Hintergrundprozesse, wenn die Startfenster geschlossen sind.

---


# Genesis 0.4 · Was steckt in acht Zahlen?

**Sofort ausprobieren:** Öffne `runs/blind-20261229/labor.html` in einem Browser mit
JavaScript. Alternativ per Doppelklick auf **Start-Genesis-Labor.cmd**. Offline, keine
Installation, kein Überschreiben des Lernstands. Wer nur das HTML hat, kann es allein
öffnen. Das Netz mit 288 Gewichten ist eingebettet. Für Python: ab 3.10, nur Standardbibliothek.
Im ZIP sind die Programmdateien und Messdaten, keine virtuelle Umgebung.

### Dein erstes Experiment (ca. eine Minute)

1. Lass A = +1 und B = −1 sowie die übrigen Werte unverändert. Klicke in **Routine**
   dreimal auf **Tür testen**. Vor der vierten Tür wählt der mitgelieferte Stand rechts.
2. Klicke auf **Kombination**. Die richtige Seite hat sich geändert. Die Wahl ist
   immer noch rechts, weil keine Zahl am Eingang den Wechsel verrät.
3. Klicke auf **Tür testen**. Rechts war falsch. Vor Tür 5 wählt das Netz jetzt links.
   Du hast keine Lampe umgeschaltet. Alle acht Zahlen sind immer sichtbar.
4. Zum Vergleich: **Neuer Besuch**, einmal **Tür testen**. Jetzt sollte rechts markiert
   sein. Drücke **Zustand löschen**: Jetzt steht da wieder links. Nur acht Zahlen
   wurden gelöscht. Kein Gewicht hat sich verändert.

**Wichtig:** 0.4 ist ein eigener Versuch, kein stilles Update von 0.3. In 0.3 durfte
Genesis einen Raum wählen und bekam beim Eintritt einen Hinweis. Hier wählt der
Simulator den Raum, im Labor du. Würden die drei Aktionen eindeutig den Räumen
entsprechen, verriete eine Kopie der eigenen Aktion die Lösung. Genau das schließen
wir in diesem Versuch aus. Die alten Modelle und Startwege bleiben separat nutzbar.

## Warum gleiche Lampen zu einer anderen Wahl führen

Routine verlangt A, Kombination A × B. +1 heißt rechts, −1 links. Im Zufallsraum
entscheidet ein unabhängiger Münzwurf. An Tür 1 kann das Netz den Raum nicht wissen.
Es bekommt fünf aktuelle Zahlen (A, B, zwei Störsignale und den konstanten Bias 1)
und acht gespeicherte Zahlen. Kein Argument enthält Raum, Besuchszähler oder Ziel.

- **Erst entscheiden:** In `genesis/observer.py` berechnet `decide(x,h)` aus 13 Werten
  zwölf Aktivierungen. Deren gewichtete Summe entscheidet über links oder rechts.
- **Dann nachsehen:** Nur die Simulation vergleicht mit dem Ziel. Fürs Netz gibt es
  die eigene Seite und die Rückmeldung richtig/falsch. Nicht die aktuelle Lösung im Voraus.
- **Jetzt merken:** `observe` berechnet acht neue Werte. Sie überleben bis zur nächsten
  Tür, weil Python sie beim nächsten Aufruf wieder übergibt. Es werden keine früheren
  Türen aus dem Bildschirmlog gelesen. Das Netz hat keinen Speicher mit dem Feld „Raum“.
- **Dauerhaft üben:** Nur im Python-Training ändert `Trainer.train` die Gewichte nach
  je sechs Besuchen. Der Besuch dauert 20 Türen. Die acht Werte starten für jeden
  Besuch wieder bei null. Der Simulator wählt anfangs gleichverteilt eine von drei
  Regeln und wechselt vor jeder Folgetür mit 5 % Wahrscheinlichkeit zu einer anderen.

### Die eingebaute Hilfe offenlegen

Bei zwei Türen gilt rückblickend: gewählte Seite × Erfolg (±1) = richtige Seite.
Das ist eine Eigenschaft unserer Simulation, keine Entdeckung des Netzes. Wir vergleichen
drei Formen **derselben Vergangenheit**, immer erst nach der Wahl:

| Kanal | Was der Gedächtniszelle gegeben wird | Tür 20 bei stabiler Regel |
|---|---|---:|
| raw | Sensoren, Zustand, Wahl, Erfolg | 86,70 % |
| signed | Sensoren, Zustand, rekonstruierte Seite, 1 | 99,11 % |
| gated (Labor) | Sensoren × rekonstruierte Seite, Zustand, Wahl, Erfolg | 99,91 % |

Nur die Aufbereitung der Erfahrung ist von uns programmiert. Bei zwei Regeln liefert
sie eine besonders nützliche Beziehung. Das Resultat ist **kein Beleg für das autonome
Entdecken beliebiger Regeln**. Die allgemeine Beobachtung, dass zwei identische Bilder
je nach Erfahrung verschiedene Antworten auslösen, ist auch von einem Entscheidungsautomaten
erklärbar. Es gibt keinen Test auf Erleben oder Selbstbewusstsein.

### Ein Blick auf die Mathematik

Vor der Wahl: `u = tanh(W · [x,h]); score = v · u`. Ein positiver Score bedeutet rechts.
Nach der Wahl: `h_neu = tanh(C · z)`. Dafür baut `transition` den 15er-Vektor z wie oben.
C hat 8 × 15, W hat 12 × 13 und v hat 12 Gewichte: zusammen 288. Die acht Zahlen h sind
Aktivierungen, nicht acht weitere Gewichte. Ein Balken mit Wert +1 ist kein Raumnamenfeld.

Im Training wird die richtige Seite aus Aktion und Rückmeldung rekonstruiert und
ein logistischer Verlust minimiert. Der Fehler an einer späten Tür beeinflusst
über die Verbindung zwischen den Zuständen auch frühere Berechnungen.
`gradient` läuft dafür die Folge rückwärts ab. Das nennt man Backpropagation
Through Time. `tests/test_hidden.py` prüft die Ableitungen numerisch.
Während der Tests und im Browser gibt es keine Gewichtsänderungen.

## Messungen, Grenzen und Wiederholung

- **G3:** 24 gepaarte Starts × 3 Kanäle × 4.800 Besuche × 20 Türen =
  6.912.000 Entscheidungen allein im Grundtraining. Messplan: VERSUCH-G3-G4.md.
  Zwei bekannte, stabile Regeln, je 96 gleiche Sensorfolgen pro Start. An Tür 20
  99,91 % mit Zustand, 75,00 % nach Löschen und 50,04 % bei vertauschter Vorgeschichte.
  Wenn B positiv ist, passen beide Regeln. An der Hälfte der ausgewogenen Endbilder
  mit negativem B ist immer nur eine Seite pro Paar möglich, wenn man den Zustand
  entfernt. Deshalb sind 75 % hier die Grenze, nicht die Rate eines Münzwurfs.
  Über alle Türen 96,83 %. Im unabhängigen Zufallsraum 49,50 %. Der Wechseltest
  sowie die Auslese durch einen externen Prüfer stehen im Bericht. Auslesbarkeit
  allein belegt nicht, dass die Information für die Steuerung genutzt wird.
- **G4:** Zwei Kopien trainieren 200 Updates mit umgekehrten Regeln. An Tür 20 bleiben
  ohne alte Beispiele in der alten Welt 41,84 %, mit Wiederholung 80,49 %. In der
  neuen Welt 97,50 % bzw. 89,11 %. Das ist ein Zielkonflikt. Der Trainer rekonstruiert
  beim Üben frühere Beispiele per Seed; das ist Zugriff auf alte Daten. Getestet wird
  ohne Abruf. Keine Behauptung über autonome Konsolidierung.
- **G5 (explorativ nach G3):** Ein früher Hinweis, dann 0–18 Türen, bei denen beide
  Regeln übereinstimmen, zuletzt eine Konflikttür. Dieselben 24 Initialisierungen,
  keine neue unabhängige Stichprobe. Sofort 97,24 %, nach 18 Zwischentüren 73,29 %,
  nach Zustandslöschung exakt 50 %. Das ist eine kontrollierte Folge und keine
  Einmal-Speicherung in Gewichten. Siehe `genesis/trace_exam.py`.

**Dateien:** `runs/blind-20261229` ist der einzelne, weiter trainierbare Demonstrator
(4.800 Besuche, 800 Updates), nicht ein ausgewählter Sieger des Vergleichs.
Die Dateien stand-*.json speichern Gewichte und Adam-Momente. Nur die beiden HTML-Dateien
im Sitzungsordner werden beim Weitertraining aktualisiert; alte Stände und Laufprotokolle
bleiben separat. Der Vergleich liegt unter `runs/ohne-hinweis-labor-915000`,
G5 unter `runs/ein-hinweis-*`. Die Rohdaten, Startwerte und Mittelwerte stehen in CSV/JSON.
Der Vergleich speichert keine 72 fortsetzbaren Modelle. Er hat die Gewichte seiner
Testnetze nicht an den Demonstrator übergeben. Die späteren Diagnosen sind Zusatzanalysen.
Die Intervalle beschreiben die Streuung über Starts, nicht über einzelne Türen.

### Befehle im Genesis-Ordner

Doppelklick auf **Start-Genesis-Training.cmd**: 600 weitere Besuche, dann öffnet sich
das aktualisierte Labor. Der alte Lernstand bleibt erhalten. Wenn Python nicht im PATH
ist, in PowerShell z. B. `python` durch `.\.venv\Scripts\python.exe` ersetzen.
Node ist nur für einen zusätzlichen Vergleich Python/JavaScript in den Tests nötig.

~~~powershell
# Tests
python -m unittest discover -s tests -q

# Nur die Rohwerte und festgehaltenen Quellstände prüfen, ohne zu trainieren.
$g34 = "runs/ohne-hinweis-labor-915000"
$g5 = (Get-ChildItem runs -Directory -Filter "ein-hinweis-*" | Select-Object -First 1).FullName
python -m genesis.audit04 $g34 $g5

# Den Lernstand fortsetzen (ohne --blocks wären es 4800 zusätzliche Besuche)
python -m genesis blind --blocks 600

# Neues Experiment in einem eigenen, bisher unbenutzten Ordner
python -m genesis blind --seed 36 --blocks 4800 --channel raw --root meine_tests

# Unabhängig vom gespeicherten Stand alle Hauptmessungen erneut rechnen (CPU)
python -m genesis blind --seed 915000 --trials 24 --blocks 4800 --workers 3 --root wiederholung
python -m genesis.trace_exam --workers 3 --root wiederholung
~~~

Das Vergleichslabor legt neue Unterordner an. Für einen selbst erzeugten Sammelbericht
die beiden neuen Ergebnisordner an `python -m genesis.audit04 ORDNER_G34 ORDNER_G5
--report mein-bericht.html` übergeben. Die Prüfung erwartet die hier verwendete
Versuchsdauer und diese gepaarten Starts. Der Bericht muss einen neuen Namen bekommen.
Python-Version des Laufs: 3.13.1. Unterschiedliche Plattformen können in den letzten
Nachkommastellen abweichen. Ein gespeicherter Stand ist kein fortlaufender Hintergrundprozess.

**Lesereihenfolge:** `hidden_world.py` (Simulation) → `hidden_exam.stream` (eine Folge)
→ `observer.py` (Wahl und Aktualisierung) → `trace_exam.py` (eine Rückmeldung)
→ `hidden_lab.py` (Weiterlernen). Die Texte weiter unten beziehen sich auf die
jeweils ältere Architektur. Die aktiven Lernstände aller Generationen sind getrennt.

---

# Genesis 0.3 · Ein Türnetz mit Kurzzeitgedächtnis

**Windows:** ZIP zuerst vollständig in einen eigenen Ordner entpacken. Im Ordner Genesis
auf **Start-Genesis-Kontext.cmd** doppelklicken. Python ab 3.10 reicht, keine Zusatzpakete,
kein Internet und keine GPU. Keine Installation oder Hintergrunddienste durch das Skript.

**Zum Anschauen ohne weiteres Training:** Öffne **runs/kontext-20261229/bericht.html**.
Der mitgelieferte Lernstand hat 500 Besuche mit je 20 Übungen hinter sich.
Der nächste Doppelklick startet daher bei Besuch 501. Der Vergleich über 20 Starts
liegt getrennt unter **runs/kontext-test-*/bericht.html**. Die älteren Startdateien
führen weiterhin die 0.2-Architektur aus. Vorhandene Stände werden nicht migriert.

## Woher kennt Genesis jetzt den Raum?

Stell dir vor, du hast beim Betreten einen von drei Knöpfen gedrückt. Danach kannst
du den Knopf nicht mehr sehen. An Tür 20 musst du dieselben Lampen je nach früherer
Wahl anders auslegen. Aus dem Lampenbild allein geht nicht hervor, welcher Knopf es war.

- **Simulation:** Python kennt den Raum, um die richtigen Antworten zu bestimmen.
  Früher stand dort auch der Aufruf des passenden Spezialnetzes. Das passiert hier nicht.
- **Zum Eintritt:** Der Raumwähler hat eine Aktion ausgelöst. Das Türnetz erhält genau
  einmal eine Kopie davon, z. B. [0, 1, 0]. Das ist bei unserer festen Zuordnung
  dieselbe Information wie ein einmaliger Raumhinweis. Nicht das Netz hat die drei
  Räume oder die Zuordnung erfunden.
- **Danach:** Der Aktionseingang ist [0, 0, 0]. Bei jeder Tür berechnet das Netz aus vier
  alten Zahlen vier neue. Alle Rechnungen laufen im RAM, aber nur diese vier Zahlen
  gelangen vom früheren Eintritt zur nächsten Türantwort. Im Code steht kein Raumname
  in dieser Rechnung. Der Gedächtnisteil bekommt keine Lampen und kein Folgefeedback.
- **An der Tür:** Ein gemeinsames Netz nutzt die fünf Lampen-/Sensorwerte einschließlich
  Bias und die vier internen Werte. Das Vorzeichen seiner Ausgabe wählt +1 oder −1.
- **Beim nächsten Besuch:** Die vier Aktivierungen beginnen wieder bei null. Das gilt
  auch bei zwei aufeinanderfolgenden Besuchen desselben Raums. Gewichte und Verlauf
  der Raumwahl bleiben erhalten. Die Aktivierungen sind also kein Langzeitgedächtnis.

### Ein Beispiel zum Nachrechnen

Für [1, −1, 0.23, −0.17, 1.0] lautet die Routine-Lösung +1, weil die erste Lampe A
positiv ist. In Kombination ist A × B = −1 richtig. Im Offlinebericht siehst du die vier
Aktivierungen für beide Fälle an Tür 20 und die tatsächlichen Ausgaben vor der Entscheidung.
Ändert man nur den Zustand auf [0, 0, 0, 0], kann das Netz keine zwei verschiedenen
Antworten mehr geben. Das bedeutet aber nicht, dass die Gewichte vergessen wurden.

## Start und Reproduktion

Im Ordner mit dieser README. Bei Problemen mit dem Windows-Befehl python stattdessen
die lokale Umgebung .venv\Scripts\python.exe oder py -3 verwenden.

~~~powershell
# Den gespeicherten Kontext-Agenten offline weitertrainieren
python -m genesis context

# Neuer Start, ohne den mitgelieferten Stand anzufassen. Freies Verzeichnis wählen.
python -m genesis context --root erster_test --seed 20261229 --blocks 500

# Vergleichslabor: voneinander getrennte Modelle. Ändert keinen Live-Stand.
python -m genesis context --trials 20 --seed 730010 --blocks 500

# Alle Tests, einschließlich des bisherigen Projekts
python -m unittest discover -s tests -v
~~~

Bei **context** ohne --trials wird der jüngste Stand desselben Seeds fortgesetzt.
Nicht zwei Sitzungen gleichzeitig im selben Lernordner starten. Der Bericht zeigt die
jüngste Sitzung. Pro Lauf gibt es neue stand-*.json und lauf-*.json. Gespeichert werden
nur Gewichte, Zähler, die letzten vier Fehlerzahlen je Raum und technische Angaben im
Lernstand. Das getrennte Protokoll dokumentiert den Versuch. Keine Testwerte fließen
in die Updates; dieselben Prüfeingaben werden bei Folgesitzungen zur Vergleichbarkeit
wiederverwendet. Der Neustartcheck lädt JSON neu und vergleicht Gewichte, Prüfergebnisse
und die nächste Wahl. Der Test test_persistent_weights_not_activations vergleicht auch die
weiteren Übungsschritte. Die Vergleichsordner enthalten Konfiguration, Quellhashes,
Rohwerte (starts.csv), Mittelwerte und einen deutschen Bericht. Kontextversuche unterstützen
weder --flip noch andere Raumwahlverfahren. Dafür bleiben die 0.2-Befehle unten erhalten.

## Lesereihenfolge im Code

1. **genesis/agent.py** – ChoiceLoop.step wählt eine Aktion. Im neuen Modus ist
   SharedAgent zuständig. Zu Beginn gibt es zwölf Orientierungsbesuche. Danach
   verwendet die Raumwahl dieselbe Lernlogik wie 0.2 mit neu initialisierten Gewichten.
   Es gibt kein separates Routine-Vortraining in 0.3.
2. **genesis/context.py** – SharedAgent.train_doors erzeugt Aufgaben, kopiert die
   Eintrittsaktion einmal und ruft immer dasselbe Türnetz auf. Die Hilfsaufgaben der
   Raumwahl werden getrennt von den Prüfaufgaben erzeugt.
3. **genesis/recurrent.py** – DoorRNN.visit. Verfolge erst previous, pulse und state
   für zwei Türen. Die Simulation prüft die Antwort erst nach der Wahl; für das Update
   kann bei zwei Türen aus Wahl und Erfolg das richtige Vorzeichen rekonstruiert werden.
   Anders als in 0.2 bleiben die Gewichte für alle 20 Türen eines Besuchs fest.
4. **genesis/context.py** – exam prüft identische Lampenmuster mit verschiedenen
   Eintrittsaktionen. Es verändert keine Gewichte und erhält keine Besuchszähler.
5. **tests/test_context.py** – überprüft u. a. den einmaligen Puls, die Lernregel per
   finiten Differenzen, die Kontrolle ohne Hinweis, das Speichern und das Fortsetzen.

### Von der Intuition zur Formel

Vier kurzlebige Zahlen h und eine Kopie der Aktion a: **h(t) = tanh(U h(t−1) + V a(t))**.
U ist eine 4×4-Matrix, V eine 4×3-Matrix. Die Implementierung legt beide nebeneinander
in einer 4×7-Matrix ab. a(1) kennzeichnet die Aktion, a(2) bis a(20) sind Nullvektoren.
Die initiale Matrix U = 1,1 × Identität begünstigt das Weiterwirken eines Impulses.
Die Speicherstruktur ist von uns konstruiert, nicht aus dem Nichts entstanden.

Der Türteil berechnet aus dem verbundenen Vektor [x(t), h(t)] mit 9 Einträgen über
16 tanh-Einheiten einen reellen Wert s. Trainiert wird die mittlere binäre logistische
Verlustfunktion log(1 + exp(−y s)) mit y aus {−1, +1}. Die Funktion residual liefert
die negative Ableitung dieses Verlusts nach der Ausgabe. _backward summiert den Fehler
der aktuellen Tür und den Einfluss auf alle späteren Türen. Diese Rückwärtsrechnung
durch die Zeit heißt BPTT. Es gibt ein gemeinsames Update pro Besuch, mit begrenzter
Gradientennorm für die rekurrente Matrix. Das Trainingsprotokoll für die Ableitungen
ist nur im aktuellen Block nötig. Es wird nicht im Lernstand abgelegt.

## G2 · Was genau messen wir?

20 frische Initialisierungen ab 730010, je 500 Besuche mit 20 Entscheidungen. An den
Positionen 1, 5, 10 und 20 je 128 identische Eingaben in Routine und Kombination,
vier Vorzeichenpaare gleich häufig. Ohne Zustand kann ein deterministisches Netz bei
gleichem Eingang höchstens 75 % lösen. Bei B = +1 stimmen die Ziele überein; bei
B = −1 ist genau eine der beiden identischen Antworten richtig. Die Zufallswelt
wird separat ausgewertet. Das Prüfprotokoll liefert kein Feedback. Im Test kann
man direkt bis zum gewünschten Schritt weiterrechnen, weil die Lampen nicht in
die Rekurrenz eingehen.

- **reset:** Nur die vier Aktivierungen unmittelbar vor der letzten Entscheidung nullen.
- **swapped:** Den Eintrittsimpuls zwischen Routine und Kombination vertauschen.
- **blind:** Eine zweite, identisch initialisierte Kopie erhält während Training UND
  Prüfung kein Signal, bei gleichen Aufgaben und identischer Besuchsreihenfolge.
- **conflict:** Nur Paare, bei denen die richtige Tür verschieden ist. Gezählt wird,
  wie oft beide Antworten richtig sind, nicht wie oft eine davon richtig ist.

Die ersten Entwicklungsdurchläufe verwendeten andere Seeds. Bei der anfänglichen
Kontrolle ohne Signal wurde versehentlich im Test doch ein Impuls gegeben. Das wurde
korrigiert und mit allen 20 gleichen Seeds wiederholt. Nur der korrigierte Vergleich
liegt im Paket. Ein Regressionstest prüft jetzt die Signalleitung auch in der Kontrolle.
Das ist ein explorativer Pilotversuch, kein allgemeiner Nachweis von Verständnis,
dauerhaftem Gedächtnis oder Bewusstsein.

## Rückblick: Genesis 0.2 · Lernende Raumwahl

**Die folgenden Angaben gelten für die alten Modi live, lab und compare.**
Die alten Lernstände auf diesem Rechner bleiben separat. Die neue ZIP-Datei enthält
nur die 0.3-Beispielläufe; die bisherigen Startskripte können frische Instanzen anlegen.

Doppelklick auf **Start-Genesis-RL.cmd** trainiert die drei Spezialnetze mit lernender Raumwahl weiter. Ein Start übt 40 Blöcke zu je 20 Türen und öffnet den Offlinebericht.

**Was soll ich im Bericht ansehen?** Öffne „Wie verändert eine Übung die Raumwahl?“. Vergleiche bei unveränderter Eingabe die Wahlchancen vor und nach einem Update. Die Tabelle darunter zeigt alle freien Entscheidungen. Der Bericht ist eine Momentaufnahme. Das JSON-Protokoll jeder Sitzung bleibt erhalten.

**Alte feste Regel:**

Doppelklick auf **Start-Genesis.cmd**. Ein Aufruf simuliert 800 Aktionen in drei Räumen, sichert einen neuen Lernstand und öffnet einen lokalen HTML-Bericht. Beim nächsten Aufruf wird der letzte Stand geladen. Es läuft nichts im Hintergrund. Das Projekt ist kein Chatbot.

## Start in PowerShell

Im Ordner mit dieser README arbeiten. Benötigt wird nur Python ab 3.10, getestet mit 3.13.1 auf Windows. Keine Pakete, kein API-Key, keine Cloud, kein CUDA. Liegt die Umgebung nicht vor (z. B. aus dem ZIP), einmal **python -m venv .venv** ausführen oder für die folgenden Befehle einfach **python** statt des vollen Pfads verwenden.

~~~powershell
.\.venv\Scripts\python.exe -m genesis live --policy learned
.\.venv\Scripts\python.exe -m genesis live --policy learned --blocks 10 --seed 42
.\.venv\Scripts\python.exe -m genesis compare --seed 20271229 --trials 100 --blocks 40
.\.venv\Scripts\python.exe -m genesis live
.\.venv\Scripts\python.exe -m genesis live --blocks 10
.\.venv\Scripts\python.exe -m genesis live --flip
.\.venv\Scripts\python.exe -m genesis lab
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

**live** setzt die Instanz derselben Strategie und desselben Seeds fort. Ohne --policy gilt weiterhin progress. Der Lernstand für learned liegt separat in runs/live-learned-SEED/. Für einen frischen ersten Lauf wähle einen noch nicht verwendeten Seed oder ein freies --root. Für eine Kopie ohne Lernupdates der Raumwahl verwende --policy frozen. Die übrigen Strategien heißen progress, random und error. **--flip** vertauscht für den Kombinationsraum links und rechts. Erst nach mindestens einem normalen Lauf einsetzen. Bei jedem erneuten --flip wechselt die Welt wieder. Der Lerner wird nicht über den Eingriff informiert. Er muss aus den Konsequenzen lernen. Der Vorher-Test findet bereits in der geänderten Welt statt. Die Regel bleibt bis zum nächsten Wechsel gültig. Für eine unabhängige Instanz nutze z. B. **python -m genesis live --seed 42**. Für dieselbe Initialisierung in einem neuen Verzeichnis nutze **--root zweite_kopie**.

**lab** startet unabhängige Versuche aus festen Seeds und ändert keinen Live-Lernstand. Ergebnisse unter runs/pilot-*/bericht.html, daneben Rohdaten, Konfiguration und Hashwerte des Quellstands. **live** schreibt nach runs/live-SEED/. Jeder Lauf legt eine Gewichtsdatei (stand-*.json) und ein Protokoll (lauf-*.json) an. Der Bericht zeigt die jüngste Sitzung. Zur Wiederaufnahme bitte das gesamte Verzeichnis behalten; die Weltregel liegt im Laufprotokoll, nicht im Netz. Falls ein Stand beschädigt ist, den Ordner sichern und einen anderen --root wählen, statt den letzten Stand zu überschreiben. Nicht zwei Instanzen gleichzeitig im selben Lernordner starten.

## Das vierte Netz Schritt für Schritt

Die ersten drei Netze beantworten nur: **links oder rechts?** Das vierte Netz bewertet: **Wo könnte sich die nächste Übung lohnen?** Es versteht keine Wörter. Wir haben die Simulation, die drei Möglichkeiten und das Ziel vorgegeben, aber nicht die Reihenfolge der freien Wahlen.

1. **Beobachten.** Die ersten zwölf Blöcke sind zur Orientierung, je vier Besuche pro Raum. Danach kennt das vierte Netz je Raum die Fehlerzahl aus seinen letzten vier Besuchen. Beispiel: 10, 13, 8, 10 von jeweils 20. Es erhält weder Raumnamen noch die richtige Tür.
2. **Auswählen.** Ein und dasselbe Netz bewertet jede der drei Zahlenfolgen. Drei Werte werden in Wahrscheinlichkeiten umgerechnet. Am Anfang sind alle drei gleich. Eine gewichtete Ziehung wählt den Raum. Genesis nimmt also nicht automatisch den höchsten Wert. 15 % gleichverteilte Erkundung sichern jedem Raum mindestens 5 % Chance.
3. **Üben.** Zuerst misst die Simulation auf 32 neuen Kontrollaufgaben, was das gewählte Türnetz kann. Es übt dann an 20 anderen Türen. Danach bekommt es dieselben Kontrollaufgaben noch einmal, ohne daran zu lernen. Die Differenz der Trefferquoten ist die Rückmeldung an das vierte Netz. Die 128 Abschlussfragen pro Raum gehören nie zu dieser Rückmeldung.
4. **Gewichte ändern.** Ein Beispiel aus Block 14: Im Kombinationsraum sank die Trefferzahl von 24 auf 14. Die Rückmeldung war (14 − 24) / 32 = −0,3125. Für dieselben Eingaben sank die Wahlchance von 33,08 % auf 31,41 %. Dieses Update verändert die Bewertung ähnlicher Fehlerverläufe in allen Räumen. Für die nächste Wahl ändern sich zusätzlich die vier Eingabewerte des besuchten Raums.

**Im Code mitlesen:** Öffne zuerst `Agent.step` in `genesis/agent.py`, dann `distribution` und `reinforce` in `genesis/selector.py`. In `genesis/model.py` wendet `Net.ascend` die Gradienten an. Der Test `test_derivative_of_actual_mixed_probability` in `tests/test_selector.py` kontrolliert alle 48 Gewichte numerisch.

**Mathematisch:** Aus vier Fehlerzahlen e entstehen vier Werte 2e/20 − 1 und ein konstanter Wert 1. Das Netz berechnet je Raum einen Wert s = vᵀ tanh(Wx). Softmax erzeugt pᵢ = exp(sᵢ) / Σ exp(sⱼ). Tatsächlich gezogen wird aus qᵢ = 0,85 pᵢ + 0,15/3. Für den gewählten Raum a und Rückmeldung r ist das Update θ ← θ + η r ∇ log qₐ. Die Ableitung nach sᵢ ist für log qₐ genau (0,85 pₐ / qₐ) · (1[i=a] − pᵢ). Alle drei Beiträge werden vor dem Ändern der Gewichte am selben Modell berechnet. Das ist eine Variante von REINFORCE mit unmittelbarer Rückmeldung, keine Optimierung über lange Handlungsfolgen.

## Wie lernt Genesis?

1. **genesis/model.py** – ein lineares Neuron oder ein kleines Netz mit einer tanh-Schicht. Net.learn rechnet die Ableitungen von Hand aus und verändert die Gewichte. Kontrolliere die Gleichungen mit dem Test test_gradients_by_finite_differences.
2. **genesis/agent.py** – die Umgebung erzeugt eine Tür mit zwei Aktionen, von denen genau eine öffnet. Nach der Entscheidung sieht die Lernregel nur Erfolg oder Misserfolg und kann dadurch auf die richtige Aktion schließen. Das gilt nicht allgemein für mehrdeutige Aktionen. Der Agent enthält drei getrennte Netze mit jeweils acht verborgenen Einheiten. Bewusst noch keine gemeinsame Repräsentation zwischen den Räumen.
3. **genesis/session.py** – sichert neue JSON-Stände. Gespeichert werden Gewichte, Startwert, Zähler und bis zu vier Fehlerzahlen je Raum, keine früheren Türbeispiele. Das Log dient dem Versuchsleiter. Die Prüfung per **checks.py** und **inference.py** läuft in einem separaten Python-Prozess mit Gewichten und Prüfeingaben ohne Labels. Das ist eine Kontrolle der Gewichtsübertragung, keine physische Sicherheitsgrenze.
4. **genesis/memory.py** – G0: zwei Neuronen sehen dieselben Folgebeispiele, aber nur eines erlebte das erste Update. Verglichen wird die Differenz der mit dem ursprünglichen Ziel multiplizierten Ausgaben. A bleibt fest, B kann eine Tabelle nutzen, C ändert Gewichte. B ohne Tabelle fällt auf A zurück. Kontrollfragen: Was geschieht mit entgegengesetztem Ziel? Was geschieht bei 63 orthogonalen Mustern? Die mittlere Differenz nach k Updates hat den Erwartungswert (63/64)^k. Das ist keine Trefferquote.
5. **genesis/transfer.py** – G1: zwei Kopien mit entgegengesetzten Erlebnissen. Nach 200 Beispielen Vortraining der Grundregel folgt ein einziges Ereignis pro Kopie. Getestet werden unbekannte Eingaben mit stärkeren Störmerkmalen. Nur Ausgabe und vollständiges Netz nutzen dieselbe, anhand der verborgenen Aktivierungen normierte Schrittweite. Das ist nicht für jede Modellvariante einzeln optimiert. Nur diese kleine Regelfamilie wird geprüft. Ein besserer Adapter ist hier kein allgemeiner Beleg gegen das Training des ganzen Netzes.
6. **genesis/report.py** und **style.css** – Berichte ohne externe Dienste. **genesis/__main__.py** enthält die Kommandozeile und die Konfiguration. **tests/test_genesis.py** enthält die automatisierten Kontrollen.

## Warum ausgerechnet diese drei Räume?

Routine: Der erste Sensor entscheidet. Alle Strategien erhalten identische 80 Vorübungen. Kombination: Das Produkt zweier Vorzeichen bestimmt die richtige Aktion. Zufall: Die richtige Antwort ist unabhängig, im Mittel sind 50 % zu erwarten. Die übrigen Sensoren lenken ab. Jede Raumentscheidung gilt für 20 Türen. Nur die alte Strategie progress funktioniert so: Nach vier Blöcken pro Raum vergleichen wir die mittlere Fehlerzahl der vorherigen beiden Blöcke mit den letzten beiden. Positive Verbesserung zieht Übung an. Bei Gleichstand wird gelost. In 15 % der Auswahlversuche nach dem Start wird unabhängig von den Werten erkundet.

Bei learned werden die Gewichte der Raumwahl online angepasst. Die Rückmeldung und der Lernalgorithmus sind von uns vorgegeben. Das Netz lernt, Türen zu öffnen, nicht seinen eigenen Programmcode umzuschreiben. Die drei kleinen Netze isolieren Fähigkeiten voneinander. Der Versuch zeigt daher nicht, dass ein gemeinsam genutztes tiefes Netz Wissen über beliebig viele Aufgaben behält. Es gibt keine offenen Aktionen außerhalb der Simulation.

## Vergleich der fünf Strategien

**compare** erzeugt unter runs/wahl-*/ einen eigenen Bericht, die Einzelwerte in auswahl.csv (0 = Routine, 1 = Kombination, 2 = Zufall), messwerte.json und config.json. **lab** ergänzt G0 und G1. Beide laufen unabhängig von den Live-Instanzen. Der Standard sind 80 Starts pro Strategie. Für den beigefügten zweiten Versuch den obigen compare-Befehl verwenden.

**Frage:** Erreicht ein lernendes Entscheidungsnetz nach 40 Blöcken im Kombinationsraum mehr Treffer als die bisherige Regel oder ein identischer Agent, dessen Entscheidungsnetz nicht lernen darf? Für jeden Start sind die Anfangsgewichte der Türnetze, die Übungen pro n-tem Besuch eines Raums und die separaten Testfragen gleich. Learned und frozen verwenden zusätzlich dieselbe Ziehungszahl pro Block. Frozen bleibt bei gleichen Chancen. Random ist ebenfalls gleichverteilt, nutzt aber den bisherigen anderen Zufallsmechanismus. Der wichtigste Vergleich für den Einfluss der Gewichtsänderungen ist deshalb learned gegen frozen. Die Messwerte aufeinanderfolgender Blöcke wären keine unabhängigen Versuche; ausgewertet werden gepaarte Unterschiede pro Start.

**Ergebnis des zweiten Piloten** (100 neue Startwerte ab 20271229; keine Weitergabe von Gewichten zwischen Starts):

| Raumwahl | Mittlere Trefferquote in Kombination |
|---|---:|
| Feste Fortschrittsregel | 94,13 % |
| Eingefrorenes Entscheidungsnetz | 89,77 % |
| Gleichverteilte Auswahl | 89,10 % |
| Lernendes Entscheidungsnetz | 87,72 % |
| Höchste Fehlerquote | 71,79 % |

Das lernende Netz liegt gegenüber der festen Regel um 6,41 Prozentpunkte zurück, gegenüber der eingefrorenen Kontrolle um 2,05 (näherungsweises gepaartes 95-%-Intervall −3,55 bis −0,56). Im Mittel änderten sich die Wahlchancen bei 13,15 der 28 freien Wahlen. Nur 0,68 der 28 tatsächlich gezogenen Räume unterschieden sich gegenüber frozen. Das sind verschiedene Messgrößen. Alle Intervalle sind explorative Normalnäherungen ohne Korrektur für Mehrfachvergleiche.

**Was ist noch offen?** In einem ersten Vergleich über 80 Starts war kein Vorteil gegen Zufall erkennbar. Die neue Messung bestätigt nicht, dass die Gewichtsanpassung eine bessere Verteilung bewirkt. Kurzfristige Trefferänderungen sind im Zufallsraum verrauscht. Außerdem bewertet der Abschlusstest den Kombinationsraum, während der Agent für unmittelbare Verbesserung in jedem Raum belohnt wird. Beides sind mögliche Erklärungen, keine nachgewiesenen Ursachen.

**Nächster Versuch:** Vor dem nächsten Lauf festlegen, ob wegen des Messrauschens eine stabilere Rückmeldung hilft. Zum Beispiel 32 gegen 128 Kontrollaufgaben bei gleichem Übungsbudget, jeweils mit passender eingefrorener Kontrolle und separatem Abschlusstest. Mehr Kontrollaufgaben kosten zusätzliche Simulationen. Es gibt bisher keinen Nachweis von Introspektion, eigenen Zielen oder Bewusstsein.
