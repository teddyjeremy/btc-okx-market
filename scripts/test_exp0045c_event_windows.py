"""Small deterministic checks for the EXP-0045C window extractor."""
import csv, tempfile, unittest
from pathlib import Path
from prepare_exp0045c_event_windows import load_samples

class WindowInputTests(unittest.TestCase):
    def test_accepts_entry_sec_and_filters_date(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"samples.csv"
            p.write_text("sample_id,entry_sec,role,family,direction\na,1791321600,event,reject,short\nb,1791235199,control,control,long\n")
            rows=load_samples(p,1791321600,1791408000)
            self.assertEqual([r["sample_id"] for r in rows],["a"])
            self.assertEqual(rows[0]["role"],"event")
    def test_rejects_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"samples.csv"
            p.write_text("sample_id,timestamp_sec\na,1791321600\na,1791321601\n")
            with self.assertRaises(ValueError):
                load_samples(p,1791321600,1791408000)
    def test_requires_timestamp_column(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"samples.csv"; p.write_text("sample_id,family\na,x\n")
            with self.assertRaises(ValueError): load_samples(p,0,9999999999)

if __name__=="__main__": unittest.main()
