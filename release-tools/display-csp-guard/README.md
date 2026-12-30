# Display-CSP-Regressionsprüfung

Offline-Prüfung für die tatsächlichen Raspberry-Pi- und Web-Releasepakete der Trainingsanzeige. Sie verhindert, dass die Funkprüfung durch über die CSP blockierte Inline-Stile wieder zu schmal dargestellt wird oder Pegelachsen und Senderfarben verloren gehen.

## Starten

Voraussetzungen: Python 3.9 oder neuer, Node.js (geprüft mit 24). Keine weiteren Pakete, kein Browser, keine Installation und kein Netzwerk nötig.

```powershell
python release-tools/display-csp-guard/guard.py ./trainingsanzeige.tar.gz
python release-tools/display-csp-guard/guard.py ./trainingsanzeige-web.json
```

Beide Befehle lesen ausschließlich das jeweilige lokale Releasepaket. Geprüft werden der tatsächliche Einstiegspunkt, Asset-Referenzen, Service-Worker-Hashes/-Größen, die RF-Layout-Regeln, der generierte RF-HTML-Code sowie die Style-Zuweisungen für Breite/Höhe, Achsen und Senderfarben. Zusätzlich kontrolliert ein synthetischer Pegeltest den relativen dB-Bereich mit bekanntem Ruhepegel sowie den dBm-Rückfall ohne Ruhepegel: die beschrifteten Achsgrenzen müssen den unteren und oberen SVG-Kurvenpunkten entsprechen. Das ist keine Kalibrierung. Die JSON-Ausgabe enthält alle Teilprüfungen samt Paket-SHA-256. Exitcode `0` bedeutet bestanden; jeder andere Exitcode (einschließlich fehlender oder nicht mehr eindeutig auffindbarer Assets/Codeabschnitte) bedeutet **nicht bestanden**. Nicht automatisch veröffentlichen, wenn der Prüfer fehlschlägt.

## Abgrenzung

- Statische Paketprüfung und isolierte Ausführung der tatsächlich enthaltenen JavaScript-Funktionen mit synthetischen Hilfsfunktionen und einem simulierten DOM. Kein Test der Browser-CSP zur Laufzeit, keine neue Signaturprüfung und keine physische Hallenabnahme.
- Minifizierte Funktionsnamen/Export-Aliase können sich durch einen Build ändern. Dann müssen die Bindungen im Prüfcode nachvollziehbar dem tatsächlich verwendeten Einstiegspunkt neu zugeordnet und die Regression erneut nachgewiesen werden. Nicht einfach eine fehlgeschlagene Prüfung überspringen.
- Separat weiterhin Signaturen, die echte `/display`-Route im Browser mit strikter CSP und die Hallenanzeige prüfen. Keine Sicherheitsrichtlinie lockern.
