import json, tempfile, shutil, unittest, subprocess
from pathlib import Path
from unittest.mock import patch
import programmer

class FailureReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        (self.root/'firmware').mkdir();self.calls=[];self.logs=[]
        for name in ('pymcuprog.exe','avrdude.exe','avrdude.conf'):(self.root/name).touch()
        self.tools={'pymcuprog':str(self.root/'pymcuprog.exe'),'avrdude':str(self.root/'avrdude.exe'),'avrdude_conf':str(self.root/'avrdude.conf')}
        for chip in ('U1','U4'):
            fw=programmer.firmware(2,chip);shutil.copyfile(fw,self.root/'firmware'/fw.name)
    def operate(self,chip,runner,mode='program',**kw):
        def fake(args,folder,log,emit):
            self.calls.append(log);(folder/log).write_text('synthetic '+log,encoding='utf8');return runner(args,folder,log,emit)
        return programmer.operate(2,chip,'COM6',self.tools,mode=mode,root=self.root,runner=fake,check_port=lambda *_:True,emit=self.logs.append,revision='B0.11',**kw)
    def receipt(self):
        folders=list((self.root/'protokolle').glob('*'));self.assertEqual(len(folders),1)
        f=folders[0]/'result.json';self.assertTrue(f.is_file(),'Failed session is missing result.json');self.assertEqual([x.name for x in folders[0].glob('*.tmp')],[]);return json.loads(f.read_text(encoding='utf8')),folders[0]
    def assert_failure(self,chip,stage,reason,write=False):
        r,folder=self.receipt();self.assertEqual((r['chip'],r['revision'],r['requested_buzzer'],r['buzzer']), (chip,'B0.11',2,2));self.assertIs(r['verified'],False);self.assertIsNone(r['detected_id']);self.assertEqual(r['status'],'failed');self.assertEqual(r['failure_stage'],stage);self.assertIn(reason,r['failure_reason']);self.assertIs(r['write_attempted'],write);self.assertEqual(r['write_state'],'attempted_unconfirmed' if write else 'not_attempted');self.assertEqual(str(folder),r['folder']);self.assertTrue((folder/r['firmware']).is_file());self.assertNotIn('fuses_after',r);return r
    def test_u1_ping_tool_failure_receipt(self):
        def fail(*_):raise programmer.Stop('synthetic no reply')
        with self.assertRaisesRegex(programmer.Stop,'synthetic no reply'):self.operate('U1',fail)
        self.assertEqual(self.calls,['ping.log']);self.assert_failure('U1','ping.log','no reply')
    def test_u1_invalid_signature_receipt(self):
        with self.assertRaisesRegex(programmer.Stop,'Signatur'):self.operate('U1',lambda *_:'wrong')
        self.assert_failure('U1','ping.log','Signatur')
    def test_u4_initial_read_failure_receipt(self):
        def fail(*_):raise programmer.Stop('synthetic target absent')
        with self.assertRaisesRegex(programmer.Stop,'target absent'):self.operate('U4',fail)
        self.assertEqual(self.calls,['read-before.log']);self.assert_failure('U4','read-before.log','target absent')
    def test_u4_timeout_receipt(self):
        def fail(*_):raise subprocess.TimeoutExpired('synthetic',1)
        with self.assertRaises(subprocess.TimeoutExpired):self.operate('U4',fail)
        self.assert_failure('U4','read-before.log','timed out')
    def test_keyboard_abort_receipt(self):
        def fail(*_):raise KeyboardInterrupt('synthetic abort')
        with self.assertRaises(KeyboardInterrupt):self.operate('U1',fail)
        self.assert_failure('U1','ping.log','synthetic abort')
    def test_write_attempt_is_not_success_claim(self):
        def runner(args,folder,log,emit):
            if log=='ping.log':return '1E9227'
            if log=='fuses-before.log':return '0x001280: 00 56 7e 00 00 f6 ff 00 00'
            if log=='flash-before.log':(folder/'flash-before.hex').write_text(':00000001FF\n');return 'OK'
            if log=='eeprom-before.log':return 'OK'
            if log=='flash-write.log':raise programmer.Stop('simulated tool aborted during write')
            self.fail(log)
        with self.assertRaisesRegex(programmer.Stop,'aborted'):self.operate('U1',runner)
        self.assert_failure('U1','flash-write.log','aborted',True)
    def test_verify_read_never_claims_write(self):
        def fail(*_):raise programmer.Stop('verify read denied')
        with self.assertRaises(programmer.Stop):self.operate('U4',fail,mode='verify')
        r=self.assert_failure('U4','read-before.log','verify read denied');self.assertEqual(r['mode'],'verify')
    def test_existing_receipt_never_clobbered(self):
        def runner(args,folder,log,emit):
            (folder/'result.json').write_bytes(b'existing');raise programmer.Stop('actual cause')
        with self.assertRaisesRegex(programmer.Stop,'actual cause'):self.operate('U1',runner)
        folder=next((self.root/'protokolle').glob('*'));self.assertEqual((folder/'result.json').read_bytes(),b'existing');self.assertEqual(list(folder.glob('*.tmp')),[])
    def test_preflight_invalid_port_does_not_create_spurious_session(self):
        with self.assertRaises(programmer.Stop):programmer.operate(2,'U4','COM0',self.tools,root=self.root,runner=lambda *_:self.fail('runner invoked'),check_port=lambda *_:True)
        self.assertFalse((self.root/'protokolle').exists())
    def test_atomic_publish_failure_preserves_existing(self):
        output=self.root/'report.json';output.write_bytes(b'old')
        with self.assertRaises(FileExistsError):programmer._publish_result(output,{'verified':True})
        self.assertEqual(output.read_bytes(),b'old');self.assertEqual(list(self.root.glob('*.tmp')),[])
    def test_atomic_serialization_failure_leaves_no_partial(self):
        output=self.root/'report.json'
        with self.assertRaises(TypeError):programmer._publish_result(output,{'bad':object()})
        self.assertFalse(output.exists());self.assertEqual(list(self.root.glob('*.tmp')),[])
    def test_success_receipt_same_schema(self):
        def runner(args,folder,log,emit):
            if log=='ping.log':return '1E9227'
            if 'fuses' in log:return '0x001280: 00 56 7e 00 00 f6 ff 00 00'
            if log.startswith('flash'):shutil.copyfile(programmer.firmware(2,'U1',self.root),folder/('flash-before.hex' if 'before' in log else 'flash-after.hex'));return 'OK'
            if log=='eeprom-before.log':return 'OK'
            self.fail(log)
        result=self.operate('U1',runner,mode='verify');r,_=self.receipt();self.assertIs(r['verified'],True);self.assertEqual(result,r);self.assertNotIn('failure_stage',r);self.assertNotIn('write_attempted',r)
if __name__=='__main__':unittest.main()
