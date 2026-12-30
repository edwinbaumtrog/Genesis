# Genesis

**Kann Genesis eine frühere Regel noch kennen und sie trotzdem im falschen Moment anwenden?**

Ein unabhängiges Forschungsprojekt von [Edwin Baumtrog](https://github.com/edwinbaumtrog) · [English](README.md) · [Versuchsprotokolle](docs/EXPERIMENTS.de.md)

## Ein Beispiel zum Ausprobieren

Du stehst vor einer Tür mit einer blauen Lampe. Du weißt, wie du sie öffnen kannst. Das Umlegen des Schalters kostet einen Punkt. Für 0,30 Punkte kannst du vorher prüfen, ob sie schon offen ist. Dann sparst du dir unter Umständen den Schalter.

Genesis bekommt die **Farbe**, aber weder die aktuelle Regel noch den Zeitpunkt eines Wechsels. Nur wenn Genesis für die Prüfung bezahlt, erfährt es, ob sie sich gelohnt hat.

1. Zunächst lohnt sich die Prüfung bei Blau häufiger als bei Orange.
2. Nach 600 Begegnungen vertauscht die Simulation die Zuordnung.
3. Nach weiteren 600 Begegnungen kopieren wir den Lernstand. In einer Welt gilt wieder die erste Regel, in einer zweiten bleibt alles gleich, in einer dritten lohnt sich das Prüfen bei beiden Farben.

Öffne [Genesis-Rueckkehr.html](Genesis-Rueckkehr.html) lokal im Browser. Nimm **Lauf 2**. Nach fünf Begegnungen reaktiviert Genesis die alten Werte. Wähle jetzt **Nichts ändert sich**. Dort ruft dieselbe Variante die Werte nach 230 Begegnungen ab, obwohl die alte Regel gar nicht zurückgekehrt ist. Genau dieser Fehler interessiert mich.

## Was haben wir gemessen?

In **32 von 32 Läufen** hätte die gespeicherte Kopie bei Rückkehr für beide Farben richtig entschieden. Aber Genesis durfte die Kopie nur einmal aktivieren. In **23 Läufen** passierte das zu früh. In den übrigen **9 Läufen** gelang der Abruf innerhalb der ersten 100 Begegnungen nach der Rückkehr.

Im Mittel sanken die Kosten in diesen 100 Begegnungen gegenüber Weiterlernen ohne Archiv um **8,3 %**. Blieb die Regel gleich, stiegen sie leicht. Der Zeitpunkt der Speicherung und der Mechanismus zum Abrufen sind programmiert. Genesis hat diese Mechanismen nicht selbst erfunden.

[Versuchsplan](VERSUCH-G11.md) · [Kontrollversuche und Rohdaten](docs/RESULTS.md) · [Lernregel](genesis/recall.py)

## Mein Ziel

Ich möchte einen Agenten entwickeln, der mit jedem neuen Erlebnis weiterlernt. Mich interessiert, was davon bleibt, wenn man den Prozess beendet, ihn später neu startet und ihm die ursprünglichen Beobachtungen nicht mehr zeigt.

Dafür möchte ich zwei anfangs identische Agenten unterschiedliche Erfahrungen machen lassen. Kann einer später eine Aufgabe lösen, an der der andere scheitert? Kann er vorab erkennen, wann sein Wissen nicht mehr passt? Und kann er durch eine gezielte Frage herausfinden, welche seiner bisherigen Annahmen falsch ist?

Langfristig möchte ich untersuchen, welche Rolle fortlaufendes Lernen, ein Gedächtnis, ein Weltmodell und ein Modell der eigenen Fähigkeiten für mögliches subjektives Erleben spielen könnten. **Die aktuellen Versuche messen Verhalten. Sie liefern keinen Nachweis für Bewusstsein.** Auch wenn ein System von sich behauptet, etwas zu fühlen, wäre das allein kein Beleg.

## Auf dem eigenen Rechner starten

Im Projektordner mit Python (Referenz: CPython 3.13.1), ohne zusätzliche Pakete:

```powershell
python -m genesis.recall_study --workers 4 --report mein-lauf.html
```

Öffne danach `mein-lauf.html`. Für einen neuen Bericht wähle einen neuen Dateinamen. Mit `--workers 1` rechnet ein Prozess, mit `--workers auto` wählt das Programm die Zahl selbst. Parallel laufen unabhängige Lernverläufe, nicht die Erlebnisse eines einzelnen Agenten.

```powershell
python -m unittest discover -s tests -q
python tools/verify_recall.py
```

## Was kommt als Nächstes?

| Frage | Wie ich sie prüfen will |
| :--- | :--- |
| Kann Genesis Wissen mehrfach verwenden? | Dieselbe Regel mehrfach zurückbringen. Auch Welten testen, in denen sie nie wiederkehrt. |
| Ist eine Regel gelernt oder nur ein Beispiel gespeichert? | Neue Kombinationen prüfen und einzelne Bedingungen gezielt ändern. |
| Kann Genesis eigene Fehler vorhersagen? | Vor der Handlung eine Prognose festhalten, danach mit dem tatsächlichen Ergebnis und einem einfachen Vergleichsmodell abgleichen. |
| Bemerkt Genesis eine Änderung der eigenen Fähigkeiten? | Lerner und Selbstbeobachtung getrennt und gemeinsam stören. Eine unveränderte externe Messung dient als Kontrolle, falls die Störung auch das Erkennen der Störung beeinträchtigt. |

Das sind geplante Versuche. Heute arbeitet Genesis in kleinen lokalen Simulationen. Es läuft nicht selbstständig im Hintergrund, surft nicht im Internet und schreibt seinen Programmcode nicht um.

[Weg durch den Code](docs/PROJECT.md) · [Frühere Experimente und Erklärungen](docs/EXPERIMENTS.de.md)
