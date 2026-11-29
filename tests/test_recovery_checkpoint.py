import json
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from goldedge.recovery_checkpoint import save_checkpoint,load_checkpoint,record_incident,ATTEMPT,FILES
from goldedge import ledger


class RecoveryTests(unittest.TestCase):
    def test_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            p=root/"state.json"
            a=root/"audit"
            a.write_bytes(b"abc")
            save_checkpoint(p,{"code":"a"},3,{"balance":100}, {"audit":a})
            self.assertEqual(load_checkpoint(p,{"code":"a"},{"audit":a})["index"],3)
            with self.assertRaises(ValueError):
                load_checkpoint(p,{"code":"b"},{"audit":a})
            a.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                load_checkpoint(p,{"code":"a"},{"audit":a})

    def test_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"state.json"
            save_checkpoint(p,{},0,{}, {})
            x=json.loads(p.read_bytes())
            x["payload"]["index"]=1
            p.write_text(json.dumps(x))
            with self.assertRaises(ValueError):
                load_checkpoint(p,{},{})

    def test_incident(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            db=root/"test.sqlite"
            ledger.register({"id":"HYP-004","kind":"test","question":"test","inputs":"test",
                             "method":"test","decision_rule":"test"},db)
            with closing(ledger.connection(db)) as con, con:
                con.execute("INSERT INTO attempts VALUES (?, ?, ?, ?)",(ATTEMPT,"HYP-004","test","{}"))
            folder=root/ATTEMPT
            folder.mkdir()
            for name in FILES:
                (folder/name).write_bytes(b"partial")
            self.assertEqual(record_incident(folder,db)["status"],"incident_recorded")
            self.assertEqual(list(ledger.history(db))[0]["status"],"error")
            self.assertTrue(all((folder/name).read_bytes()==b"partial" for name in FILES))
            with self.assertRaises(ValueError):
                record_incident(folder,db)
