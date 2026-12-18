import ast, pathlib, re, subprocess, unittest,yaml
p=pathlib.Path(__file__).parent
doc=yaml.load((p.parent/'.github/workflows/verify-release-plan.yml').read_text(),Loader=yaml.BaseLoader)
py=(p/'verify-release-plan.py').read_text()
class Tests(unittest.TestCase):
 def test_events(self):
  self.assertEqual(set(doc['on']),{'workflow_dispatch'})
  self.assertEqual(set(doc['on']['workflow_dispatch']['inputs']),{'candidate','mode'})
 def test_permissions(self):
  self.assertEqual(doc['permissions'],{'contents':'read'})
  self.assertNotIn('permissions',doc['jobs']['verify'])
  self.assertNotIn('TA_RELEASE_API_TOKEN',str(doc))
 def test_gate(self):
  self.assertIn('github.ref_protected',doc['jobs']['verify']['if'])
  self.assertIn('github.event.repository.default_branch',doc['jobs']['verify']['if'])
 def test_no_apply(self):
  self.assertNotIn('--apply',py);self.assertNotIn('update_flags',py)
  self.assertNotIn('--apply',doc['jobs']['verify']['steps'][-1]['run'])
  self.assertNotIn('PATCH',py)
 def test_sha_and_input(self):
  steps=doc['jobs']['verify']['steps']
  self.assertIn('?ref=$GITHUB_SHA',steps[0]['run'])
  self.assertIn('--method GET',steps[0]['run'])
  self.assertIn('[[ "$CANDIDATE" =~',steps[-1]['run'])
  self.assertNotIn('inputs.candidate',steps[-1]['run'])
  self.assertIn('--inspect-public',steps[1]['run']);self.assertIn('--pilot-only',steps[-1]['run'])
  self.assertNotIn('secrets.',str(steps[1]))
  for step in steps:subprocess.run(['bash','-n'],input=step['run'].encode(),check=True)
 def test_cli_no_apply(self):
  r=subprocess.run(['python3',str(p/'verify-release-plan.py'),'--help'],capture_output=True,check=True)
  self.assertNotIn(b'--apply',r.stdout)
 def test_private_context_not_in_code(self):
  self.assertNotIn('pilot.json',doc['jobs']['verify']['steps'][0]['run'])
  self.assertNotIn('secrets.TA_RELEASE_API_TOKEN',str(doc))
if __name__=='__main__':unittest.main(verbosity=2)
