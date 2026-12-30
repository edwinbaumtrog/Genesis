# G11 · Erkennen oder noch einmal lernen? Plan vor dem ersten Lauf

Lokale Festlegung für 0.10.0, keine externe Präregistrierung. 0.9/G10 bleibt
unangetastet. Die Ergebnisse von G10, seine zwei Regelfamilien, Vorzeichen und
Extremwerte sind bekannt. Das ist eine Fortsetzung, keine unabhängige Bestätigung.

## Aufgabe und Vorhersage

A: Bei Blau lohnt sich Prüfen häufiger, bei Orange seltener. B: umgekehrt.
Die ersten 600+600 Episoden, die Kosten (Umlegen 1, Prüfung 0,30), Lernrate 0,05,
erzwungene Prüfung mit Wahrscheinlichkeit 0,10, Startwerte und Trennung der
Türen nach Regel sind exakt G10. Alle 32 Startwerte 91000–91031. Keine Auswahl
gelungener Verläufe. Bei 600 und 1200 wird der Zustand auf Platte gespeichert
und von dort neu geladen. Erwartung: Die beiden aktuellen Werte allein reichen
nicht zum sofortigen Abruf von A. Ein zusätzliches Archiv könnte A schneller
wieder nutzbar machen, aber auch schaden, wenn die Welt gar nicht zurückkehrt.

Nach 1200 wird derselbe Zustand dreimal unabhängig fortgesetzt, je 600 Episoden:
Rückkehr A, B unverändert und neue Mischung C (beide Farben häufig offen).
Je Startwert in allen drei Zweigen derselbe neue Zufallsstart 100000 + Startwert.
Kein Neuversuch nach Sichtung der Kosten. Es werden identische Lernende samt
laufender Evidenz kopiert, nicht mit Wissen über den Wechsel neu initialisiert.

## Mechanismus und Kontrollen

* Basis: 0.9, nur zwei laufende Werte. Keine Rückmeldung zur Frage ohne bezahlten Test.
* Archiv: einmal bei Schritt 500 (nicht genau an der Grenze) eine unveränderliche
  Kopie beider Werte ablegen. Keine weiteren Kopien. Ab dann von jedem bezahlten
  Test den Nettovorteil g = 0 oder 1 minus 0,30 empfangen. Vor der Wertänderung
  Evidenz S = max(0, S + (g−live)² − (g−alt)² − 0,05). Falls S ≥ 1,50:
  nach diesem Test die Momentaufnahme als aktiven Zustand wiederherstellen.
  Keine rückwirkende Änderung der gewählten Handlung. Höchstens ein Abruf pro Leben.
  S wird weder beim Laden noch beim Weltwechsel zurückgesetzt.
* Reset: gleicher Detektor und gleiche gespeicherte Vergleichswerte. Statt
  Wiederherstellung beim Signal zwei Nullen einsetzen. Isoliert den Nutzen des
  Inhalts gegenüber einem Neustart nach exakt demselben Signal.
* Umkehr: gleicher Detektor, aber beim Signal nur die laufenden Werte vertauschen.
  Prüft, ob die kleine Aufgabe eine viel einfachere Lösung zulässt. Ein Gleichstand
  ist kein Beleg dafür, dass ein Archiv notwendig ist.
* Kaltstart zum Vergleich: zwei Nullen erst am Beginn des dritten Abschnitts.
  Dieser Vergleich hat einen künstlichen Neustarthinweis, die vier anderen nicht.

Der Detektor bekommt nur die Farbe und das Ergebnis eines tatsächlich bezahlten
Tests. Kein Zugang zu Phase, Zielregel, Uhrzeit des Wechsels oder Prüfregeln.
Die Speicherzeit 500 und der Vergleich sind von uns vorgegeben. Alle Strategien
sehen je Trainingsfolge dieselben Türen und Erkundungsimpulse. Die Aktion
bestimmt, ob sie eine Antwort erhalten. Das Archiv ist kein selbst entstandener
Speicher. Keine nachträgliche Auswahl einer günstigeren Schwelle.

## Auswertung

Primär: tatsächlich bezahlte mittlere Kosten der ersten 100 Rückkehr-Episoden
inklusive Erkundung. Differenz gepaart über Starts, positive Einsparung = Kontrolle
minus Archiv. Zeige Mittelwert und Zahl strikter Vorteile. Vorteil durch Archivinhalt
nur, falls die Kosten dabei im Mittel sowohl unter Basis als auch unter Reset liegen.
Frühe Abrufe (vor Ende von B) bleiben enthalten. Zusätzlich: direkte Entscheidungen
ohne neue Erfahrungen, exakte eingefrorene Testkosten auf den G10-Prüftüren
(bei 0, 10, 25, 50, 100, 200 und 600), Trainingskosten über 600, Abrufzeit,
Fehlabrufe in B und C separat. Nullpunkt ist jeweils vor dem ersten neuen Test.
Zeit bis die passende Entscheidung für beide Farben 50 Schritte am Stück gilt:
erster Schritt eines solchen Intervalls, sonst nicht erreicht; keine Mittelwertbildung
nur über Erfolge. 50 richtige aufeinanderfolgende Messpunkte sind kein Beleg für
dauerhafte Stabilität. Protokolliere auch, was die alte Kopie für sich allein
bei Rückkehr getan hätte, ohne ihr Ergebnis dem Lerner zu zeigen.

Keine Online-Updates aus dem Test. Gleiche Testverteilung wie G10. Explorativ,
keine Signifikanzversprechen: getrennte Welten mit denselben Familien, 32 gepaarte
Zufallsfolgen. Die Fachdateien müssen bei serieller und paralleler Ausführung
übereinstimmen. Ein einzelner Agent bleibt zeitlich geordnet. Kein Netzverkehr,
keine Änderung eigener Programme, keine Aussagen über Erleben.
