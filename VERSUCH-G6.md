# G6 · Eine Welt vorhersagen (Genesis 0.5)

Lokaler explorativer Plan vor dem Vergleich. Keine externe Präregistrierung.
Ziel: Kann dasselbe kleine Netz aus zwei Kamerabildern und zwei eigenen
Kamerabefehlen den nächsten Bildpunkt lernen, ohne ein Aufgabenlabel, eine
Raumnummer oder eine Belohnung? Was passiert beim Wechsel der Bewegungsart?

## Welt und eingebaute Hilfen

9 × 9 Pixel, periodische Ränder, genau ein Licht. Kamera und Objekt bewegen
sich je höchstens ein Feld horizontal oder vertikal, die Kamera darf stehen.
Ein Bild ist ein Feld mit +1 (blau) oder −1 (orange), sonst 0. Blau gleitet
geradeaus, Orange dreht nach jedem Schritt im Uhrzeigersinn ab. Farbe und
Verhalten sind im Versuch gekoppelt. Die Position der Kamera ist intern in der
Welt; Genesis bekommt keine Koordinaten, Geschwindigkeit oder Regeln. Ein
fest programmierter Bewegungssensor vergleicht zwei Bilder über mögliche
Verschiebungen. Der Bildgenerator des Netzes kann das Licht nur um maximal
zwei Felder pro Achse verschieben und ändert seine Farbe nicht. Damit sind
Ortstreue und Objektbestand vorgegeben. Kein allgemeines Sehen.

Nach je 24 Vorhersagen kommt ein neues Licht mit zufälliger Position und
Richtung. Zu Beginn jeder solchen Folge zwei Bilder bei ruhender Kamera,
dann die erste Vorhersage. Kamera, Netz und Reservoir bleiben erhalten.
Entwicklungsversuch mit nur einem geraden Flug (Seed 3): 25/100 Fälle
nach 2.400 Schritten; die anderen drei Richtungen kamen nie im Training vor.
Angepasst vor dem gepaarten Lauf, also explorativ. 2.400 Vorhersagen
geradeaus und 2.400 mit Richtungswechsel. Abwechselnde Phasen im Dauerbetrieb.
Der Wechsel liegt vor der Entscheidung: das aktuelle Licht hat schon die neue
Farbe. Wie bei allen anderen neuen Lichtern beginnt ein neues Bildpaar. Das Netz erfährt den
Befehl der vorigen Bewegung und den aktuellen Befehl, keine Rückmeldung vor
der Vorhersage. Die nächste Beobachtung ist selbst das Lernziel.
Vorhersage vor Update; kein Zugriff auf zukünftige Frames oder den Test.
Die Erkundungsstrategie ist Zufall, nicht gelernt. Sie wiederholt keine
Nicht-Null-Aktion direkt. Zufallsquellen für Welt, Politik und Übung trennen.

## Auswertung

Paarung über 12 neue Seeds ab 551700 bei identischer Umwelt und gleichen
Startgewichten pro Seed. Entwicklungsstarts separat. Kein Aussuchen der
besten Gewichte. Hauptmaß: Anteil exakt richtiger nächster Positionen bei
festen Gewichten. Teste pro Regel alle 4 Richtungen × 25 Befehlspaare und
behandle die 16 Fälle mit zweimal derselben Bewegung gesondert (Transfer).
Die übrigen 84 Fälle sind bekannte Kombinationstypen, keine unbekannte
Weltphysik. Getrennte Prüfabläufe, keine Gewichtsänderungen. Ein Speicher
für Episoden wird beim Test nicht gelesen. Zusätzliche Kontrollen: unverändertes
Bild, Fortschreiben der letzten Bildbewegung, separat trainiertes Netz ohne
beide Aktionssignale. Die 81 Positionen werden nicht als 81 unabhängige
Versuchswiederholungen gewertet: die Architektur ist verschiebungsäquivariant.

Vergleich vier Zweige mit der identischen Geschichte am Ende von A (alle mit
demselben Replay in A; erst der erste Schritt in B unterscheidet die Zweige):
(1) gleich groß, Wiederholung des aktuellen Schritts; (2) gleich groß, Replay;
(3) acht weitere verborgene Einheiten, aktuelle Wiederholung; (4) acht weitere
Einheiten, Replay. Zusätzlich eine aktionsblinde Kontrolle mit Replay.
Jeder vierte Schritt eine Zusatzübung. Für Replay nach dem Wechsel: gleichmäßig
aus höchstens 128 tatsächlich vorangegangenen, nach dem Reservoirverfahren
gewählten Beispielen. Das ist externer Zugriff beim Training, kein Nachweis
eines selbst entstandenen Langzeitgedächtnisses. Erweiterung einmalig nach
2.400 Schritten durch Aufteilung bestehender Einheiten; kein autonomes Wachstum.
Anzahl Updates angeglichen, nicht Rechenaufwand bei unterschiedlicher Breite.
Die aktionsblinde Kontrolle wird bereits ab Schritt 1 ohne Befehle trainiert.
In einem Entwicklungslauf (3) wurde auch die Variante ohne Replay ab Beginn
ausprobiert. Diese ist wegen der unterschiedlichen Vorgeschichte nicht Teil
des Vergleichs. Der Stand 2400 wird unmittelbar vor der Erweiterung gemessen.

Messzeitpunkte 0, 600, 1200, 2400, 3000, 3600, 4800. Vergleiche am Ende alte
Regel, neue Regel, balanciertes Mittel beider und Transfer. Bericht über
Startwerte, Rohwerte pro Start, gepaarte Differenzen. Kein Beweis für
Verständnis jenseits der Aufgabe, Kausalbegriffe, Bewusstsein oder eine
allgemeine Verbesserung der Lernfähigkeit. Wenn die Bilder ohne Befehle
ebenso gut vorhersagbar sind, ist der behauptete Nutzen des Handlungssignals
nicht belegt. Übertragung kann trotz hoher Leistung im bekannten Teil scheitern.
