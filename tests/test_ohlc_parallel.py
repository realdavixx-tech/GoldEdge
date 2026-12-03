"""Invented fixtures; no market archive or registry access."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from goldedge.continuous_full import digest
from goldedge.historical_acquisition import write_json_atomic
from goldedge.ohlc_parallel import YEARS, combine_chunks, worker_results, trial_job
from goldedge.ohlc_benchmark import synthetic_bars
from goldedge.ohlc_signals import load_trials


class OHLCParallelTests(unittest.TestCase):
    def test_calendar_reduction_is_ordered_and_verified(self):
        with TemporaryDirectory() as directory:
            root=Path(directory)
            chunks={}
            for year in reversed(YEARS):
                path=root/f"{year}.json"
                write_json_atomic(path,{"M15":[{"day":f"{year}-01-02","open_ms":year}]})
                chunks[year]=(path,{"bars_sha256":digest(path),"inventory_sha256":"same",
                                    "read_sources_sha256":str(year)})
            rows,provenance=combine_chunks("XAUUSD",["M15"],chunks)
            self.assertEqual([x["open_ms"] for x in rows["M15"]],list(YEARS))
            self.assertEqual(list(provenance["year_source_sha256"]),list(map(str,YEARS)))
            chunks[2015][0].write_text("{}",encoding="utf-8")
            with self.assertRaises(ValueError):
                combine_chunks("XAUUSD",["M15"],chunks)

    def test_spawned_trial_paths_match_serial_csv_and_metrics(self):
        with TemporaryDirectory() as directory:
            root=Path(directory)
            path=root/"bars.json"
            write_json_atomic(path,{"M15":synthetic_bars("XAUUSD","M15",30)})
            trials=load_trials()
            hashes=[]
            for workers in (1,2):
                out=root/f"w{workers}"
                out.mkdir()
                jobs=[(key,trials[key],path,digest(path),out,{"id":key})
                      for key in ("OHLC30-07","OHLC30-10")]
                result={key:r for key,r,_ in worker_results(trial_job,jobs,workers)}
                self.assertEqual(len(result),2)
                self.assertTrue(all(r["status"]=="completed" for r in result.values()))
                hashes.append(json.dumps(result,sort_keys=True,allow_nan=False))
            self.assertEqual(hashes[0],hashes[1])


if __name__=="__main__":
    unittest.main()
