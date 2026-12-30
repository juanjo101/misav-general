import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from tools import misav
from tools.check_expediente import check_linked
ROOT=Path(__file__).resolve().parents[1]
class TestHardening(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()
        misav.init(self.root);self.d=misav.create(self.root,"CH-TEST","Sintético","R3","Rol ficticio","simulado")
        self.control=self.d/"control-cambio.json"
        self.data=misav.read(self.control);self.data.update(entorno="local sintético",implementador="A",verificador="B")
        self.ids={}
        for i in range(1,9):
            f=self.root/f"e{i}.txt";f.write_text(f"Ejemplo sintético E{i}, no prueba real",encoding="utf8")
            self.ids[i]=misav.register(self.root,"CH-TEST",f"E{i}","ejemplo","informativo","simulada","local sintético","fixture","rol","ejemplo","ejemplo",str(f),True)["id"]
            self.data["artefactos"][f"A{i}"]=self.ids[i]
        for row in self.data["controles"].values():row.update(estado="cumplido",evidencia=self.ids[6])
        for gate,i in zip(self.data["decisiones"],(2,4,6,7,8)):
            self.data["decisiones"][gate].update(estado="aprobado",responsable="rol ficticio",fecha="2026-12-29 simulada",evidencia=self.ids[i])
        self.save()
    def save(self):misav.write(self.control,self.data)
    def tearDown(self):self.tmp.cleanup()
    def test_linked_valid_fixture(self):self.assertEqual(check_linked(self.control),[])
    def test_nonexistent_ref(self):
        self.data["artefactos"]["A1"]="EV-9999";self.save()
        self.assertTrue(any("no existe" in x for x in check_linked(self.control)))
    def test_wrong_stage(self):
        self.data["artefactos"]["A1"]=self.ids[2];self.save()
        self.assertTrue(any("otra etapa" in x for x in check_linked(self.control)))
    def test_bad_gate_stage(self):
        self.data["decisiones"]["G4"]["evidencia"]=self.ids[1];self.save()
        self.assertTrue(any("G4" in x and "otra etapa" in x for x in check_linked(self.control)))
    def test_tampered_asset(self):
        (self.d/"evidencias/EV-0001.txt").write_text("alterado",encoding="utf8")
        self.assertTrue(any("huella" in x for x in check_linked(self.control)))
    def test_metadata_mode_disagreement(self):
        self.data["modo"]="real";self.save();self.assertTrue(any("modo no coincide" in x for x in check_linked(self.control)))
    def test_c09_contradiction(self):
        self.data["controles"]["C09"].update(estado="no_aplica",justificacion="sin",aprobador="rol")
        self.save();self.assertTrue(any("G4 aprobado" in x for x in check_linked(self.control)))
    def test_c08_na_needs_impact(self):
        self.data["controles"]["C08"].update(estado="no_aplica",justificacion="sin",aprobador="rol")
        self.save();self.assertTrue(any("C08:" in x for x in check_linked(self.control)))
        self.data["impacto"]={"datos":"no","servicio":"no","justificacion":"fixture simulada"};self.save()
        self.assertEqual(check_linked(self.control),[])
    def test_duplicate_manifest_id(self):
        p=self.d/"evidencias.json";rows=misav.read(p);rows.append(rows[0]);misav.write(p,rows)
        self.assertTrue(any("duplicado" in x for x in check_linked(self.control)))
    def test_manifest_traversal(self):
        p=self.d/"evidencias.json";rows=misav.read(p);rows[0]["archivo"]="../secret.txt";misav.write(p,rows)
        self.assertTrue(any("ruta" in x for x in check_linked(self.control)))
    def test_empty_verify_cli(self):
        misav.create(self.root,"CH-EMPTY","Vacío","R1","Rol","simulado")
        r=subprocess.run([sys.executable,str(ROOT/"tools/misav.py"),"verificar","--proyecto",str(self.root),"--cambio","CH-EMPTY"],capture_output=True,encoding="utf8")
        self.assertEqual(r.returncode,1);self.assertIn("SIN EVIDENCIAS",r.stdout)
    def test_standalone_example_requires_opt_in(self):
        f=ROOT/"ejemplos/simulado-listo.json"
        cmd=[sys.executable,str(ROOT/"tools/check_expediente.py"),str(f)]
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
        self.assertEqual(subprocess.run(cmd+["--solo-estructura"],capture_output=True).returncode,0)
    def test_new_project_and_ignore(self):
        self.assertTrue((self.root/"AGENTS.md").is_file())
        self.assertIn("expedientes/",(self.root/".misav/.gitignore").read_text(encoding="utf8"))
        self.assertIn("continuidad/",(self.root/".misav/.gitignore").read_text(encoding="utf8"))
