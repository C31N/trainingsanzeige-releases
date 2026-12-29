"""Synthetic AST-exact GUI method/preflight tests, no native Tk or serial imports."""
import ast,sys,types,re,pathlib,unittest
from unittest.mock import Mock
from pathlib import Path
root=Path(__file__).resolve().parents[1]; app_ast=ast.parse((root/'app.py').read_bytes());p=ast.parse((root/'programmer.py').read_bytes())

def selected(tree,names,cls=None):
 if cls: tree=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==cls)
 return [x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names]

class Var:
 def __init__(self,v):self.v=v
 def get(self):return self.v
 def set(self,v):self.v=v

class PortTest(unittest.TestCase):
 def setUp(self):
  self.entries=[types.SimpleNamespace(vid=0x1a86,pid=0x7523,device='COM9')]
  self.comports=Mock(side_effect=lambda:self.entries)
  self.serial=types.ModuleType('serial');self.tools=types.ModuleType('serial.tools');self.lp=types.ModuleType('serial.tools.list_ports');self.lp.comports=self.comports;self.tools.list_ports=self.lp;self.serial.tools=self.tools
  from unittest.mock import patch
  t=patch.dict(sys.modules,{'serial':self.serial,'serial.tools':self.tools,'serial.tools.list_ports':self.lp});t.start();self.addCleanup(t.stop)
  self.runner=Mock(side_effect=AssertionError('hardware call forbidden'))
  prog={'ROOT':Path('.'),'Path':Path,'re':re,'_run':self.runner,'firmware':Mock(side_effect=AssertionError('firmware access forbidden'))}
  defs=selected(p,{'Stop','port_ok','operate'});exec(compile(ast.Module(body=defs,type_ignores=[]),'exact programmer methods','exec'),prog);self.prog=prog
  self.backend=Mock(side_effect=AssertionError('backend execution forbidden'))
  self.thread=Mock();self.box=Mock();self.box.askyesno.return_value=True
  ns={'programmer':types.SimpleNamespace(port_ok=prog['port_ok'],operate=self.backend),'threading':types.SimpleNamespace(Thread=self.thread),'messagebox':self.box}
  funcs=selected(app_ast,{'reset_program_confirmation','select_programmer','refresh_ports','program_start'},cls='App');assert len(funcs)==4
  # Class methods execute exactly; only GUI, enumeration and thread calls are faked.
  node=ast.ClassDef(name='App',bases=[],keywords=[],body=funcs,decorator_list=[]);ast.fix_missing_locations(node);exec(compile(ast.Module(body=[node],type_ignores=[]),'exact App methods','exec'),ns)
  self.a=ns['App']();a=self.a;a.program_active=False;a.rx_active=False;a.chip=Var('U1');a.port=Var('COM9');a.safe=Var(True);a.overwrite=Var(True);a.id=Var('2');a.revision=Var('B0.11')
  a.step_buttons={'U1':Mock(),'U4':Mock()};a.ports=Mock();a.port_status=Var('');a.hint=Var('');a.safe_text=Var('');a.verifybtn=Mock();a.flashbtn=Mock();a.tools_vars={};a.rx_state=Mock();a.status=Var('');a.messages=Mock()
 def change(self,*ports):self.entries=[types.SimpleNamespace(vid=0x1a86,pid=0x7523,device=x) for x in ports]
 def assert_stale(self,mode):
  self.change('COM21');self.a.program_start(mode);self.thread.assert_not_called();self.backend.assert_not_called();self.box.askyesno.assert_not_called();self.assertEqual(self.a.port.get(),'');self.assertIn('COM21',self.a.port_status.get());self.assertEqual(self.a.ports.config.call_args.kwargs['values'],['COM21']);self.assertFalse(self.a.safe.get());self.assertFalse(self.a.overwrite.get());self.assertIn('COM9',self.box.showwarning.call_args.args[1]);self.assertIn('COM21',self.box.showwarning.call_args.args[1])
 def test_stale_read_preflight(self):self.assert_stale('verify')
 def test_stale_write_preflight(self):self.assert_stale('program')
 def test_refresh_never_replaces_stale_selection_silently(self):
  self.change('COM21');self.a.refresh_ports();self.assertEqual(self.a.port.get(),'');self.assertIn('COM21',self.a.port_status.get());self.assertFalse(self.a.safe.get())
 def test_refresh_retains_existing_valid_choice(self):
  self.change('COM9','COM21');self.a.refresh_ports();self.assertEqual(self.a.port.get(),'COM9');self.assertFalse(self.a.safe.get())
 def test_valid_read_dispatch_same_port(self):
  self.a.program_start('verify');self.thread.assert_called_once();self.thread.return_value.start.assert_called_once();self.box.askyesno.assert_not_called();self.backend.assert_not_called()
 def test_explicit_mode_select_single_adapter_unchanged(self):
  self.entries.append(types.SimpleNamespace(vid=0x16c0,pid=0x2a9b,device='COM6'));self.a.select_programmer('U4');self.assertEqual(self.a.port.get(),'COM6');self.assertFalse(self.a.safe.get())
 def test_disconnect_no_adapter(self):
  self.change();self.a.program_start('verify');self.thread.assert_not_called();self.assertEqual(self.a.port.get(),'');self.assertIn('kein passender',self.a.port_status.get())
 def test_ambiguous_duplicate_same_port_refused(self):
  self.change('COM9','COM9');self.a.program_start('program');self.thread.assert_not_called();self.box.askyesno.assert_not_called();self.assertEqual(self.a.port.get(),'')
 def test_backend_stale_preflight_no_command(self):
  self.change('COM21')
  with self.assertRaises(self.prog['Stop']) as e:self.prog['operate'](2,'U1','COM9',{})
  self.assertIn('COM9',str(e.exception));self.assertIn('USB suchen',str(e.exception));self.runner.assert_not_called();self.prog['firmware'].assert_not_called()
 def test_enumeration_error_stops_before_prompt(self):
  self.comports.side_effect=OSError('synthetic unavailable');self.a.program_start('program');self.thread.assert_not_called();self.box.askyesno.assert_not_called();self.assertFalse(self.a.safe.get());self.assertEqual(self.a.port.get(),'')
 def test_no_selection_refresh_lists_current_without_switch(self):
  self.a.port.set('');self.change('COM21');self.a.program_start('verify');self.thread.assert_not_called();self.assertEqual(self.a.port.get(),'');self.assertIn('COM21',self.a.port_status.get())
if __name__=='__main__':unittest.main(verbosity=2)
