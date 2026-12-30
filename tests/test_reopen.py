"""Synthetic local recovery, never actual human authorization."""
import json, os, subprocess, sys, time, unittest
from pathlib import Path
from tools import misav
import test_flujo
# Do not inherit unittest cases: delegate fixture methods to the existing test helper.
class TestReopen(unittest.TestCase):
    setUp=test_flujo.TestFlujo.setUp
    tearDown=test_flujo.TestFlujo.tearDown
    git=test_flujo.TestFlujo.git
    cli=test_flujo.TestFlujo.cli
    begin=test_flujo.TestFlujo.begin
    file=test_flujo.TestFlujo.file
    plan=test_flujo.TestFlujo.plan
    record=test_flujo.TestFlujo.record
    decision=test_flujo.TestFlujo.decision
    advance_to_g2=test_flujo.TestFlujo.advance_to_g2
    def setup_e6(self):
        self.advance_to_g2();self.decision("G2")
        self.run_case(1,1)
        (self.p/"app.py").write_text("def norm(x): return x.strip()\n",encoding="utf8");self.git("add","app.py");self.git("commit","-qm","fixture correction")
        self.record("E5")
    def run_case(self,i,expected):
        t=time.monotonic_ns()
        r=subprocess.run([sys.executable,"-B","test_local.py",str(i)],cwd=self.p,capture_output=True)
        ms=(time.monotonic_ns()-t)//1000000;self.assertEqual(r.returncode,expected)
        evidence=self.file(f"case{i}-{expected}")
        if expected:
            evidence.write_bytes(r.stderr.replace(os.fsencode(self.p), b"<fixture>"))
        self.cli("prueba","--proyecto",self.p,"--cambio","CH-T","--archivo",evidence,"--id-prueba",f"T-{i:02}","--estado","cumple" if expected==0 else "no_cumple","--observado","fixture","--comando",f"python -B test_local.py {i}","--duracion-ms",str(ms),"--codigo-salida",str(expected),"--confirmar-sanitizado")
        return ms
    def drift(self):
        (self.p/"app.py").write_text("def norm(x):\n return x.strip()\n",encoding="utf8");self.git("add","app.py");self.git("commit","-qm","second fixture correction")
    def review(self,code=0):
        return self.cli("revisar-deriva","--proyecto",self.p,"--cambio","CH-T",code=code)
    def approve(self,info,paths=("app.py",),confirm=True,code=0,decision="aprobado"):
        f=self.p/".misav/expedientes/CH-T/artefactos/review.json"
        doc={k:info[k] for k in ("revision_anterior","revision_nueva","diff_sha256","rutas")}
        doc.update(decision=decision,alcance_y_riesgo_sin_cambio=True,motivo="fixture correction within scope",rol="fixture no human")
        misav.write(f,doc)
        args=["reconciliar-e6","--proyecto",self.p,"--cambio","CH-T","--archivo",f]
        for path in paths:args+=["--ruta",path]
        if confirm:args+=["--confirmar-humano"]
        return self.cli(*args,code=code)
    def test_reconcile_preserves_gates_and_requires_retest(self):
        self.setup_e6()
        for i in (1,2,3,5):self.run_case(i,0)
        d=self.p/".misav/expedientes/CH-T";before=misav.read(d/"control-cambio.json");oldrows=misav.read(d/"evidencias.json")
        self.drift();self.cli("siguiente","--proyecto",self.p,"--cambio","CH-T",code=1)
        info=self.review();self.assertEqual(info["rutas"],["app.py"]);self.approve(info)
        after=misav.read(d/"control-cambio.json")
        self.assertEqual(before["decisiones"],after["decisiones"])
        self.assertEqual(misav.read(d/"evidencias.json")[:len(oldrows)],oldrows)
        self.record("E6","cumple",("--comando","fixture","--duracion-ms","0","--codigo-salida","0"),code=1)
        self.decision("G3",code=1)
        ms=sum(self.run_case(i,0) for i in (1,2,3,5))
        self.record("E6","cumple",("--comando","fixture","--duracion-ms",str(ms),"--codigo-salida","0"))
        self.decision("G3");self.record("E7");self.decision("G4");self.record("E8")
        out=self.decision("G5")
        self.assertEqual(out["estado"],"exportado_borrador");self.assertEqual(misav.read(Path(out["json"]))["desviaciones_registradas"],1)
    def test_reject_missing_confirmation_outside_paths_and_denied(self):
        self.setup_e6();self.drift();info=self.review()
        self.approve(info,confirm=False,code=1);self.approve(info,paths=("other.py",),code=1);self.approve(info,decision="rechazado",code=1)
        self.cli("siguiente","--proyecto",self.p,"--cambio","CH-T",code=1)
    def test_dirty_blocks(self):
        self.setup_e6();self.drift();(self.p/"app.py").write_text("dirty fixture",encoding="utf8")
        self.review(code=1)
    def test_rules_blocks(self):
        self.setup_e6();self.drift();(self.p/"AGENTS.md").write_text("new rule",encoding="utf8")
        self.review(code=1)
    def test_pre_g2_mutation_not_reconciled(self):
        self.advance_to_g2()
        (self.p/"app.py").write_text("early fixture",encoding="utf8")
        self.decision("G2",code=1)
        self.review(code=1)
        d=self.p/".misav/expedientes/CH-T";self.assertEqual(misav.read(d/"control-cambio.json")["decisiones"]["G2"]["estado"],"pendiente")
        self.cli("registrar-desviacion-g2","--proyecto",self.p,"--cambio","CH-T","--archivo",self.file("deviation"),"--confirmar-humano",code=1)
        state=misav.read(d/"flujo.json");self.assertTrue(state["denegado"]);self.assertEqual(state["eventos"][-1]["resultado"],"desviacion_mutacion_pre_G2")
        self.decision("G2",code=1)
