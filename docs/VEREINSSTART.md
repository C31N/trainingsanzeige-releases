# Eine Trainingsanzeige für unseren Verein

## Vor dem Einkauf

| Erforderlich für die Grundanlage | Nach Bedarf |
| --- | --- |
| Raspberry Pi 4B oder Pi 5, passendes Netzteil, Kühlung, mindestens 32 GB Speicher | 433-MHz-Empfänger und Buzzer für Trainingsanschläge und Quiz |
| Display mit HDMI, passendes Micro-HDMI-Kabel, sichere Halterung | USB-Bluetooth-Adapter für Musik, CEC für Ein-/Standby-Steuerung |
| LAN zum Hallennetz oder geeignetes WLAN, Handy oder Tablet zur Bedienung | Kompatibles Gerät für Bildschirmspiegelung |
| Für die Ersteinrichtung Tastatur und Maus; für die Online-App eigenes HTTPS-Webhosting mit PHP und MariaDB | Eigene Bilder, Sender und Lernfolgen |

Vor der Montage stimmen Hallentechnik und Verein Standort, Stromversorgung, Befestigung, Feuchtigkeitsschutz, Belüftung und Netzwerkzugang ab. In Dalum wird die Anlage per HDMI am Fernseher betrieben. Andere Bildschirmmodelle am vorgesehenen Eingang mit Bild, Ton und bei Bedarf CEC testen.

## Am Tisch einrichten

1. [Signierte Pakete und Betriebssystem vorbereiten](NEUINSTALLATION-LG-UND-CLOUD.md). Auf Pi OS Trixie 64 Bit mit Desktop den Benutzer `pi` als ersten Benutzer anlegen. Die Vorprüfung vor der Installation ausführen.
2. Unter `http://PI-IP:8080/setup` ist Dalum vorausgefüllt: SV Wasserfreunde Dalum e.V., Hallenbad Dalum, 16⅔ m, drei Bodenlinien und sechs Trainingsbahnen. Vereinsname, Homepage, Halle, Beckenmaße und Zeitzone prüfen und speichern. Einen eindeutigen Hostnamen vergeben. Das mitgelieferte Dalumer Wappen kann bleiben oder durch ein [anderes Logo](VEREINSLOGOS.md) ersetzt werden.
3. Die sieben öffentlichen Start-PINs ändern und für den Wettkampfzugang eine eigene PIN festlegen. Für Bluetooth, Spotify und Spiegelung bei Bedarf unterscheidbare Gerätenamen in den jeweiligen Admin-Einstellungen vergeben. Musikdienste mit eigenen Zugängen einrichten. Die Dalumer Öffnungszeiten stehen als Muster unter **Informationen & Werbung**. Vor dem Einschalten der Automatik an die eigene Halle anpassen.
4. Eine neue Datenbank und eigene HTTPS-Adresse vorbereiten. Das Websetup erzeugt die Gerätekennung und die Kopplungsdatei für genau diese Anlage. Nur den Inhalt von `www/` unter `/trainingsanzeige/` veröffentlichen. SQL-Datei und Kopplungsdatei privat verwahren. [Webhosting, Kopplung und Lernbibliothek](NEUINSTALLATION-LG-UND-CLOUD.md)
5. Unter **Administration → Funktaster** jeden Buzzer einzeln anlernen, nach Bahn benennen und zuordnen. Mehrere Tasten einer Trainerfernbedienung zusammenfassen. [Funkdiagnose und Zuordnung](FUNKDIAGNOSE.md)
6. Unter **Training** stehen die Dalumer Gruppen, Wochenzeiten und Trainingsvorlagen als Muster. Zeiten und Trainingsorte anpassen. Am Handy einen kurzen Plan mit zwei Bahnen, Abgang und Pause erstellen. Zuerst die Planübersicht am Fernseher zeigen, dann das Training laden, starten und beenden. Im Archiv den Fortschritt beider Bahnen kontrollieren. [Trainerhandbuch](TRAINER-HANDBUCH.md)

## Übergabe am Beckenrand

Verein / Halle ____________________  Datum __________  Technik __________  Trainer __________

- [ ] Fernseher zeigt die Uhr und das gewählte Logo vollständig. Ansagen und Startsignal sind am Becken hörbar.
- [ ] Nach Neustart ist die Bedienung im Hallennetz erreichbar. LAN-Ausfall, Notfallzugang und Rückkehr ins Hallennetz wurden erprobt.
- [ ] Jeder Bahn-Buzzer reagiert auf den ersten kurzen Druck und steuert seine zugeordnete Bahn. Trainerfernbedienung und Fernsehtaste sind geprüft.
- [ ] Der Testplan ist im Archiv. Geladene Lernmedien funktionieren auch bei getrennter Internetverbindung.
- [ ] Die Online-App erreicht nur die eigene Anlage. Zugangsdaten sind an die zuständige Person übergeben.
- [ ] Eine verschlüsselte Sicherung ist erstellt, der Schlüssel getrennt verwahrt und die Wiederherstellung auf einem getrennten Ziel geprüft.

Beobachtungen und offene Prüfungen ________________________________

Für den laufenden Betrieb die [Kurzanleitung](NUTZER-KURZANLEITUNG.md) am Bedienplatz bereithalten. Ersatzgeräte erhalten die bisherige Identität erst bei der Umschaltung. [Wiederherstellung](WIEDERHERSTELLUNG.md)
