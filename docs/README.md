# Anleitungen zur Trainingsanzeige

[Neue Vereinsanlage einrichten](VEREINSSTART.md) · [Logos auswählen](VEREINSLOGOS.md) · [Ersatzgerät einrichten](WIEDERHERSTELLUNG.md)

**Buzzer-Projektstand:** Die eingesetzten Funkbuzzer sind mit aktueller Hardware und Firmware praktisch getestet. [Sperrzeit je Buzzer](BUZZER-DISZIPLINWECHSEL.md), ausschließlich im Admin-Menü; verfügbar ab 2.21.32. Die [Abnahmeliste](ABNAHME.md) hält separat fest, was an der Gesamtanlage noch zu prüfen ist.

Die Dokumentation beschreibt den aktuellen Ausgangspunkt für Installation und
Abnahme in der Schwimmhalle. Für Dalum wird der vorhandene Pi 5 übernommen.
Eine Neuinstallation ab null ist als eigener vollständiger Weg beschrieben.

## Installation und Übergabe

- [Vorhandenen Hallen-Pi installieren](INSTALLATION.md)
- [LAN-Internet und automatisches Notfall-WLAN](LAN-UND-NOTFALL-WLAN.md)
- [Neuinstallation ab null: Betriebssystem, Anwendung, Display und Cloud](NEUINSTALLATION-LG-UND-CLOUD.md)
- [Zweite Anlage und Ersatz: private Sicherung und Wiederherstellung](WIEDERHERSTELLUNG.md)
- [Standardausstattung und alle öffentlichen Start-PINs](STANDARD-AUSSTATTUNG.md)
- [Abnahme am endgültigen Standort](ABNAHME.md)

## Tägliche Bedienung

- [Trainerhandbuch](TRAINER-HANDBUCH.md)
- [Kurzanleitung am Beckenrand](NUTZER-KURZANLEITUNG.md)
- [Musik über Bluetooth und Webradio](MUSIK.md)
- [Lernbibliothek: Swim & Improve](SWIM_IMPROVE.md)
- [Die Eule & das Schwimmen: Aufgaben, Lernfolgen und Medienupdate](DIE-EULE.md)
- [Schwimmabzeichen und Quiz](SCHWIMMABZEICHEN.md)
- [Alle 72 Fragen mit Lösungen und Erklärungen](QUIZFRAGEN.md)
- [Spiele mit vier Buzzern](SPIELE.md)
- [Wettkampf, Buzzer und Startbereitschaft](WETTKAMPF.md)
- [IPTV](IPTV.md)
- [Infotafel und Einschaltzeiten](GEMEINDEANZEIGE.md)
- [Bildschirmspiegelung](MIRACAST.md)

## Administration und Technik

- [Adminhandbuch, Sicherungen und Fehlerhilfe](ADMIN-HANDBUCH.md)
- [Anwendungsupdates für Pi und Online-App](ANWENDUNGSUPDATES.md)
- [Systemupdates mit Paketwechsel](SYSTEMUPDATES-MIT-PAKETWECHSEL.md)
- [Cloudbetrieb](../cloud/README.md)
- [Trainingssignale](TRAININGSSIGNALE.md)
- [Displayerkennung, Bildausgabe und Ton](DISPLAY_AUTO.md)
- [HDMI-Eingang und Standby](input-guard.md)
- [Vereinsgrafiken und SVG-Bearbeitung](svg-logo.md)
- [Funktaster und DIAMEX-Programmierung](../hardware/funktaster/README.md)
- [Architektur und Datenfluss](ARCHITEKTUR.md)
- [Medien vorbereiten und prüfen – Entwicklung](SWIM_IMPROVE_MEDIA.md)

Offene praktische Prüfungen bleiben in der Abnahmeliste offen. Frühere Fassungen
und Entwicklungsberichte sind über die Versionsgeschichte des Quellprojekts
nachvollziehbar und gehören nicht mehr zum aktuellen Bedienhandbuch.

## Funkdiagnose und Fernbedienungen

Unter **Administration → Funktaster** stehen **Fernbedienungen und Buzzer**,
**Empfang live** und **Signal senden** bereit. Die vollständige Anleitung erklärt
Messwerte, Gruppierung, gespeicherte Signale und Sendesperren:
[Funkdiagnose bedienen](FUNKDIAGNOSE.md).

- [Nutzerprotokoll und direkte PIN-Verwaltung](NUTZERPROTOKOLL-UND-PINS.md)
