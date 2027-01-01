"""Synthetic release generations only: actual checker, independent Ed25519 keys, no remote."""
from copy import deepcopy
from datetime import timedelta
import json
from types import SimpleNamespace
import pytest
import test_readonly_protocol as prior

p = prior.promotion
NOW = prior.NOW
STABLE = "trainingsanzeige-v2.5.13"
OLDER = "trainingsanzeige-v2.5.14"
MID = "trainingsanzeige-v2.5.29"
BETA = "trainingsanzeige-v2.5.30"
NEW = "trainingsanzeige-v2.5.31"
def identity(row):
    return {"release_id": row["id"], "tag": row["tag_name"],
            "asset_sha256": {a["name"]: a["digest"][7:] for a in row["assets"]}}

def setup(tmp_path, mode, case):
    ssl = prior.get_openssl()
    private, pub = prior.make_key(ssl,tmp_path,"release")
    pprivate, ppub = prior.make_key(ssl,tmp_path,"pilot")
    stable = prior.release(11,STABLE)
    old = prior.release(12,OLDER,beta=True)
    mid = prior.release(13,MID,beta=True)
    beta, assets = prior.signed_release(ssl,private,tmp_path,14,BETA,beta=True)
    draft, draft_assets = prior.signed_release(ssl,private,tmp_path,15,NEW,draft=True,immutable=False)
    rows = [stable,old,mid,beta] + ([draft] if mode=="local" else [])
    selection = {"format":1,"candidate":identity(beta),"superseded":[identity(old),identity(mid)]}
    holds = {"format":1,"paused":False,"blocked_tags":{},"pilot_selection":selection}
    proof = prior.evidence(beta)
    if case=="absent": holds.pop("pilot_selection")
    if case=="null": holds["pilot_selection"]=None
    if case=="missing-old": selection["superseded"].pop()
    if case=="extra-old": selection["superseded"].append(identity(prior.release(90,"trainingsanzeige-v2.5.12",beta=True)))
    if case=="higher": rows.append(prior.release(99,NEW if mode=="public" else "trainingsanzeige-v2.5.32",beta=True))
    if case=="lower-selected": selection["candidate"],selection["superseded"] = identity(mid),[identity(old),identity(beta)]
    if case=="candidate-id": selection["candidate"]["release_id"] = 100
    if case=="bool-id": selection["candidate"]["release_id"] = True
    if case=="candidate-digest": selection["candidate"]["asset_sha256"][p.MANIFEST] = "f"*64
    if case=="superseded-id": selection["superseded"][0]["release_id"]=15
    if case=="superseded-digest": selection["superseded"][1]["asset_sha256"][p.PI]="e"*64
    if case=="duplicate-id": selection["superseded"][1]["release_id"]=selection["superseded"][0]["release_id"]
    if case=="duplicate-tag": selection["superseded"].append(identity(old))
    if case=="mutable": beta["immutable"]=False
    if case=="hold": holds["blocked_tags"][BETA]="test objection"
    if case=="paused": holds["paused"]=True
    if case=="too-recent": proof["healthy_since"]=(NOW-timedelta(hours=47)).isoformat()
    if case=="proof-other": proof["release_id"]=old["id"]
    if case=="stale-proof": proof["observed_at"]=(NOW-timedelta(hours=2)).isoformat()
    if case=="bad-bytes": assets[beta["assets"][0]["id"]]=b"other"
    if case=="bad-signature":
        other,_ = prior.make_key(ssl,tmp_path,"untrusted")
        pprivate=other
    h,e,s=[tmp_path/n for n in ("holds.json","evidence.json","evidence.sig")]
    h.write_text(json.dumps(holds),encoding="utf-8")
    e.write_text(json.dumps(proof),encoding="utf-8")
    prior.sign(ssl,pprivate,e,s)
    gh=prior.FakeGh(rows,assets|draft_assets)
    if case in {"late-beta","late-history-digest","late-hold","late-selection"}:
        original=gh.releases
        counter=0
        def recheck():
            nonlocal counter
            counter+=1
            if counter==2:
                if case=="late-beta": gh.rows[99]=prior.release(99,"trainingsanzeige-v2.5.32",beta=True)
                if case=="late-history-digest": gh.rows[12]["assets"][0]["digest"]="sha256:"+"d"*64
                if case=="late-hold": holds["blocked_tags"][BETA]="new report";h.write_text(json.dumps(holds))
                if case=="late-selection": holds["pilot_selection"]["superseded"].reverse();h.write_text(json.dumps(holds))
            return original()
        gh.releases=recheck
    args=SimpleNamespace(candidate=NEW if mode=="local" else BETA,repo=prior.REPO,
        pilot_id=proof["pilot_id"],evidence=e,evidence_signature=s,holds=h,
        openssl=ssl,release_key=pub,pilot_key=ppub)
    work=tmp_path/"work";work.mkdir()
    return gh,args,work

@pytest.mark.parametrize("mode",["public","local"])
@pytest.mark.parametrize("case",["authorized","absent","null","missing-old","extra-old","higher","lower-selected","candidate-id","bool-id","candidate-digest","superseded-id","superseded-digest","duplicate-id","duplicate-tag","mutable","hold","paused","too-recent","proof-other","stale-proof","bad-bytes","bad-signature","late-beta","late-history-digest","late-hold","late-selection"])
def test_explicit_supersession(tmp_path, mode, case):
    gh,args,work=setup(tmp_path,mode,case)
    check=p.perform_public if mode=="public" else p.perform
    if case=="authorized":
        result=check(gh,args,work,NOW)
        if mode=="public":
            assert result["verified_beta"]==BETA and result["publication_authorized"] is False
        else:
            assert result["release_to_stable"]==BETA and result["release_to_beta"]==NEW
    else:
        with pytest.raises(p.Blocked): check(gh,args,work,NOW)
    assert gh.actions==[]
