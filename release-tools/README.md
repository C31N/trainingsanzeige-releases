# Release-Prüfung (nur lesend)

Der manuell gestartete Workflow `verify-release-plan.yml` prüft die eindeutige aktuell veröffentlichte Beta. Modus `inspect` liest nur öffentliche Metadaten ohne Geheimnisse; Modus `verify` prüft zusätzlich die vier Paketdateien und den signierten Pilotnachweis. Er veröffentlicht, ändert und löscht keine Release-Dateien. Die GitHub-Berechtigung ist ausschließlich `contents: read`.

Vorbedingungen:
- Geschützter Default-Branch und aktivierte Unveränderlichkeit für zukünftige Releases.
- Genau eine neuere veröffentlichte Beta oberhalb von Stable, oder eine explizite, betreibergepflegte Auswahl des tatsächlich vorgesehenen Pilotstands plus aller abgelösten älteren Betas. Versionen unterhalb von Stable gelten weiterhin als Historie; Releases werden nicht geändert.
- Vier vollständige signierte Update-Dateien, separate Ed25519-Prüfschlüssel und ein frischer privater Pilotnachweis über mindestens 48 Stunden fehlerfreien Betrieb.
- Betreibergepflegte aktuelle Sperrliste ohne Einwände.

Die Workflow-Umgebung `release-readonly` muss auf den Default-Branch eingeschränkt sein. Die in der Workflow-Datei benannten Nachweiswerte werden ausschließlich dort vertraulich bereitgestellt; keine echten Schlüssel, Pilotdaten oder Sperrlisten gehören in dieses Repository. Fehlen Nachweise oder bleiben mehrere Beta-Versionen uneindeutig, muss die Prüfung scheitern. Die öffentlichen Metadaten allein sind kein Nachweis der Pilotzuordnung. Die GitHub-API zeigt Entwürfe nur mit Schreibzugang, die Repository-Einstellung für Unveränderlichkeit nur mit Admin-Lesezugang. Daher prüft GitHub Actions mit seinem reinen Lese-Token ausschließlich das unveränderliche veröffentlichte Paket. Der getrennte lokale CLI-Dry-run ohne `--pilot-only` benötigt die bereits vorhandene Betreiber-Anmeldung, um den nächsten Entwurf und die künftige Unveränderlichkeit zu prüfen, führt aber ausschließlich GET-Anfragen aus. Ein erfolgreicher Dry-run ist **weder eine Freigabe zur Veröffentlichung noch eine Zusicherung einer atomaren Veröffentlichung**.

Lokale synthetische Tests: Python 3.12, OpenSSL 3, pytest und PyYAML.
```sh
python3 -m pytest -q release-tools/test_readonly_protocol.py
python3 release-tools/test_readonly.py
```

## Explizite Pilot-Auswahl (Privater Prüfkontext)

Bei mehreren oberhalb von Stable veröffentlichten Betas kann die bestehende private Sperrliste (format 1) optional ein Objekt `pilot_selection` enthalten. Es hat die Felder `format` (1), `candidate` (die konkret autorisierte Pilotgeneration) und `superseded` (Liste aller ausdrücklich abgelösten aktiven älteren Betas). Jede Identität besteht ausschließlich aus `release_id` (positive numerische GitHub-ID), `tag` (exakter numerischer Tag) und `asset_sha256` (alle vier Dateinamen mit jeweils exakter SHA-256-Prüfsumme ohne Präfix). Die Auswahl muss mit dem tatsächlich vorgesehenen Piloten aus einem vertrauenswürdigen Release-/Installationsnachweis übereinstimmen, nicht allein mit dem höchsten Tag. Unbekannte, neuere, doppelte, fehlende oder abweichende Einträge sperren den Lauf. Eine abgelöste Beta wird nicht verändert oder veröffentlicht. Die Sperrliste, die Releases und alle Prüfsummen werden nach der Verifikation erneut geprüft.

Die Auswahl ersetzt weder den unabhängigen signierten 48-Stunden-Nachweis noch die unveränderliche Paketgeneration oder eine aktuelle Einwandliste. Ohne Auswahl bleibt die Mehrdeutigkeit wie bisher ein Blocker. Der Modus `--inspect-public` besitzt absichtlich keinen privaten Prüfkontext. Die Änderung erteilt keine Publikationsberechtigung und führt keine Veröffentlichung durch. Ein tatsächlicher Automatismus für eine stille Freigabe und das passende autorisierte Veröffentlichungssystem sind hiervon getrennt.
