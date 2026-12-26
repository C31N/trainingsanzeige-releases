# Windows Buzzer-Werkstatt · Wasserfreunde Dalum

Die Werkstatt verbindet die bestehenden B0.10-S2 / B0.11 Projektunterlagen mit sicherer Programmierung und Empfangsprüfung für die neun DIAMEX-V2-N9.1-Sender. B0.11 ist eine separate Fertigungsrevision; die gleiche Firmware ist per offizieller Prüfsumme bestätigt, die reale Musterabnahme muss dennoch für die konkrete Platine erfolgen.

## Windows starten

1. Python 3.12 installieren (inklusive Tk). Die offiziellen Werkzeuge HackRF (hackrf_transfer), Microchip pymcuprog und AVRDUDE 6.3.0-arduino17 werden verwendet. Die Werkstatt findet auf dem bereits geprüften Notebook die bereits geprüften Werkzeuge; auf anderen PCs unter **Programmierung → Werkzeuge** die tatsächlichen Pfade wählen. AVRDUDE-Konfigurationsdatei gehört zum verwendeten Programm.
2. Einmal **Setup-Werkstatt.cmd** ausführen. Abhängigkeiten sowie, falls fehlend, die Original-Platinenunterlagen werden geladen. Die Unterlagen werden gegen die Projekt-Prüfsummen geprüft.
3. **Start-Werkstatt.cmd** starten. Windows-GUI mit vier Bereichen.

### Funkprüfung

- HackRF mit passiver Antenne anschließen. **Live starten** startet einen reinen Empfangsprozess (2 MS/s, 434,100 MHz Empfangsmitte, RF-Amp und Antennenspeisung aus). Keine Sendefunktion vorhanden.
- Im Prüfplan IDs 1–9 auswählen, erwartete Drücke pro ID setzen, **Neue Prüfung** anklicken. Einzel- und Gruppenprüfungen möglich. Jede neue Live-Aufnahme und jede IQ-Datei startet die Zähler neu; der gewählte Prüfplan bleibt erhalten. Dann Geräte betätigen.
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

Pro physischem Buzzer und Revision ein eigenes manuelles Abnahmeprotokoll. Messwerte und Prüfstatus müssen vom Bediener tatsächlich geprüft und eingetragen werden. Unbekannte Werte leer lassen; kein automatischer Fertigungs- oder Betriebsfreigabestatus. Die Protokolle bleiben standardmäßig lokal.

## Tests

`venv\Scripts\python.exe -B -m unittest discover -s tests -v`

`venv\Scripts\python.exe -B ui_smoke.py` (keine Hardwarezugriffe).

`venv\Scripts\python.exe -B replay_smoke.py "Pfad-zum-Ordner-mit-den-drei-IQ-Aufnahmen"` (keine Hardwarezugriffe).

`venv\Scripts\python.exe -B live_smoke.py` (nur explizit ausführen, wenn der eigene HackRF angeschlossen ist; drei Sekunden reine RX-Probe, keine automatische Ausführung).

Die nachgewiesenen Programmierläufe Buzzer 2/3 wurden vor Erstellung der Werkstatt mit den gleichen Originalwerkzeugen durchgeführt; der neue Programmier-Workflow ist mit simuliertem Gerät geprüft und muss an der nächsten realen Platine als vollständiger GUI-Workflow abgenommen werden.
