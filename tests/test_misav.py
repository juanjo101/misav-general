import tempfile,unittest
from pathlib import Path
from tools import misav
class TestMISAV(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()
        (self.root/"AGENTS.md").write_text("Regla previa",encoding="utf8")
        misav.init(self.root)
        self.d=misav.create(self.root,"CH-01","Tarea sintética","R3","Rol ficticio","simulado")
        (self.root/"resultado.txt").write_text("Artefacto sintético, no corresponde a prueba real",encoding="utf8")
    def tearDown(self):self.tmp.cleanup()
    def reg(self,**kwargs):
        named=dict(project=self.root,change="CH-01",stage="E6",kind="resultado-prueba",state="informativo",revision="simulada",environment="local",origin="ejemplo",actor="Rol ficticio",expected="documentar estructura",observed="artefacto sintético",archivo="resultado.txt",confirmed=True);named.update(kwargs)
        return misav.register(**named)
    def test_init_preserves(self):self.assertEqual((self.root/"AGENTS.md").read_text(encoding="utf8"),"Regla previa")
    def test_no_overwrite(self):
        with self.assertRaises(ValueError):misav.init(self.root)
        with self.assertRaises(ValueError):misav.create(self.root,"CH-01","Otra","R1","Rol","simulado")
    def test_all_templates(self):self.assertEqual(len(list((self.d/"artefactos").glob("A*.md"))),8)
    def test_registration_integrity(self):
        r=self.reg();self.assertEqual(r["id"],"EV-0001");self.assertEqual(misav.verify(self.root,"CH-01")[0][1],"ÍNTEGRO")
        (self.d/r["archivo"]).write_text("modificado",encoding="utf8")
        self.assertIn("MODIFICADO",misav.verify(self.root,"CH-01")[0][1])
    def test_absence_honest(self):
        r=self.reg(state="no_ejecutado",archivo=None,observed="pendiente")
        self.assertIsNone(r["archivo"])
    def test_no_fake_pass(self):
        with self.assertRaises(ValueError):self.reg(state="cumple",archivo=None)
    def test_require_sanitization(self):
        with self.assertRaises(ValueError):self.reg(confirmed=False)
    def test_no_secret(self):
        (self.root/".env").write_text("synthetic",encoding="utf8")
        with self.assertRaises(ValueError):self.reg(archivo=".env")
    def test_escape_root(self):
        with self.assertRaises(ValueError):self.reg(archivo="../no-existe.txt")
    def test_report(self):
        self.reg();p=misav.report(self.root,"CH-01","DOC-001","html","G3")
        s=p.read_text(encoding="utf8");self.assertIn("BORRADOR",s);self.assertIn("EV-0001",s);self.assertIn("firma",s)
        with self.assertRaises(ValueError):misav.report(self.root,"CH-01","DOC-001","html")
    def test_pdf_and_archive(self):
        try:import reportlab
        except ImportError:self.skipTest("Dependencia opcional")
        self.reg();p=misav.report(self.root,"CH-01","DOC-001","pdf","G3")
        self.assertTrue(p.read_bytes().startswith(b"%PDF"))
        # Copy solely as simulated archive fixture; it is NOT a signed PDF.
        copied=self.root/"copia-ficticia.pdf";copied.write_bytes(p.read_bytes())
        r=misav.archive(self.root,"CH-01","DOC-001","copia-ficticia.pdf","fisica","Rol ficticio","Simulación sin firma real",True)
        self.assertTrue("no verifica firmas" in r["alcance"])
        self.assertTrue((self.d/r["archivo"]).exists())
        with self.assertRaises(ValueError):misav.report(self.root,"CH-01","DOC-001","pdf","G3")
