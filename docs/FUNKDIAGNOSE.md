# Funktaster prüfen und Fernbedienungen verwalten

Unter **Administration → Funktaster** stehen aufklappbare Bereiche für
Fernbedienungen, Empfangsdiagnose, Sendetests und weitere Sender bereit. Sie stehen lokal am Pi und über die gekoppelte Online-App zur Verfügung.
Für alle Bereiche ist eine Admin-Anmeldung erforderlich.

## Fernbedienungen und Buzzer

**Projektstand vom 7. Dezember 2026:** Die eingesetzten Buzzer sind laut Betreiber mit aktueller Hardware und Firmware getestet. Die vorhandene HOLD-Sperre und der Funkfilter bleiben unverändert. Die [einstellbare Sperrzeit je Buzzer im Admin-Menü](BUZZER-DISZIPLINWECHSEL.md) ist ab Version 2.21.32 verfügbar. Sie ist kein Diagnosefilter.

1. Unter **Fernbedienungen und Buzzer** einen Namen eingeben, zum Beispiel
   „Trainer“, und **Fernbedienung anlegen** wählen.
2. Bei jeder zugehörigen Taste diese Fernbedienung auswählen und **Speichern**
   drücken. Vier Tasten einer Trainerfernbedienung können unterschiedliche
   Funktionen haben; die Anzahl der Tasten ist nicht auf vier begrenzt.
3. Einzelne Bahnbuzzer behalten die Auswahl **Einzelner Buzzer**. Jede Taste
   hat weiterhin ihren eigenen Namen, Funkcode und ihre Bahn- oder Trainerfunktion.
4. Eine Taste lässt sich durch eine andere Auswahl verschieben. **Gruppe auflösen**
   entfernt nur die Zusammenfassung; die Tasten und ihre Funktionen bleiben bestehen.

Neue Sender weiterhin mit **Sender anlernen** erfassen. Eine Gruppierung ändert
weder die Firmware noch den Funkcode. Bestehende Zuordnungen bleiben beim Update erhalten.

Ab 2.20.13 bleibt die gespeicherte Fernbedienungszuordnung auch beim erneuten
Öffnen korrekt sichtbar, wenn die Fernbedienungsliste langsamer geladen wird als
die Tasten. Währenddessen erscheint kurz „Fernbedienung wird geladen …“.
Bereits gespeicherte Zuordnungen müssen nicht erneut angelegt werden.

## Empfang live

Ab **2.20.27** werden auch bei durchgehendem Rauschen ohne Empfangspause
begrenzte Fragmente veröffentlicht: Nach 2.048 Impulsen erscheint eine ausdrücklich
unvollständige, nicht sendbare Aufzeichnung. Der Empfang läuft unmittelbar weiter.
Die normale Auswahl **Relevante Signale** blendet solche Fragmente aus. Eine leere
Liste bedeutet deshalb nicht automatisch, dass der Empfänger nichts empfängt:
Der Hinweis nennt ausgeblendete Aufzeichnungen; die Statuszeile zeigt geladene
Einträge und Impulse der gerade laufenden Aufnahme. Zum Prüfen **Alle Rohereignisse
ohne Ignorierliste**, **Rauschen** oder **Unvollständig** auswählen.

Fernbedienungsgruppen, einzelne Buzzer und ihre Einstellformulare sind zunächst
eingeklappt. Zum Bearbeiten erst die Gruppe und dann den gewünschten Buzzer öffnen.
Bewusst geöffnete Bereiche und ungespeicherte Eingaben bleiben beim Aktualisieren
der Liste innerhalb der laufenden Bedienseite erhalten.

Ab **2.20.26** unterscheidet die passive Diagnose **Rauschen**, **Unvollständig**,
**Unbekanntes Signal**, **Signalkandidat** und **Verifiziert**. Weniger als acht
Impulse gelten als Rauschen. Die normale Ansicht zeigt bekannte Tasten immer;
andere Aufzeichnungen mit weniger als 24 Impulsen, unvollständige Aufzeichnungen
und Messwerte unter −94 dBm bleiben über die Rohansicht und Filter erreichbar.
Diese Startwerte betreffen ausschließlich die Anzeige, niemals die Buzzer-Auswertung.

EV1527 wird in der Diagnose zusätzlich auf Synchronisation, 24 Datenbits und
kurze/lange Impulse im Verhältnis 1:3 mit 30 Prozent Toleranz geprüft. Ein
vollständiges Telegramm ist ein Kandidat; drei übereinstimmende vollständige
Telegramme innerhalb einer Aufzeichnung bestätigen es. DIAMEX nutzt seine
Prüfsumme. Das ist eine technische Plausibilitätsprüfung, keine Authentifizierung
eines Senders. Die Anwendung wartet für einen Tastendruck nicht auf diese Bewertung.

Die normale Ansicht fasst unmittelbar aufeinanderfolgende gleichartige
Aufzeichnungen innerhalb von 300 ms zusammen. Die Rohansicht enthält weiterhin
jeden Eintrag. Drei gleichartige Sendeblöcke mit ähnlichen Abständen (20 Prozent
Toleranz, mindestens eine Sekunde) erscheinen als mögliches periodisches Muster.
Das beweist weder einen bestimmten Sensor noch eine Störquelle.

Die Details nennen Decoder-Version, vollständige Telegramme, Wiederholungszahl
und Aufnahmeende: Ruhegrenze von 20 ms, Empfangsprofilwechsel, Sendebeginn oder
Impulsgrenze. Der Puffer bleibt auf 200 Einträge mit je 2.048 Impulsen begrenzt.
Eine Länge von etwa 121 Impulsen ist daher allein kein Beleg für einen vollen Puffer.
Abgeschnittene EV1527-Kennungen werden nur als unbestätigte Decoderkennung gezeigt.
Rauschen, reine Fingerabdrücke und Aufzeichnungen ohne erkanntes vollständiges
Telegramm erhalten keine Sendefreigabe; alte gespeicherte Aufzeichnungen werden
vor dem Senden erneut geprüft. Ein einzelner plausibler Festcode bleibt ein
Kandidat; wechselnde Codes sind damit nicht zuverlässig reproduzierbar.

**Diagnose exportieren** lädt die Rohimpulse der aktuell erfassten Einträge nach.
Inzwischen überlaufene oder gelöschte Einträge werden unter `missing_pulse_ids`
aufgeführt. Empfang und Tastenverarbeitung laufen währenddessen weiter.

**Empfangsverlauf leeren** funktioniert ab 2.20.26 auch über die Cloud. Alte
Cloud-Anfragen mit einer leeren JSON-Liste bleiben kompatibel; andere falsche
Parameter werden mit HTTP 422 abgewiesen. Einzellöschung und Leeren ändern die
Verlaufskennung, sodass andere Bediengeräte ihre Ansicht neu einlesen. Neue
Signale dürfen unmittelbar wieder erscheinen. Tasten, Gruppen, Ignorierliste
und gespeicherte Aufzeichnungen bleiben erhalten; es gibt keine Datenbankmigration.

Die Softwareprüfungen ersetzen keinen Reichweiten- und Gegenempfangstest am
installierten Pi. Aus der vorliegenden Zusammenfassung allein lassen sich die
behaupteten Häufigkeiten im ursprünglichen Export nicht unabhängig bestätigen.

**Empfang live** öffnen und den gewünschten Taster einmal drücken. Die neueste
Aufzeichnung steht oben. Die Tabelle zeigt die Zeit, erkannte Taste, Fernbedienung,
Protokoll, Kennung, Signalstärke, erfasste Dauer und das Ergebnis der Verarbeitung.

- **dBm:** stärkster zeitnah erfasster Signalstärkewert innerhalb der Aufzeichnung.
  Ein weniger negativer Wert bedeutet ein stärkeres Empfangssignal. Fehlt ein
  zuordenbarer Messwert, steht dort **nicht erfasst**. Das ist keine Reichweitengarantie.
- **MHz:** eingestellte Empfangsfrequenz, normalerweise **433,92 MHz**. Das Gerät
  ermittelt damit nicht die genaue Sendefrequenz eines unbekannten Senders.
- **Dauer:** aufgezeichneter Abschnitt einschließlich erfasster Pausen. Er ist
  nicht automatisch identisch mit der Zeit, die der Knopf gedrückt gehalten wurde.
- **Code und Telegramminhalt:** erkannte Kennung beziehungsweise auslesbare
  Telegrammbytes. Ein **Fingerabdruck** ist nur ein Vergleichswert für ein unbekanntes
  Impulsmuster und kein entschlüsselter Telegramminhalt.
- **Verarbeitung:** eine erkannte Wiederholung löst nicht nochmals dieselbe Aktion
  aus. „Von der Anwendung angenommen“ bestätigt die Übergabe; die Wirkung hängt
  zusätzlich vom aktuellen Training, Spiel oder Quiz ab.

Mit **Details** den Impulsverlauf, Pegel und Impulszeiten in Mikrosekunden sowie
die Prüfsummenprüfung ansehen. Nicht jedes Funkprotokoll enthält eine Prüfsumme.
Die Filter zeigen bekannte Tasten, unbekannte Signale oder Fehler.

**Ansicht pausieren** hält ausschließlich die Darstellung an. Der Empfang und die
Bedienung laufen weiter. **Diagnose exportieren** speichert die aktuell gelisteten
Messwerte und Ergebnisse als JSON-Datei auf dem Bediengerät.

Der Verlauf ist flüchtig: höchstens 200 Aufzeichnungen mit jeweils 2.048 Impulsen.
Ältere Einträge werden ersetzt; Lücken und abgeschnittene Aufzeichnungen werden
angezeigt. Nach einem Funkdienst-Neustart beginnt ein neuer Verlauf. In der Cloud
kann die Anzeige verzögert sein. Zeitstempel und Verbindungsmeldung beachten;
alte Daten gelten nicht als aktueller Empfangsnachweis.

## Weitere Sender & Sensoren (experimentell)

Unter **Administration → Funktaster → Weitere Sender & Sensoren** ist die Zusatzsuche
zunächst eingeklappt und **ausgeschaltet**. Mit **Suche starten** wird passiv auf
der bisherigen Empfänger-Konfiguration **433,92 MHz ASK/OOK** nach zusätzlichen
Sendern gesucht. Der CC1101 bleibt vollständig unter Kontrolle des bestehenden
Funkdienstes. Weder SPI/GPIO noch Frequenz, Empfangsprofil, Sendesperren oder
Buzzerpriorität werden verändert.

Die Zusatzsuche lässt sich nur beginnen, wenn kein Training (auch nicht pausiert),
Lernmodus, Quiz oder Spiel geladen ist. Beim Start solcher Anwendungen wird die
Suche automatisch gestoppt. Ein erneuter Start muss ausdrücklich erfolgen.
**Suche stoppen** beendet die Erkennung auch im eingeschalteten Empfangsbetrieb.
Beim Neustart des Funkdienstes beginnt sie immer ausgeschaltet.

Ab **2.20.41** richten Neuinstallation und signiertes Update den Offline-Decoder
**rtl_433** ein und prüfen seine Dateieingabe mit einem synthetischen Testsignal.
Dafür benötigt der Pi beim Update Zugang zu den Betriebssystem-Paketquellen.
Der Test bestätigt keinen tatsächlichen Sensor-Empfang. Fehlt der Decoder,
zeigt die Verwaltung **rtl_433 fehlt**. Die bestehende Funkfunktion benötigt es
nicht. Der Decoder verarbeitet ausschließlich zeitlich begrenzte, synthetische
AM-Dateien aus passiven OOK-Aufnahmen. Dies ist **kein SDR-I/Q-Empfang**;
Dateiformat und Protokollunterstützung müssen mit der tatsächlich installierten
rtl_433-Version sowie einem realen Sender geprüft werden. 868 MHz und FSK sind
hier **nicht** verfügbar. Fehlende Ergebnisse beweisen nicht, dass kein Sensor
in Reichweite ist.

Temperatur und relative Luftfeuchtigkeit werden nach Modell, Senderkennung und
Kanal getrennt angezeigt, sobald mindestens **zwei voneinander getrennte und
plausible Empfänge** vorliegen. Telegrammwiederholungen innerhalb desselben
kurzen Funkbursts zählen nicht mehrfach. Messungen älter als **zehn Minuten**
werden als **veraltet** behandelt und nicht als aktuelle Werte ausgegeben.
Bei nicht unterstützten Signalen zeigt die Oberfläche **Noch nicht unterstützt**
und bietet für die Administration einen temporären Rohdatenexport an.

Die Warteschlange umfasst höchstens zwölf Aufnahmen, die Liste 64 Sender. Pro
Aufnahme gelten 2.048 Impulse, 500 ms Signaldauer und vier Sekunden Decoderzeit.
Überläufe und Analysefehler werden angezeigt. Ab 2.20.42 zählen ungeeignete
Impulsfolgen als verworfen; sie erzeugen keine Decoder-Störungsmeldung. Die Frischeprüfung bezieht sich auf
den Empfangszeitpunkt, nicht auf das Ende einer verzögerten Analyse. Aufgeklappte
Karten und eingegebene Namen bleiben bei Aktualisierungen erhalten; auch im
Fehlerzustand lässt sich eine laufende Suche stoppen.

Namen bekannter Sender bleiben im Pi-Datenbestand gespeichert und sind Teil der
normalen Trainingsanzeige-Sicherung. Rohaufnahmen und Messwertverläufe werden
nicht dauerhaft archiviert. Bei maximal 64 Senderkandidaten können ältere,
noch nicht benannte Signale aus dem flüchtigen Verlauf verschwinden. Die Anzeige
ist ausschließlich für angemeldete Administratoren lokal sowie in der gekoppelten
Online-App verfügbar. Es gibt **keine öffentliche Wetter-API** und derzeit auch
keine Wetteranzeige auf dem Hallenfernseher.

Als Fernbedienung erkannte EV1527-/DIAMEX-Signale können mit dem **bestehenden
Anlernverfahren** ausdrücklich einer Funktion und gegebenenfalls einer
Fernbedienungsgruppe zugeordnet werden. Ein unbekannter Fingerabdruck ist
kein nachgewiesener Tastencode und kein freigegebener Wiedergabecode.

**Hardwareabnahme:** Vor einem Produktivupdate den ersten, schnellen und
parallelen Druck aller Buzzer prüfen, die Suche bei laufendem Training/Lernen/Quiz
auf Startverweigerung testen und das Stoppen beim Programmstart kontrollieren.
Ohne diese Abnahme sowie Prüfung des Offline-Decoders darf kein erfolgreicher
Sensor-Empfang behauptet werden.

## Signal senden

Training, Lernen, Quiz und Spiele zuerst beenden. Ein pausiertes oder nur geladenes
Training zählt weiterhin als aktiv. Die Sperre gilt auch für den bisherigen
Lernsender zum Vorbereiten einer Universalfernbedienung.

### Ein empfangenes Signal wiederholen

1. In **Empfang live → Details** eine vollständige, sendbare Aufzeichnung benennen
   und **Aufzeichnung speichern** wählen.
2. **Signal senden** öffnen, **Gespeicherte Aufzeichnung wiederholen** wählen und
   die gewünschte Aufzeichnung auswählen.
3. Frequenz und Wiedergabeeinstellung prüfen und **Ausgewähltes Signal senden** drücken.

Die Wiederholung unterstützt geeignete OOK-Impulsfolgen im bestehenden Bereich
433,05 bis 434,79 MHz. Abgeschnittene Aufzeichnungen, beschädigte Prüfsummen,
ungültige Impulszeiten und zu große Aufzeichnungen können nicht gesendet werden.
Wechselnde und verschlüsselte Codes lassen sich durch eine Aufnahme nicht
zuverlässig nachbilden. Ein empfangenes DIAMEX2-Telegramm enthält außerdem eine
Ereigniskennung: Seine Wiederholung ist kein neu erzeugter Tastendruck.

### Einen Tastencode eingeben

**EV1527-Tastencode eingeben** wählen und sechs Hex-Zeichen zwischen **100000** und
**FFFFFF** eintragen, beispielsweise **A1B2C3**. Das Feld erzeugt ausschließlich ein
EV1527-Signal; andere Protokolle werden dadurch nicht automatisch unterstützt.

Standardmäßig wird einmal gesendet. **Zeitlich begrenzt wiederholen** erlaubt eine
Sendedauer bis zwölf Sekunden. Danach gilt eine Sendepause von zehn Sekunden.
**Senden abbrechen** beendet einen laufenden Auftrag. Während des Sendens kann der
Funkbaustein keine Buzzer empfangen. Anschließend schaltet er automatisch zurück;
die Oberfläche zeigt Empfangsbereitschaft oder eine Störung an. Nach unklarer
Verbindungsunterbrechung bleibt der Start einer Anwendung kurz gesperrt, bis der
maximale mögliche Sendezeitraum abgelaufen ist.

Cloud-Sendebefehle verfallen nach fünf Sekunden und werden nicht automatisch
wiederholt. Eine verlorene Bestätigung ist kein Anlass für eine automatische
erneute Sendung. Ein angenommener Sendeauftrag bestätigt keinen Gegenempfang:
Diesen immer am vorgesehenen Empfangsgerät prüfen.

## Sicherung und Prüfung am Standort

Fernbedienungsgruppen, Tasten und gespeicherte Aufzeichnungen sind Bestandteil der
vollständigen privaten Pi-Sicherung nach [Wiederherstellung](WIEDERHERSTELLUNG.md).
Der flüchtige Diagnoseverlauf und laufende Sendeaufträge werden nicht wieder aktiviert.
Der normale Trainings-JSON-Export ersetzt diese vollständige Gerätesicherung nicht.

Am tatsächlichen Standort jede Taste einzeln, mehrmals schnell und während einer
Quizfrage testen – insbesondere den ersten Druck des roten Buzzers. Dabei die
Diagnose öffnen und Ergebnis sowie sichtbare Reaktion vergleichen. Anschließend
den Gegenempfang eines Testsignals und die Rückkehr zum Buzzerempfang prüfen.
Diese Hardwareprüfungen erst nach Durchführung in der [Abnahmeliste](ABNAHME.md) bestätigen.

## Mobile Ansicht und Aufräumen ab 2.20.7

Empfangseinträge, Fernbedienungen und Buzzer lassen sich aufklappen. Einträge
können einzeln gelöscht oder mit „Empfangsverlauf leeren“ für alle Bediengeräte
entfernt werden. Neue Signale werden weiterhin empfangen. Gespeicherte
Aufzeichnungen werden separat gelöscht; Tasten und Trainings bleiben erhalten.

Eindeutig erkannte unbekannte Codes lassen sich ignorieren und unter
„Ignorierte Signale verwalten“ wieder zulassen. Zugeordnete Tasten sind geschützt.
Ignorierte Codes werden standardmäßig ausgeblendet, bleiben aber über den Filter
sichtbar. Die Ignorierliste gehört zur privaten Datenbanksicherung. Eine Sperre
unterdrückt Softwareaktionen; sie beseitigt keine physische Funkstörung.
