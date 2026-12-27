from pathlib import Path
import tempfile,unittest
import programmer
class PortablePaths(unittest.TestCase):
 def test_tools_relative_after_move(self):
  with tempfile.TemporaryDirectory(prefix='portable dir with spaces ') as tmp:
   root=Path(tmp)/'Buzzer'
   tools=programmer.detect_tools(root)
   expected={'hackrf':'tools/HackRF/hackrf_transfer.exe','pymcuprog':'tools/pymcuprog/pymcuprog.exe','avrdude':'tools/AVRDUDE/bin/avrdude.exe','avrdude_conf':'tools/AVRDUDE/etc/avrdude.conf'}
   self.assertEqual({k:Path(v).relative_to(root).as_posix() for k,v in tools.items()},expected)
if __name__=='__main__':unittest.main()

