# G7 · Welche Frage lohnt sich? (Genesis 0.6)

Lokaler Plan vor den Hauptläufen. Keine externe Präregistrierung. Diese Fassung
ist ein eigenständiges symbolisches Experiment; die Gewichte von G6 werden
weder benutzt noch verändert. Der Versuch untersucht Lernverhalten, nicht
Bewusstsein, subjektives Interesse oder unbeschränktes autonomes Handeln.

## Welt und eingebaute Annahmen

Eine isolierte Tür, 2, 4 oder 6 binäre Schalter. Eine Abfrage kostet einen
Versuch: Eine gesamte Belegung wird eingestellt und die Tür liefert ein Bit.
Bei der Planung zählen wir dagegen jeden einzelnen umgelegten Schalter.
Deterministisch; keine Kostenunterschiede, keine Zeitverzögerung, kein Rauschen.
Für jeden Schalter kann die Regel AN, AUS oder EGAL verlangen. Alle verlangten
Bedingungen müssen gleichzeitig erfüllt sein. Auch immer offen ist möglich.
Der Lernalgorithmus kennt dieses Bauprinzip, aber nicht die versteckte Regel.
Die vollständige Liste aller 3^n Möglichkeiten ist absichtlich klein.

Verbleibende Erklärungen nach einem Versuch = alle bisherigen Erklärungen, die
das beobachtete Ergebnis erwartet haben. Für die aktive Auswahl wählen wir die
Frage, die diese Menge möglichst gleichmäßig in offen und zu teilt. Bei einer
Gleichverteilung maximiert das den erwarteten Informationsgewinn für nur diesen
Schritt. Dazu muss Genesis weder die Antwort noch die richtige Regel kennen.
Bei genau einer Möglichkeit: aufhören. Bei keiner: Konflikt melden, keine Lösung
erfinden. Eindeutigkeit innerhalb der Annahmen ist kein Beweis, dass sie stimmen.

## G7a · Vergleich mit gleicher Reihenfolge bei Gleichstand

Alle Regeln vollständig durchlaufen für n = 2, 4, 6. Startwert 770200.
Je Regel 4 unabhängig gemischte Reihenfolgen der Belegungen, gepaart für:
1. Zufall ohne Zurücklegen: erste ungetestete Belegung der Reihenfolge.
2. Nur offene Fragen: erste Belegung, bei der beide Antworten noch möglich sind.
3. Gezielte Auswahl: möglichst ausgeglichene Aufteilung, bei Gleichstand erste.

Kein bekanntes Öffnungsbeispiel, keine heimliche Hilfe beim ersten Versuch.
Hauptmaß: mittlere Anzahl Abfragen bis genau eine Regel verbleibt, pro Größe.
Zusätzlich: Median, 90. Perzentil, maximale Anzahl, Anteil eindeutig nach
höchstens n+2 Fragen, Paarvergleiche und Aufschlüsselung nach Anzahl relevanter
Schalter. Trennung von „keine Wiederholung“ und „keine logisch überflüssige
Frage“. Ein Vorteil gegenüber 1, aber nicht 2, wäre kein Nachweis eines
zusätzlichen Vorteils der gezielten Aufteilung. Mehr Rechenzeit pro Frage
ist möglich. Paare und Mehrfachläufe sind keine unabhängigen neuen Türtypen.
Die Regelmischung ist künstlich; daraus folgt keine Leistung in fremden Welten.

Prüfung: Am Ende alle 2^n Belegungen ohne Lernen, Auszählung vorher nie
gestellter Fragen separat. Für jeden Startzustand den kürzesten Öffnungsplan
an der wirklichen Tür prüfen. Alle möglichen Startzustände, auch offene.
Diese Prüfungen erhält der Lerner nicht zurück. Vollständige Identifikation
bei passender Regelklasse ist eine Funktionsprüfung, kein überraschender Befund.

## G7b · Eine Bedingung gezielt vergessen

Nur aus der vollständig erlernten Regel im aktiven Zweig. Immer offene Türen
haben keine Bedingung zum Löschen und entfallen. Pro Lauf eine gleichverteilt
gezogene notwendige Bedingung auf EGAL setzen. Alle früheren Beobachtungen,
Kandidaten, Modellzustände und Löschmarkierungen aus dem Lerner entfernen.
Die intakte Kopie dient ausschließlich dem Vergleich. Das beschädigte Modell
erhält weder die Nummer noch den Sollwert der gelöschten Bedingung.

Vergleiche die falschen Öffnungszusagen vor/nach Löschung für sämtliche
Belegungen. Dann darf das beschädigte Modell zufällig gewählte Belegungen,
die es selbst für offen hält, ohne Wiederholung prüfen, bis eine fehlschlägt.
Jede Prüfung zählt. Die erste Gegenbeobachtung löst die Korrektur aus.
Zwei Lerner erhalten dieselben frischen Prüfungen (inklusive Fehlversuch):
A behält die verbliebenen Bedingungen als fest und darf weitere ergänzen,
B vergisst das komplette Regelwissen. Beide wählen danach gezielt mit
derselben Prioritätenliste, ohne Rückmeldung aus der Prüfung aller Belegungen.
Hauptmaß: zusätzliche Anfragen ab Entdeckung bis zur eindeutigen Regel.
Berichte auch Prüfungen bis zum Fehler und Kosten ab Gedächtnisverlust.
Falls kein Vorteil entsteht, hat das Restwissen hier keinen messbaren Nutzen.
A profitiert von der vorgegebenen Annahme, dass keine erhaltene Bedingung falsch
ist. Das ist keine allgemeine Fehlerdiagnose. Keine spontanen Gedächtnislücken.

## G7c · Gegenbeispiel außerhalb der eingebauten Regelsprache

Zwei Schalter, Tür öffnet bei genau einem Schalter AN. Erst 00, 10 und 11
zeigen. Dann 01 als unabhängige Kontrolle, auch wenn Genesis schon sicher ist.
Erwartung: eine vermeintlich eindeutige Lösung nach drei Fällen, falsche
Vorhersage beim vierten und anschließend ein gemeldeter Widerspruch. Das
ist ein konstruierter Grenzfall, kein weiterer zufälliger Leistungswert.
Die erfolgreiche Regelbildung im kleinen Labor bedeutet weder, dass Genesis
diese Sprache selbst erfunden hat, noch dass es beliebige Ziele entwickeln kann.
