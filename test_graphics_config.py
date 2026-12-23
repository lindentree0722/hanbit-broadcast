import json
import tempfile
import unittest
from pathlib import Path
from graphics_config import default,validate,load

class GraphicsTests(unittest.TestCase):
    def test_blank(self):
        d=validate(default())
        self.assertIsNone(d["mvp"])
        self.assertIsNone(d["result"])
        self.assertEqual(d["teams"][0]["players"],[])
    def test_result(self):
        d=default()
        d["result"]={"winner":1,"kills":[7,10],"clock":1207}
        self.assertEqual(validate(d)["result"],d["result"])
    def test_bad_winner(self):
        d=default()
        d["result"]={"winner":2,"kills":[7,10],"clock":1207}
        with self.assertRaises(ValueError):validate(d)
    def test_config_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"graphics.json"
            self.assertIsNone(load(p))
            p.write_text(json.dumps(default()),encoding="utf-8")
            self.assertEqual(load(p),validate(default()))
            p.write_text("{",encoding="utf-8")
            self.assertIsNone(load(p))
