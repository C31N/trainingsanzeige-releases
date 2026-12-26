import tkinter as tk, unittest
from unittest.mock import patch,MagicMock
from types import SimpleNamespace
from app import App
class ProgrammingGuiTest(unittest.TestCase):
    def setUp(self):
        self.ports=[SimpleNamespace(vid=0x1a86,pid=0x7523,device='COM13'),SimpleNamespace(vid=0x16c0,pid=0x2a9b,device='COM6')]
        self.mock=patch('serial.tools.list_ports.comports',return_value=self.ports);self.mock.start()
        self.root=tk.Tk();self.a=App(self.root);self.a.notebook.select(self.a.program);self.root.update()
    def tearDown(self):
        self.a.close();self.mock.stop()
    def test_explicit_choices(self):
        a=self.a;self.assertEqual(a.port.get(),'COM13');self.assertIn('UPDI',a.flashbtn.cget('text'))
        a.safe.set(True);a.overwrite.set(True);a.step_buttons['U4'].invoke();self.root.update()
        self.assertEqual(a.chip.get(),'U4');self.assertEqual(a.port.get(),'COM6');self.assertIn('DIAMEX',a.flashbtn.cget('text'));self.assertIn('J5',a.safe_text.get())
        self.assertFalse(a.safe.get());self.assertFalse(a.overwrite.get())
        self.assertIsNotNone(a.header_logo)
    def test_no_adapter_no_possible_write(self):
        a=self.a;self.ports.pop(1);a.step_buttons['U4'].invoke();a.safe.set(True)
        with patch('app.messagebox.showwarning') as warning,patch('app.programmer.operate') as op:
            a.flashbtn.invoke();warning.assert_called_once();op.assert_not_called()
    def test_diamex_button_dispatches_expected_identity(self):
        a=self.a;a.step_buttons['U4'].invoke();a.id.set('3');a.safe.set(True)
        with patch('app.messagebox.askyesno',return_value=True),patch('app.programmer.operate',return_value={'verified':True}) as op:
            a.flashbtn.invoke()
            import time
            for _ in range(60):
                self.root.update();time.sleep(.02)
                if not a.program_active:break
            op.assert_called_once();args=op.call_args.args
            self.assertEqual(args[:3],(3,'U4','COM6'));self.assertEqual(args[4:6],('program',False))
            self.assertFalse(a.program_active)
    def test_busy_controls_locked(self):
        a=self.a;a.program_active=True;a.rx_state(False)
        a.step_buttons['U4'].invoke();self.assertEqual(a.chip.get(),'U1');self.assertEqual(str(a.ports.cget('state')),'disabled')
        a.program_active=False;a.rx_state(False);a.step_buttons['U4'].invoke();self.assertEqual(a.chip.get(),'U4')
if __name__=='__main__':unittest.main()

