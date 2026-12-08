# Projektstand: Buzzer-Sperrzeit

Stand: 8. Dezember 2026

Status: Verfügbar ab [Trainingsanzeige 2.21.32](https://github.com/C31N/trainingsanzeige-releases/releases/tag/trainingsanzeige-v2.21.32). Die Freigabe installiert das Update nicht automatisch in der Halle.

## Bestätigter Buzzer-Stand

Laut Betreiber gilt: Alle eingesetzten Buzzer haben die aktuelle Hardware und Firmware, sind getestet und reagieren sauber. Diese Bestätigung gilt für die Buzzer; sie ist kein protokollierter Nachweis der Anzeige-Latenz, der Funkverlustquote oder der vollständigen Hallenabnahme. Hardware, Firmware, HOLD-Sperre, Funkentprellung und Anlernung bleiben unverändert.

## Sofortiger Einschwimmstart ab 2.21.33

Beim ersten gültigen Druck auf einen Bahnbuzzer startet die Uhr dieser Bahn sofort, ohne Startton. Andere Bahnen, manuelle Starts und spätere Startsignale bleiben unverändert.

## Sperrzeit je Buzzer seit 2.21.32

- Die Sperrzeit ist ausschließlich unter **Admin → Funktaster → Fernbedienungen und Buzzer → jeweiliger Buzzer** einstellbar. Erlaubt sind 0 bis 30 Sekunden, voreingestellt ist 0 (aus). Sie gilt je Buzzer für Folgeaktionen im Trainingsbetrieb.
- Der erste gültige Druck wird ohne Wartezeit durch die Sperre verarbeitet. Die Sperrzeit beginnt erst nach einer erfolgreich ausgeführten Aktion. Ein Druck während der Sperre wird verworfen und nicht nachgeholt. Ein fehlgeschlagener Druck löst keine Sperre aus.
- Keine Änderung am Disziplinwechsel oder an der Wettkampfzeitnahme. Keine neue Zwischenmeldung. Andere Buzzer, der manuelle Trainer-Stopp sowie Handzeiten und Anschlagmatten bleiben unbeeinflusst.

## Lokaler Nachweis und Hallenabnahme

Lokal wurden Speichern und Wiederladen im Browser sowie Erstaktion, gesperrte Folgeaktion, verspätete Zustellung, Ablauf der Sperre und unabhängige Bedienung eines zweiten Buzzers geprüft. Der Funktionstest in der Entwicklungsumgebung ersetzt keine Messung der Anzeigelatenz in der Halle.

Vor dem Halleneinsatz:

Einstellung für einen einzelnen Buzzer speichern und neu laden. Ersten Druck, weiteren Druck während und ersten Druck nach der Sperrzeit prüfen. Gegenprobe: ein zweiter Buzzer und der manuelle Trainer-Stopp bleiben bedienbar; der bestehende Disziplinwechsel und Startton verhalten sich unverändert.
