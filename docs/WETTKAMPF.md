# Wettkampf für bis zu acht Bahnen

Die lokale Trainingsanzeige begleitet einen Wettkampf mit unabhängigen Richter-Stoppuhren. Der Pi speichert die Startliste, die eingetragenen Zeiten und die Freigaben auch ohne Internet. Die Veranstaltung nutzt die Bezeichnungen aus der EasyWK-Startliste.

1. Auf dem Gerät im Hallennetz **Wettkampf** öffnen und mit der Wettkampf-PIN anmelden. Die Administration kann diese unter **Zugang & PINs** ändern. Für die Ergebnisfreigabe meldet sich ein Offizieller mit dem Admin-Zugang an.
2. Unter **Lauf anlegen** Veranstaltung, Wettkampfnummer, Disziplin und Laufnummer eintragen. Für jede belegte Bahn Name und Verein ergänzen. Leere Bahnen bleiben frei.
3. Den Lauf in der Liste wählen und **Lauf anzeigen** drücken. Startliste auf dem Hallenbildschirm kontrollieren. Als Startsignal steht ein externer Starter oder der vorbereitete Startton am konfigurierten Pi-Audioausgang zur Verfügung. Der ALSA-Ausgang verwendet standardmäßig `default`. Der Betreiber kann ihn über `TRAININGSANZEIGE_START_PCM` festlegen.
4. **Startbereit melden**. Play auf der zugeordneten Trainerfernbedienung oder **Start auslösen** startet den Versuch einmal. Im externen Betrieb den tatsächlichen Start organisatorisch mit dem Starter abstimmen. Die Zeitnehmer starten ihre unabhängigen Uhren auf das tatsächliche Startsignal. Die Hallenuhr dient der Orientierung. Bei Fehlstart den Grund eintragen, abbrechen und einen neuen Versuch vorbereiten.
5. Nach dem letzten Anschlag **Lauf beenden und Zeiten erfassen** wählen. Für jede Stoppuhr Zeitnehmer und Zeit eintragen. Schnellschrift wie `10437` zeigt vor der Bestätigung `01:04,37`. Den maßgeblichen Stoppuhrwert je Bahn ausdrücklich übernehmen. DNS, DNF und DSQ sowie spätere Änderungen begründen.
6. Der Offizielle prüft die belegten Bahnen, trägt seinen Namen ein und gibt das Ergebnis frei. Für eine Korrektur die Freigabe mit Begründung öffnen. Beim Ändern einer Wertung Bearbeiter und Grund angeben. Freigegebene Platzierungen beruhen auf Hundertsteln. Gleiche Zeiten ergeben denselben Platz.
7. Vor und Zurück der Trainerfernbedienung wechseln zwischen Läufen derselben Veranstaltung. Der lokale Bildschirm bietet dieselben Aktionen. Unter **Ergebnisprotokoll** lassen sich die freigegebenen Läufe drucken oder als CSV für die manuelle Übernahme in EasyWK herunterladen. Die CSV enthält die Exportrevision. Die Antwort liefert zusätzlich die SHA-256-Prüfsumme.
8. Zum Abschluss die Hallenanzeige schließen und die Sicherung der Trainingsanzeige herunterladen. Nach einem Neustart ist ein unterbrochener Versuch als abgebrochen gekennzeichnet. Eingegebene Werte und Änderungsprotokoll sind weiter verfügbar.

## Abnahmestand

Die Wettkampfbedienung erfolgt am Pi im Hallennetz. Die gekoppelte Online-Anzeige verwendet den öffentlichen Laufzustand. Der Startton ist am tatsächlich verwendeten Hallenausgang zu prüfen. Der Godox-Anschluss ist für eine spätere abgenommene Ansteuerung vorbereitet und standardmäßig deaktiviert. Für elektronische Zeitmessung, EasyWK-SST und den offiziellen Wettkampfeinsatz sind die jeweiligen Abnahmen offen.

## Online-App (Entwicklungsstand)

Der Wettkampf-PIN wird vom Pi als Hash mit PIN-Version synchronisiert. In der
Online-App `/trainingsanzeige/control` den Wettkampf-PIN eingeben. Der Admin-Zugang ermöglicht die Ergebnisfreigabe.

Die Online-App liest den tatsächlichen Laufstand vom Pi und sendet Aktionen
über den vorhandenen signierten Gerätekanal. Keine zweite Ergebnisdatenbank.
Eine geänderte PIN macht alte Sitzungen ungültig. Bei Offlinebetrieb werden
keine Wettkampfaktionen für später vorgemerkt; bei Timeout zuerst den
Laufstand prüfen, nicht blind erneut starten. Start am Beckenrand lokal oder
mit der Trainerfernbedienung auslösen. Die Hallenuhr bleibt Orientierungszeit.
CSV, Änderungsprotokoll, Laufwahl, Zeitenerfassung und Freigabe werden vom Pi
bereitgestellt. Die automatische EasyWk-Verbindung kann ein Admin einrichten;
die manuelle SPLASH-Testdatei bleibt bewusst lokal.

Nach Aktualisierung beider Komponenten und der ersten erfolgreichen
Katalogsynchronisierung (normalerweise innerhalb einer Minute bei erreichbarem
Pi) die Online-Anmeldung prüfen. Die Online-Funktion ist erst nach bestandener
CI, Test mit gekoppelter Cloud und Pi sowie signiertem Release freigegeben.


## Neun Funkplatinen: Matten und Handtaster

Die tatsächliche Bahnanzahl wird unter **Admin → Halle → Halle & Becken einrichten → Tatsächliche Beckenbahnen (Wettkampf)** festgelegt. Der Wettkampf übernimmt diese Zahl für Laufanlage und Import (maximal acht Bahnen). **Trainingsbereiche (inkl. Halbbahnen)** bleiben eine getrennte Einstellung. Das bisherige Dalumer 16⅔-m-Profil mit sechs Trainingsbereichen erhält drei tatsächliche Beckenbahnen; ausdrücklich gespeicherte Werte werden beibehalten. Eine spätere Verringerung löscht keine vorhandenen Ergebnisse, verhindert aber neue Starts mit nicht mehr eingerichteten Bahnen.

Laufwahl und Bedienung stehen oben. Selten benötigte Erklärungen, EasyWK-Verbindungen und Skriptdownloads befinden sich unten unter **Hinweise und Verbindungen**. Aktuelle Verbindungsfehler bleiben sichtbar. Der Admin-Zugang zum Wettkampf verwendet denselben aufklappbaren Bereich und Schaltflächenstil wie die übrigen Einstellungen.

Die vorgesehenen neun Rev-B-Platinen mit V2-N9.1 senden das vorhandene Dalum-DIAMEX2-Format. Die Firmware-Dokumentation nennt diamex-5 als kompatiblen Empfänger. Es wird keine neue Firmware automatisch auf Sender geschrieben.

Im Admin-Zugang einen vorbereiteten Lauf auswählen und **Funkzeitmessung · Matten und Handtaster** öffnen. Die neun vorher angelernten Sender zuordnen: pro Bahn eine Matte an der Blockseite, eine Matte gegenüber und ein Handtaster. Anzahl der Beckenlängen und Startseite ausdrücklich einstellen. Für drei Längen mit Start gegenüber lautet die erwartete Folge Blockseite → Gegenseite → Blockseite/Ziel. Die normalen Trainingszuordnungen bleiben erhalten.

Nach Startfreigabe und Start werden die vom Funkdecoder rekonstruierten Ereigniszeitpunkte gegen einen gemeinsamen Startzeitpunkt gerechnet. Die Empfangsreihenfolge bestimmt keine Platzierung. Jede Matten- und Handzeit bleibt als eigener Rohwert im Versuch erhalten. Wiederholungen werden gefiltert; nach Fehlstart zählen neue Kontakte ausschließlich für den neu gestarteten Versuch. Kurz verspätet empfangene Kontakte mit Zeitstempel vor dem Laufende werden noch bis 1,25 Sekunden nach Laufende angenommen.

Fehlende Wenden werden markiert, soweit die Seitenfolge die Lücke erkennen lässt. Mehrere verlorene Anschläge lassen sich nicht immer eindeutig erkennen oder rekonstruieren. Deshalb Anschlagliste, Handzeit und Zielmatte prüfen, danach die maßgeblichen Werte ausdrücklich auswählen und freigeben. Funkwerte sind vorher nur vorläufig. Die reale Kontakt-/Starttonverzögerung und Empfangsqualität müssen am aufgebauten System gemessen werden; die Rohzeitauflösung ist keine Genauigkeitsgarantie.

## EasyWK / Omega: zwei unterschiedliche Übertragungsrichtungen

Der neue HTTP-Empfänger verarbeitet den von EasyWK erzeugten Livetiming-Verkehr unter `/trainingsanzeige/livework.php`. Einrichtung im Online-Adminzugang unter **EasyWK / Omega-Livetiming** mit dem Passwort aus dem EasyWK-Skriptexport. Standardmäßig deaktiviert. Passwort wird nur als Hash gespeichert. Unterstützt: ping, init, ready/newrace, time (RT/Zwischen-/Endzeit), disq, raceresult, text und clearsum; höchstens acht Bahnen. Ergebnisdaten werden getrennt von freigegebenen manuellen Wettkampfdaten gespeichert. Der Pi erhält die reine Anzeige über den bestehenden signierten Onlinekanal. Bei unterbrochener Verbindung wird der letzte Stand als solcher gekennzeichnet.

Dies ist **EasyWK → Online-Anzeige/Pi**, keine Simulation des seriellen Omega-Eingangs von EasyWK. Für die Gegenrichtung **Funkmatten/Handtaster → Pi → Omega-Zeitmessdialog** enthält der Admin-Download eine experimentelle OSM6-Testbrücke. Ihr Paketformat ist rekonstruiert; die tatsächliche Annahme durch EasyWK ist noch nicht abgenommen. Vorhanden bleiben das gesonderte SPLASH-/ALGE-Testprofil und CSV-Export freigegebener Ergebnisse. Keine bestätigte Omega-Kompatibilität aus dem HTTP-Empfang ableiten.


## Skripte herunterladen

Im Admin-Wettkampfbereich **EasyWK-Verbindungspaket → EasyWK-Skripte herunterladen** öffnen. Derselbe ZIP-Inhalt ist lokal und online erhältlich. `START-ONLINE.cmd` startet die Online-Dateibrücke mit Python 3 ohne Zusatzpakete. Sie benötigt Online-Adresse, Admin-PIN und einen Austauschordner am EasyWK-PC (Vorschlag: `C:\EasyWk`). EasyWK auf den SPLASH-Dateiaustausch in diesem Ordner einstellen und die Wettkampffolge übertragen. Die Brücke transportiert Startlisten und Ergebnisanfragen über HTTPS und den signierten Gerätekanal; Antworten werden atomar als `splash_receive.txt` bereitgestellt. Doppelte HTTP-Anfragen werden anhand der Verbindung und laufenden Nummer wiedererkannt. Kein gemeinsames LAN nötig; Pi und Windows-PC müssen online sein.

Die Zuordnung erfolgt über importierte Veranstaltungs-, Lauf-, Bahn- und Schwimmerkennungen. Erst ausdrücklich freigegebene Ergebnisse werden auf EasyWK-Anfrage zurückgegeben. Zwischenanschläge zählen nicht als Ersatz-Endzeiten. Der automatisierte Testumfang umfasst Einzel- und Staffelrennen bis acht Bahnen. Bei Staffeln werden Team- und Ersatzzeiten zurückgegeben, sobald sie freigegeben sind. Die tatsächliche automatische Annahme durch EasyWK und der Lauf mit realen Sendern müssen separat bestätigt werden; der DSV8-Import prüft eine andere Schnittstelle.

Zusätzlich enthält das Paket die experimentelle serielle OSM6-Brücke, `START-HEXTEST.cmd`, `requirements.txt` und die Einrichtungsanleitung. Die Online-Empfängerskripte werden durch das gemeinsame signierte Update installiert.


## Manueller Start, Anschlag und Starterstatus

Im Wettkampfbereich den Lauf anzeigen und startbereit melden. Mit „Start auslösen“ beginnt die Zeitmessung am Pi. Sobald eine Bahn anschlägt, „Anschlag Bahn …“ klicken. Diese vorläufige Browserzeit wird separat von Funkzeiten erfasst. Bei Onlinebedienung zählt die Ankunft am Pi, daher beeinflusst die Übertragungszeit den Messwert. Die Zeit nach dem Lauf als Wertung auswählen und prüfen.

„Nicht angetreten“, „Aufgegeben“ und „Disqualifiziert“ lassen sich je Bahn mit Begründung setzen. Korrekturen und Ergebnisfreigabe erfolgen in der Ergebnisprüfung. Die Auswahl in der Trainingsanzeige ist vom unterstützten Statusformat des EasyWK-Rückimports getrennt.
