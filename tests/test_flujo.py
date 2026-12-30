"""Fixtures exclusivamente sintéticos. Las decisiones de pruebas no son aprobaciones reales."""
import json,os,subprocess,sys,tempfile,unittest,time
from pathlib import Path
from tools import flujo,misav
ROOT=Path(__file__).resolve().parents[1]
class TestFlujo(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name).resolve()
        self.git("init","-q");self.git("config","user.name","Fixture");self.git("config","user.email","fixture@example.invalid")
        (self.p/"app.py").write_text("def norm(x): return x\n",encoding="utf8")
        (self.p/"test_local.py").write_text('from app import norm\nimport sys\ncase=int(sys.argv[1])\nif case==1: assert norm(" x ")=="x"\nif case==2:\n try: norm(None)\n except (TypeError,AttributeError): pass\n else: raise AssertionError("negative")\nif case==3: assert norm("")==""\nif case==5: assert norm("abc")=="abc"\n',encoding="utf8")
        self.git("add","app.py","test_local.py");self.git("commit","-qm","base sintética")
    def tearDown(self):self.tmp.cleanup()
    def git(self,*args):return subprocess.check_output(["git","-C",str(self.p),*args],stderr=subprocess.DEVNULL)
    def cli(self,*args,code=0):
        r=subprocess.run([sys.executable,str(ROOT/"tools/flujo.py"),*map(str,args)],capture_output=True,encoding="utf8",cwd=self.p)
        self.assertEqual(r.returncode,code,r.stdout+r.stderr)
        return json.loads(r.stdout) if r.stdout else r.stderr
    def begin(self):
        return self.cli("iniciar","--proyecto",self.p,"--cambio","CH-T","--titulo","Fixture sin datos","--riesgo","R1","--modo","simulado","--confirmar-aislado")
    def file(self,name):
        d=self.p/".misav"/"expedientes"/"CH-T"/"artefactos"
        f=d/(name+".txt");f.write_text("Evidencia de fixture sintética; ninguna aprobación real",encoding="utf8");return f
    def plan(self):
        f=self.p/".misav/expedientes/CH-T/artefactos/plan.json"
        if not f.exists():
            cases=[]
            for i,cat in enumerate(flujo.CATEGORIES,1):
                t={"id":f"T-{i:02}","requisito":"RQ-01","tipo":cat,"critica":i in (1,2,3,5),"aplicabilidad":"aplica" if i in (1,2,3,5) else "no_aplica"}
                if t["aplicabilidad"]=="aplica":t.update(precondicion="fixture sintética",comando=f"python -B test_local.py {i}",esperado="assert del caso correcto",alcance="función norm",origen="nueva" if getattr(self,"sin_suite",False) else "existente",red_green=i==1,justificacion_red_green="caso de límite/regresión existente sin defecto conocido")
                else:t["justificacion"]="fixture de función pura sin integración, persistencia, servicio, red ni requisitos de rendimiento"
                cases.append(t)
            misav.write(f,{"alcance":"validación norm","suite_base":"sin suite al inicio; crear harness autorizado" if getattr(self,"sin_suite",False) else "test_local.py sintético","requisitos":[{"id":"RQ-01","criterio":"normalizar texto"}],"pruebas":cases})
        return f
    def record(self,step,state="informativo",extra=(),code=0):
        if step in ("E2","E4"):extra=("--plan",str(self.plan()),*extra)
        return self.cli("registrar","--proyecto",self.p,"--cambio","CH-T","--etapa",step,"--archivo",self.file(step),"--estado",state,"--controles",*flujo.CONTROL[step],"--confirmar-sanitizado",*extra,code=code)
    def decision(self,g,state="aprobado",confirm=True,code=0):
        return self.cli("decision","--proyecto",self.p,"--cambio","CH-T","--gate",g,"--estado",state,"--archivo",self.file(g),"--rol","fixture de test no humano",*(["--confirmar-humano"] if confirm else []),code=code)
    def advance_to_g2(self):
        self.begin();self.record("E1");self.record("E2");self.decision("G1");self.record("E3");self.record("E4")
    def test_dirty_no_writes(self):
        (self.p/"app.py").write_text("modified",encoding="utf8")
        r=self.begin_dirty();self.assertEqual(r["estado"],"bloqueado_dirty");self.assertFalse((self.p/".misav").exists());self.assertEqual((self.p/"app.py").read_text(encoding="utf8"),"modified")
    def begin_dirty(self):return self.cli("iniciar","--proyecto",self.p,"--cambio","CH-T","--titulo","Fixture","--riesgo","R1","--modo","simulado","--confirmar-aislado",code=1)
    def test_out_of_order_and_no_gate(self):
        self.begin();self.record("E5",code=1);self.record("E1");self.record("E2");self.decision("G1",confirm=False,code=1);self.record("E3",code=1)
    def test_pre_g2_deviation(self):
        self.begin();self.record("E1",extra=("--comando","fixture no ejecutada","--duracion-ms","1","--codigo-salida","0"),code=1)
        s=misav.read(self.p/".misav/expedientes/CH-T/flujo.json");self.assertEqual(s["eventos"][0]["resultado"],"desviacion_pre_G2");self.assertTrue(s["denegado"])
    def test_rejected_stops(self):
        self.begin();self.record("E1");self.record("E2");self.decision("G1","rechazado",code=1);self.record("E3",code=1)
    def test_drift(self):
        self.begin();(self.p/"app.py").write_text("drift",encoding="utf8")
        self.record("E1",code=1)
    def test_tamper_evidence(self):
        self.begin();self.record("E1");(self.p/".misav/expedientes/CH-T/evidencias/EV-0001.txt").write_text("tamper",encoding="utf8")
        self.record("E2",code=1)
    def test_header(self):
        self.begin();f=self.p/".misav/expedientes/CH-T/flujo.json";d=misav.read(f);d["version"]="alterada";misav.write(f,d);self.record("E1",code=1)
    def test_missing_evidence(self):
        self.begin();self.record("E1");(self.p/".misav/expedientes/CH-T/evidencias/EV-0001.txt").unlink();self.record("E2",code=1)
    def test_existing_preserve(self):
        (self.p/"AGENTS.md").write_text("regla previa",encoding="utf8");self.git("add","AGENTS.md");self.git("commit","-qm","regla")
        misav.init(self.p);self.git("add",".misav");self.git("commit","-qm","misav previo")
        self.begin();self.assertEqual((self.p/"AGENTS.md").read_text(encoding="utf8"),"regla previa")
        self.assertEqual(self.begin_duplicate(),1)
    def begin_duplicate(self):
        r=subprocess.run([sys.executable,str(ROOT/"tools/flujo.py"),"iniciar","--proyecto",str(self.p),"--cambio","CH-T","--titulo","Otra","--riesgo","R1","--modo","simulado","--confirmar-aislado"],capture_output=True);return r.returncode
    def test_missing_plan(self):
        self.begin();self.record("E1")
        self.cli("registrar","--proyecto",self.p,"--cambio","CH-T","--etapa","E2","--archivo",self.file("E2"),"--estado","informativo","--controles","C02","--confirmar-sanitizado",code=1)
    def test_critical_matrix_missing(self):
        self.begin();self.record("E1");f=self.plan();v=misav.read(f);v["pruebas"][0]["aplicabilidad"]="no_aplica";v["pruebas"][0]["justificacion"]="fixture";misav.write(f,v)
        self.record("E2",code=1)
    def test_exception_requires_reason(self):
        self.begin();self.record("E1");self.record("E2");self.decision("G1");self.record("E3")
        common=["registrar","--proyecto",self.p,"--cambio","CH-T","--etapa","E4","--plan",str(self.plan()),"--archivo",self.file("E4"),"--estado","informativo","--controles","C04","--excepciones","C08","--confirmar-sanitizado"]
        self.cli(*common,code=1)
        self.cli(*common,"--justificacion","fixture sin datos")
        self.decision("G2")
        d=misav.read(self.p/".misav/expedientes/CH-T/control-cambio.json")
        self.assertEqual(d["controles"]["C08"]["estado"],"no_aplica");self.assertTrue(d["controles"]["C08"]["aprobador"])
    def test_r3_not_admitted(self):
        r=self.cli("iniciar","--proyecto",self.p,"--cambio","CH-T","--titulo","Fixture","--riesgo","R3","--modo","simulado","--confirmar-aislado",code=1)
        self.assertEqual(r["estado"],"bloqueado_r3");self.assertFalse((self.p/".misav").exists())
    def test_rules_drift(self):
        self.begin();(self.p/"AGENTS.md").write_text("regla alterada",encoding="utf8")
        self.record("E1",code=1)
    def test_g3_failed_case_blocks(self):
        self.advance_to_g2();self.decision("G2")
        (self.p/"app.py").write_text("def norm(x): return x # cambio insuficiente\n",encoding="utf8");self.git("add","app.py");self.git("commit","-qm","fixture fallo")
        self.record("E5")
        t=time.monotonic_ns();r=subprocess.run([sys.executable,"-B","test_local.py","1"],cwd=self.p,capture_output=True);ms=(time.monotonic_ns()-t)//1000000;self.assertEqual(r.returncode,1)
        self.cli("prueba","--proyecto",self.p,"--cambio","CH-T","--archivo",self.file("failed"),"--id-prueba","T-01","--estado","no_cumple","--observado","fixture falla","--comando","python -B test_local.py 1","--duracion-ms",str(ms),"--codigo-salida","1","--confirmar-sanitizado")
        self.record("E6","cumple",("--comando","prueba","--duracion-ms",str(ms),"--codigo-salida","0"),code=1);self.decision("G3",code=1)
    def test_new_suite_functional(self):
        self.sin_suite=True;test_source=(self.p/"test_local.py").read_text(encoding="utf8")
        self.git("rm","test_local.py");self.git("commit","-qm","proyecto sin suite")
        self.full_flow(test_source)
    def test_full_functional(self):
        self.full_flow()
    def full_flow(self,new_test_source=None):
        self.advance_to_g2()
        self.decision("G2")
        if new_test_source:
            self.assertFalse((self.p/"test_local.py").exists())
            (self.p/"test_local.py").write_text(new_test_source,encoding="utf8");self.git("add","test_local.py");self.git("commit","-qm","harness nuevo, sin cambiar implementación")
        # real fixture tests only after its simulated G2; no claim of human approval
        def run_case(i,expected):
            t=time.monotonic_ns();r=subprocess.run([sys.executable,"-B","test_local.py",str(i)],cwd=self.p,capture_output=True);elapsed=(time.monotonic_ns()-t)//1000000;self.assertEqual(r.returncode,expected)
            evidence=self.file(f"case{i}-{expected}")
            if expected:
                evidence.write_bytes(r.stderr.replace(os.fsencode(self.p), b"<fixture>"))
            self.cli("prueba","--proyecto",self.p,"--cambio","CH-T","--archivo",evidence,"--id-prueba",f"T-{i:02}","--estado","cumple" if expected==0 else "no_cumple","--observado","resultado de prueba sintética","--comando",f"python -B test_local.py {i}","--duracion-ms",str(elapsed),"--codigo-salida",str(expected),"--confirmar-sanitizado")
            return elapsed
        run_case(1,1)
        (self.p/"app.py").write_text("def norm(x): return x.strip()\n",encoding="utf8");self.git("add","app.py");self.git("commit","-qm","cambio real de fixture")
        self.record("E5")
        self.record("E6","cumple",("--comando","pruebas locales","--duracion-ms","0","--codigo-salida","0"),code=1)
        elapsed=run_case(1,0)
        self.record("E6","cumple",("--comando","pruebas locales","--duracion-ms",str(elapsed),"--codigo-salida","0"),code=1)
        for i in (2,3,5):elapsed+=run_case(i,0)
        self.record("E6","cumple",("--comando","pruebas locales","--duracion-ms",str(elapsed),"--codigo-salida","0"))
        self.decision("G3");self.record("E7");self.decision("G4");self.record("E8");result=self.decision("G5")
        self.assertEqual(result["estado"],"exportado_borrador")
        data=misav.read(Path(result["json"]));self.assertEqual(data["numero_gates_aprobados_declarados"],5);self.assertEqual([x["codigo_salida"] for x in data["pruebas_ejecutadas"]],[1,0,0,0,0]);self.assertNotIn("Fixture sin datos",json.dumps(data))
        self.assertTrue(Path(result["html"]).is_file())
        if result["pdf"]:self.assertTrue(Path(result["pdf"]).read_bytes().startswith(b"%PDF"))
        self.assertEqual(result,self.cli("exportar","--proyecto",self.p,"--cambio","CH-T"))
        Path(result["html"]).write_text("tampered",encoding="utf8")
        self.cli("exportar","--proyecto",self.p,"--cambio","CH-T",code=1)
