"""Synthetic file lifecycle only; no RF device, hardware, real capture or decoder."""
import importlib.util
import pathlib
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import numpy as np

source=(pathlib.Path(sys.argv.pop(sys.argv.index('--source')+1)) if '--source' in sys.argv else pathlib.Path(__file__).resolve().parents[1]/'verguss_vergleich.py').resolve()
if '--source' in sys.argv:sys.argv.remove('--source')
rf=types.ModuleType('rf')
rf.RATE=2000
rf.CENTER=434100000
frames=[(.10+(event*4+repeat)*.05,2,event,repeat) for event in range(10) for repeat in range(4)]
rf.analyze_file=lambda path: types.SimpleNamespace(frames=frames)
spec=importlib.util.spec_from_file_location('verguss_test_source',source)
v=importlib.util.module_from_spec(spec)
with patch.dict(sys.modules,{'rf':rf}):spec.loader.exec_module(v)

def cfg():
    d=dict(receiver='synthetic receiver',antenna='synthetic antenna',distance_cm=30,
           orientation_deg=0,lna_db=16,vga_db=16,amp=0,frequency_hz=rf.CENTER,
           sample_rate=rf.RATE,bandwidth_hz=1750000,position_fixed=True,same_battery_state=True)
    return dict(before=d.copy(),after=d.copy())

class Stability(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.a=pathlib.Path(self.temp.name)/'a.iq';self.b=pathlib.Path(self.temp.name)/'b.iq'
        raw=np.full(20000,2,np.int8)
        for t,*_ in frames:
            lo=round((t-.01)*rf.RATE)*2;hi=round(t*rf.RATE)*2
            raw[lo:hi]=30
        self.a.write_bytes(raw.tobytes());self.b.write_bytes(raw.tobytes())
    def fake_decode(self,path):
        return types.SimpleNamespace(frames=frames)
    def test_stable_and_same_file_bytes(self):
        a=v.analyze(self.a,2,10);b=v.analyze(self.b,2,10)
        self.assertTrue(a['valid_for_comparison'])
        self.assertFalse(v.compare(a,b,cfg())['valid_for_comparison'])
        raw=bytearray(self.b.read_bytes());raw[-1]=3;self.b.write_bytes(raw)
        b=v.analyze(self.b,2,10)
        self.assertTrue(v.compare(a,b,cfg())['valid_for_comparison'])
    def test_append_during_decode(self):
        a=v.analyze(self.a,2,10)
        def append(path):
            with path.open('ab') as f:f.write(bytes(20))
            return self.fake_decode(path)
        with patch.object(v,'analyze_file',append):
            with self.assertRaisesRegex(ValueError,'capture changed'):
                v.analyze(self.b,2,10)
    def test_replace_during_decode(self):
        def replace(path):
            raw=bytearray(path.read_bytes());raw[-1]=3
            new=path.with_suffix('.tmp');new.write_bytes(raw);new.replace(path)
            return self.fake_decode(path)
        with patch.object(v,'analyze_file',replace):
            with self.assertRaisesRegex(ValueError,'capture changed'):
                v.analyze(self.b,2,10)
    def test_append_during_hash(self):
        sha=v.sha_file
        def append(path):
            digest=sha(path)
            with path.open('ab') as f:f.write(bytes(20))
            return digest
        with patch.object(v,'sha_file',append):
            with self.assertRaisesRegex(ValueError,'capture changed'):
                v.analyze(self.b,2,10)
    def test_empty_and_foreign(self):
        with patch.object(v,'analyze_file',lambda p:types.SimpleNamespace(frames=[])):
            self.assertFalse(v.analyze(self.a,2,10)['valid_for_comparison'])
        with patch.object(v,'analyze_file',lambda p:types.SimpleNamespace(frames=frames+[(4.,3,7,0)])):
            self.assertFalse(v.analyze(self.a,2,10)['valid_for_comparison'])
    def test_mismatch_and_setup(self):
        a=v.analyze(self.a,2,10)
        raw=bytearray(self.b.read_bytes());raw[-1]=3;self.b.write_bytes(raw)
        b=v.analyze(self.b,2,10)
        invalid=cfg();invalid['after']['distance_cm']=31
        self.assertFalse(v.compare(a,b,invalid)['valid_for_comparison'])
        self.assertFalse(v.compare(a,dict(b,id=3),cfg())['valid_for_comparison'])

if __name__=='__main__':unittest.main()
