# Musik über Bluetooth und Webradio

## Zugang

Am Anmeldeschirm den eingerichteten Musik-PIN eingeben. Öffentlicher Startwert:
**654321**. Der Zugang öffnet die Musik- und Displaysteuerung, keine Trainingspläne
oder Administration. Unter [Start-PINs](STANDARD-AUSSTATTUNG.md) stehen alle Zugänge.

## Spotify Connect im Training

In der Traineransicht ein Training laden und unter **Ton während des Trainings**
**Spotify Connect starten** wählen. Dann auf dem Handy im Hallen-WLAN in Spotify
unter **Verfügbare Geräte** die Trainingsanzeige auswählen. Der Musik-PIN wird
dafür nicht benötigt. Spotify Connect muss in den Audioeinstellungen aktiviert
sein. Bis zum Beenden, einem Quellenwechsel oder dem Trainingsende gibt es kein
festes Verbindungsfenster. Läuft oder pausiert Spotify bereits, kann es wie andere
Musikquellen nach dem Training weiterlaufen. Die Lautstärke der Trainingssignale
bleibt von der Musik getrennt.

## Spotify Connect im Lern- und Musikbereich

Im **Lernbereich → Musik** Spotify Connect starten oder beenden. Videoton und
Musik bleiben getrennt regelbar. Im **Musikbereich → Spotify Connect** gibt es
zusätzlich **Spotify Connect neu starten**. Das startet nur den Spotify-Empfänger
neu, nicht den Raspberry Pi oder die Anzeige. Eine laufende Spotify-Verbindung
kann dabei kurz abbrechen; danach die Trainingsanzeige bei Bedarf erneut in Spotify
unter **Verfügbare Geräte** auswählen.

## Bluetooth verwenden

1. Musiksteuerung öffnen und **Neues Gerät koppeln** wählen.
2. Am Smartphone Bluetooth öffnen, nach dem angezeigten Namen suchen und koppeln.
3. Die gewünschte Audioquelle am Smartphone starten und Lautstärke prüfen.
4. Bereits bekannte Geräte bei Bedarf bewusst aus der Liste verbinden.
5. Zum Abschluss die Quelle trennen beziehungsweise **Audiomodus beenden** wählen.

Ein gespeichertes Gerät wird nicht allein durch seine Nähe automatisch verbunden.
Das Schließen des Handy-Browsers beendet die Wiedergabe nicht. Nach einem
Pi-Wechsel kann wegen der neuen Bluetooth-Adresse erneutes Koppeln nötig sein.

## Webradio und Lautstärke

Einen der eingerichteten Sender wählen und dessen Wiedergabe starten. Webradio
benötigt Internet am Pi. Bluetooth benötigt für die lokale Übertragung keine
Internetverbindung; die verwendete Musik-App kann selbst Internet benötigen.

Die Musiklautstärke ist von Trainingssignalen, Spielen, Lernvideo und IPTV getrennt.
Musik wird bei Trainingssignalen oder Lernvideos nicht automatisch abgesenkt.
Die Lautstärke des Displays und dessen Stummschaltung wirken zusätzlich.
Am Pi 5 erfolgt die Ausgabe normalerweise über HDMI.

## Einstellungen und Zusammenspiel

Unter **Admin → Bluetooth & Webradio** Namen, Ausgabegerät und freigegebene
Webradioadressen pflegen. Der Musikzugang kann diese Einstellungen nicht ändern.
Der Lernzugang bietet ebenfalls begrenzte Musiksteuerung; sein Videoton hat einen
eigenen Regler. IPTV und Spiegelung haben eigene Wechselbedingungen.

Die Funktaste **Fernseher ein / Standby** beendet zunächst die Musik und weitere
Anzeigeinhalte und führt zur Uhr. Erst der nächste Druck schaltet in Standby.
Onlinebefehle benötigen einen verbundenen Pi und werden nicht für später vorgemerkt.

Wenn kein Ton kommt: tatsächliche Quelle, Verbindung, richtigen Audioausgang,
App-Lautstärke und Displaylautstärke prüfen. Anschließend Trainingssignal und Musik
getrennt testen. Die physische Hörprüfung gehört zur [Abnahme](ABNAHME.md).

## Bluetooth-Musik mit kurzen Aussetzern

Ab 2.20.8 beendet die Anlage die Sichtbarkeit für neue Kopplungen, sobald ein
Telefon verbunden ist. Die bestehende Musikverbindung bleibt erhalten.
„Koppeln“ öffnet bei bestehender Verbindung ein zweiminütiges Kopplungsfenster.
Ohne verbundenes Telefon ist die Musikfunktion weiterhin sichtbar.

Bei Aussetzern Telefon nahe am Pi testen und die Audioausgabe prüfen. Einträge
„Unexpected continuation frame“ im Kernelprotokoll weisen auf fehlerhafte
Bluetooth-Paketverarbeitung hin. Sie beweisen allein keine bestimmte Ursache.
Die Hallenabnahme enthält deshalb einen Hörtest über mehrere Minuten; eine
verbundene App ist kein Nachweis störungsfreien Tons.

## Lange Songtitel und Interpreten

Ab 2.20.9 laufen Titel und Interpretennamen in der Musikansicht langsam hin und
zurück, wenn die Zeile zu schmal ist. Kurze Angaben bleiben stehen. Die Anzeige
passt sich an Handy, Hallenbildschirm und Größenänderungen an. Bei aktivierter
Betriebssystem-Einstellung „Bewegung reduzieren“ bleibt der Text ruhig und wird
umgebrochen. Die Funktion zeigt Titelinformationen, keine Liedtexte.

## Kopplung erneuern und gespeicherte Geräte entfernen

Unter **Administration → Bluetooth & Webradio → Gespeicherte Bluetooth-Geräte**
steht die Geräteliste vor den Webradio-Sendern. Sie bleibt auch bei geschlossenem
Musikmodus sichtbar. **Entfernen** löscht die Kopplung und eine vorhandene Sperre
nur des ausgewählten Geräts. Die Funktion erfordert Admin-Anmeldung.

Bei „Keine Verbindung möglich“ zunächst in der Musiksteuerung **Koppeln** öffnen.
Bleibt die Verbindung erfolglos, die betreffende Kopplung im Adminbereich
entfernen und am Telefon den alten Eintrag über **Vergessen/Entkoppeln** löschen.
Anschließend „Trainingsanzeige Audio“ neu auswählen. Der Gerätename kann vom
Administrator geändert worden sein; dann den tatsächlich angezeigten Namen verwenden.

Ein ausdrücklich geöffnetes Kopplungsfenster wird ab 2.20.10 nicht durch den
vorherigen Fortsetzungsmodus nach Trainingsende geschlossen. Telefone dürfen
„gestoppt“ als Bestätigung eines Pausebefehls melden. Die Kopplungskorrektur ist
kein Nachweis, dass die weiterhin untersuchten Bluetooth-Tonaussetzer behoben sind.


## Ton vorhanden, Titelinformationen fehlen

Titel und Interpret werden vom Telefon über den Bluetooth-Steuerkanal AVRCP
übertragen. Eine bestehende Tonverbindung allein bestätigt diesen Kanal nicht.
Ab 2.20.10 versucht der Pi bei einem verbundenen, geeigneten Telefon nach zehn
Sekunden ohne Player diesen Steuerkanal gezielt zu verbinden. Es gibt höchstens
zwei Versuche pro ununterbrochen fehlendem Player mit mindestens einer Minute
Abstand. Dabei werden weder Kopplungen gelöscht noch Audioverbindungen getrennt.
Eine erfolgreiche Steuerkanalverbindung muss anschließend echte Titelinformationen
liefern; fehlende Angaben werden nicht durch alte Titel ersetzt.

Bei der Prüfung am vorhandenen Pi kamen nach dem Neustart des Bluetooth-Dienstes
und gezieltem Profilaufbau Titel, Interpret und Wiedergabeposition wieder an.
Das ist kein Nachweis, dass die separat untersuchten Tonaussetzer behoben sind.

Ab 2.20.11 haben die Lauftextzeilen oben und unten zusätzlichen Platz, damit
auch Umlaute, Akzente und Unterlängen vollständig sichtbar bleiben.


## Offizieller Spotify-Empfänger Soloist

Ab 2.20.23 kann unter **Administration → Bluetooth & Webradio → Spotify Connect
→ Spotify Soloist einrichten** der eigene Soloist-API-Schlüssel gespeichert,
ersetzt oder entfernt werden. Der Schlüssel wird nicht wieder angezeigt und
nicht in öffentliche Downloads oder die normale JSON-Datensicherung aufgenommen.
Er liegt als private Datei auf dem Pi und ist Teil der verschlüsselten privaten
Pi-Sicherung. Die gespeicherte Spotify-Sitzung wird ebenfalls privat gesichert;
der Wiedergabecache und die erneut ladbare Programmdatei werden ausgelassen.

**Spotify Connect im Audiomodus aktivieren** einschalten und Einstellungen speichern.
Anschließend die Musiksteuerung öffnen und in Spotify im selben lokalen Netz
**Trainingsanzeige Spotify** (oder den eingestellten Gerätenamen) auswählen.
Spotify Premium ist erforderlich. Titel, Interpret, Cover und Fortschritt werden
vom Empfänger übernommen; es gibt keine Spotify-Musikvideoübertragung.
Bluetooth-Koppeln, Geräteverbinden und Webradio wechseln ausdrücklich zu dieser
Quelle. Die Fernsehtaste beendet auch Soloist über die bestehende Musiksteuerung.

Die ARM64-Programmdatei wird ausschließlich direkt von Spotify auf den Pi geladen;
sie ist nicht Bestandteil der GitHub-Pakete. Internet wird für Download und Musik
benötigt. Ein fehlgeschlagener Download verhindert kein Anwendungsupdate.
Soloist-Builds laufen nach 90 Tagen ab. **Soloist aktualisieren** lädt einen neuen
Build; anschließend die Musiksteuerung neu öffnen. Ein abgelaufener Build löst
ebenfalls einen Downloadversuch aus. Beim Entfernen des Schlüssels wird wieder
der bisherige librespot-Empfänger verwendet; dessen bekannte Audioschlüsselstörung
kann weiterhin auftreten.

Die lokale Soloist-Steuerung bindet nur an 127.0.0.1. Adminänderungen lokal und
über die Cloud erfordern Admin-Anmeldung und CSRF-Bestätigung. Der Schlüssel wird
in der Cloud nur für den kurz gültigen Einrichtungsauftrag übertragen und nach
Bestätigung oder Ablauf aus dem Auftrag entfernt. Es wird kein öffentlicher
Soloist-Steuerport geöffnet.

Offizielle Quellen: [Soloist und Schlüssel](https://developer.spotify.com/documentation/soloist),
[Downloads und Updates](https://developer.spotify.com/documentation/soloist/reference/downloads-and-updates).

## Bluetooth nach dem Wechsel zum USB-Adapter

Der USB-Dongle besitzt eine eigene Bluetooth-Adresse. Bereits mit dem internen
Adapter gekoppelte Telefone verbinden sich nicht automatisch mit dem Dongle,
auch wenn beide denselben Anzeigenamen haben. In der Musiksteuerung zuerst
**Handy koppeln** wählen. Am Telefon den bisherigen Bluetooth-Eintrag vergessen
und neu nach dem eingestellten Audionamen suchen. Bestehende Kopplungen auf dem
Pi werden dabei nicht pauschal gelöscht. Spotify Connect im WLAN ist davon
unabhängig. **Handy koppeln** beendet den Spotify-Empfänger und aktiviert den
ausgewählten Bluetooth-Adapter.

Ab Version 2.20.25 gilt „Bluetooth sichtbar“ nur bei eingeschaltetem Adapter.
BlueZ behält seine Sichtbarkeitswerte auch im ausgeschalteten Zustand; zuvor
konnte deshalb während Spotify Connect fälschlich „Bereit zum Koppeln“ erscheinen
und die Kopplungstaste gesperrt sein. Lokal und online wird jetzt die tatsächliche
Verfügbarkeit angezeigt. Eine neue physische Kopplung und ein Hörtest müssen
am jeweiligen Telefon bestätigt werden.
