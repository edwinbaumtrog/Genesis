# G10 · Lohnt sich meine Frage? Festlegung vor dem ersten Lernlauf

Lokaler Plan, keine externe Präregistrierung. Ziel: Lernen einer Abfrageentscheidung
aus den Folgen der eigenen Tests. Kein Beleg für allgemeine Einsicht. Nicht erneut
auf dem G9-Datensatz optimieren. Neue Geschichten derselben Regelklasse wie G8;
die Tabellen sind also nicht neu für das gesamte Forschungsprojekt.

## Versuch

Eine Tür mit vier Schaltern. Der Agent erfährt eine Stellung, die sicher öffnet.
Der Start ist genau einen Schalter davon entfernt; die Tür zeigt nicht, ob sie
jetzt offen ist. Der Agent kann direkt umlegen (Kosten 1) oder die aktuelle
Stellung vorher prüfen (Kosten 0,30). Wenn offen, geht er ohne Schalten durch;
wenn zu, legt er wie geplant einen Schalter um. Jeder Abschluss muss öffnen.

Pro Farbsignal gibt es genau ein lernendes Gewicht. Nullstart; ohne positive
Schätzung direkt handeln. In 10 % der Trainingsfälle wird unabhängig davon
eine Prüfung erzwungen. Nur nach einem tatsächlichen Test gibt es Rückmeldung:
eingesparter Schritt (0/1) minus Prüfpreis. Schätzung mit Lernrate 0,05 zum
beobachteten Wert verschieben. Weder Lernziel noch Kosten entstehen spontan.
Keine Übernahme von Beispielen in die Prüfung. Testentscheidungen ohne
erzwungene Fragen und ohne Anpassung, Gewichte aus JSON neu einlesen.

## Stichprobe

Alle 4-Schalter-Tabellen aus G8, die bei 2 oder 3 bzw. 9 oder 10 Stellungen
öffnen. Sortiert, pro Gruppe gemischt mit Startwert 90091 bzw. 90092; erstes
Viertel abgerundet nur Prüfung, Rest nur Training. Trennung nach ganzer
Wahrheitstabelle, nicht nach Startpunkt. Gleichverteilung erst über Tabellen,
dann über deren offene Stellungen, dann über vier mögliche einzelne Änderungen.
Blau zuerst viele, Orange wenige offene Stellungen. Nach 600 Episoden tauschen
die Farben ihre Bedeutung ohne Ankündigung. Weitere 600 Episoden mit gleichen
Gewichten. 32 unabhängige Zufallsfolgen mit Startwerten 91000 bis 91031.
Kontrolle: genau ein gemeinsamer Lernwert ohne Farbinformation, dieselben
Trainingsaufgaben und Zufallszahlen; außerdem immer bzw. nie prüfen.

## Auswertung

Bei 0, 100, 600, direkt nach dem Wechsel vor neuem Training, nach 100 weiteren
und am Ende: mittlere Kosten unter der obigen Testverteilung, beide Farben gleich
gewichtet. Auswertung exakt über alle reservierten Fälle, keine Zufallsauswahl.
Berichte den Mittelwert über Starts, Anzahl der Starts mit Vorteil und
Frageentscheidungen. Getrennt davon: tatsächlich bezahlte Trainingskosten
einschließlich Exploration. Kein Lernen aus der Auswertung. Primär: niedrigere
mittlere Kosten als die bessere feste Strategie am Ende BEIDER Phasen.
Anpassung: direkt nach Tausch schlechter als direkt vorher, am Ende besser als
sofort nach Tausch. Ein Misserfolg bleibt im Bericht. Wechsel ist absichtlich
stark; kein Nachweis für dauerhafte Generalisierung, kein isolierter Test von
Gedächtnisverlust. Dieselbe Regelmenge pro Testzeitpunkt. Keine Balken aus
Einzelaufgaben als unabhängige Evidenz interpretieren.

Parallelität über vollständige Lerngeschichten. Pro Folge sind Reihenfolge,
Zufallszustand und Lernwerte privat. Der Hauptprozess schreibt die Daten.
Die Fachergebnisse müssen mit einem und mehreren Prozessen identisch sein.
