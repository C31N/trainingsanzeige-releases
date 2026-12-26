# Buzzer-Vergussvergleich – relative 433-MHz-Feldmessung
Nur Empfang, kein Senden, keine Programmierung. Keine dBm-, EIRP- oder Reichweitenmessung.
Der Test vergleicht dieselbe Buzzer-ID vor und nach dem Verguss bei identischen Einstellungen.
1. Antenne frei lassen. HackRF und Buzzer auf feste Halterungen, gleiche Ausrichtung und Abstand. Gain so einstellen, dass kein ADC-Clipping auftritt. Gleichwertiger Batteriezustand, gleiche Umgebung.
2. Mit derselben Werkstatt-Konfiguration (2 MS/s, 434,100 MHz, BW 1,75 MHz, Verstärkung fest, RF-AMP aus) vor und nach dem Verguss je genau zehn deutlich getrennte Tastendrücke aufzeichnen. Nur einen Buzzer. Keine Handänderung des Abstands während der Aufnahme.
3. Beide IQ-Dateien und die ausgefüllte Setup-JSON vergleichen:
   python -B verguss_vergleich.py --id 2 --presses 10 --before VORHER.iq --after NACHHER.iq --setup SETUP.json --output VERGLEICH.json
4. Das Programm gibt die Leistungsänderung in relativen dB nur aus, wenn die Qualitätskriterien eingehalten sind. Bei fehlenden CRC-gültigen Wiederholungen, unterschiedlichem Aufbau, Clipping oder zu geringem Störabstand wird die Aussage ausdrücklich gesperrt. Kein Urteil über tatsächliche Reichweite ohne Hallentest.
5. Mindestens eine weitere Messposition in der Halle wiederholen und die Funktion der Hallenempfänger prüfen.

Realer Altbestand 26.12.: ID 2 und 3 jeweils 3/3 Drücke mit vollständigen vier Wiederholungen. Bei ID 2 im Nahbereich erreichten bis zu 29,525 % der I/Q-Komponenten in einem Telegramm-Messfenster den ADC-Anschlag; diese Aufnahme ist nicht für dB-Vergleiche geeignet. ID 3 hatte kein Clipping, aber nur 3 statt 10 Messereignisse. Keine Vergusswirkung gemessen.

Die Setup-Datei benötigt tatsächliche Empfänger- und Antennenbezeichnungen, einen endlichen positiven Abstand, einen gemessenen Winkel 0 bis unter 360 Grad sowie zulässige ganzzahlige RX-Gainwerte. Unklare, doppelte oder nicht endliche JSON-Werte blockieren die Auswertung. Gain-Referenz: https://hackrf.readthedocs.io/en/stable/setting_gain.html
