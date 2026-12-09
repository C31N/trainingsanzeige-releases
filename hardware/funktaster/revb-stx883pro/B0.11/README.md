# Funkbuzzer B0.11 für die Musterfertigung

Die Revision baut auf der in Dalum eingesetzten B0.10-S2 auf. Die Betreiber haben die Funktion der eingesetzten Buzzer bestätigt. Bei der Bestückung waren offene Durchkontaktierungen in Lötflächen aufgefallen, unter anderem an Q4 und C1. Die neun bestückten Boards wurden nachbearbeitet.

## Bestellen, programmieren und prüfen

1. Für ein Muster die drei Dateien im Unterordner [Fertigung](fertigung/) zusammen verwenden. Leiterplatte 30 × 70 mm, zwei Kupferlagen. In der Bestückungsvorschau alle 35 SMD-Positionen mit der [Bestückungszeichnung](Bestueckung.pdf) vergleichen. D2 (SS14) hat die Kathode an BAT, Pin 1. Der zweite Anschluss ist BAT_FUSED.
2. [Schaltplan](Schaltplan.pdf) und [KiCad-Quellen](kicad/) enthalten die Anschlussbezeichnungen. Die bewährten Footprints, Bohrungen für die Befestigung, Steckerpositionen und Funkfirmware sind unverändert.
3. [Programmierung und Musterprüfung](Programmierung-und-Musterpruefung.pdf) ausdrucken. Den zwei Controllern die jeweils passende Firmware geben. Für jeden Buzzer eine eigene U4-ID wählen.
4. Erstes gefertigtes Muster am tatsächlichen Empfänger testen und das Ergebnis festhalten. Eine Serienfreigabe steht aus.

## Geprüfter CAD-Stand

31 von 46 Durchkontaktierungen wurden verlegt. Der kleinste geprüfte Abstand zwischen dem Kupferring einer Durchkontaktierung und der rechteckigen Hüllfläche eines SMD-Lands beträgt 0,125 mm. Alle Via-Koordinaten wurden in den exportierten Bohrdaten wiedergefunden. Netz- und Bauteilzuordnung sowie die CPL-Koordinaten und Drehungen stimmen mit der bestellten Variante überein. KiCad 8.0.9 meldet null DRC-/ERC-Verstöße, unverbundene Stellen und Abweichungen zwischen Schaltplan und Layout. Die Prüfberichte liegen unter [Prüfung](pruefung/).

Die Fernbedienung und die ältere V5-Nachrüstplatine haben eigene Unterlagen. Der [Fertigungsvorgänger B0.10-S2](https://github.com/C31N/trainingsanzeige-releases/tree/main/hardware/funktaster/revb-stx883pro/dokumentation-b10-d2) bleibt zur Wartung vorhandener Geräte erreichbar.
