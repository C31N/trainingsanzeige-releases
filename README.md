# Trainingsanzeige für Schwimmvereine

Die Trainingsanzeige zeigt den Trainingsplan am Beckenrand. Die Bahnbuzzer melden Anschläge und steuern Übungen. Eine Lehrperson bedient Training, Lernen, Spiele und Wettkampf am Handy. Der Raspberry Pi hält den Zeitstand in der Halle. Jeder Verein kann die zugehörige Online-App auf seinem eigenen Webhosting betreiben. Bei der Ersteinrichtung stehen Vereinsdaten, Logos, Hallenmaße, Gruppen, Zeiten und Trainingsvorlagen aus Dalum als bearbeitbares Muster bereit.

| Was möchtest du tun? | Einstieg |
| --- | --- |
| Neue Vereinsanlage einrichten | [Ausstattung, Installation und Übergabe](docs/VEREINSSTART.md) |
| Vorhandene Anlage bedienen und aktualisieren | [Trainerhandbuch](docs/TRAINER-HANDBUCH.md) · [Signiertes Update](docs/ANWENDUNGSUPDATES.md) |
| Anlage nach Ausfall wiederherstellen | [Pi, Webhosting oder beide Komponenten ersetzen](docs/WIEDERHERSTELLUNG.md) |

## Downloads

- [Installationspaket 2.21.37, Prüfschlüssel, Medien und Signaturen](https://github.com/C31N/trainingsanzeige-releases/releases/tag/trainingsanzeige-v2.21.37). Die [Anleitung ab leerem Speichermedium](docs/NEUINSTALLATION-LG-UND-CLOUD.md) nennt die benötigten Dateien und Prüfbefehle.
- [Buzzer B0.11 zur Musterfertigung](https://github.com/C31N/trainingsanzeige-releases/tree/main/hardware/funktaster/revb-stx883pro/B0.11) · [Bestandshardware, Programmierung und Zuordnung](hardware/funktaster/README.md).
- [Vereinslogos und Wappen](docs/VEREINSLOGOS.md) · [alle Bedienungsanleitungen](DOKUMENTATION.md).

## Projektstand in Dalum

Die Anlage ist in der Schwimmhalle installiert. Die Trainereinweisung fand am 7. Dezember 2026 statt. Der Verwendungsnachweis zur Mikroförderung wurde nach Auskunft des Vereins am 8. Dezember 2026 bei der LAGFA eingereicht. Weitere Vereine haben Interesse bekundet. Die erste Installation außerhalb Dalums steht noch aus.

Die Betreiber bestätigen die Funktion der eingesetzten Buzzer B0.10-S2. Die B0.11 verlegt Durchkontaktierungen aus SMD-Lötflächen, an denen bei der ersten Fertigung Nacharbeit nötig war. Für diese neue Revision steht der Funktionstest an einem gefertigten Muster aus.

## Öffentliche Start-PINs

| Zugang | Öffentliche Start-PIN | Funktion |
| --- | --- | --- |
| Administration | 136542 | Einstellungen, Zugangsdaten, Sicherungen und Training |
| Training | 123456 | Trainingspläne vorbereiten, laden und steuern |
| Musik | 654321 | Bluetooth, Webradio und Displaysteuerung |
| IPTV | 654322 | Sender auf dem Hallenbildschirm wiedergeben |
| Infotafel | 654323 | Bilder, Informationen und Einschaltzeiten verwalten |
| Lernen / Swim & Improve | 654333 | Lerninhalte, Abzeichenfragen und begrenzte Musiksteuerung |
| Bildschirmspiegelung | 13698642 | Experimentellen Miracast-Modus öffnen |

Für **Wettkampf** unter **Administration → Zugang & PINs** eine eigene PIN setzen und den berechtigten Personen geben. [Wettkampf bedienen](docs/WETTKAMPF.md)

Diese PINs sind öffentlich bekannte **Startwerte für eine neue Standardinstallation**.
Bereits eingerichtete oder geänderte PINs gelten weiter. Ein Update setzt sie
nicht zurück. Auch bei älteren Installationen können andere Startwerte gelten.
Jeder Zugang braucht eine andere PIN. Vor der Internetfreigabe unter
**Admin → Zugang & PINs** eigene PINs festlegen und vertraulich aufbewahren.
Die getrennten Zugänge für Medien und Lernen vergeben keine Trainer- oder Adminrechte.
