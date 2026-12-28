"""Check real PDF report rendering across page breaks; synthetic summaries only."""
from pathlib import Path
import tempfile,unittest,re
import pymupdf
from acceptance_report import make_report
from signal_history import SignalHistory
ROOT=Path(__file__).resolve().parents[1]
class ContinuationReport(unittest.TestCase):
    def make(self,d,count):
        # Unique synthetic counts ensure every row is accountable without RF processing.
        summary={str(i):{'events':i,'frames':4*i,'expected_frames':4*i,'complete_events':i} for i in range(1,count+1)}
        r={'created':'2026-12-28T03:00:00','id':12,'revision':'B0.11','automatic_evidence':{},'live_capture':{'mode':'replay','source':'synthetic report only','state':'complete'},'live_rx':summary,'automatic_release':False}
        p=Path(d)/'test.pdf';make_report(p,r,SignalHistory(),[],ROOT/'Buzzer-Logo.png');return p
    def test_multi_page_table_has_header_for_each_data_page(self):
        with tempfile.TemporaryDirectory() as d,pymupdf.open(self.make(d,255)) as pdf:
            data_pages=[];rows=[]
            for page in pdf:
                lines=page.get_text().splitlines();data=[line.strip() for line in lines if re.fullmatch(r'\d+/\d+',line.strip())]
                if data:
                    # Summary values only; narrative evidence counters are separate text.
                    data_pages.append((page.number+1,lines));rows.extend(data)
            self.assertGreater(len(data_pages),2)
            self.assertCountEqual(rows,[f'{4*i}/{4*i}' for i in range(1,256)])
            for number,lines in data_pages:
                with self.subTest(page=number):
                    for label in ('ID','Drücke','Telegramme','Vollständig 4/4'):self.assertIn(label,lines)
    def test_detached_page_has_report_identity_and_number(self):
        with tempfile.TemporaryDirectory() as d,pymupdf.open(self.make(d,255)) as pdf:
            self.assertGreater(len(pdf),2)
            for page in pdf:
                with self.subTest(page=page.number+1):
                    footer=page.get_text(clip=pymupdf.Rect(0,page.rect.height-32,page.rect.width,page.rect.height))
                    self.assertIn('Wasserfreunde Dalum',footer);self.assertIn('ID 12',footer);self.assertIn('B0.11',footer);self.assertIn('2026-12-28 03:00:00',footer);self.assertIn(f'Seite {page.number+1}',footer)
                    # Distinct text boxes must fit before the right-aligned page number.
                    words=page.get_text('words',clip=pymupdf.Rect(0,page.rect.height-32,page.rect.width,page.rect.height));number=next(w for w in words if w[4]=='Seite');identity=[w for w in words if w[0]<number[0]];self.assertTrue(identity);self.assertLess(max(w[2] for w in identity),number[0])
    def test_single_page_report_has_header_and_footer(self):
        with tempfile.TemporaryDirectory() as d,pymupdf.open(self.make(d,1)) as pdf:
            text='\n'.join(page.get_text() for page in pdf)
            self.assertIn('Telegramme',text);self.assertIn('4/4',text);self.assertIn('Keine automatische Betriebs-',text)
if __name__=='__main__':unittest.main()