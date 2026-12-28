import unittest, copy
from datetime import datetime,timezone,timedelta
from test_signed_disposition import gate as base
from test_signed_disposition import gate
validate_coverage=gate.validate_coverage
Blocked=gate.Blocked

T=datetime(2026,1,1,tzinfo=timezone.utc)
BETA={'id':1,'tag_name':'trainingsanzeige-v2.5.22','published_at':(T-timedelta(hours=1)).isoformat()}
ASSETS={n:(i,n,'a'*64) for i,n in enumerate(('trainingsanzeige.json','trainingsanzeige.sig','trainingsanzeige.tar.gz','trainingsanzeige-web.json'))}
KW={'repo':'fixture/repo','pilot':'fixture-monitor','beta':BETA,'assets':ASSETS,'now':T+timedelta(hours=48,minutes=1)}
def fixture():
 p={'format':2,'repository':'fixture/repo','pilot_id':'fixture-monitor','release_id':1,'tag':BETA['tag_name'],'asset_sha256':{k:v[2] for k,v in ASSETS.items()},'status':'healthy','rolled_back':False,'pi_version':'2.5.22','web_version':'2.5.22','healthy_since':T.isoformat(),'observed_at':(T+timedelta(hours=48)).isoformat(),'source_generation':'fixture-boot','coverage_kind':'independent_continuous_health_journal_v1','coverage':[]}
 for i in range(48):
  p['coverage'].append({'from':(T+timedelta(hours=i)).isoformat(),'to':(T+timedelta(hours=i+1)).isoformat(),'sequence':i,'journal_start':i*3,'journal_end':(i+1)*3,'source_generation':'fixture-boot','health_journal_complete':True,'device_continuously_reachable':True,'services_continuously_ready':True,'pi_version':'2.5.22','web_version':'2.5.22','outages':0,'update_failures':0,'rollbacks':0,'unresolved_alerts':0})
 return p

class Coverage(unittest.TestCase):
 def test_valid_exact_48h(self):
  r=validate_coverage(fixture(),**KW);self.assertEqual(r['intervals'],48);self.assertEqual(r['covered_seconds'],172800)
 def test_old_endpoint_only_accepted_by_baseline_not_candidate(self):
  p=fixture();p['format']=1;del p['coverage'];base.validate_evidence(p,**KW)
  with self.assertRaises(Blocked):validate_coverage(p,**KW)
 def test_missing_first_middle_last_window(self):
  for i in (0,24,47):
   p=fixture();p['coverage'].pop(i)
   with self.subTest(i=i),self.assertRaises(Blocked):validate_coverage(p,**KW)
 def test_each_interval_field_failure(self):
  bad={'from':(T+timedelta(hours=17,minutes=1)).isoformat(),'to':(T+timedelta(hours=19)).isoformat(),'sequence':18,'journal_start':52,'journal_end':-1,'source_generation':'different','health_journal_complete':False,'device_continuously_reachable':False,'services_continuously_ready':False,'pi_version':'2.5.21','web_version':'2.5.21','outages':1,'update_failures':1,'rollbacks':1,'unresolved_alerts':1}
  for k,v in bad.items():
   p=fixture();p['coverage'][17][k]=v
   with self.subTest(field=k),self.assertRaises(Blocked):validate_coverage(p,**KW)
 def test_bool_and_noninteger_counters(self):
  for k,v in [('sequence',True),('journal_start',False),('outages',False),('rollbacks',0.0),('unresolved_alerts','0')]:
   p=fixture();p['coverage'][0][k]=v
   with self.subTest(field=k),self.assertRaises(Blocked):validate_coverage(p,**KW)
 def test_mismatch_and_staleness(self):
  for k,v in [('format',True),('coverage_kind','ui_status'),('source_generation',''),('release_id',2),('status','unknown'),('observed_at',(T+timedelta(hours=47)).isoformat()),('rolled_back',True),('asset_sha256',{})]:
   p=fixture();p[k]=v
   with self.subTest(field=k),self.assertRaises(Blocked):validate_coverage(p,**KW)
  with self.assertRaises(Blocked):validate_coverage(fixture(),**{**KW,'now':T+timedelta(hours=50)})
 def test_out_of_order_duplicate_and_zero_length(self):
  for mode in ('swap','duplicate','zero'):
   p=fixture();w=p['coverage']
   if mode=='swap':w[0],w[1]=w[1],w[0]
   if mode=='duplicate':w.insert(1,copy.deepcopy(w[0]))
   if mode=='zero':w[1]['to']=w[1]['from']
   with self.subTest(mode=mode),self.assertRaises(Blocked):validate_coverage(p,**KW)
 def test_no_events_allowed_when_journal_is_complete(self):
  p=fixture()
  for w in p['coverage']:w['journal_start']=w['journal_end']=7
  self.assertEqual(validate_coverage(p,**KW)['intervals'],48)

if __name__=='__main__':unittest.main(verbosity=2)
