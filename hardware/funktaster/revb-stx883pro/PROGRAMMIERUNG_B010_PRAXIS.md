# Programmierung Rev B0.10 – dokumentierte Praxisläufe Buzzer 2 und 3

**26.12.2026, 15:05–15:09 Uhr (MEZ).** Erstprogrammierung beider Controller an der realen Platine. Flash und Fuses wurden unabhängig rückgelesen. Die reale Akku-, Taster- und Funkprüfung ist noch nicht bestätigt.

## 1. Vorbereitung und Schutzmaßnahmen

- Buzzer anhand der Platinenrevision B0.10 und der Gerätekennzeichnung eindeutig auswählen.
- Die beiden Versorgungsbereiche J4/Controller3V3 und J5/TX3V3 sind getrennt. Akku immer abziehen, nur eine geregelte 3,3-V-Quelle pro Programmierschritt verwenden. Keine parallele Versorgung, keine 5 V, kein zusätzliches HV-Signal.
- UPDI Friend 5893: USB getrennt auf 3 V stellen, J4 Pin 1 UPDI, Pin 2 3V3, Pin 3 GND. Danach USB verbinden, die Versorgung messen. Der COM-Port kann sich ändern.
- DIAMEX-ISP: erst UPDI/J4 trennen. J5 Pin 1 MISO / 2 TX3V3 / 3 SCK / 4 MOSI / 5 RESET / 6 GND. Eigene geregelte 3,3-V-Versorgung an J5/2, beide Target-Schalter am DIAMEX AUS. Akku bleibt getrennt.
- Bei abweichender Signatur, unbekannter Fuse, Versorgungseinbruch, Erwärmung oder Fehler sofort stoppen. Keine Signatur erzwingen, keine Verifikation abschalten, keine Lockbits setzen.

## 2. Originaldateien und Toolchain

Archivbasis: GitHub C31N/trainingsanzeige-releases, Commit c451c03f9885291f036ed66761ff1de048818fc2, hardware/funktaster/revb-stx883pro/dokumentation-b10-d2/firmware. Beide Dateien wurden bytegenau gegen die archivierte SHA256SUMS.txt geprüft.

- ATtiny402_HOLD_RevA.hex (für alle Buzzer identisch): SHA-256 63e557235adffdc2c65c94177741f8966084850d9d334701b7bd607a773e47a8
- ATtiny13A_V2_N9_ID2.hex (nur Buzzer 2): SHA-256 b1e852253fc836a1893959737462a8f66b346ad04375d49095fb977d9fcd74bc

Tatsächliche Werkzeuge: Python 3.12, pymcuprog 3.19.4.61 in einer separaten virtuellen Umgebung; AVRDUDE 6.3.0-arduino17 (Arduino15, Partname t13 statt t13a). Die lokale Einsatzmappe wurde in Dokumente/Buzzer-2-Programmierung-20261226 angelegt. Kein globaler Python-Paketwechsel.

## 3. U1 ATtiny402 – UPDI

PowerShell in der Einsatzmappe, die HEX-Dateien müssen bereits geprüft vorliegen:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install pymcuprog
$prog = ".\venv\Scripts\pymcuprog.exe"
& $prog ping -t uart -u COM13 -d attiny402
& $prog read -t uart -u COM13 -d attiny402 -m fuses
& $prog read -t uart -u COM13 -d attiny402 -m flash -f U1-flash-before.hex
& $prog read -t uart -u COM13 -d attiny402 -m eeprom -f U1-eeprom-before.hex
```

Signatur 1E9227 bestätigt. Flash (4096 Bytes) und EEPROM (128 Bytes) vorab vollständig FF. Fuse-Readback vorab: 00 00 02 FF 00 F6 07 00 00. OSCCFG 02 entspricht 7E in den definierten Bits (Maske 83), SYSCFG1 07 entspricht FF in den definierten Bits (Maske 07). Reservierte Bits werden nicht umprogrammiert. Einzige funktionale Abweichung: BODCFG 00 statt 56. Dieses Byte wurde gemäß der vorhandenen Fuse-Vorgabe korrigiert.

```powershell
& $prog write -t uart -u COM13 -d attiny402 -f ATtiny402_HOLD_RevA.hex --erase --verify
& $prog write -t uart -u COM13 -d attiny402 -m fuses -o 1 -l 0x56 --verify
& $prog read -t uart -u COM13 -d attiny402 -m fuses
& $prog read -t uart -u COM13 -d attiny402 -m flash -f U1-flash-after.hex
```

Ergebnis: Programmer meldete Flash-Verifikation OK. Fuse-Readback nachher 00 56 02 FF 00 F6 07 00 00; alle übrigen Fuse-Bytes blieben gleich. Eine separate Aufnahme hat 4096 Flash-Bytes nachgewiesen: alle 738 im Firmware-HEX spezifizierten Bytes stimmen, alle übrigen Bytes FF. Kein Lockbit geändert. Vorherigen Flash, EEPROM und die Fuse-Werte sichern.

## 4. U4 ATtiny13A – DIAMEX-ISP

Erst UPDI vom J4 entfernen und die sichere J5-Versorgung wie oben herstellen. Im Praxislauf meldete Windows den DIAMEX als AVR-ISP2 (COM6). Die lokale Arduino-AVRDUDE-Version verwendet den kompatiblen Namen t13 mit der erwarteten ATtiny13A-Signatur 1E9007. Keine Option -F oder -V verwenden.

```powershell
$tool = "$env:LOCALAPPDATA\Arduino15\packages\arduino\tools\avrdude\6.3.0-arduino17"
$avrdude = Join-Path $tool "bin\avrdude.exe"
$conf = Join-Path $tool "etc\avrdude.conf"
& $avrdude -C $conf -p t13 -c stk500v2 -P COM6 -B 50 -n -U flash:r:U4-flash-before.hex:i -U eeprom:r:U4-eeprom-before.hex:i -U lfuse:r:U4-lfuse-before.txt:h -U hfuse:r:U4-hfuse-before.txt:h -U lock:r:U4-lock-before.txt:h
```

Vorab: Chip-Signatur 1E9007; Flash leer; LFUSE 6A, HFUSE FF, LOCK 3F. Nach Abgleich mit der für B0.10 dokumentierten V2-N9-Firmware:

```powershell
& $avrdude -C $conf -p t13 -c stk500v2 -P COM6 -B 50 -U flash:w:ATtiny13A_V2_N9_ID2.hex:i
& $avrdude -C $conf -p t13 -c stk500v2 -P COM6 -B 50 -U lfuse:w:0x76:m -U hfuse:w:0xFB:m
& $avrdude -C $conf -p t13 -c stk500v2 -P COM6 -B 50 -n -U flash:r:U4-flash-after.hex:i -U lfuse:r:U4-lfuse-after.txt:h -U hfuse:r:U4-hfuse-after.txt:h -U lock:r:U4-lock-after.txt:h
```

AVRDUDE meldete Schreib- und Verifikations-Erfolg (680 Firmwarebytes). LFUSE 76 und HFUSE FB wurden geschrieben, verifiziert und unabhängig rückgelesen. LOCK blieb 3F. Ein unabhängiger Vergleich aller 1024 logischen Flash-Bytes mit dem Original-HEX ergab vollständige Gleichheit (implizite leere Adressen als FF).

## 5. Abnahme und Dokumentation

| Prüfpunkt | Buzzer 2 |
|---|---|
| U1 Signatur | 1E9227 |
| U1 Firmware | HOLD Rev A, 738 Bytes gültig, 4096 Bytes verglichen |
| U1 BODCFG | 56, bestätigt |
| U4 Signatur | 1E9007 |
| U4 Firmware | N9 ID 2, 680 Bytes gültig, 1024 Bytes verglichen |
| U4 Fuses | LFUSE 76 / HFUSE FB, bestätigt |
| U4 Lockbits | 3F unverändert |
| Akku / Taster / Funk in Halle | noch zu prüfen |

Vor Akkuanschluss sämtliche Programmer und externe Versorgungen entfernen. Antenne montieren. Danach kontrollierte Funktionsabnahme nach Kapitel 6 (Taster, Versorgung, Funk, richtige ID). Der erfolgreiche Flash ist keine vollständige elektrische oder Funkabnahme.

Belegdateien in der lokalen Einsatzmappe von Buzzer 2: ping.log, fuses-before.log, U1-write-verify.log, U1-BOD-write.log, fuses-after.log, U1-flash-before.hex, U1-eeprom-before.hex, U1-flash-after.hex, U4-read-before.log, U4-write-verify.log, U4-fuses-write.log, U4-read-after.log, U4-flash-before.hex, U4-eeprom-before.hex, U4-flash-after.hex sowie Fuse-/Lock-Readbacks. SHA-256 aller Belege steht in PROGRAMMIER-NACHWEIS-SHA256.txt.

Technische Referenzen: Microchip ATtiny202/204/402/404/406 Datenblatt DS40002318A, Kapitel 6.10.3/6.10.4; ATtiny13A Datenblatt DS40002307A, Kapitel Fuse Bits; vorhandene B0.10-D4 Anleitung, Kapitel 4, 5 und 11. Die Anschluss- und Flashsequenz wurde auf der realen Platine ausgeführt; die Spannungsmessung selbst wurde nicht vom PC erhoben.


## 6. Wiederholung am zweiten Muster – Buzzer 3

26.12.2026, 15:11–15:17 MEZ. U1 wurde mit identischer HOLD-Datei programmiert. Signatur 1E9227, Flash/EEPROM vorab leer, danach 4096 logische Flashbytes bytegleich sowie BODCFG 56 bei unveränderten anderen Fuse-Werten.

U4 erhielt ausschließlich ATtiny13A_V2_N9_ID3.hex (SHA-256 b5e1c77f5eebedfa412f03b79ede44cf3df340f4a2bf29af53c101b0ff53eb97). Original-Fuses 6A/FF, LOCK 3F, Signatur 1E9007. AVRDUDE hat 688 Firmwarebytes geschrieben und verifiziert. Beim anschließenden Fuses-Schritt brach die Kommunikation ab (stk500v2 initialization failed). Wiederholte lesende Versuche, einschließlich einer langsameren ISP-Verbindung mit -B100, waren erfolglos. Nicht mit -F oder -V fortfahren, kein erneutes Löschen. USB-Adapter, Stecker, RESET und 3,3-V-Versorgung prüfen. Nach erneuter Anschlusskontrolle war der Controller wieder erreichbar; die bereits geschriebene ID-3-Firmware wurde vollständig rückgelesen und stimmte. Erst dann Fuses wie in Kapitel 4 gesetzt und nochmals unabhängig rückgelesen, ohne die Firmware erneut zu löschen.

| Prüfpunkt | Buzzer 3 |
|---|---|
| U1 Signatur | 1E9227 |
| U1 Firmware | HOLD Rev A, 738 Bytes gültig, 4096 Bytes verglichen |
| U1 BODCFG | 56, bestätigt |
| U4 Signatur | 1E9007 |
| U4 Firmware | N9 ID 3, 688 Bytes gültig, 1024 Bytes verglichen |
| U4 Fuses | LFUSE 76 / HFUSE FB, bestätigt |
| U4 Lockbits | 3F unverändert |
| Akku / Taster / Funk in Halle | noch zu prüfen |

Die elektrische Ursache des vorübergehenden Verbindungsabbruchs wurde nicht bestimmt. Ein isolierter Programmierfehler ist kein Beleg für einen Defekt der Firmware oder der Platine.
