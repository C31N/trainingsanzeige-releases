# Standardausstattung und öffentliche Start-PINs

Für einen neuen Verein mit eigener Gerätekennung und eigener Datenbank mit der [Vereinsinstallation](https://github.com/C31N/trainingsanzeige-releases/blob/main/docs/VEREINSSTART.md) beginnen.

## Welcher PIN öffnet welchen Bereich?

Am gemeinsamen Anmeldeschirm wird die PIN in dasselbe Eingabefeld eingetragen.
Die Anwendung öffnet anschließend den zugehörigen Bereich.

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

## Mitgelieferte Ausstattung

Das Installationspaket enthält die freigegebene Vereinsgrafik als PNG mit
bearbeitbarer SVG-Quelle sowie 14 Trainingssounds mit Originalen und vorbereiteten
WAV-Dateien. Bei einer leeren Anlage übernimmt der Installer die Standardmedien
und Bahnzuordnungen. Bereits vorhandene Grafiken und Klangbibliotheken bleiben erhalten.
Die Einrichtung zeigt die Dalumer Vereins- und Hallendaten als Muster. Im Einrichtungsassistenten prüfen, an den eigenen Verein anpassen und speichern.

Die Grafik dient App, Hallenanzeige, Desktop und Bootanzeige. Nach der Kopplung
werden Grafik und Klangbibliothek mit der eigenen Onlineinstallation abgeglichen.
Die große Offline-Lernbibliothek wird separat im Adminbereich geladen.

Geräteschlüssel und Hotspot-Kennwort werden individuell erzeugt. Datenbanken,
WLAN-Zugangsdaten, PIN-Hashes, private Signierschlüssel und Sicherungen einer
anderen Anlage gehören nicht ins Standardpaket. Eigene neue Medien werden nur
nach ausdrücklicher Freigabe zu öffentlich ausgelieferten Standardmedien.

## Anleitungen

- [Vorhandene Anlage installieren](docs/INSTALLATION.md)
- [Neuinstallation ab null](docs/NEUINSTALLATION-LG-UND-CLOUD.md)
- [Administration](docs/ADMIN-HANDBUCH.md)
