from pathlib import Path
import copy, unittest
from datetime import timedelta
from types import SimpleNamespace
import test_signed_disposition as f
gate=f.gate
class MockAdmin(f.MockGH):
    def __init__(self,rows,assets,mutate=None,protections=(True,True)):
        super().__init__(rows,assets,mutate)
        self.protections=iter(protections)
    def immutable_enabled(self):return next(self.protections)
class DraftCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f.Cases.setUpClass()
        cls.fixture=f.Cases()
        cls.p=f.Cases.p
        cls.draft_files={gate.PI:b'synthetic next pi',gate.WEB:b'synthetic next web'}
        cls.draft_files[gate.MANIFEST]=f.dump(dict(format=2,version='2.5.24',release_series='training-2026-v2.5',artifacts={
            kind:dict(name=name,version='2.5.24',sha256=f.hash_(cls.draft_files[name])) for kind,name in [('pi',gate.PI),('web',gate.WEB)]}))
        tmp=cls.p/'draft.json';tmp.write_bytes(cls.draft_files[gate.MANIFEST]);sig=cls.p/'draft.sig'
        f.command('pkeyutl','-sign','-inkey',cls.p/'release-private.pem','-rawin','-in',tmp,'-out',sig)
        cls.draft_files[gate.SIGNATURE]=sig.read_bytes()
        cls.draft=dict(tag_name=f.tag(24),id=24,draft=True,prerelease=False,immutable=False,published_at=None,
            assets=[dict(id=i,name=k,state='uploaded',size=len(v),digest='sha256:'+f.hash_(v)) for i,(k,v) in enumerate(cls.draft_files.items(),200)])
    @classmethod
    def tearDownClass(cls):f.Cases.tearDownClass()
    def setUp(self):
        self.fixture=f.Cases();self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.work=self.fixture.work;self.rows=self.fixture.rows+[copy.deepcopy(self.draft)]
        self.assets={**self.fixture.assets,**dict(enumerate(self.draft_files.values(),200))}
        self.ev=self.fixture.ev;self.dp=self.fixture.dp;self.holds=self.fixture.holds
    def execute(self,*,without=False, partial=False,pilot=23,target=24,operator='operator',mutate=None,protections=(True,True),legacy=False,coverage_change=None):
        proof=self.ev if without or legacy else f.coverage_fixture(self.ev)
        if coverage_change:coverage_change(proof)
        ev,es=self.fixture.signed('pilot','source-pilot',proof)
        dp,ds=self.fixture.signed('operator','source-disposition',self.dp)
        hold=self.work/'holds.json';hold.write_bytes(f.dump(self.holds))
        args=SimpleNamespace(repo='synthetic/release',candidate=f.tag(target),pilot_tag=None if without or pilot is None else f.tag(pilot),
            pilot_id='synthetic-pilot',release_key=self.p/'release.pem',pilot_key=self.p/'pilot.pem',
            operator_id=None if without else 'synthetic-operator',operator_key=None if without else self.p/(operator+'.pem'),
            evidence=ev,evidence_signature=es,holds=hold,openssl=f.OPENSSL,disposition=None if without else dp,
            disposition_signature=None if without or partial else ds)
        return gate.perform(MockAdmin(self.rows,self.assets,mutate,protections),args,self.work,f.NOW)
    def blocked(self,**kwargs):
        with self.assertRaises(gate.Blocked):self.execute(**kwargs)
    def test_exact_newest_pilot_and_next_draft(self):
        result=self.execute();self.assertEqual(result['mode'],'dry-run');self.assertEqual(result['release_to_stable'],f.tag(23))
        self.assertEqual(result['release_to_beta'],f.tag(24));self.assertFalse(result['publication_authorized']);self.assertEqual(result['superseded_beta_count'],7);self.assertEqual(result['coverage']['covered_seconds'],172800);self.assertTrue(result['coverage_verified'])
    def test_old_single_beta_contract(self):
        self.rows=[self.rows[0],self.rows[-2],self.rows[-1]];r=self.execute(without=True);self.assertEqual(r['release_to_stable'],f.tag(23));self.assertFalse(r['coverage_verified']);self.assertFalse(r['publication_authorized'])
    def test_signed_legacy_endpoint_claim_blocked(self):self.blocked(legacy=True)
    def test_signed_coverage_gap(self):self.blocked(coverage_change=lambda p:p['coverage'].pop(17))
    def test_signed_coverage_overlap(self):self.blocked(coverage_change=lambda p:p['coverage'].insert(17,copy.deepcopy(p['coverage'][16])))
    def test_signed_coverage_service_fault(self):self.blocked(coverage_change=lambda p:p['coverage'][17].update(services_continuously_ready=False))
    def test_signed_coverage_version_drift(self):self.blocked(coverage_change=lambda p:p['coverage'][17].update(web_version='2.5.22'))
    def test_signed_coverage_journal_reset(self):self.blocked(coverage_change=lambda p:p['coverage'][17].update(journal_start=0))
    def test_signed_coverage_source_change(self):self.blocked(coverage_change=lambda p:p['coverage'][17].update(source_generation='different'))
    def test_signed_coverage_outage(self):self.blocked(coverage_change=lambda p:p['coverage'][17].update(outages=1))
    def test_no_disposition(self):self.blocked(without=True)
    def test_partial(self):self.blocked(partial=True)
    def test_missing_pilot_tag(self):self.blocked(pilot=None)
    def test_old_pilot(self):self.blocked(pilot=22)
    def test_no_draft(self):self.rows.pop();self.blocked()
    def test_draft_published(self):self.rows[-1]['draft']=False;self.blocked()
    def test_draft_not_newer(self):self.rows[-1]['tag_name']=f.tag(12);self.blocked(target=12)
    def test_missing_retired(self):self.dp['retired'].pop();self.blocked()
    def test_operator_equals_pilot(self):self.blocked(operator='pilot')
    def test_wrong_repository(self):self.dp['repository']='synthetic/other';self.blocked()
    def test_repository_immutable_disabled(self):self.blocked(protections=(False,True))
    def test_repository_immutable_changed(self):self.blocked(protections=(True,False))
    def test_draft_hold(self):self.holds['blocked_tags'][f.tag(24)]='synthetic';self.blocked()
    def test_pilot_hold(self):self.holds['blocked_tags'][f.tag(23)]='synthetic';self.blocked()
    def test_retired_hold(self):self.holds['blocked_tags'][f.tag(14)]='synthetic';self.blocked()
    def test_global_pause(self):self.holds['paused']=True;self.blocked()
    def test_47h59m(self):self.ev['healthy_since']=f.iso(f.NOW-timedelta(hours=48)+timedelta(seconds=1));self.blocked()
    def test_pilot_rollback(self):self.ev['rolled_back']=True;self.blocked()
    def test_wrong_draft_bytes(self):self.assets[200]=b'bad';self.blocked()
    def test_wrong_pilot_bytes(self):self.assets[100]=b'bad';self.blocked()
    def test_draft_metadata_changed(self):self.blocked(mutate=lambda rows:rows[-1].update(id=77))
    def test_new_beta_appears(self):
        self.blocked(mutate=lambda rows:rows.append(dict(tag_name=f.tag(25),id=25,draft=False,prerelease=True,immutable=True)))
    def test_retired_identity_changes(self):self.blocked(mutate=lambda rows:rows[1].update(id=77))
    def test_stable_identity_changes(self):self.blocked(mutate=lambda rows:rows[0].update(id=77))
if __name__=='__main__':unittest.main(verbosity=2)
