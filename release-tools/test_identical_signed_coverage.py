from pathlib import Path
import copy, unittest
from types import SimpleNamespace
import test_signed_draft_disposition as draft
f=draft.f
gate=f.gate
class IdenticalProof(unittest.TestCase):
    @classmethod
    def setUpClass(cls):draft.DraftCases.setUpClass()
    @classmethod
    def tearDownClass(cls):draft.DraftCases.tearDownClass()
    def test_exact_same_independent_signed_bytes_in_both_paths(self):
        fixture=draft.DraftCases();fixture.setUp();self.addCleanup(fixture.doCleanups)
        proof=f.coverage_fixture(fixture.ev)
        ev,es=fixture.fixture.signed('pilot','source-pilot',proof)
        dp,ds=fixture.fixture.signed('operator','source-disposition',fixture.dp)
        holds=fixture.work/'holds.json';holds.write_bytes(f.dump(fixture.holds))
        shared=dict(repo='synthetic/release',pilot_id='synthetic-pilot',release_key=fixture.p/'release.pem',
            pilot_key=fixture.p/'pilot.pem',operator_id='synthetic-operator',operator_key=fixture.p/'operator.pem',
            evidence=ev,evidence_signature=es,holds=holds,openssl=f.OPENSSL,disposition=dp,disposition_signature=ds)
        public=fixture.work/'public';public.mkdir()
        admin=fixture.work/'admin';admin.mkdir()
        r1=gate.perform_public(f.MockGH(fixture.rows,fixture.assets),SimpleNamespace(**shared,candidate=f.tag(23)),public,f.NOW)
        r2=gate.perform(draft.MockAdmin(fixture.rows,fixture.assets),SimpleNamespace(**shared,candidate=f.tag(24),pilot_tag=f.tag(23)),admin,f.NOW)
        self.assertEqual((public/'pilot.json').read_bytes(),ev.read_bytes())
        self.assertEqual((admin/'evidence.json').read_bytes(),ev.read_bytes())
        self.assertEqual((public/'pilot.sig').read_bytes(),es.read_bytes())
        self.assertEqual((admin/'evidence.sig').read_bytes(),es.read_bytes())
        self.assertEqual(r1['coverage'],r2['coverage'])
        self.assertEqual(r1['coverage']['covered_seconds'],172800)
        self.assertFalse(r1['publication_authorized']);self.assertFalse(r2['publication_authorized'])
if __name__=='__main__':unittest.main(verbosity=2)
