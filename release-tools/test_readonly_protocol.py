from __future__ import annotations
import hashlib

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace

import pytest


SCRIPT = Path(__file__).resolve().parent / "verify-release-plan.py"
SPEC = importlib.util.spec_from_file_location("update_channel_promotion", SCRIPT)
promotion = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = promotion
SPEC.loader.exec_module(promotion)
UTC = timezone.utc
NOW = datetime(2026, 12, 14, 11, 0, tzinfo=UTC)
STABLE = "trainingsanzeige-v2.21.43"
BETA = "trainingsanzeige-v2.5.0"
NEW = "trainingsanzeige-v2.5.1"
REPO = "example/training-releases"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def release(rid, tag, *, draft=False, beta=False, immutable=True, files=None):
    if files is None:
        files = {f: f.encode() for f in promotion.ASSET_LIMITS}
    return {
        "id": rid, "tag_name": tag, "draft": draft, "prerelease": beta, "immutable": immutable,
        "published_at": None if draft else (NOW - timedelta(days=4)).isoformat(),
        "assets": [{"name": name, "id": rid * 10 + i, "size": len(blob),
                    "digest": "sha256:" + sha(blob), "state": "uploaded"}
                   for i, (name, blob) in enumerate(files.items())],
    }


def evidence(beta):
    v = beta["tag_name"].removeprefix("trainingsanzeige-v")
    return {
        "format": 1, "repository": REPO, "pilot_id": "dalum-approved-pilot",
        "release_id": beta["id"], "tag": beta["tag_name"], "status": "healthy",
        "rolled_back": False, "pi_version": v, "web_version": v,
        "healthy_since": (NOW - timedelta(hours=49)).isoformat(),
        "observed_at": (NOW - timedelta(minutes=5)).isoformat(),
        "asset_sha256": {n: z[2] for n, z in promotion.asset_snapshot(beta).items()},
    }


def test_legacy_and_pilot_order():
    stable = release(1, STABLE)
    beta = release(2, BETA, beta=True)
    draft = release(3, NEW, draft=True)
    plan = promotion.choose_plan([stable, beta, draft], NEW)
    assert plan.stable == stable
    assert plan.beta == beta
    assert plan.candidate == draft


@pytest.mark.parametrize("reason", ["mutable", "multiple", "published", "older", "no-candidate"])
def test_block_ambiguous_or_dangerous_channels(reason):
    stable = release(1, STABLE)
    beta = release(2, BETA, beta=True, immutable=reason != "mutable")
    draft = release(3, NEW, draft=reason != "published")
    rows = [stable, beta, draft]
    target = NEW
    if reason == "multiple":
        rows += [release(4, "trainingsanzeige-v2.21.44", beta=True)]
    if reason == "older":
        target = "trainingsanzeige-v2.21.45"
        rows[2] = release(3, target, draft=True)
    if reason == "no-candidate":
        rows.pop()
    with pytest.raises(promotion.Blocked):
        promotion.choose_plan(rows, target)


@pytest.mark.parametrize("entry", ["global", "beta", "candidate", "invalid"])
def test_hold_gates(entry):
    holds = {"format": 1, "paused": entry == "global", "blocked_tags": {}}
    if entry in ("beta", "candidate"):
        holds["blocked_tags"][BETA if entry == "beta" else NEW] = "Offener Regressionsbericht"
    if entry == "invalid":
        holds.pop("blocked_tags")
    with pytest.raises(promotion.Blocked):
        promotion.no_objections(holds, [NEW, BETA])


@pytest.mark.parametrize("patch", [
    {},
    {"pilot_id": "wrong"},
    {"pi_version": "2.21.43"},
    {"web_version": "2.21.43"},
    {"release_id": 25},
    {"status": "failed"},
    {"rolled_back": True},
    {"asset_sha256": {}},
    {"healthy_since": (NOW - timedelta(hours=47)).isoformat()},
    {"healthy_since": (NOW - timedelta(days=5)).isoformat()},
    {"observed_at": (NOW - timedelta(hours=2)).isoformat()},
    {"observed_at": (NOW + timedelta(seconds=1)).isoformat()},
])
def test_pilot_evidence_binds_health_time_exact_bytes_and_site(patch):
    beta = release(2, BETA, beta=True)
    proof = evidence(beta) | patch
    kwargs = dict(repo=REPO, pilot="dalum-approved-pilot", beta=beta,
                  assets=promotion.asset_snapshot(beta), now=NOW)
    if patch:
        with pytest.raises(promotion.Blocked):
            promotion.validate_evidence(proof, **kwargs)
    else:
        promotion.validate_evidence(proof, **kwargs)


def test_manifest_requires_exact_artifacts_and_signed_series():
    raw = {"format": 2, "version": "2.5.1",
           "artifacts": {"pi": {"name": promotion.PI, "version": "2.5.1", "sha256": "1" * 64},
                         "web": {"name": promotion.WEB, "version": "2.5.1", "sha256": "2" * 64}}}
    with pytest.raises(promotion.Blocked, match="Kennung"):
        promotion.manifest_artifacts(json.dumps(raw), NEW)
    raw["release_series"] = "training-2026-v2.5"
    assert promotion.manifest_artifacts(json.dumps(raw), NEW) == {promotion.PI: "1" * 64, promotion.WEB: "2" * 64}
    raw["artifacts"]["pi"]["name"] = "anders.gz"
    with pytest.raises(promotion.Blocked):
        promotion.manifest_artifacts(json.dumps(raw), NEW)


def test_reject_duplicate_release_or_json_keys():
    row = release(1, STABLE)
    with pytest.raises(promotion.Blocked, match="doppelte"):
        promotion.release_list([row, row])
    with pytest.raises(promotion.Blocked, match="Doppelter"):
        promotion.json_object('{"format": 1, "format": 2}')


def get_openssl():
    candidates = [shutil.which("openssl"), r"C:\Program Files\Git\usr\bin\openssl.exe"]
    result = next((p for p in candidates if p and Path(p).is_file()), None)
    if result is None:
        pytest.skip("OpenSSL 3 not available")
    return result


def make_key(openssl, directory, name):
    private, public = (directory / f"{name}.{s}.pem" for s in ("private", "public"))
    subprocess.run([openssl, "genpkey", "-algorithm", "Ed25519", "-out", str(private)], check=True)
    subprocess.run([openssl, "pkey", "-in", str(private), "-pubout", "-out", str(public)], check=True)
    return private, public


def sign(openssl, key, src, dst):
    subprocess.run([openssl, "pkeyutl", "-sign", "-inkey", str(key), "-rawin", "-in", str(src), "-out", str(dst)],
                   check=True)


def signed_release(openssl, private, temp, rid, tag, **flags):
    version = tag.removeprefix("trainingsanzeige-v")
    files = {promotion.PI: ("pi:" + version).encode(), promotion.WEB: ("web:" + version).encode()}
    manifest = {"format": 2, "version": version, "release_series": "training-2026-v2.5",
                "artifacts": {kind: {"name": name, "sha256": sha(data), "version": version}
                              for kind, (name, data) in zip(("pi", "web"), files.items())}}
    inp, sig = temp / "manifest", temp / "signature"
    inp.write_text(json.dumps(manifest), encoding="utf-8")
    sign(openssl, private, inp, sig)
    files |= {promotion.MANIFEST: inp.read_bytes(), promotion.SIGNATURE: sig.read_bytes()}
    row = release(rid, tag, files=files, **flags)
    return row, {a["id"]: files[a["name"]] for a in row["assets"]}


class FakeGh:
    def __init__(self, rows, assets, *, immutable=True):
        self.rows = {r["id"]: r for r in rows}
        self.assets = assets
        self.actions = []
        self.immutable = immutable
        self.fail_release_id = None

    def releases(self):
        return deepcopy(list(self.rows.values()))

    def release(self, key):
        return deepcopy(self.rows[key])

    def immutable_enabled(self):
        return self.immutable

    def download(self, key, dst):
        dst.write_bytes(self.assets[key])

    def update_flags(self, key, *, beta):
        self.actions.append((key, beta))
        if self.fail_release_id == key:
            raise promotion.Blocked("GitHub fault")
        self.rows[key].update({"draft": False, "prerelease": beta, "immutable": True})
        return self.release(key)


@pytest.mark.parametrize("kind", ["dry-run", "wrong-bytes", "early-report", "mutable-repo", "hold-arrives", "immutability-lost", "draft-changed"])
def test_protocol_with_real_signatures_and_no_live_github(tmp_path, kind):
    ssl = get_openssl()
    private, public = make_key(ssl, tmp_path, "release")
    pilot_private, pilot_public = make_key(ssl, tmp_path, "pilot")
    stable = release(1, STABLE)
    beta, a = signed_release(ssl, private, tmp_path, 2, BETA, beta=True)
    draft, b = signed_release(ssl, private, tmp_path, 3, NEW, draft=True, immutable=False)
    gh = FakeGh([stable, beta, draft], a | b, immutable=kind != "mutable-repo")
    proof = evidence(beta)
    if kind == "early-report":
        proof["healthy_since"] = (NOW - timedelta(hours=30)).isoformat()
    holds, ev, es = (tmp_path / n for n in ("holds.json", "evidence.json", "evidence.sig"))
    holds.write_text('{"format":1,"paused":false,"blocked_tags":{}}', encoding="utf-8")
    ev.write_text(json.dumps(proof), encoding="utf-8")
    sign(ssl, pilot_private, ev, es)
    args = SimpleNamespace(candidate=NEW, repo=REPO, pilot_id=proof["pilot_id"], evidence=ev,
                           evidence_signature=es, holds=holds, openssl=ssl, release_key=public,
                           pilot_key=pilot_public, apply=kind != "dry-run")
    if kind == "wrong-bytes":
        aid = beta["assets"][0]["id"]
        gh.assets[aid] = b"x" * len(gh.assets[aid])
    if kind == "hold-arrives":
        previous_releases = gh.releases
        counter = 0

        def releases_with_hold():
            nonlocal counter
            counter += 1
            if counter == 2:
                holds.write_text('{"format":1,"paused":true,"blocked_tags":{}}', encoding="utf-8")
            return previous_releases()

        gh.releases = releases_with_hold
    if kind == "immutability-lost":
        calls = iter((True, False))
        gh.immutable_enabled = lambda: next(calls)
    if kind == "draft-changed":
        original = gh.releases
        counter = 0
        def changed():
            nonlocal counter
            counter += 1
            if counter == 2:
                gh.rows[3]["assets"][0]["digest"] = "sha256:" + "f"*64
            return original()
        gh.releases = changed

    if kind not in ("apply", "dry-run"):
        with pytest.raises(promotion.Blocked):
            promotion.perform(gh, args, tmp_path, NOW)
        if kind == "second-fails":
            assert gh.actions == [(2, False), (3, True)]
            assert gh.release(2)["prerelease"] is False
            assert gh.release(3)["draft"] is True
        else:
            assert gh.actions == []
    else:
        result = promotion.perform(gh, args, tmp_path, NOW)
        assert result["release_to_stable"] == BETA
        assert result["release_to_beta"] == NEW
        assert gh.actions == ([(2, False), (3, True)] if kind == "apply" else [])
        assert promotion.asset_snapshot(gh.release(2)) == promotion.asset_snapshot(beta)
        assert promotion.asset_snapshot(gh.release(3)) == promotion.asset_snapshot(draft)

@pytest.mark.parametrize('state', ['ok','mutable','two-newer','wrong-tag','no-beta'])
def test_public_pilot_selection(state):
    stable=release(1,'trainingsanzeige-v2.5.13')
    beta=release(2,'trainingsanzeige-v2.5.14',beta=True,immutable=state!='mutable')
    old=release(3,'trainingsanzeige-v2.5.12',beta=True)
    legacy=release(4,'trainingsanzeige-v2.21.44',beta=True)
    rows=[stable,old,legacy]
    if state!='no-beta':rows.append(beta)
    if state=='two-newer':rows.append(release(5,'trainingsanzeige-v2.5.15',beta=True))
    tag='trainingsanzeige-v2.5.12' if state=='wrong-tag' else beta['tag_name']
    if state=='ok':
        assert promotion.choose_public_pilot(rows,tag)==(beta,stable)
    else:
        with pytest.raises(promotion.Blocked):promotion.choose_public_pilot(rows,tag)

def test_historical_betas_not_future_candidates():
    stable=release(1,'trainingsanzeige-v2.5.13')
    beta=release(2,'trainingsanzeige-v2.5.14',beta=True)
    old=release(3,'trainingsanzeige-v2.5.12',beta=True)
    legacy=release(4,'trainingsanzeige-v2.21.44',beta=True)
    draft=release(5,'trainingsanzeige-v2.5.15',draft=True)
    assert promotion.choose_plan([stable,beta,old,legacy,draft],draft['tag_name']).beta==beta

@pytest.mark.parametrize('case',['ok','tampered','newer-appears','hold-arrives'])
def test_public_protocol_no_draft_or_admin_permission(tmp_path,case):
    ssl=get_openssl()
    private,key=make_key(ssl,tmp_path,'release')
    pprivate,pkey=make_key(ssl,tmp_path,'pilot')
    stable=release(1,'trainingsanzeige-v2.5.13')
    beta,assets=signed_release(ssl,private,tmp_path,2,'trainingsanzeige-v2.5.14',beta=True)
    gh=FakeGh([stable,beta,release(3,'trainingsanzeige-v2.5.12',beta=True)],assets)
    def admin_denied():raise AssertionError('read-only workflow requested administration')
    gh.immutable_enabled=admin_denied
    holds,ev,es=(tmp_path/n for n in ('holds.json','evidence.json','evidence.sig'))
    holds.write_text('{"format":1,"paused":false,"blocked_tags":{}}')
    ev.write_text(json.dumps(evidence(beta)));sign(ssl,pprivate,ev,es)
    args=SimpleNamespace(candidate=beta['tag_name'],repo=REPO,pilot_id='dalum-approved-pilot',evidence=ev,
        evidence_signature=es,holds=holds,openssl=ssl,release_key=key,pilot_key=pkey)
    if case=='tampered':gh.assets[beta['assets'][0]['id']]=b'bad'
    if case in ('newer-appears','hold-arrives'):
        base=gh.releases;count=0
        def changed():
            nonlocal count
            count+=1
            if count==2:
                if case=='newer-appears':gh.rows[4]=release(4,'trainingsanzeige-v2.5.15',beta=True)
                else:holds.write_text('{"format":1,"paused":true,"blocked_tags":{}}')
            return base()
        gh.releases=changed
    work=tmp_path/'work';work.mkdir()
    if case=='ok':
        result=promotion.perform_public(gh,args,work,NOW)
        assert result['verified_beta']==beta['tag_name'] and result['publication_authorized'] is False
    else:
        with pytest.raises(promotion.Blocked):promotion.perform_public(gh,args,work,NOW)
    assert not gh.actions


def test_github_rfc3339_z_and_explicit_offset():
    assert promotion.instant("2026-12-18T12:14:00Z")==promotion.instant("2026-12-18T12:14:00+00:00")
    with pytest.raises(promotion.Blocked):promotion.instant("2026-12-18T12:14:00")
    with pytest.raises(promotion.Blocked):promotion.instant(None)

def test_streaming_hash_supports_python_without_file_digest(tmp_path,monkeypatch):
    ssl=get_openssl()
    private,key=make_key(ssl,tmp_path,'release')
    beta,assets=signed_release(ssl,private,tmp_path,2,'trainingsanzeige-v2.5.14',beta=True)
    gh=FakeGh([beta],assets)
    monkeypatch.delattr(hashlib,"file_digest",raising=False)
    work=tmp_path/'work';work.mkdir()
    assert promotion.verify_release(gh,beta,work,ssl,key)==promotion.asset_snapshot(beta)
