import unittest, json, copy
from pathlib import Path
from tools.check_expediente import check
ROOT=Path(__file__).resolve().parents[1]
class TestExpediente(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"ejemplos/simulado-listo.json").read_text(encoding="utf8"))
    def test_synthetic_structure(self):self.assertEqual(check(self.d),[])
    def test_blocked(self):
        d=json.loads((ROOT/"ejemplos/bloqueado.json").read_text(encoding="utf8"))
        self.assertGreaterEqual(len(check(d)),3)
    def test_empty(self):self.assertTrue(check({}))
    def test_missing_evidence(self):
        self.d["controles"]["C06"]["evidencia"]=""
        self.assertTrue(any("C06" in x for x in check(self.d)))
    def test_r3_review_independent(self):
        self.d["verificador"]=self.d["implementador"]
        self.assertTrue(any("R3:" in x for x in check(self.d)))
    def test_unjustified_na(self):
        self.d["controles"]["C08"]={"estado":"no_aplica"}
        self.assertTrue(any("C08" in x for x in check(self.d)))
    def test_critical_na(self):
        self.d["controles"]["C07"]={"estado":"no_aplica","justificacion":"simulado","aprobador":"rol"}
        self.assertTrue(any("C07: control mínimo" in x for x in check(self.d)))
