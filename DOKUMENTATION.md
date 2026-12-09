# Anleitungen zur Trainingsanzeige

[Neue Vereinsanlage einrichten](docs/VEREINSSTART.md) · [Logos auswählen](docs/VEREINSLOGOS.md) · [Ersatzgerät einrichten](docs/WIEDERHERSTELLUNG.md)

**Buzzer-Projektstand:** Die eingesetzten Funkbuzzer sind mit aktueller Hardware und Firmware praktisch getestet. [Sperrzeit je Buzzer](docs/BUZZER-DISZIPLINWECHSEL.md), ausschließlich im Admin-Menü; verfügbar ab 2.21.32. Die [Abnahmeliste](docs/ABNAHME.md) hält separat fest, was an der Gesamtanlage noch zu prüfen ist.

Die Dokumentation beschreibt den aktuellen Ausgangspunkt für Installation und
Abnahme in der Schwimmhalle. Für Dalum wird der vorhandene Pi 5 übernommen.
Eine Neuinstallation ab null ist als eigener vollständiger Weg beschrieben.

## Installation und Übergabe

- [Vorhandenen Hallen-Pi installieren](docs/INSTALLATION.md)
- [LAN-Internet und automatisches Notfall-WLAN](docs/LAN-UND-NOTFALL-WLAN.md)
- [Neuinstallation ab null: Betriebssystem, Anwendung, Display und Cloud](docs/NEUINSTALLATION-LG-UND-CLOUD.md)
- [Zweite Anlage und Ersatz: private Sicherung und Wiederherstellung](docs/WIEDERHERSTELLUNG.md)
- [Standardausstattung und alle öffentlichen Start-PINs](docs/STANDARD-AUSSTATTUNG.md)
- [Abnahme am endgültigen Standort](docs/ABNAHME.md)

## Tägliche Bedienung

- [Trainerhandbuch](docs/TRAINER-HANDBUCH.md)
- [Kurzanleitung am Beckenrand](docs/NUTZER-KURZANLEITUNG.md)
- [Musik über Bluetooth und Webradio](docs/MUSIK.md)
- [Lernbibliothek: Swim & Improve](docs/SWIM_IMPROVE.md)
- [Die Eule & das Schwimmen: Aufgaben, Lernfolgen und Medienupdate](docs/DIE-EULE.md)
- [Schwimmabzeichen und Quiz](docs/SCHWIMMABZEICHEN.md)
- [Alle 72 Fragen mit Lösungen und Erklärungen](docs/QUIZFRAGEN.md)
- [Spiele mit vier Buzzern](docs/SPIELE.md)
- [Wettkampf, Buzzer und Startbereitschaft](docs/WETTKAMPF.md)
- [IPTV](docs/IPTV.md)
- [Infotafel und Einschaltzeiten](docs/GEMEINDEANZEIGE.md)
- [Bildschirmspiegelung](docs/MIRACAST.md)

## Administration und Technik

- [Adminhandbuch, Sicherungen und Fehlerhilfe](docs/ADMIN-HANDBUCH.md)
- [Anwendungsupdates für Pi und Online-App](docs/ANWENDUNGSUPDATES.md)
- [Systemupdates mit Paketwechsel](docs/SYSTEMUPDATES-MIT-PAKETWECHSEL.md)
- [Cloudbetrieb](cloud/README.md)
- [Trainingssignale](docs/TRAININGSSIGNALE.md)
- [Displayerkennung, Bildausgabe und Ton](docs/DISPLAY_AUTO.md)
- [HDMI-Eingang und Standby](docs/input-guard.md)
- [Vereinsgrafiken und SVG-Bearbeitung](docs/svg-logo.md)
- [Funktaster und DIAMEX-Programmierung](hardware/funktaster/README.md)
- [Architektur und Datenfluss](docs/ARCHITEKTUR.md)
- [Medien vorbereiten und prüfen – Entwicklung](docs/SWIM_IMPROVE_MEDIA.md)

Offene praktische Prüfungen bleiben in der Abnahmeliste offen. Frühere Fassungen
und Entwicklungsberichte sind über die Versionsgeschichte des Quellprojekts
nachvollziehbar und gehören nicht mehr zum aktuellen Bedienhandbuch.

## Funkdiagnose und Fernbedienungen

Unter **Administration → Funktaster** stehen **Fernbedienungen und Buzzer**,
**Empfang live** und **Signal senden** bereit. Die vollständige Anleitung erklärt
Messwerte, Gruppierung, gespeicherte Signale und Sendesperren:
[Funkdiagnose bedienen](docs/FUNKDIAGNOSE.md).

- [Nutzerprotokoll und direkte PIN-Verwaltung](docs/NUTZERPROTOKOLL-UND-PINS.md)
