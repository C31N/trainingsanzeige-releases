# Release-Prüfung (nur lesend)

Die noch nicht aktivierte Vorlage `verify-release-plan.yml.template` für einen manuell gestarteten Workflow prüft einen bereits vorhandenen Release-Entwurf. Er veröffentlicht, ändert und löscht keine Release-Dateien. Die GitHub-Berechtigung ist ausschließlich `contents: read`.

Vorbedingungen:
- Geschützter Default-Branch und aktivierte Unveränderlichkeit für zukünftige Releases.
- Genau ein eindeutiger veröffentlichter Beta-Kandidat (bestehende historische Pre-Releases werden nicht eigenmächtig geändert).
- Vier vollständige signierte Update-Dateien, separate Ed25519-Prüfschlüssel und ein frischer privater Pilotnachweis über mindestens 48 Stunden fehlerfreien Betrieb.
- Betreibergepflegte aktuelle Sperrliste ohne Einwände.

Die Vorlage darf erst nach gesonderter Einrichtung in `.github/workflows/verify-release-plan.yml` übernommen werden. Die Workflow-Umgebung `release-readonly` muss auf den Default-Branch eingeschränkt sein. Die in der Workflow-Datei benannten Nachweiswerte werden ausschließlich dort vertraulich bereitgestellt; keine echten Schlüssel, Pilotdaten oder Sperrlisten gehören in dieses Repository. Fehlen Nachweise oder bleiben mehrere Beta-Versionen uneindeutig, muss die Prüfung scheitern. Ein erfolgreicher Dry-run ist **weder eine Freigabe zur Veröffentlichung noch eine Zusicherung einer atomaren Veröffentlichung**.

Lokale synthetische Tests: Python 3.12, OpenSSL 3, pytest und PyYAML.
```sh
python3 -m pytest -q release-tools/test_readonly_protocol.py
python3 release-tools/test_readonly.py
```
