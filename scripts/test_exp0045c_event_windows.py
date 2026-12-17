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
    def test_frozen_oct07_fixture_matches_catalogue_manifest(self):
        fixture = Path(__file__).resolve().parents[1] / "research/strategy-lab/fixtures/EXP-0045C-OCT07-REJECTION-EVENTS.csv"
        with fixture.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        observed = [(int(r["entry_sec"]), r["family"], r["direction"]) for r in rows]
        expected = [
            (1791336900,"12bar_low_rejection","long"),
            (1791337200,"12bar_low_rejection","long"),
            (1791339000,"12bar_low_rejection","long"),
            (1791342600,"12bar_high_rejection","short"),
            (1791343200,"12bar_high_rejection","short"),
            (1791345300,"12bar_high_rejection","short"),
            (1791348300,"12bar_low_rejection","long"),
            (1791350100,"12bar_high_rejection","short"),
            (1791351300,"12bar_high_rejection","short"),
            (1791353100,"12bar_high_rejection","short"),
            (1791354300,"12bar_low_rejection","long"),
            (1791355500,"12bar_high_rejection","short"),
            (1791360300,"12bar_low_rejection","long"),
            (1791360900,"12bar_low_rejection","long"),
            (1791363300,"12bar_low_rejection","long"),
            (1791365100,"12bar_low_rejection","long"),
            (1791366000,"12bar_low_rejection","long"),
            (1791366300,"12bar_low_rejection","long"),
            (1791367800,"12bar_low_rejection","long"),
            (1791372300,"12bar_low_rejection","long"),
            (1791373500,"12bar_low_rejection","long"),
            (1791373800,"12bar_low_rejection","long"),
            (1791375600,"12bar_low_rejection","long"),
            (1791377400,"12bar_low_rejection","long"),
            (1791378300,"12bar_low_rejection","long"),
            (1791378600,"12bar_low_rejection","long"),
            (1791380700,"12bar_low_rejection","long"),
            (1791385200,"12bar_low_rejection","long"),
            (1791385800,"12bar_low_rejection","long"),
            (1791387600,"12bar_high_rejection","short"),
            (1791387900,"12bar_high_rejection","short"),
            (1791388200,"12bar_high_rejection","short"),
            (1791390300,"12bar_high_rejection","short"),
            (1791390900,"12bar_high_rejection","short"),
            (1791394500,"12bar_low_rejection","long"),
            (1791399300,"12bar_high_rejection","short"),
            (1791399900,"12bar_high_rejection","short"),
            (1791401400,"12bar_high_rejection","short"),
            (1791403500,"12bar_high_rejection","short"),
            (1791404100,"12bar_high_rejection","short"),
            (1791413100,"12bar_high_rejection","short"),
            (1791414900,"12bar_low_rejection","long"),
        ]
        self.assertEqual(observed, expected)
        self.assertEqual(len({x[0] for x in observed}), 42)
        self.assertEqual(sum(x[1] == "12bar_high_rejection" for x in observed), 18)
        self.assertEqual(sum(x[1] == "12bar_low_rejection" for x in observed), 24)

if __name__=="__main__": unittest.main()
