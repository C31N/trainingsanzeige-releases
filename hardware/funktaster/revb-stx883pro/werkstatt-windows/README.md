# Windows Buzzer-Werkstatt · Wasserfreunde Dalum

Die Werkstatt verbindet die bestehenden B0.10-S2 / B0.11 Projektunterlagen mit sicherer Programmierung und Empfangsprüfung für DIAMEX-V2-N9.1-Sender. B0.11 ist eine separate Fertigungsrevision; die gleiche Firmware ist per offizieller Prüfsumme bestätigt, die reale Musterabnahme muss dennoch für die konkrete Platine erfolgen.

## Windows starten

**Fertiges Windows-Paket:** Den gesamten Ordner entpacken und Buzzer-Werkstatt.exe öffnen. Keine Python-Installation, keine Arduino-Installation und keine externen Programmpfade für die gebündelten Werkzeuge nötig. Der PC benötigt weiterhin die passenden USB-Gerätetreiber (falls Windows diese nicht schon eingerichtet hat). Nicht nur die EXE kopieren: _internal, firmware, project-data und tools gehören zum Programm.

- tools/HackRF: Empfangstool und benötigte DLLs
- tools/pymcuprog: eigenständiges Microchip-UPDI-Werkzeug inklusive Python-Laufzeit und Abhängigkeiten
- tools/AVRDUDE/bin und etc: DIAMEX-Programmierwerkzeug und passende Konfiguration
- Werkzeuge & Pfade zeigt die automatisch aus dem tatsächlichen Programmordner gebildeten Pfade; ein anderer Ablageort des gesamten Ordners funktioniert ebenso.

**Quellversion:** Python 3.12 mit Tk, Setup-Werkstatt.cmd für Python-Abhängigkeiten; Prepare-Tools.ps1 erstellt den lokalen Werkzeugordner aus vorhandenen, autorisierten Tool-Installationen. Prüfsummen mit verify_tools.py prüfen. Build-EXE.cmd erstellt die portable Version. Die Binärwerkzeuge werden lokal gebündelt, nicht in den Quellbranch hochgeladen.

### Funkprüfung

- HackRF mit passiver Antenne anschließen. **Live starten** startet einen reinen Empfangsprozess (2 MS/s, 434,100 MHz Empfangsmitte, RF-Amp und Antennenspeisung aus). Keine Sendefunktion vorhanden.
- Im Prüfplan IDs 1–9 auswählen, erwartete Drücke pro ID setzen, **Neue Prüfung** anklicken. Einzel- und Gruppenprüfungen möglich. Jede neue Live-Aufnahme und jede IQ-Datei startet die Zähler neu; der gewählte Prüfplan bleibt erhalten. Dann Geräte betätigen.
- Das große Signaldiagramm zeigt die tatsächliche relative Leistung als 50-µs-Peak-Hüllkurve über der Aufnahmezeit und darunter für jede beobachtete/gewählte ID eine eigene farbige Spur. Gültige CRC-Telegramme sind als Striche markiert; erste Wiederholungen zusätzlich als Punkt. Zeitfenster Gesamt (bis 120 s), 5 s, 1 s, 0,2 s, 50 ms oder 10 ms und Schieberegler zur Navigation; Klick nahe einem Telegramm zeigt seinen Zeitpunkt, ID und Wiederholung. Dies ist keine Messung der exakten mechanischen Kontaktgleichzeitigkeit. Die ID-Tabelle ist per Schaltfläche einblendbar.
- Nur DIAMEX-V2-Frames mit gültiger CRC und zulässiger ID werden gezählt. Vier Wiederholungen pro physischem Ereignis sind vorgesehen; Duplikate aus der überlappenden Auswertung werden nicht doppelt gezählt. Status **Alle Drücke erkannt** bei fehlenden Wiederholungen ausdrücklich von **Vollständig** unterscheiden. Keine kalibrierte Sendeleistungsmessung.
- **IQ-Datei auswerten** spielt vorhandene HackRF I/Q-Dateien im selben Streamingdecoder ab (2 MS/s, 8-Bit komplex, 434,100 MHz Capture-Mitte). Keine Hardwareverbindung erforderlich. **Prüfbericht speichern** speichert JSON mit Zeitstempeln, Einzel-IDs, Wiederholungen, Soll und Ist sowie den tatsächlichen Aufnahme-/Abschlussstatus. Ein gestoppter oder fehlgeschlagener Lauf gilt nicht als vollständige Dateiauswertung.
- Vorherige Tests Buzzer 2 und 3: je einzeln 3/3 Drücke, 12/12 CRC-Telegramme. Gemeinsam 6/6 Ereignisse, 19/24 Telegramme (12 ID2, 7 ID3). Diese Aufnahmen wurden mit der neuen Streaminglogik vollständig nachgebildet. Der reale Live-Empfangspfad hat 12 MB von der angeschlossenen Hardware gelesen; vollständige GUI-live-Betätigungsabnahme separat erwünscht.

### Programmierung

**Achtung: Akku abziehen; die jeweils andere Programmierschnittstelle trennen. Keine parallele Versorgung oder 5 V.**

- U1 ATtiny402 über J4 / UPDI Friend auf 3 V: Weiß UPDI, Rot 3V3, Schwarz GND anhand Pin-Nummern. U1-HOLD-Firmware für alle IDs identisch.
- U4 ATtiny13A über J5 / DIAMEX-ISP: geregelte 3,3 V an J5/2, Masse J5/6. Beide Target-Schalter am DIAMEX AUS. Eigene N9-Firmware für ID1–9.
- Die beiden großen Schaltflächen **1 UPDI Friend · J4 · ATtiny402** und **2 DIAMEX ISP · J5 · ATtiny13A** stehen direkt unter Programmierung. Zuerst den tatsächlich angeschlossenen Weg wählen; die Werkstatt sucht den dazugehörigen USB-Adapter und zeigt COM-Port sowie Anschlussbedingungen an. Buzzer-ID, Revision und passenden COM-Port kontrollieren. Nach jedem Wechsel werden beide Bestätigungen zurückgesetzt. **Nur lesen/prüfen** schreibt nichts. **Programmieren & verifizieren** benötigt eine zusätzliche Bestätigung.
- Firmware-SHA-256 wird geprüft; Signatur, Fuses, Flash/EEPROM-Backup werden vor jeder Änderung erfasst. Unbekannte Fuse-Konfiguration, falscher USB-Adapter oder Signatur stoppt den Vorgang. Bereits richtige Firmware wird nicht neu gelöscht. Andere vorhandene Firmware wird nur nach ausdrücklich gewähltem Überschreiben verändert; Sicherung bleibt erhalten.
- Fuse-Ziele U1 BOD 0x56, U4 LFUSE 0x76 / HFUSE 0xFB; alle Werte und Flash werden unabhängig rückgelesen. Lockbits werden nie gesetzt. Bei Verbindungsausfall Gerät/Versorgung prüfen; keine erzwungenen Zugriffe, kein blindes Wiederholen. Erneuter Start prüft zuerst den aktuellen Zustand.
- Pro Programmierlauf eigener Ordner mit lesbaren Logs und result.json. Hardware-Flash wird erst mit vollständigem Rücklesen als verifiziert angezeigt. Die Werkstatt flasht nicht automatisch beim Öffnen, erkennt nicht die physische Beschriftung allein aus dem USB-Port, und kann keine Spannung selbst messen.

### Platinen & Teile

Zwei getrennte lokale Originaldatenordner: B0.10-Bestandsdaten (Anleitung, Gerber/CPL/BOM, natives CAD-Archiv) und B0.11-Fertigung (Schaltplan, Bestückung, Gerber, Stückliste, native KiCad-Dateien), jeweils verifiziert gegen veröffentlichte SHA-256-Listen. Stücklistenübersicht 35 SMD-Positionen, 19 Bauteiltypen; die Stückliste ist in beiden Revisionen gleich, das Layout nicht. Links führen zu den Projektunterlagen. Keine Bestellungen oder Layoutänderungen aus der Werkstatt.

### Abnahme & Protokolle

Die Ansicht füllt sich automatisch aus tatsächlich vorliegenden Programmier-Rücklesenachweisen (U1/U4) und der aktuellen Funkprüfung. Keine Handeingaben für Messwerte, Prüffelder oder Bemerkungen. Fehlende, nicht geprüfte oder widersprüchliche Nachweise bleiben offen. Spannung, Strom, Temperatur, Hallenempfänger, tatsächliche Zeitgenauigkeit und Reichweite werden nicht aus Funkdaten hergeleitet.

**PDF & JSON automatisch speichern** erstellt ein gestaltetes A4-Prüfprotokoll mit den drei Nachweisbereichen, Senderdaten, Signalgraphik und Quellstatus sowie JSON. Das letzte PDF lässt sich direkt öffnen. Eine Betriebsfreigabe wird nicht automatisch erteilt.

## Tests

`venv\Scripts\python.exe -B -m unittest discover -s tests -v`

`venv\Scripts\python.exe -B ui_smoke.py` (keine Hardwarezugriffe).

`venv\Scripts\python.exe -B replay_smoke.py "Pfad-zum-Ordner-mit-den-drei-IQ-Aufnahmen"` (keine Hardwarezugriffe).

`venv\Scripts\python.exe -B live_smoke.py` (nur explizit ausführen, wenn der eigene HackRF angeschlossen ist; drei Sekunden reine RX-Probe, keine automatische Ausführung).

Die nachgewiesenen Programmierläufe Buzzer 2/3 wurden vor Erstellung der Werkstatt mit den gleichen Originalwerkzeugen durchgeführt; der neue Programmier-Workflow ist mit simuliertem Gerät geprüft und muss an der nächsten realen Platine als vollständiger GUI-Workflow abgenommen werden.

## Vergussvergleich (Testkandidat)
Der zusätzliche Reiter nutzt vorhandene IQ-Dateien und eine ausgefüllte Aufbau-JSON; keinerlei neue Geräteaktion. Eine unvollständige oder übersteuerte Aufnahme erhält keine Dämpfungsaussage. Das Ergebnis ist nur eine relative Empfangsmessung. Siehe README-Vergussvergleich.md und SETUP-VORLAGE.json.

Die Signalansicht besitzt eine Spurauswahl für mehr als neun aktive IDs; Pfeile neben dem Zeitregler wechseln die Spurgruppe ohne Verlust von Messdaten. Fehlende Hüllkurvenwerte werden nicht überbrückt. Das Abnahme-PDF enthält bei mehr als neun beobachteten IDs sämtliche Sendergruppen mit identischem Zeitfenster; einzelne isolierte Werte werden sichtbar dargestellt.

Die zusätzlichen Hosttests `tests/test_signal_lanes.py` verwenden für die PDF-Textprüfung auch das Testwerkzeug PyMuPDF. Es wird nicht von der Windows-Anwendung zur Laufzeit benötigt.

Programmiernachweise werden strikt nach gewaehlter Buzzer-ID und U1/U4 getrennt ausgewertet. Fehlerhafte Berichte anderer IDs beeinflussen die Auswahl nicht; unvollstaendige, falsch zugeordnete oder ungueltige Nachweise der gewaehlten ID bleiben offen und werden nicht durch aeltere gueltige Berichte ersetzt. Bekannte andere Platinenrevisionen bleiben getrennt. Nur ein echtes boolesches verified=true mit unveraendertem Firmwarehash, vollstaendigem Flash-Ruecklesen und passenden Fuses gilt als belegt.

### Prüfplan für erweiterte Sender-IDs
Die neun Schnellwahl-Kästchen bleiben erhalten. **Weitere IDs** öffnet eine grafische Mehrfachauswahl (10–255). Abbrechen oder ein ungültiger/leer ausgewählter neuer Plan lässt den vorherigen Plan und seine Messwerte unverändert. Ein gültiger neuer Plan beginnt eine frische Prüfsitzung.

Der Prüfplan und die PDF-/JSON-Ausgabe weisen belegte N9-Slots explizit aus. IDs mit gleicher Slotnummer `(ID−1) modulo 9 + 1` können bei gleichzeitigem Druck kollidieren; für solche Gruppen einzeln prüfen. Das ist eine planbasierte Warnung, keine tatsächlich gemessene Kollision. Auch unterschiedliche Slots beweisen keine mechanische Gleichzeitigkeit. Eine echte Hallenabnahme und kalibrierte Kontaktzeitmessung bleiben separat.

Die Funkprüfung unterscheidet erkannte Drücke und vollständige Wiederholungsgruppen. Ein geplanter Druck gilt nur mit vier verschiedenen CRC-geprüften Wiederholungen als vollständig belegt. Fehlende Wiederholungen bleiben als Abweichung sichtbar, auch wenn alle geplanten Drücke erkannt wurden. Dies ist keine Hallen- oder mechanische Kontaktzeitabnahme.

### Zeitfensterdiagnose (nur lokale IQ-Daten)
Im neuen Reiter **Zeitfenster** je Sender eine Einzel-IQ-Aufnahme mit mindestens drei vollständigen Ereignissen (vier CRC-bestätigte Wiederholungen) und eine gemeinsame Aufnahme auswählen. IDs werden aus der Aufzeichnung erkannt; keine manuelle ID-Eingabe, kein Funkbetrieb und keine Programmierung in diesem Reiter. Die Anzeige zeichnet für jede fehlende Wiederholung ein aus gemessenen Wiederholungsabständen abgeleitetes **erwartetes** Zeitfenster (gestrichelt) und die zeitlich benachbarten CRC-bestätigten Pakete der anderen Sender. Eine zeitliche Überschneidung bedeutet nur einen Kollisionshinweis, keine CRC-Bestätigung oder Senderidentifikation des fehlenden Pakets. Zeitfenster verwenden eine nominale Paketdauer von 25 ms (24 ms konservatives Modell) und ±2 ms Ankertoleranz; genaue individuelle Dauer wird nicht gemessen. Nicht ausreichend belegte oder uneindeutige Referenzen werden abgelehnt oder als ungeklärt ausgewiesen. Vollständig unbekannte Drücke sind nicht rekonstruierbar. Der JSON-Modellnachweis enthält die Prüfsummen ausgewählter Quellen und alle Ergebnisfenster, überschreibt keinen vorhandenen Bericht. Keine Änderung der eigentlichen Funkabnahme, des Sendecodes oder der Firmware. Während eines Hardwarelaufs und einer anderen IQ-Auswertung ist diese Funktion gesperrt.

### Abnahmeprotokolle: unvollstaendige Datei verhindern

JSON und PDF werden einzeln im Protokollordner vorlaeufig geschrieben und
erst nach erfolgreicher Fertigstellung unter dem endgueltigen Namen
veroeffentlicht. Eine vorhandene Protokolldatei wird nicht ueberschrieben.
Schlaegt JSON fehl, wird keine PDF-Erzeugung begonnen. Schlaegt nur die
PDF-Erzeugung fehl, bleibt das erfolgreiche JSON erhalten; ein unvollstaendiges
PDF wird nicht als fertiges Protokoll angeboten. Keine automatische Freigabe.


### IQ-Dateiauswertung: Dateipruefung

Leere, unlesbare, ungerade oder nicht regulaere Dateien werden vor dem Start abgewiesen; die vorherige Sitzung bleibt erhalten. Der Hintergrundleser prueft die Dateigroesse und Metadaten erneut und kennzeichnet eine waehrend der Auswertung veraenderte oder verkuerzte Datei als fehlgeschlagen, nicht vollstaendig. Keine Aussage ueber die Funkqualitaet oder eine sichere Originalherkunft.


### Mehrseitige PDF-Pruefprotokolle

Bei vielen erkannten Sender-IDs wiederholt die PDF-Uebersicht die Tabellenspalten auf jeder Folgeseite. Jede Seite traegt die ausgewaehlte Buzzer-ID, Revision, Erstellungszeit und Seitenzahl. So bleiben auch einzeln gedruckte Seiten nachvollziehbar. Auswertungsdaten und Freigabegrenzen bleiben unveraendert.
