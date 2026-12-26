import tempfile,unittest,shutil
from pathlib import Path
import numpy as np
from intelhex import IntelHex
import rf,programmer
from receiver_diamex5_reference import diamex_v2_packet
class RFTest(unittest.TestCase):
    def test_no_transmit_arguments(self):
        cmd=rf.rx_command('hackrf_transfer.exe');self.assertIn('-r',cmd);self.assertNotIn('-t',cmd);self.assertEqual(cmd[cmd.index('-p')+1],'0')
    def test_all_nine_and_dedup(self):
        s=rf.Stream();c=rf.Counters()
        wave=[]
        for i in range(1,10):
            data=diamex_v2_packet(i,i,0,500)
            pulses=[(0,10000)]+[(s,150) for _ in range(8) for s in (1,0)]+[(1,300),(0,900)]
            for b in data:
                for k in range(7,-1,-1):
                    bit=(b>>k)&1;pulses.extend([(1,200 if bit else 100),(0,100 if bit else 200)])
            pulses.append((0,10000))
            for val,us in pulses:
                wave.append(np.tile(np.array([70 if val else 3,3],dtype=np.int8),int(us*2)).tobytes())
        raw=b''.join(wave)
        for k in range(0,len(raw),400000):
            h,_=s.push(raw[k:k+400000]);c.add(h)
        h,_=s.flush();c.add(h)
        self.assertEqual([c.row(i)[0] for i in range(1,10)],[1]*9)
        self.assertEqual([c.row(i)[1] for i in range(1,10)],[1]*9)
    def test_repeated_frame_count(self):
        c=rf.Counters();c.add([(1.0,2,7,0),(1.001,2,7,0),(1.10,2,7,1),(1.3,3,7,2)])
        self.assertEqual(c.row(2),(1,2,0));self.assertEqual(c.row(3),(1,1,0))
class ProgrammerTest(unittest.TestCase):
    def test_manifest_all_ids(self):
        for i in range(1,10):
            for chip,size in [('U1',4096),('U4',1024)]:
                fw=programmer.firmware(i,chip)
                self.assertEqual(len(programmer.logical(fw,size)),size)
    def test_bad_port_no_writes(self):
        cmds=[]
        with self.assertRaises(programmer.Stop):
            programmer.operate(2,'U4','COM6',{},runner=lambda *a:cmds.append(a),check_port=lambda *a:False)
        self.assertEqual(cmds,[])
    def test_verify_never_writes(self):
        self.mock_run('verify',blank=False,expect=True)
    def test_blank_program(self):
        self.mock_run('program',blank=True,expect=True)
    def test_resume_exact_flash_only_fuses(self):
        self.mock_run('program',blank=False,expect=True,old_fuses=True)
    def mock_run(self,mode,blank,expect,old_fuses=False):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'firmware').mkdir()
            fw=programmer.firmware(2,'U4');shutil.copyfile(fw,p/'firmware'/fw.name)
            exe=p/'avrdude.exe';exe.touch();conf=p/'avrdude.conf';conf.touch()
            calls=[];state={'flash':not blank,'fuses':not blank and not old_fuses}
            def runner(args,folder,log,emit):
                calls.append(args);opts=[args[k+1] for k,v in enumerate(args) if v=='-U']
                for opt in opts:
                    kind,op,val,fmt=opt.split(':',3)
                    if op=='w':
                        if kind=='flash':state['flash']=True
                        else:state['fuses']=True
                    else:
                        q=folder/val
                        if kind=='flash':
                            if state['flash']:shutil.copyfile(fw,q)
                            else:IntelHex().write_hex_file(str(q))
                        elif kind=='eeprom':IntelHex().write_hex_file(str(q))
                        elif kind=='lfuse':q.write_text('0x76' if state['fuses'] else '0x6a')
                        elif kind=='hfuse':q.write_text('0xfb' if state['fuses'] else '0xff')
                        elif kind=='lock':q.write_text('0x3f')
                return 'Device signature = 0x1e9007'
            r=programmer.operate(2,'U4','COM6',{'avrdude':str(exe),'avrdude_conf':str(conf)},mode=mode,root=p,runner=runner,check_port=lambda *a:True,emit=lambda _:None)
            self.assertEqual(r['verified'],expect)
            ops=[str(x) for a in calls for x in a if ':w:' in str(x)]
            if mode=='verify':self.assertEqual(ops,[])
            if old_fuses:self.assertTrue(any(x.startswith('lfuse:w:') for x in ops));self.assertFalse(any(x.startswith('flash:w:') for x in ops))
            if blank:self.assertTrue(any(x.startswith('flash:w:') for x in ops))
    def test_u1_blank_and_verify_only(self):
        for mode,blank in [('program',True),('verify',False)]:
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as t:
                p=Path(t);(p/'firmware').mkdir();fw=programmer.firmware(1,'U1');shutil.copyfile(fw,p/'firmware'/fw.name)
                exe=p/'pymcuprog.exe';exe.touch();state={'flash':not blank,'fuse':not blank};ops=[]
                def runner(args,folder,log,emit):
                    ops.append(args);act=args[1]
                    if act=='ping':return 'Ping response: 1E9227'
                    mem=args[args.index('-m')+1] if '-m' in args else None
                    if act=='read' and mem=='fuses':
                        return f"0x001280: 00 {'56' if state['fuse'] else '00'} 02 FF 00 F6 07 00 00 xx"
                    if act=='read':
                        q=folder/args[args.index('-f')+1]
                        if mem=='flash' and state['flash']:shutil.copyfile(fw,q)
                        else:IntelHex().write_hex_file(str(q))
                    if act=='write':
                        if mem=='fuses':state['fuse']=True
                        else:state['flash']=True
                    return 'OK'
                r=programmer.operate(1,'U1','COM13',{'pymcuprog':str(exe)},mode=mode,root=p,runner=runner,check_port=lambda *a:True,emit=lambda _:None)
                self.assertTrue(r['verified'])
                self.assertEqual(sum(a[1]=='write' for a in ops),2 if blank else 0)
    def test_firmware_tampering_blocked(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'firmware').mkdir()
            (p/'firmware'/'ATtiny402_HOLD_RevA.hex').write_text('not firmware')
            with self.assertRaises(programmer.Stop):programmer.firmware(1,'U1',p)
    def test_wrong_fuses(self):
        with self.assertRaises(programmer.Stop):programmer.validate_u1((0,0,1,255,0,246,7,0,0))
if __name__=='__main__':unittest.main()
