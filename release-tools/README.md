# Release-Prüfung (nur lesend)

Der manuell gestartete Workflow `verify-release-plan.yml` prüft die eindeutige aktuell veröffentlichte Beta. Modus `inspect` liest nur öffentliche Metadaten ohne Geheimnisse; Modus `verify` prüft zusätzlich die vier Paketdateien und den signierten Pilotnachweis. Er veröffentlicht, ändert und löscht keine Release-Dateien. Die GitHub-Berechtigung ist ausschließlich `contents: read`.

Vorbedingungen:
- Geschützter Default-Branch und aktivierte Unveränderlichkeit für zukünftige Releases.
- Genau eine neuere veröffentlichte Beta oberhalb von Stable; ältere als Stable gelten als Historie, ohne Änderungen an alten Releases.
- Vier vollständige signierte Update-Dateien, separate Ed25519-Prüfschlüssel und ein frischer privater Pilotnachweis über mindestens 48 Stunden fehlerfreien Betrieb.
- Betreibergepflegte aktuelle Sperrliste ohne Einwände.

Die Workflow-Umgebung `release-readonly` muss auf den Default-Branch eingeschränkt sein. Die in der Workflow-Datei benannten Nachweiswerte werden ausschließlich dort vertraulich bereitgestellt; keine echten Schlüssel, Pilotdaten oder Sperrlisten gehören in dieses Repository. Fehlen Nachweise oder bleiben mehrere Beta-Versionen uneindeutig, muss die Prüfung scheitern. Die GitHub-API zeigt Entwürfe nur mit Schreibzugang, die Repository-Einstellung für Unveränderlichkeit nur mit Admin-Lesezugang. Daher prüft GitHub Actions mit seinem reinen Lese-Token ausschließlich das unveränderliche veröffentlichte Paket. Der getrennte lokale CLI-Dry-run ohne `--pilot-only` benötigt die bereits vorhandene Betreiber-Anmeldung, um den nächsten Entwurf und die künftige Unveränderlichkeit zu prüfen, führt aber ausschließlich GET-Anfragen aus. Ein erfolgreicher Dry-run ist **weder eine Freigabe zur Veröffentlichung noch eine Zusicherung einer atomaren Veröffentlichung**.

Lokale synthetische Tests: Python 3.12, OpenSSL 3, pytest und PyYAML.
```sh
python3 -m pytest -q release-tools/test_readonly_protocol.py
python3 release-tools/test_readonly.py
```
