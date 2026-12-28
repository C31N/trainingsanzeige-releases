#!/usr/bin/env python3
"""Read-only check of a proposed Training Display release transition. Never publishes."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


TAG = re.compile(r"trainingsanzeige-v(0|[1-9][0-9]{0,3})\.(0|[1-9][0-9]{0,3})\.(0|[1-9][0-9]{0,3})")
REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
DIGEST = re.compile(r"[a-f0-9]{64}")
MANIFEST = "trainingsanzeige.json"
SIGNATURE = "trainingsanzeige.sig"
PI = "trainingsanzeige.tar.gz"
WEB = "trainingsanzeige-web.json"
ASSET_LIMITS = {MANIFEST: 65536, SIGNATURE: 64, PI: 100 * 1024**2, WEB: 12 * 1024**2}
SOAK = timedelta(hours=48)
MAX_PROOF_AGE = timedelta(hours=1)


class Blocked(ValueError):
    """The release must not advance."""


def parse_tag(tag):
    m = TAG.fullmatch(tag) if isinstance(tag, str) else None
    if not m:
        raise Blocked("Nur exakte numerische Trainingsanzeige-Tags sind zulässig.")
    return tuple(map(int, m.groups()))


def release_order(tag):
    major, minor, patch = parse_tag(tag)
    return major, int((major, minor) == (2, 5)), minor, patch


def instant(value):
    try:
        if not isinstance(value, str):
            raise TypeError("timestamp must be text")
        # GitHub RFC3339 timestamps use literal Z. Python 3.10's parser
        # only accepts an explicit UTC offset; accept both without
        # granting timezone-less dates.
        normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            raise ValueError
        return dt.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError) as error:
        raise Blocked("Ungültige Zeitangabe ohne eindeutige Zeitzone.") from error


def unique_object(members):
    result = {}
    for key, value in members:
        if key in result:
            raise Blocked("Doppelter Schlüssel im JSON.")
        result[key] = value
    return result


def json_object(raw):
    try:
        result = json.loads(raw, object_pairs_hook=unique_object)
    except (json.JSONDecodeError, UnicodeError) as error:
        raise Blocked("Ungültiges JSON.") from error
    if not isinstance(result, dict):
        raise Blocked("JSON-Objekt erwartet.")
    return result


def read_limited(path, limit):
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    if not raw or len(raw) > limit:
        raise Blocked("Datei ist leer oder überschreitet ihre zulässige Größe.")
    return raw


def verify_signature(openssl, public_key, data, signature):
    if not public_key.is_file() or signature.stat().st_size != 64:
        raise Blocked("Öffentlicher Prüfschlüssel oder Ed25519-Signatur ungültig.")
    result = subprocess.run(
        [openssl, "pkeyutl", "-verify", "-pubin", "-inkey", str(public_key),
         "-rawin", "-in", str(data), "-sigfile", str(signature)],
        capture_output=True, timeout=20,
    )
    if result.returncode:
        raise Blocked("Signatur konnte nicht mit dem hinterlegten öffentlichen Schlüssel bestätigt werden.")


def canonical_public_key(openssl, path):
    result = subprocess.run(
        [openssl, "pkey", "-pubin", "-in", str(path), "-outform", "DER"],
        capture_output=True, timeout=20,
    )
    if result.returncode or not result.stdout:
        raise Blocked("Hinterlegter öffentlicher Schlüssel konnte nicht gelesen werden.")
    return result.stdout


def distinct_keys(openssl, release_key, pilot_key):
    if pilot_key and canonical_public_key(openssl, release_key) == canonical_public_key(openssl, pilot_key):
        raise Blocked("Pilotnachweis und Release brauchen getrennte Prüfschlüssel.")


def manifest_artifacts(raw, tag):
    manifest = json_object(raw)
    version = tag.removeprefix("trainingsanzeige-v")
    if manifest.get("format") != 2 or manifest.get("version") != version:
        raise Blocked("Signiertes Manifest passt nicht zum Tag.")
    if parse_tag(tag)[:2] == (2, 5) and manifest.get("release_series") != "training-2026-v2.5":
        raise Blocked("Für 2.5.x fehlt die signierte Kennung der neuen Reihe.")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict) or set(artifacts) != {"pi", "web"}:
        raise Blocked("Pi und Web müssen im selben signierten Manifest stehen.")
    expected = {}
    for kind, asset in (("pi", PI), ("web", WEB)):
        item = artifacts[kind]
        if (not isinstance(item, dict) or item.get("name") != asset or
                item.get("version") != version or not DIGEST.fullmatch(str(item.get("sha256", "")))):
            raise Blocked("Ein signierter Pi-/Web-Paketdatensatz ist ungültig.")
        expected[asset] = item["sha256"]
    return expected


def release_list(rows):
    by_tag = {}
    for row in rows:
        tag = row.get("tag_name")
        if not isinstance(tag, str) or not TAG.fullmatch(tag):
            continue
        if tag in by_tag:
            raise Blocked("GitHub meldet doppelte Release-Tags.")
        if (type(row.get("draft")) is not bool or type(row.get("prerelease")) is not bool
                or type(row.get("id")) is not int or row["id"] <= 0):
            raise Blocked("GitHub meldet unvollständige Release-Metadaten.")
        by_tag[tag] = row
    return by_tag


def asset_snapshot(row):
    items = row.get("assets")
    if not isinstance(items, list) or len(items) != len(ASSET_LIMITS):
        raise Blocked("Genau die vier signierten Pi-/Web-Updatedateien werden erwartet.")
    found = {}
    for item in items:
        if not isinstance(item, dict):
            raise Blocked("Ungültige Paketmetadaten.")
        name, digest, size, aid = (item.get(k) for k in ("name", "digest", "size", "id"))
        if (not isinstance(name, str) or name in found or name not in ASSET_LIMITS
                or type(size) is not int or not 1 <= size <= ASSET_LIMITS[name]
                or type(aid) is not int or aid <= 0 or item.get("state") != "uploaded"
                or not isinstance(digest, str) or not digest.startswith("sha256:")
                or not DIGEST.fullmatch(digest[7:])):
            raise Blocked("Fehlendes, ungültiges oder nicht vollständig hochgeladenes Paket.")
        found[name] = (aid, size, digest[7:])
    if len({v[0] for v in found.values()}) != len(found):
        raise Blocked("GitHub meldet doppelte Paket-IDs.")
    return found


def snapshot(row):
    return row["id"], row["tag_name"], row["draft"], row["prerelease"], row.get("immutable"), row.get("published_at"), asset_snapshot(row)


def no_objections(holds, tags):
    blocked = holds.get("blocked_tags")
    if (holds.get("format") != 1 or type(holds.get("paused")) is not bool
            or not isinstance(blocked, dict)
            or any(not TAG.fullmatch(tag) or not isinstance(reason, str) or not reason.strip()
                   for tag, reason in blocked.items())):
        raise Blocked("Sperrliste ist unvollständig oder ungültig.")
    if holds["paused"]:
        raise Blocked("Freigabelauf ist durch die Release-Verwaltung pausiert.")
    if any(tag in blocked for tag in tags):
        raise Blocked("Eine beteiligte Version hat einen offenen Einwand.")


def validate_evidence(proof, *, repo, pilot, beta, assets, now):
    tag = beta["tag_name"]
    version = tag.removeprefix("trainingsanzeige-v")
    if (proof.get("format") != 1 or proof.get("repository") != repo
            or proof.get("pilot_id") != pilot or proof.get("release_id") != beta["id"]
            or proof.get("tag") != tag or proof.get("asset_sha256") != {k: v[2] for k, v in assets.items()}
            or proof.get("status") != "healthy" or proof.get("rolled_back") is not False
            or proof.get("pi_version") != version or proof.get("web_version") != version):
        raise Blocked("Dalum-Abnahme gilt nicht für genau diese fehlerfreie Paketgeneration.")
    published = instant(beta.get("published_at"))
    since, observed = (instant(proof.get(k)) for k in ("healthy_since", "observed_at"))
    if not published <= since <= observed <= now or now - observed > MAX_PROOF_AGE:
        raise Blocked("Dalum-Nachweis ist zu alt oder seine Zeitfolge ist unplausibel.")
    if observed - since < SOAK:
        raise Blocked("Die Dalumer Beta benötigt 48 Stunden bestätigte störungsfreie Laufzeit.")


MAX_INTERVAL=timedelta(hours=1)
MAX_WINDOWS=96


def require(condition,reason):
    if not condition: raise Blocked(reason)


def validate_coverage(proof, *, repo, pilot, beta, assets, now):
    """Called only AFTER exact proof bytes and independent signature have been verified.

    This is a structure/consistency gate, not a way to prove a monitor's assertions.
    No signing, collector, production source, user interaction or API writes exist here.
    """
    require(isinstance(proof,dict) and type(proof.get('format')) is int and proof['format']==2,
            'Unabhängiger Pilotnachweis mit lückenloser Intervallabdeckung erforderlich.')
    # Retain exact identity, asset, version, time and soak validation from the prior gate.
    validate_evidence({**proof,'format':1},repo=repo,pilot=pilot,beta=beta,assets=assets,now=now)
    require(proof.get('coverage_kind')=='independent_continuous_health_journal_v1',
            'Kontinuierlicher unabhängiger Überwachungsnachweis fehlt.')
    require(proof.get('source_generation') and isinstance(proof['source_generation'],str)
            and len(proof['source_generation'])<=128,'Unklare Monitor-Generation.')
    windows=proof.get('coverage')
    require(isinstance(windows,list) and 1<=len(windows)<=MAX_WINDOWS,'Keine gültige Intervallliste.')
    start,end=instant(proof['healthy_since']),instant(proof['observed_at'])
    cursor=start; last_seq=None; last_event=None
    version=beta['tag_name'].removeprefix('trainingsanzeige-v')
    for w in windows:
        require(isinstance(w,dict),'Ungültiges Monitorintervall.')
        a,b=instant(w.get('from')),instant(w.get('to'))
        require(a==cursor and a<b and b-a<=MAX_INTERVAL and b<=end,'Zeitlücke, Überlappung oder zu langes Monitorintervall.')
        seq=w.get('sequence');j0=w.get('journal_start');j1=w.get('journal_end')
        require(all(type(x) is int and 0<=x<2**63 for x in (seq,j0,j1)), 'Ungültige Monitor- oder Journalfolge.')
        require((last_seq is None or seq==last_seq+1) and (last_event is None or j0==last_event) and j1>=j0,
                'Monitor- oder Journalfolge hat eine Lücke, Wiederholung oder Rücksetzung.')
        require(w.get('source_generation')==proof['source_generation'], 'Monitor-Generation wechselte während des Piloten.')
        require(w.get('health_journal_complete') is True and w.get('device_continuously_reachable') is True
                and w.get('services_continuously_ready') is True, 'Monitorabdeckung nicht vollständig gesund.')
        require(w.get('pi_version')==version and w.get('web_version')==version, 'Versionswechsel während Pilotbetrieb.')
        for field in ('outages','update_failures','rollbacks','unresolved_alerts'):
            require(type(w.get(field)) is int and w[field]==0,'Ausfall, Fehler, Rückfall oder Alarm im Pilotintervall.')
        cursor=b;last_seq=seq;last_event=j1
    require(cursor==end,'Pilotnachweis endet vor der Beobachtungszeit.')
    return {'intervals':len(windows),'covered_seconds':int((end-start).total_seconds()),'source_generation':proof['source_generation'],
            'identity_and_interval_consistency':True,'signature_must_be_verified_separately':True}


def validate_pilot_proof(proof, *, repo, pilot, beta, assets, now, require_coverage):
    """Preserve old metadata-only dry-run compatibility, never treat it as coverage."""
    if require_coverage or proof.get("format") == 2:
        return validate_coverage(proof, repo=repo, pilot=pilot, beta=beta, assets=assets, now=now)
    validate_evidence(proof, repo=repo, pilot=pilot, beta=beta, assets=assets, now=now)
    return None


@dataclass
class Plan:
    candidate: dict
    beta: dict | None
    stable: dict | None


def choose_plan(rows, candidate_tag):
    releases = release_list(rows)
    candidate = releases.get(candidate_tag)
    if not candidate or not candidate["draft"]:
        raise Blocked("Kandidat muss als vorhandener GitHub-Entwurf bereitliegen.")
    stable = max((r for r in releases.values() if not r["draft"] and not r["prerelease"]),
                 default=None, key=lambda r: release_order(r["tag_name"]))
    betas = [r for r in releases.values() if not r["draft"] and r["prerelease"]
             and (stable is None or release_order(r["tag_name"]) > release_order(stable["tag_name"]))]
    if len(betas) > 1:
        raise Blocked("Mehrere veröffentlichte Betas; zuerst eindeutigen Pilotstand herstellen.")
    beta = betas[0] if betas else None
    current = [r for r in (beta, stable) if r]
    if any(release_order(candidate_tag) <= release_order(r["tag_name"]) for r in current):
        raise Blocked("Kandidat ist nicht neuer als die veröffentlichten Kanäle.")
    if beta and stable and release_order(beta["tag_name"]) <= release_order(stable["tag_name"]):
        raise Blocked("Beta ist nicht neuer als Stable; keine automatische Herabstufung.")
    if beta and beta.get("immutable") is not True:
        raise Blocked("Die veröffentlichte Beta ist nicht unveränderlich.")
    return Plan(candidate, beta, stable)


def choose_public_pilot(rows, beta_tag):
    """Only public published objects: old versions below Stable are history."""
    parse_tag(beta_tag)
    releases = release_list(rows)
    stable = max((r for r in releases.values() if not r["draft"] and not r["prerelease"]),
                 default=None, key=lambda r: release_order(r["tag_name"]))
    betas = [r for r in releases.values() if not r["draft"] and r["prerelease"]
             and (stable is None or release_order(r["tag_name"]) > release_order(stable["tag_name"]))]
    if len(betas) != 1 or betas[0]["tag_name"] != beta_tag:
        raise Blocked("Kein eindeutig aktueller veröffentlichter Beta-Tag.")
    beta=betas[0]
    if beta.get("immutable") is not True:
        raise Blocked("Die aktuelle Beta ist noch veränderbar; keine Freigabe.")
    return beta, stable

def public_disposition(gh, args, working, now, *, target_tag=None, rows=None):
    """Select the sole current pilot or verify exact, signed supersession."""
    target_tag = args.candidate if target_tag is None else target_tag
    fields = ('operator_id', 'operator_key', 'disposition', 'disposition_signature')
    supplied = [getattr(args, name, None) for name in fields]
    if not any(value is not None for value in supplied):
        beta, stable = public_snapshot(gh, args.candidate)
        return beta, stable, (), None
    if not all(supplied) or not args.pilot_key or not args.release_key:
        raise Blocked("Signierte Betreiber-Disposition ist unvollständig.")
    keys = [canonical_public_key(args.openssl, key)
            for key in (args.release_key, args.pilot_key, args.operator_key)]
    if len(set(keys)) != 3:
        raise Blocked("Betreiber, Pilot und Release brauchen getrennte Prüfschlüssel.")
    raw = read_limited(args.disposition, 65536)
    sig = read_limited(args.disposition_signature, 64)
    local, local_sig = working / "disposition.json", working / "disposition.sig"
    local.write_bytes(raw)
    local_sig.write_bytes(sig)
    verify_signature(args.openssl, args.operator_key, local, local_sig)
    proof = json_object(raw)
    required = {"format", "repository", "operator_id", "target_tag", "target_release_id",
                "issued_at", "expires_at", "retired"}
    if (set(proof) != required or type(proof["format"]) is not int or proof["format"] != 1
            or proof["repository"] != args.repo or proof["operator_id"] != args.operator_id
            or proof["target_tag"] != target_tag
            or type(proof["target_release_id"]) is not int or proof["target_release_id"] <= 0):
        raise Blocked("Betreiber-Disposition passt nicht zur Pilotidentität.")
    issued, expires = instant(proof["issued_at"]), instant(proof["expires_at"])
    if not issued <= now <= expires or expires - issued > timedelta(days=7):
        raise Blocked("Betreiber-Disposition ist abgelaufen oder zeitlich ungültig.")
    if not isinstance(proof["retired"], list):
        raise Blocked("Ungültige Betreiber-Disposition.")
    retired = {}
    for entry in proof["retired"]:
        if (not isinstance(entry, dict) or set(entry) != {"tag", "release_id", "disposition"}
                or entry["disposition"] != "superseded"
                or type(entry["release_id"]) is not int or entry["release_id"] <= 0):
            raise Blocked("Ungültiger Eintrag für ersetzte Beta.")
        tag = entry["tag"]
        parse_tag(tag)
        if tag in retired or entry["release_id"] in retired.values():
            raise Blocked("Doppelte ersetzte Beta.")
        retired[tag] = entry["release_id"]
    selection = (proof["target_release_id"], retired)
    beta, stable, retired_snapshot = disposition_snapshot(gh, target_tag, selection, rows=rows)
    return beta, stable, retired_snapshot, (selection, raw, sig)


def disposition_snapshot(gh, beta_tag, selection, *, rows=None):
    target_id, retired = selection
    parse_tag(beta_tag)
    releases = release_list(gh.releases() if rows is None else rows)
    if len({r["id"] for r in releases.values()}) != len(releases):
        raise Blocked("GitHub meldet doppelte Release-IDs.")
    stable = max((r for r in releases.values() if not r["draft"] and not r["prerelease"]),
                 default=None, key=lambda r: release_order(r["tag_name"]))
    betas = [r for r in releases.values() if not r["draft"] and r["prerelease"]
             and (stable is None or release_order(r["tag_name"]) > release_order(stable["tag_name"]))]
    if not betas:
        raise Blocked("Kein aktueller Beta-Tag.")
    beta = max(betas, key=lambda r: release_order(r["tag_name"]))
    if beta["tag_name"] != beta_tag or beta["id"] != target_id or beta.get("immutable") is not True:
        raise Blocked("Disposition gilt nicht für die neueste unveränderliche Beta.")
    older = [r for r in betas if r is not beta]
    if retired != {r["tag_name"]: r["id"] for r in older}:
        raise Blocked("Disposition deckt nicht exakt alle übrigen aktuellen Betas ab.")
    # Superseded releases need no artifact approval: precisely none can be
    # promoted here. Keep their channel identity in the final consistency gate.
    identities = tuple(sorted((r["tag_name"], r["id"], r["draft"], r["prerelease"],
                               r.get("immutable"), r.get("published_at")) for r in older))
    if snapshot(gh.release(beta["id"])) != snapshot(beta):
        raise Blocked("Beta änderte sich während der Prüfung.")
    return beta, stable, identities


def public_snapshot(gh, tag):
    beta, stable = choose_public_pilot(gh.releases(), tag)
    if snapshot(gh.release(beta["id"])) != snapshot(beta):
        raise Blocked("Beta änderte sich während der Prüfung.")
    return beta, stable

def perform_public(gh,args,working,now):
    # The least-privilege GitHub Actions token cannot list private drafts or
    # read repository administration settings. Check the immutable RELEASE
    # itself. A separate local admin preflight checks the next draft and setting.
    beta,stable,retired,disposition=public_disposition(gh,args,working,now)
    tags=[beta["tag_name"]]+[row[0] for row in retired]
    initial_holds=read_limited(args.holds,65536)
    no_objections(json_object(initial_holds),tags)
    if not all((args.pilot_id,args.pilot_key,args.evidence,args.evidence_signature)):
        raise Blocked("Signierter Pilotnachweis fehlt.")
    artifacts=verify_release(gh,beta,working,args.openssl,args.release_key)
    proof,signature=working/"pilot.json",working/"pilot.sig"
    proof.write_bytes(read_limited(args.evidence,65536))
    signature.write_bytes(read_limited(args.evidence_signature,64))
    verify_signature(args.openssl,args.pilot_key,proof,signature)
    coverage=validate_pilot_proof(json_object(proof.read_bytes()),repo=args.repo,pilot=args.pilot_id,
                                  beta=beta,assets=artifacts,now=now,require_coverage=disposition is not None)
    if disposition:
        selection,raw,sig=disposition
        if read_limited(args.disposition,65536)!=raw or read_limited(args.disposition_signature,64)!=sig:
            raise Blocked("Betreiber-Disposition wurde während der Prüfung geändert.")
        after,after_stable,after_retired=disposition_snapshot(gh,args.candidate,selection)
        if after_retired!=retired:
            raise Blocked("Ersetzte Beta-Identitäten wurden während der Prüfung geändert.")
    else:
        after,after_stable=public_snapshot(gh,args.candidate)
    if (snapshot(after)!=snapshot(beta) or
        ((after_stable["id"],after_stable["tag_name"]) if after_stable else None)!=
        ((stable["id"],stable["tag_name"]) if stable else None)):
        raise Blocked("Release-Kanäle haben sich während der Prüfung geändert.")
    current_holds=read_limited(args.holds,65536)
    no_objections(json_object(current_holds),tags)
    if current_holds!=initial_holds:raise Blocked("Einwandliste wurde während der Prüfung geändert.")
    return {"mode":"public-beta-dry-run","verified_beta":beta["tag_name"],
            "requires_separate_draft_and_admin_preflight":True,"publication_authorized":False,
            "operator_disposition_verified":disposition is not None,
            "superseded_beta_count":len(retired),"coverage_verified":coverage is not None,
            "coverage":coverage}


class GitHub:
    def __init__(self, repo, gh):
        if not REPO.fullmatch(repo):
            raise Blocked("Ungültiges Release-Repository.")
        self.repo = repo
        self.gh = gh

    def _api(self, path, *args):
        output = subprocess.run(
            [self.gh, "api", "--hostname", "github.com", "--method", "GET", "-H", "Accept: application/vnd.github+json",
             f"repos/{self.repo}/{path}", *args],
            capture_output=True, timeout=90,
        )
        if output.returncode:
            raise Blocked("GitHub konnte den angeforderten Release-Schritt nicht bestätigen.")
        try:
            return json.loads(output.stdout)
        except (json.JSONDecodeError, UnicodeError) as error:
            raise Blocked("GitHub meldet keine gültigen Release-Daten.") from error

    def releases(self):
        pages = self._api("releases?per_page=100", "--paginate", "--slurp")
        if not isinstance(pages, list) or not all(isinstance(p, list) for p in pages):
            raise Blocked("GitHub-Releaseliste konnte nicht vollständig gelesen werden.")
        return [r for p in pages for r in p]

    def immutable_enabled(self):
        return self._api("immutable-releases").get("enabled") is True

    def release(self, release_id):
        return self._api(f"releases/{release_id}")

    def download(self, asset_id, dst):
        # Use the authenticated, exact asset ID, also for drafts. Never follow
        # an arbitrary browser_download_url provided by release metadata.
        with dst.open("xb") as file:
            run = subprocess.run(
                [self.gh, "api", "--hostname", "github.com", "--method", "GET", "-H", "Accept: application/octet-stream",
                 f"repos/{self.repo}/releases/assets/{asset_id}"],
                stdout=file, stderr=subprocess.PIPE, timeout=180,
            )
        if run.returncode:
            raise Blocked("GitHub-Paket konnte nicht gelesen werden.")



def verify_release(gh, row, workspace, openssl, release_key):
    expected = asset_snapshot(row)
    for name, (aid, size, digest) in expected.items():
        dest = workspace / name
        gh.download(aid, dest)
        if dest.stat().st_size != size:
            raise Blocked("Heruntergeladene Paketgröße weicht von GitHub ab.")
        with dest.open("rb") as f:
            # Streaming works on Python 3.10 as well as newer runners.
            hasher = hashlib.sha256()
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                hasher.update(chunk)
            if hasher.hexdigest() != digest:
                raise Blocked("Heruntergeladene Paketprüfsumme weicht von GitHub ab.")
    verify_signature(openssl, release_key, workspace / MANIFEST, workspace / SIGNATURE)
    signed = manifest_artifacts(read_limited(workspace / MANIFEST, ASSET_LIMITS[MANIFEST]), row["tag_name"])
    if any(digest != expected[name][2] for name, digest in signed.items()):
        raise Blocked("Heruntergeladene Pi-/Web-Pakete weichen vom signierten Manifest ab.")
    if snapshot(gh.release(row["id"])) != snapshot(row):
        raise Blocked("Release änderte sich während der Prüfung.")
    return expected


def compare_plan(before, after):
    for old, new in zip((before.candidate, before.beta, before.stable),
                        (after.candidate, after.beta, after.stable)):
        if bool(old) != bool(new):
            raise Blocked("Release-Kanäle haben sich während der Prüfung geändert.")
        if old is None:
            continue
        if old is before.stable:
            same = (old["id"], old["tag_name"]) == (new["id"], new["tag_name"])
        else:
            same = snapshot(old) == snapshot(new)
        if not same:
            raise Blocked("Release-Kanäle haben sich während der Prüfung geändert.")


def draft_plan_with_disposition(rows, candidate, pilot, stable, retired):
    """Apply the existing draft gate only to the exact signed current selection."""
    retired_ids = {row[1] for row in retired}
    plan = choose_plan([row for row in rows if row.get("id") not in retired_ids], candidate)
    if plan.beta != pilot or plan.stable != stable:
        raise Blocked("Entwurfsplan stimmt nicht mit der signierten Pilotidentität überein.")
    return plan


def perform(gh, args, working, now):
    parse_tag(args.candidate)
    rows = gh.releases()
    disposition_fields = ("operator_id", "operator_key", "disposition", "disposition_signature", "pilot_tag")
    has_disposition = any(getattr(args, name, None) is not None for name in disposition_fields)
    disposition = None
    retired = ()
    if has_disposition:
        pilot_tag = getattr(args, "pilot_tag", None)
        if not pilot_tag:
            raise Blocked("Expliziter aktueller Pilot-Tag für Entwurfsprüfung fehlt.")
        parse_tag(pilot_tag)
        pilot, stable, retired, disposition = public_disposition(gh, args, working, now,
                                                               target_tag=pilot_tag, rows=rows)
        if disposition is None:
            raise Blocked("Signierte Betreiber-Disposition für Entwurfsprüfung fehlt.")
        plan = draft_plan_with_disposition(rows, args.candidate, pilot, stable, retired)
    else:
        plan = choose_plan(rows, args.candidate)
    tags = [r["tag_name"] for r in (plan.candidate, plan.beta) if r] + [r[0] for r in retired]
    initial_holds = read_limited(args.holds, 65536)
    no_objections(json_object(initial_holds), tags)
    if not gh.immutable_enabled():
        raise Blocked("Unveränderliche Veröffentlichungen sind für dieses Repository nicht aktiviert.")
    candidate_dir = working / "candidate"
    candidate_dir.mkdir()
    new_assets = verify_release(gh, plan.candidate, candidate_dir, args.openssl, args.release_key)
    old_assets = None
    coverage = None
    if plan.beta:
        if not all((args.pilot_id, args.pilot_key, args.evidence, args.evidence_signature)):
            raise Blocked("Signierter Dalum-Pilotnachweis fehlt.")
        beta_dir = working / "beta"
        beta_dir.mkdir()
        old_assets = verify_release(gh, plan.beta, beta_dir, args.openssl, args.release_key)
        verified_evidence = working / "evidence.json"
        verified_signature = working / "evidence.sig"
        # Verify and parse the same bytes, regardless of parallel file updates.
        verified_evidence.write_bytes(read_limited(args.evidence, 65536))
        verified_signature.write_bytes(read_limited(args.evidence_signature, 64))
        verify_signature(args.openssl, args.pilot_key, verified_evidence, verified_signature)
        coverage = validate_pilot_proof(json_object(verified_evidence.read_bytes()), repo=args.repo,
                                        pilot=args.pilot_id,beta=plan.beta,assets=old_assets,now=now,
                                        require_coverage=disposition is not None)
    final_rows = gh.releases()
    if disposition:
        selection, raw, sig = disposition
        after, after_stable, after_retired = disposition_snapshot(gh, pilot_tag, selection, rows=final_rows)
        if (after_retired != retired or read_limited(args.disposition,65536) != raw
                or read_limited(args.disposition_signature,64) != sig):
            raise Blocked("Betreiber-Disposition oder ersetzte Beta-Identitäten wurden geändert.")
        final_plan = draft_plan_with_disposition(final_rows, args.candidate, after, after_stable, after_retired)
    else:
        final_plan = choose_plan(final_rows, args.candidate)
    compare_plan(plan, final_plan)
    if not gh.immutable_enabled():
        raise Blocked("Unveränderliche Veröffentlichungen wurden während der Prüfung deaktiviert.")
    final_holds = read_limited(args.holds, 65536)
    no_objections(json_object(final_holds), tags)
    if initial_holds != final_holds:
        raise Blocked("Einwandliste wurde während der Prüfung geändert.")
    summary = {"mode": "dry-run",
               "release_to_stable": plan.beta["tag_name"] if plan.beta else None,
               "release_to_beta": plan.candidate["tag_name"]}
    summary.update(coverage_verified=coverage is not None, coverage=coverage, publication_authorized=False)
    if disposition:
        summary.update(operator_disposition_verified=True, superseded_beta_count=len(retired))
    return summary


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo", required=True)
    cli.add_argument("--candidate", required=True)
    cli.add_argument("--release-key", type=Path, help="Fest hinterlegter öffentlicher Releaseschlüssel")
    cli.add_argument("--holds", type=Path, help="Private, betreibergepflegte Einwandliste")
    cli.add_argument("--pilot-id")
    cli.add_argument("--pilot-key", type=Path, help="Separater öffentlicher Nachweisschlüssel des Piloten")
    cli.add_argument("--evidence", type=Path)
    cli.add_argument("--evidence-signature", type=Path)
    cli.add_argument("--pilot-tag", help="Exakter aktueller Pilot für den signierten lokalen Entwurfs-Dry-run")
    cli.add_argument("--operator-id")
    cli.add_argument("--operator-key", type=Path)
    cli.add_argument("--disposition", type=Path)
    cli.add_argument("--disposition-signature", type=Path)
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument("--inspect-public", action="store_true")
    mode.add_argument("--pilot-only", action="store_true")
    cli.add_argument("--openssl", default="openssl")
    cli.add_argument("--gh", default="gh")
    args = cli.parse_args(argv)
    try:
        supplied_disposition = any(value is not None for value in (args.operator_id,args.operator_key,args.disposition,args.disposition_signature))
        if args.inspect_public and (supplied_disposition or args.pilot_tag is not None):
            raise Blocked("Öffentliche Metadatenprüfung akzeptiert keinen privaten Prüfkontext.")
        if args.pilot_only and args.pilot_tag is not None:
            raise Blocked("Pilot-Dry-run verwendet bereits den expliziten Kandidaten-Tag.")
        gh=GitHub(args.repo,args.gh)
        if args.inspect_public:
            beta,stable=public_snapshot(gh,args.candidate)
            result={"mode":"public-metadata-only","beta":beta["tag_name"],
                    "immutable":True,"publication_authorized":False}
        else:
            if not args.release_key or not args.holds:raise Blocked("Privater Prüfkontext fehlt.")
            distinct_keys(args.openssl, args.release_key, args.pilot_key)
            with tempfile.TemporaryDirectory(prefix="wfd-channels-") as tmp:
                check=perform_public if args.pilot_only else perform
                result=check(gh,args,Path(tmp),datetime.now(timezone.utc))
    except (Blocked, OSError, subprocess.SubprocessError) as error:
        message = str(error) if isinstance(error, Blocked) else "Datei oder benötigtes Werkzeug nicht verfügbar."
        print(f"Freigabe gestoppt: {message}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
