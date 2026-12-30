# Genesis 0.4 · Messplan für zwei explorative Versuche

Vor dem gepaarten Hauptlauf festgelegt. Kein externes Studienregister. Entwicklung und
Hyperparameterwahl auf Starts 0, 1, 2 und 20261229; diese werden im Hauptlauf nicht gezählt.
Hauptlauf: 24 frische Initialisierungen ab 915000. Pro Start drei vergleichbare
Trainingsläufe à 4.800 Besuche mit 20 Entscheidungen. Je Update sechs Besuche (Adam,
800 Updates). Keine Auswahl des besten Checkpoints. Vor den Messungen sind die Gewichte
eingefroren. Ausgewertet werden Starts, nicht einzelne Türen als unabhängige Stichprobe.

## G3: Verborgener Kontext

Ein gemeinsames Türnetz, acht rekurrente Werte. Keine Rückleitung von der alten
Raumwahl. Die Umwelt zieht die Startregel gleichverteilt. Nach jeder Tür wechselt
vor der nächsten Tür die Regel mit Wahrscheinlichkeit 0,05 zu einer der beiden anderen.
Der Agent sieht weder Regel, Raumnamen, Seed, Besuchsdauer noch Wechselzeitpunkt.
Pro Besuch beginnt der Zustand bei null. Alle drei Varianten haben dieselbe
Topologie, Initialisierung, Sensorenfolge und Umwelt. Wir variieren die Eingabe
des Speichers erst NACH der Entscheidung. a ist die gewählte Seite, r = ±1
der Erfolg. Weil genau eine von zwei Türen korrekt ist, ergibt y = a × r im Nachhinein
die richtige Tür. Keine Lehrantwort vor der Wahl. Die Varianten sind nicht gleich stark
vorstrukturiert, auch wenn sie dieselbe Erfahrung verwenden.

- raw: Sensoren x, bisheriges h, a, r.
- signed: x, h, y, 1. Die Rekonstruktion aus der Aktion und dem Erfolg ist vorgegeben.
- gated (Hauptvariante): y × x, h, a, r. Alle Sensoren werden mit demselben Vorzeichen
  multipliziert. Diese Wechselwirkung ist als Lernhilfe programmiert, keine Raumklassifikation.
  Die Weltregeln stehen ausschließlich im Simulator und in der externen Prüfung.

**Hauptgröße:** mittlere Trefferquote an Tür 20 bei 96 gepaarten, stabilen Besuchen in den
zwei regelbasierten Räumen, minus Trefferquote bei gelöschtem Zustand desselben Netzes
unmittelbar vor der Antwort. Identische 20 Eingaben paarweise, alle vier Vorzeichenpaare
an Tür 20 gleich häufig. Ohne unterscheidbare Vorgeschichte sind hier höchstens 75 %
möglich: bei B=+1 stimmen beide Regeln überein, bei B=−1 muss eine der beiden Antworten
falsch sein. Das ist eine Obergrenze, kein allgemeines Zufallsniveau. Ein fehlender oder
negativer Vorteil spräche gegen nützliche Nutzung des Zustands in dieser Aufgabe.

**Kontrollen:** Zustand zwischen beiden Vorgeschichten vertauschen; Tür 1 ohne
informative Vergangenheit; reiner Zufallsraum (50 % erwartet). Zusätzlich alle
20 Positionen inklusive Eintritt und die Paare mit zwingend gegensätzlichen Türen.
Nur wenn frühere Rückmeldungen eine andere Aktion bei identischem Bild ermöglichen,
ist die einfache Erklärung 'nur Lampen' unzureichend. Eine symbolische Raum-ID
oder ein autonom entstandenes Weltmodell folgt daraus nicht.

**Wechsel:** eigener Testsatz mit einer unmarkierten Änderung zwischen Routine und
Kombination nach 5 bis 14 Türen in beiden Richtungen. Auswertung relativ zum
Wechsel und separat für die ersten drei Fälle, in denen sich beide Regeln tatsächlich
widersprechen. Fall 2 bzw. 3 wird nur gezählt, falls er im Besuch noch vorkommt.
Kein Training in der Prüfung. Die Welt wechselt hier nicht in den Zufallsraum.

**Fehlerprognose:** Vor der Wahl aus dem Betrag der Ausgabe die modellierte Chance
für die gewählte Seite ableiten. Brier-Fehler auf einem getrennten Strom mit zufälligen
Wechseln gegen eine konstante Trefferquote aus einem weiteren Referenzstrom.
Zusätzlich Treffer im obersten und untersten Viertel der Modellzuversicht.
Das misst Vorhersagequalität der Ausgabe, nicht Introspektion oder Bewusstsein.

## G4: Was bleibt nach echtem Weiterlernen?

Nur für gated. Pro Start zwei unabhängige Kopien desselben Lernstands inklusive
Adam-Momente. Welt A wie oben. In B sind die Türziele invertiert; die Welt
sendet kein Zusatzbit. Die Gewichte ändern sich dabei wirklich.
Je Update im zweiten Abschnitt vier frische B-Besuche plus zwei Wiederholungen:

- **Nur neu:** Die ersten beiden aktuellen B-Besuche noch einmal.
- **Mit Wiederholung alter Erfahrungen:** Zwei per Seed gezogene Besuche aus dem A-Training.
  Hier rekonstruiert der Versuchsleiter alte Daten aus dem Simulator. Das entspricht
  Replay mit Zugriff auf alte Erfahrungen, nicht Lernen ohne externen Abruf.

Damit sind neue Daten, Zahl der Entscheidungen und Updates gleich, nicht die Zahl
verschiedener Beispiele. Tests bei 0, 10, 50, 100 und 200 Schritten in beiden Welten,
jeweils feste neue Lampenpaare in beiden Welten. Vor jedem Besuch ein leerer Zustand,
dazwischen werden keine Testdaten zum Optimieren verwendet. Hauptwerte an Tür 20
nach 200 Updates: A, B sowie ihr gleich gewichteter Mittelwert. Alle Positionen
zusätzlich getrennt ausgewiesen. Der Nutzen der Wiederholung ist nicht gegeben:
Er kann durch schlechteres Lernen in B aufgehoben werden. Ohne Rückmeldung
können A und B an der ersten Tür nicht unterschieden werden.

**Auswertung:** Mittelwerte und rohe Einzelstarts, gepaarte Differenzen innerhalb
desselben Seeds. Näherungsweise 95-%-Intervalle: Mittelwert ± 1,96 Standardfehler
über Starts, keine Korrektur für Mehrfachvergleiche. Beschreibende Pilotdaten,
nicht als Leistungsnachweis außerhalb dieser simulierten Aufgabe zu verwenden.
Die bisherige 0.3-Instanz ist keine gepaarte Vergleichsgruppe, da Architektur,
Übungsbudget, Eingabekanal und Training abweichen.
