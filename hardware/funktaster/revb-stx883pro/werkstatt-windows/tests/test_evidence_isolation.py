from pathlib import Path
import tempfile,unittest,shutil,json
import programmer
from evidence import readback_evidence,evidence
class EvidenceIsolation(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
  (self.root/'firmware').mkdir();(self.root/'protokolle').mkdir()
  fw=programmer.firmware(2,'U4');shutil.copyfile(fw,self.root/'firmware'/fw.name)
  self.fw=self.root/'firmware'/fw.name
 def tearDown(self): self.tmp.cleanup()
 def folder(self,i,stamp):
  f=self.root/'protokolle'/f'Buzzer-{i:02d}-U4-{stamp}';f.mkdir();return f
 def valid(self,folder,**override):
  r={'revision':'B0.10','buzzer':2,'chip':'U4','verified':True,'full_flash_size':1024,'firmware_sha256':programmer.hashfile(self.fw),'fuses_after':['76','fb','3f']};r.update(override)
  (folder/'result.json').write_text(json.dumps(r),encoding='utf8');shutil.copyfile(self.fw,folder/'flash-after.hex')
 def read(self,rev='B0.10'):return readback_evidence(self.root,2,rev,'U4')
 def test_valid(self):
  f=self.folder(2,'20261226-150001');self.valid(f);self.assertEqual(self.read()['status'],'BELEGT')
 def test_corrupt_other_id_does_not_poison(self):
  f=self.folder(2,'20261226-150001');self.valid(f);g=self.folder(10,'20261226-150002');(g/'result.json').write_text('{BROKEN',encoding='utf8');self.assertEqual(self.read()['status'],'BELEGT');self.assertEqual(self.read()['folder'],f.name)
 def test_other_incomplete_does_not_poison(self):
  f=self.folder(2,'20261226-150001');self.valid(f);self.folder(18,'20261226-150002');self.assertEqual(self.read()['status'],'BELEGT')
 def test_selected_latest_corrupt_blocks_stale_valid(self):
  self.valid(self.folder(2,'20261226-150001'));g=self.folder(2,'20261226-150002');(g/'result.json').write_text('{BROKEN',encoding='utf8');self.assertEqual(self.read()['status'],'OFFEN');self.assertEqual(self.read()['folder'],g.name)
 def test_selected_latest_incomplete_blocks_stale_valid(self):
  self.valid(self.folder(2,'20261226-150001'));g=self.folder(2,'20261226-150002');self.assertEqual(self.read()['status'],'OFFEN');self.assertEqual(self.read()['folder'],g.name)
 def test_other_revision_does_not_override(self):
  f=self.folder(2,'20261226-150001');self.valid(f);self.valid(self.folder(2,'20261226-150002'),revision='B0.11');self.assertEqual(self.read()['folder'],f.name);self.assertEqual(self.read('B0.11')['status'],'BELEGT')
 def test_wrong_identity_in_selected_folder_blocks_stale(self):
  self.valid(self.folder(2,'20261226-150001'));g=self.folder(2,'20261226-150002');self.valid(g,buzzer=3);self.assertEqual(self.read()['status'],'OFFEN');self.assertEqual(self.read()['folder'],g.name)
 def test_false_string_never_evidence(self):
  g=self.folder(2,'20261226-150001');self.valid(g,verified='false');self.assertEqual(self.read()['status'],'OFFEN')
 def test_unknown_revision_in_selected_folder_blocks_stale(self):
  self.valid(self.folder(2,'20261226-150001'));g=self.folder(2,'20261226-150002');self.valid(g,revision=None);self.assertEqual(self.read()['status'],'OFFEN');self.assertEqual(self.read()['folder'],g.name)
 def test_id255_and_u1_u4_separate(self):
  ext=self.root/'firmware'/'extended';ext.mkdir();u4=programmer.firmware(255,'U4');shutil.copyfile(u4,ext/u4.name);shutil.copyfile(u4.parent/'manifest.json',ext/'manifest.json')
  u1=programmer.firmware(255,'U1');shutil.copyfile(u1,self.root/'firmware'/u1.name)
  for chip,fw,size,fuses in [('U4',ext/u4.name,1024,['76','fb','3f']),('U1',self.root/'firmware'/u1.name,4096,['00','56','02','ff','00','f6','07','00','00'])]:
   folder=self.root/'protokolle'/f'Buzzer-255-{chip}-20261226-150001';folder.mkdir();shutil.copyfile(fw,folder/'flash-after.hex');(folder/'result.json').write_text(json.dumps({'revision':'B0.10','buzzer':255,'chip':chip,'verified':True,'full_flash_size':size,'firmware_sha256':programmer.hashfile(fw),'fuses_after':fuses}),encoding='utf8')
  corrupt=self.root/'protokolle'/'Buzzer-254-U1-20261226-150002';corrupt.mkdir();(corrupt/'result.json').write_text('{BROKEN',encoding='utf8')
  self.assertEqual(readback_evidence(self.root,255,'B0.10','U1')['status'],'BELEGT');self.assertEqual(readback_evidence(self.root,255,'B0.10','U4')['status'],'BELEGT')
  bad=self.root/'protokolle'/'Buzzer-255-U4-20261226-150002';bad.mkdir()
  self.assertEqual(readback_evidence(self.root,255,'B0.10','U1')['status'],'BELEGT');self.assertEqual(readback_evidence(self.root,255,'B0.10','U4')['status'],'OFFEN')
 def test_invalid_selection(self):
  for i,rev,chip in [(0,'B0.10','U4'),(256,'B0.10','U4'),(True,'B0.10','U4'),(2,'unknown','U4'),(2,'B0.10','other')]:
   self.assertEqual(readback_evidence(self.root,i,rev,chip)['status'],'OFFEN')
 def test_duplicate_readback_fields_cannot_grant_evidence(self):
  # Native JSON text with conflicting first/last members, not a reconstructed dict.
  self.valid(self.folder(2,'20261226-150001'));latest=self.folder(2,'20261226-150002');self.valid(latest)
  path=latest/'result.json';original=path.read_text(encoding='utf8')
  cases=[('verified',False),('buzzer',3),('revision','B0.11'),('firmware_sha256','bad'),('fuses_after',['00','00','00'])]
  for field,first in cases:
   with self.subTest(field=field):
    path.write_text('{'+json.dumps(field)+':'+json.dumps(first)+','+original[1:],encoding='utf8')
    result=self.read();self.assertEqual(result['status'],'OFFEN');self.assertEqual(result['folder'],latest.name)
  class NoCaptureCounter:
   def row(self,ident):return (0,0,0)
  summary=evidence(self.root,2,'B0.10',None,{},NoCaptureCounter())
  self.assertEqual(summary['U4']['status'],'OFFEN');self.assertFalse(summary['hardware_release'])
  path.write_text(original,encoding='utf8');self.assertEqual(self.read()['status'],'BELEGT')
 def test_duplicate_other_id_report_does_not_poison_selected_id(self):
  self.valid(self.folder(2,'20261226-150001'));other=self.folder(10,'20261226-150002');self.valid(other,buzzer=10)
  path=other/'result.json';original=path.read_text(encoding='utf8');path.write_text('{"verified":false,'+original[1:],encoding='utf8')
  self.assertEqual(self.read()['status'],'BELEGT')
if __name__=='__main__':unittest.main()