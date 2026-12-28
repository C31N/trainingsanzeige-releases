import copy, hashlib, importlib.util, json, shutil, subprocess, sys, tempfile, unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
SRC=Path(__file__).with_name('verify-release-plan.py')
spec=importlib.util.spec_from_file_location('verifier', SRC)
gate=importlib.util.module_from_spec(spec); sys.modules[spec.name]=gate;spec.loader.exec_module(gate)
OPENSSL=shutil.which('openssl') or r'C:\Program Files\Git\usr\bin\openssl.exe'
NOW=datetime(2030,1,7,tzinfo=timezone.utc)
def tag(n):return f'trainingsanzeige-v2.5.{n}'
def dump(o):return json.dumps(o,sort_keys=True).encode()
def iso(dt):return dt.isoformat()
def command(*args):subprocess.run([OPENSSL,*map(str,args)],check=True,capture_output=True,timeout=10)
def hash_(b):return hashlib.sha256(b).hexdigest()
def coverage_fixture(proof):
    result=copy.deepcopy(proof)
    start=datetime.fromisoformat(proof['healthy_since'])
    end=datetime.fromisoformat(proof['observed_at'])
    result.update(format=2,coverage_kind='independent_continuous_health_journal_v1',
                  source_generation='synthetic-monitor-generation',coverage=[])
    cursor=start; i=0
    while cursor<end:
        nxt=min(cursor+timedelta(hours=1),end)
        result['coverage'].append(dict(sequence=i, journal_start=i*3, journal_end=(i+1)*3,
            source_generation=result['source_generation'], health_journal_complete=True,
            device_continuously_reachable=True, services_continuously_ready=True,
            pi_version=proof['pi_version'],web_version=proof['web_version'],
            outages=0,update_failures=0,rollbacks=0,unresolved_alerts=0,**{'from':iso(cursor),'to':iso(nxt)}))
        cursor=nxt;i+=1
    return result

class MockGH:
    def __init__(self,rows,assets,mutate=None):
        self.rows=copy.deepcopy(rows);self.assets=assets;self.count=0;self.mutate=mutate
    def releases(self):
        self.count+=1
        if self.count==2 and self.mutate:self.mutate(self.rows)
        return copy.deepcopy(self.rows)
    def release(self,id):return copy.deepcopy(next(r for r in self.rows if r['id']==id))
    def download(self,id,dst):dst.write_bytes(self.assets[id])
class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='synthetic-ta-disposition-')
        cls.p=Path(cls.tmp.name)
        for key in ('release','pilot','operator'):
            command('genpkey','-algorithm','ED25519','-out',cls.p/f'{key}-private.pem')
            command('pkey','-in',cls.p/f'{key}-private.pem','-pubout','-out',cls.p/f'{key}.pem')
        cls.rows=[dict(tag_name=tag(13),id=13,draft=False,prerelease=False,immutable=True)]
        for n in range(14,24):
            if n in (15,16):continue
            cls.rows.append(dict(tag_name=tag(n),id=n,draft=False,prerelease=True,immutable=n!=14,published_at=iso(NOW-timedelta(days=5))))
        data={gate.PI:b'synthetic rational fixture pi',gate.WEB:b'synthetic rational fixture web'}
        data[gate.MANIFEST]=dump(dict(format=2,version='2.5.23',release_series='training-2026-v2.5',artifacts={
            kind:dict(name=name,version='2.5.23',sha256=hash_(data[name])) for kind,name in [('pi',gate.PI),('web',gate.WEB)]}))
        f=cls.p/'manifest.tmp';f.write_bytes(data[gate.MANIFEST])
        sig=cls.p/'manifest.sig';command('pkeyutl','-sign','-inkey',cls.p/'release-private.pem','-rawin','-in',f,'-out',sig)
        data[gate.SIGNATURE]=sig.read_bytes()
        cls.assets={i:b for i,b in enumerate(data.values(),100)}
        cls.rows[-1]['assets']=[dict(id=i,name=k,state='uploaded',size=len(v),digest='sha256:'+hash_(v)) for i,(k,v) in enumerate(data.items(),100)]
        cls.evidence=dict(format=1,repository='synthetic/release',pilot_id='synthetic-pilot',release_id=23,tag=tag(23),
            asset_sha256={k:hash_(v) for k,v in data.items()},status='healthy',rolled_back=False,pi_version='2.5.23',web_version='2.5.23',
            healthy_since=iso(NOW-timedelta(hours=48)),observed_at=iso(NOW))
        cls.disposition=dict(format=1,repository='synthetic/release',operator_id='synthetic-operator',target_tag=tag(23),target_release_id=23,
            issued_at=iso(NOW-timedelta(hours=1)),expires_at=iso(NOW+timedelta(days=1)),
            retired=[dict(tag=r['tag_name'],release_id=r['id'],disposition='superseded') for r in cls.rows[1:-1]])
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.local=tempfile.TemporaryDirectory(dir=self.p);self.addCleanup(self.local.cleanup);self.work=Path(self.local.name)
        self.rows=copy.deepcopy(self.__class__.rows);self.ev=copy.deepcopy(self.evidence);self.dp=copy.deepcopy(self.disposition)
        self.holds=dict(format=1,paused=False,blocked_tags={})
    def signed(self,key,stem,record):
        f=self.work/(stem+'.json');sig=self.work/(stem+'.sig');f.write_bytes(dump(record))
        command('pkeyutl','-sign','-inkey',self.p/(key+'-private.pem'),'-rawin','-in',f,'-out',sig)
        return f,sig
    def execute(self,*,without=False, partial=False, operator='operator', mutate=None, corrupt=False, badpilot=False, legacy=False, coverage_change=None):
        proof=self.ev if without or legacy else coverage_fixture(self.ev)
        if coverage_change:coverage_change(proof)
        ev,es=self.signed('pilot','source-pilot',proof)
        if badpilot:es.write_bytes(b'0'*64)
        dp,ds=self.signed('operator','source-disposition',self.dp)
        if corrupt:ds.write_bytes(b'0'*64)
        hold=self.work/'holds.json';hold.write_bytes(dump(self.holds))
        args=SimpleNamespace(repo='synthetic/release',candidate=tag(23),pilot_id='synthetic-pilot',release_key=self.p/'release.pem',
            pilot_key=self.p/'pilot.pem',operator_id=None if without else 'synthetic-operator',operator_key=None if without else self.p/(operator+'.pem'),
            evidence=ev,evidence_signature=es,holds=hold,openssl=OPENSSL,disposition=None if without else dp,
            disposition_signature=None if without or partial else ds)
        return gate.perform_public(MockGH(self.rows,self.assets,mutate),args,self.work,NOW)
    def blocked(self,**kwargs):
        with self.assertRaises(gate.Blocked):self.execute(**kwargs)
    def test_exact_eight_betas_pass(self):
        result=self.execute();self.assertEqual(result['verified_beta'],tag(23));self.assertFalse(result['publication_authorized'])
        self.assertEqual(result['superseded_beta_count'],7);self.assertEqual(result['coverage']['covered_seconds'],172800);self.assertTrue(result['coverage_verified'])
    def test_old_single_beta_pass(self):
        self.rows=[self.rows[0],self.rows[-1]];result=self.execute(without=True);self.assertFalse(result['publication_authorized']);self.assertFalse(result['coverage_verified'])
    def test_signed_legacy_endpoint_claim_blocked(self):self.blocked(legacy=True)
    def test_signed_coverage_gap(self):self.blocked(coverage_change=lambda p:p['coverage'].pop(17))
    def test_signed_coverage_overlap(self):self.blocked(coverage_change=lambda p:p['coverage'].insert(17,copy.deepcopy(p['coverage'][16])))
    def test_signed_coverage_service_fault(self):self.blocked(coverage_change=lambda p:p['coverage'][17].update(services_continuously_ready=False))
    def test_signed_coverage_version_drift(self):self.blocked(coverage_change=lambda p:p['coverage'][17].update(web_version='2.5.22'))
    def test_signed_coverage_journal_reset(self):self.blocked(coverage_change=lambda p:p['coverage'][17].update(journal_start=0))
    def test_signed_coverage_source_change(self):self.blocked(coverage_change=lambda p:p['coverage'][17].update(source_generation='different'))
    def test_signed_coverage_outage(self):self.blocked(coverage_change=lambda p:p['coverage'][17].update(outages=1))
    def test_old_multiple_block_without_disposition(self):self.blocked(without=True)
    def test_partial(self):self.blocked(partial=True)
    def test_bad_operator_signature(self):self.blocked(corrupt=True)
    def test_operator_equals_pilot(self):self.blocked(operator='pilot')
    def test_operator_equals_release(self):self.blocked(operator='release')
    def test_bad_pilot_signature(self):self.blocked(badpilot=True)
    def test_target_id(self):self.dp['target_release_id']=123;self.blocked()
    def test_target_tag(self):self.dp['target_tag']=tag(22);self.blocked()
    def test_wrong_repo(self):self.dp['repository']='synthetic/other';self.blocked()
    def test_wrong_operator(self):self.dp['operator_id']='someone-else';self.blocked()
    def test_expired(self):self.dp['expires_at']=iso(NOW-timedelta(seconds=1));self.blocked()
    def test_future(self):self.dp['issued_at']=iso(NOW+timedelta(seconds=1));self.blocked()
    def test_too_long(self):self.dp['expires_at']=iso(NOW+timedelta(days=8));self.blocked()
    def test_missing_retired(self):self.dp['retired'].pop();self.blocked()
    def test_extra_retired(self):self.dp['retired'].append(dict(tag=tag(13),release_id=13,disposition='superseded'));self.blocked()
    def test_duplicate_retired(self):self.dp['retired'].append(self.dp['retired'][0]);self.blocked()
    def test_retired_wrong_id(self):self.dp['retired'][0]['release_id']=500;self.blocked()
    def test_retired_target(self):self.dp['retired'].append(dict(tag=tag(23),release_id=23,disposition='superseded'));self.blocked()
    def test_newer_beta(self):self.rows.append(dict(tag_name=tag(24),id=24,draft=False,prerelease=True,immutable=True));self.blocked()
    def test_target_mutable(self):self.rows[-1]['immutable']=False;self.blocked()
    def test_paused(self):self.holds['paused']=True;self.blocked()
    def test_target_hold(self):self.holds['blocked_tags'][tag(23)]='synthetic';self.blocked()
    def test_retired_hold(self):self.holds['blocked_tags'][tag(14)]='synthetic';self.blocked()
    def test_47h59m(self):self.ev['healthy_since']=iso(NOW-timedelta(hours=48)+timedelta(seconds=1));self.blocked()
    def test_stale_evidence(self):self.ev['observed_at']=iso(NOW-timedelta(hours=2));self.ev['healthy_since']=iso(NOW-timedelta(hours=50));self.blocked()
    def test_rollback(self):self.ev['rolled_back']=True;self.blocked()
    def test_asset_binding(self):self.ev['asset_sha256'][gate.PI]='0'*64;self.blocked()
    def test_readback_new_beta(self):
        self.blocked(mutate=lambda r:r.append(dict(tag_name=tag(24),id=24,draft=False,prerelease=True,immutable=True)))
    def test_retired_changed(self):self.blocked(mutate=lambda r:r[1].update(immutable=True))
    def test_stable_changed(self):self.blocked(mutate=lambda r:r[0].update(id=77))
    def test_duplicate_ids(self):self.rows[1]['id']=23;self.blocked()
if __name__=='__main__':unittest.main(verbosity=2)
