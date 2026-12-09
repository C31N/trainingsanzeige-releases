# EasyWk – automatische Wettkampfverbindung

**Stand 24.11.2026 · Entwicklungsbranch auf Basis MANUAL 2.21.0.** Automatische lokale SPLASH-Dateikommunikation und ALGE-UDP-Livetiming sind eingebaut. Der reale Windows-Roundtrip ist noch nicht abgenommen: zunächst nur einen separaten Testwettkampf verwenden. Kein produktives Release oder Hardwarefreigabe. Die vorhandene CSV-/Druckübernahme bleibt erhalten.

## Kurz erklärt

EasyWk verwaltet Meldungen, Wettkämpfe und das offizielle Ergebnisprotokoll. Die Trainingsanzeige übernimmt die Lauf- und Bahnbelegungen, zeigt sie in der Halle und sendet die laufende Anzeigezeit und die ausgewählten Bahnzeiten per UDP. Nach Freigabe stellt sie das angeforderte Ergebnis automatisch über SPLASH bereit. Der Windows-PC und der Raspberry Pi müssen im selben lokalen Netz erreichbar sein. Für den manuellen Wettkampf sind keine Anschlagmatten und keine Bahn-Handsender erforderlich.

| Verbindung | Zweck | Einstellung |
|---|---|---|
| SPLASH | Wettkampffolge, Namen und freigegebene Ergebnisse | Dedizierter gemeinsamer Ordner; splash_send.txt und splash_receive.txt |
| ALGE UDP | Vorläufige Laufzeiten, Bahnzeiten und Anzeigezustand | IPv4 des EasyWk-PCs, Standardport 26 |
| Hallenanzeige | Eigener lokaler Wettkampfzustand | Unabhängig von EasyWk und Internet |

## 1. Einmalige Vorbereitung durch die Administration

Diese Einrichtung ist nicht bei jedem Lauf zu wiederholen. Der Trainer benötigt danach nur den Wettkampfzugang.

1. Auf einem **separaten Testsystem** den geprüften Entwicklungsstand installieren. Nicht die laufende Halleninstallation überschreiben, solange Release-, Update- und Rückrollprüfung offen sind.
2. Am Windows-PC EasyWk starten und einen kleinen **Testwettkampf** mit zwei 100-m-Läufen, drei Bahnen und fiktiven Teilnehmern anlegen.
3. In der Trainingsanzeige den Wettkampf mit dem Admin-Zugang öffnen. Die Wettkampfanzeige schließen, falls ein Lauf ausgewählt ist.
4. Im Abschnitt **EasyWk-Verbindung → Verbindung einrichten** steht der konkrete Austauschordner am Pi (unterhalb des Anwendungs-Datenordners: `easywk-exchange`). Die Administration muss ausschließlich diesen dedizierten Ordner als Windows-Netzfreigabe bereitstellen. Kein Gastzugriff, keine Freigabe des übergeordneten Datenordners oder der Datenbank. Pi-Dienst und berechtigter Windows-Nutzer brauchen für die zwei Mailboxdateien passende Lese-/Schreibrechte. Den tatsächlichen Freigabezugang und den Ordnerpfad beim Installieren dokumentieren. Ist der Ordner noch nicht vorhanden, administrativ mit passenden Dienstbenutzerrechten anlegen; die Anwendung legt ihn bei der ersten Aktivierung ebenfalls an. Die Trainingsanzeige erzeugt keine Samba-Konfiguration und keine Windows-Freigabe.
5. Auf dem Windows-PC die IPv4-Adresse ermitteln (z. B. Eingabeaufforderung → `ipconfig`). In EasyWk die ALGE-Zeitmessungs-/SPLASH-Schnittstelle auswählen, den gemeinsamen Ordner konfigurieren und den lokalen UDP-Empfang auf Port 26 einstellen. Die genaue Menübezeichnung kann je EasyWk-Version abweichen und muss bei der Abnahme verifiziert werden. Windows-Firewall: ausschließlich UDP 26 (oder den tatsächlich vereinbarten Port) aus dem lokalen vertrauenswürdigen Netz zulassen.
6. Bei beidseitig beendeter Kommunikation alte Austauschdateien sichern und aus dem gemeinsamen Ordner entfernen. Keine laufenden Dateien löschen.
7. Im Pi-Webmenü die Windows-IP und den Port eingeben, den Hinweis zum Testwettkampf bestätigen und **Automatische Verbindung starten** wählen. Die Verbindung startet bewusst nicht ungefragt nach einem Neustart.
8. EasyWk über seine vorgesehene ALGE/SPLASH-Funktion die Wettkampffolge übertragen lassen. Die Trainingsanzeige fordert nacheinander die Bahnbelegungen an. Der Fortschritt erscheint unter EasyWk-Verbindung (z. B. 2/2). Erst wenn dort „Wettkampfdaten übernommen“ steht, einen importierten Lauf auswählen. Vor dem Start die Namen und Bahnnummern mit EasyWk vergleichen.

## 2. Ablauf für Trainer – nach erfolgreicher Einrichtung und Abnahme

1. Trainingsanzeige öffnen → Wettkampf-PIN **666333** eingeben.
2. Im Bereich EasyWk-Verbindung kontrollieren, ob die Wettkampfdaten vollständig übernommen wurden. Bei einer Störung nicht blind erneut importieren. Der manuelle Wettkampf bleibt verfügbar.
3. Ersten Lauf aus der Laufliste auswählen. Startliste erscheint auf dem Hallen-TV; Event-/Heat-/Layout-/Reset-Telegramme werden automatisch an EasyWk gesendet.
4. Startsignal auswählen, **Startbereit melden**. Der vorhandene Play-Taster der Trainerfernbedienung ist der vorgesehene Startbefehl; vor Ort muss seine Funkzuordnung noch geprüft sein. Alternativ **Start auslösen** am Bildschirm verwenden. Bei ausgewähltem Pi-Startton gibt der vorhandene Audioausgang den Ton aus. Die Godox-Blitzauslösung und physische Ton-/Blitzsynchronität sind noch nicht abgenommen und werden mit diesem Protokollupdate nicht hinzugefügt.
5. Die lokale Anzeigeuhr läuft; der UDP-Dienst überträgt automatisch positive RunningTime-Werte mit etwa 10 Hz. Die unabhängigen Zeitnehmer starten und stoppen ihre Stoppuhren am tatsächlichen Start-/Zielsignal. Die Anzeigeuhr ist **keine amtliche Messzeit**.
6. Nach dem Zieleinlauf **Lauf beenden und Zeiten erfassen**. Pro Bahn die unabhängig gemessenen Stoppuhrwerte und unterschiedliche Zeitnehmernamen eintragen. Beispiel: 1:05,43 als `10543` oder `01:05,43`. Den tatsächlich zu wertenden Zeitwert nach den geltenden Regeln auswählen. Die Trainingsanzeige sendet die ausgewählte Zeit und vorläufige Platzierung automatisch an EasyWk. Keine erfundenen Zwischenzeiten.
7. Die berechtigte Wettkampfleitung öffnet die Admin-Ansicht, prüft alle Bahnwertungen und gibt das Ergebnis namentlich frei. Auf die EasyWk-Anfrage ASK RESULTS stellt die Trainingsanzeige das freigegebene XML automatisch bereit. Nicht freigegebene oder unbekannte Läufe werden nicht als Ergebnis übermittelt.
8. In EasyWk kontrollieren, ob der angeforderte Lauf vollständig und korrekt übernommen wurde. Nicht „Datei gesendet“ mit bestätigtem Import verwechseln. Bis zur echten Abnahme ist der direkte EasyWk-Test zwingend.
9. Mit **Vor** bzw. **Zurück** der Trainerfernbedienung (oder den Bildschirmtasten) den nächsten bzw. vorherigen Lauf auswählen. Während eines laufenden Rennens ist der Wechsel gesperrt. Bei Rückkehr zu bereits freigegebenen Läufen werden alte UDP-Zeiten nicht erneut abgespielt.
10. Nach dem letzten Lauf Ergebnisse in EasyWk kontrollieren, Protokoll erstellen, lokale Wettkampfdaten sichern und die Verbindung als Admin trennen.

## 3. Ersatzzeiten verständlich erklärt

Der ausgewählte, freigegebene Zeitwert ist die Hauptzeit. Die automatische Antwort berücksichtigt bis zu drei weitere Zeiten, wenn jeder Wert eindeutig von einem anderen unabhängigen Zeitnehmer stammt. Die Reihenfolge entspricht ihrer Erfassung; sie ist keine sportrechtliche Rangfolge. Die Anwendung ermittelt nicht eigenständig eine amtliche Ersatzzeit und bildet keinen Mittelwert.

| Feld | Beispiel |
|---|---|
| swimtime | 00:01:05.43 |
| backuptime1 | 00:01:05.48 |
| backuptime2 | 00:01:05.51 |
| backuptime3 | 00:01:05.46 |

Bei mehrfach erfassten Zeiten desselben Richters, mehr als drei weiteren Zeiten, DNS/DSQ oder nicht eindeutig unterstützten Fällen stoppt die automatische Antwort für diesen Lauf und zeigt eine Meldung. Alle Rohwerte bleiben erhalten. Den vorhandenen manuellen SPLASH-Testexport mit expliziter Backup-Auswahl oder CSV/Druck verwenden. DNF ist als rekonstruierter XML-Testfall unterstützt; der Import ist noch zu bestätigen.

## 4. Wenn etwas nicht funktioniert

| Anzeige / Situation | Vorgehen |
|---|---|
| Warte auf Wettkampffolge | EasyWk-Export, gemeinsame Freigabe, korrekten Ordner und Rechte prüfen. |
| Warte auf Bahnbelegungen | Fortschritt kontrollieren. Der Dienst wartet höchstens 30 s auf eine Teilnehmerantwort bzw. Abholung einer Antwortdatei. |
| Unvollständige XML-Datei | Nicht von Hand korrigieren, Originaldatei zur Diagnose sichern. Dienst wartet auf vollständigen Rahmen. |
| Vorhandener Lauf weicht ab | Kein Überschreiben. Alte Veranstaltung sichern; Importkonflikt administrativ lösen. |
| UDP-Ausgabe läuft, in EasyWk keine Zeit | Windows-IP, Port, Firewall und ALGE-Auswahl prüfen. UDP sendet ohne Empfangsquittung. |
| Ergebnis nicht bereitgestellt | Admin-Freigabe und Event-/Heat-ID prüfen; bei mehrdeutigen Backupzeiten oder nicht unterstütztem Status manuelle Übernahme nutzen. |
| Netzwerk/Dateifreigabe ausgefallen | Lokal weiterarbeiten. Stoppuhren, Hallenanzeige und CSV/Druck funktionieren unabhängig. |
| Pi-Neustart | Laufstatus prüfen, ggf. externe Stoppuhrwerte nachtragen. Die Verbindung muss bewusst neu aktiviert werden; alte Dateien vorher sichern. |

Die Schnittstelleninformationen im Wettkampfbereich enthalten Fortschritt, Zustände und Fehlermeldungen. Das Status-API enthält zusätzlich einen begrenzten Dateiereignis-Ringpuffer mit Richtung, Zeitpunkt, Länge, SHA-256 sowie UDP-Paketzähler. Kein Roh-XML oder Richtername in diesen Protokolldaten. Für die Abnahme Originaldateien und Mitschnitte eines fiktiven Testwettkampfs separat sichern.

## 5. Technische Grenzen und Testprotokoll

- Protokoll basiert auf statischer EasyWk-Analyse (EXE-SHA-256 `9d320d885448942a7dcce7ac0ad1f9baf96f0b5a19eeb5a9ff057a87613bab74`). Kein Originalmitschnitt oder bestätigter Windows-Handshake.
- Automatische Dateien: stabilen vollständigen Eingang lesen, eigene Ausgabe nur in freien Slot veröffentlichen, Anfrage-/Antwortdateien niemals eigenmächtig löschen oder überschreiben. Der rekonstruierte Mailboxablauf erwartet, dass EasyWk die Antwort abholt/freigibt. VERSION und bekannte Download-Befehle verarbeitet; STATUS wird nur beobachtet, vollständige Bedeutung nicht nachgewiesen. UTF-8 und Einzelläufe bis drei Bahnen, max. 1000 Läufe und 2 MB Import; Staffel-/weitere Encoding-/XML-Sonderfälle nicht abgenommen.
- Der UDP-Dienst übernimmt ausschließlich lokale Laufzustände, nicht umgekehrt. Vorläufige Zeitkorrekturen werden als aktualisierte Zeit gesendet; bei zurückgenommener Bahnzeit stoppt die Ausgabe dieses Laufversuchs, da die Löschsemantik nicht bestätigt ist. Keine alte Zeit nach Auswahl bereits begonnener/freigegebener Läufe nachsenden. Lokale Freigabe bleibt unabhängig.
- Ein eigener Dateithread und ein UDP-Thread isolieren die lokale Steuerung von Dateifreigabe-/Netzwerkfehlern. Bei einer fatalen Dateistörung wird die automatische Kommunikation für die betroffenen Laufidentitäten beendet. Der manuelle XML-Download und CSV bleiben als Rückfall. Eine bereits laufende Dateisystemoperation kann bei einer blockierten SMB-Freigabe nicht sicher sofort abgebrochen werden; vor Neuanbindung auf Beendigung achten.
- Zeitumrechnung: intern µs, UDP Ganzzahl in 100-µs-Einheiten, XML bereits freigegebene Hundertstel. Das sagt nichts über reale Kontakt-/Startmessgenauigkeit aus.

### Automatische Softwaretests

Aus `trainingsanzeige`:

```sh
python -m app.easywk_simulator /tmp/easywk-test-neu --heats 20
python -m pytest -q tests/test_easywk_protocol.py tests/test_easywk_integration.py tests/test_easywk_service.py tests/test_competition.py
```

Der Simulator erzeugt 20 Läufe mit insgesamt 60 fiktiven Bahnbelegungen, XML-Testdaten, Gleichstände und Datagramm-Hex-/Hash-Protokoll; optional expliziter lokaler Test-UDP-Versand. Die Service-Tests simulieren einen EasyWk-Dateipartner, vollständigen Import, Laufwechsel, laufende UDP-Zeit, Haupt-/Backupzeiten, Freigabesperre, veraltete Ergebnisantwort und Admin-Berechtigung. Geschriebene Tests sind nicht automatisch bestandene Tests.

### Abnahme vor Einsatz mit realen Teilnehmern

- [ ] Windows-IP und gemeinsame Mailboxdateien stimmen; keine Freigabe von Datenbank oder PIN.
- [ ] Echter EasyWk-Download einer Testveranstaltung, alle Namen/Bahnbelegungen und IDs exakt übernommen.
- [ ] Startliste, Reset, positive RunningTime, Bahnzeit, Platzierung und Laufwechsel in EasyWk tatsächlich kontrolliert.
- [ ] Freigegebene Haupt- und drei Ersatzzeiten tatsächlich importiert; fehlende Werte, Gleichstand und Statusfälle geprüft.
- [ ] Keine unerwünschte amtliche Speicherung vor Freigabe durch UDP; Korrekturen und erneute Abfragen kontrolliert.
- [ ] Reale Datei-Abholung, VERSION/STATUS/OK/BUSY/ABORT, Encoding, Dateisperren und Wiederanlauf bestätigt.
- [ ] Regression, Paketinstallation und Rückrollprüfung bestanden.
- [ ] Hallenpilot mit echter Fernbedienung und Startton; Godox und elektronische Zeitmessung getrennt prüfen.

**Bis dahin nur Testprofil.** G-ALGE-UDP, G-SPLASH, G-SPLASH-MODI, G-TIMEFORMAT, G-BACKUP3 und G-PROTOCOL-FAULT bleiben offen. Das veröffentlichte MANUAL 2.21.0 bleibt Ausgangsstand; kein signiertes Update ohne Abnahme. Der HTTP-Livetiming-Adapter und die elektronischen HAND/MAT/HYBRID-Modi sind nicht Bestandteil dieses Protokollupdates.
