"""Pruebas de CLI sin datos reales. Ninguna decisión es una aprobación humana."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

import test_flujo
import test_verificacion
from tools import misav as m


def stamp(seconds=0):
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat()


class Delegado(unittest.TestCase):
    git = test_flujo.TestFlujo.git
    cli = test_flujo.TestFlujo.cli
    tearDown = test_flujo.TestFlujo.tearDown
    commit = test_verificacion.Local.commit
    command = test_verificacion.Local.command
    folder = test_verificacion.Local.folder

    def setUp(self):
        test_flujo.TestFlujo.setUp(self)
        self.git("checkout", "-qb", "revision-local")
        self.name = "CH-EXISTENTE"
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.plan = Path(tmp.name).resolve() / "plan.json"
        self.decision = self.plan.with_name("decision.json")
        self.data = test_verificacion.Local.make_plan(self)
        for t in self.data["pruebas"]:
            if t["aplicabilidad"] == "aplica":
                t.update(harness=["test_local.py"], comando=t["comando"].replace("case.py", "test_local.py"))
        self.data.update(modificar=["app.py"], inventario=dict(tipo="existente",
                         codigo_existente=["app.py"], arquitectura="módulo puro",
                         funcionalidades="normalización", diagnostico="no elimina espacios"))

    def propose(self, code=0, budget=3600):
        m.write(self.plan, self.data)
        return self.command("piloto-proponer", "--modo", "simulado", "--riesgo", "R2",
                            "--plan", self.plan, "--vence", stamp(7200), "--limite-segundos", budget,
                            "--segundos-caso", min(budget, 30), code=code)

    def grant(self, proposal=None, code=0):
        if proposal is None:
            proposal = self.propose()["propuesta"]
        m.write(self.decision, dict(propuesta=proposal, decision="simulacion", rol="fixture",
                                    fecha=stamp(), aislamiento_declarado=True))
        return self.command("piloto-autorizar", "--plan", self.plan, "--archivo", self.decision,
                            "--simulacion", code=code)

    def run_batch(self, code=0, *args):
        result = self.command("piloto-lote", *args, code=code)
        folder = self.folder / result["acta"]
        self.assertTrue((folder / "acta.html").is_file())
        self.assertTrue((self.folder / "CONTINUIDAD.md").is_file())
        self.assertNotIn("app.py", (folder / "agregado-local.json").read_text(encoding="utf8"))
        return m.read(folder / "acta.json")

    def change(self, expr):
        (self.p / "app.py").write_text("def norm(x): return " + expr + "\n", encoding="utf8")
        self.commit("app.py")

    def test_complete_and_reconcile(self):
        initial = self.grant()
        self.assertEqual(initial["resumen"]["intentos"], 0)
        self.assertEqual(self.run_batch()["estado"], "espera_cambio")
        self.change("x.upper()")
        partial = self.run_batch(1)
        self.assertEqual(len(partial["intentos"]), 4)
        self.assertEqual(partial["controles_tecnicos"]["G3"]["estado"], "pendiente")
        self.change("x.strip()")
        final = self.run_batch()
        self.assertEqual(final["estado"], "cerrado")
        self.assertFalse(final["produccion_autorizada"])
        self.assertEqual(final["resumen"]["matriz"], {"cumple": 2, "no_aplica": 7})
        self.assertEqual(final["resumen"]["intentos"], 6)
        self.assertEqual(sum(x["actual"] for x in final["intentos"]), 2)
        self.assertTrue(final["cobertura"][0]["red_green_verificado"])
        self.assertEqual(final["transiciones"][-1]["resultado"], "reconciliacion_e6")
        self.assertEqual({g["fuente"] for g in final["controles_tecnicos"].values()},
                         {m.digest(self.decision)})
        self.assertEqual(self.run_batch()["intentos"], final["intentos"])
        (self.folder / "evidencias/EV-0001.json").write_bytes(b"{}")
        self.assertEqual(self.run_batch(1)["integridad"], "no_verificable")

    def test_existing_without_suite(self):
        self.git("rm", "test_local.py")
        self.git("commit", "-qm", "sin suite")
        self.data["suite_base"] = "sin suite. Crear harness en commit separado"
        for t in self.data["pruebas"]:
            if t["aplicabilidad"] == "aplica":
                t["origen"] = "nueva"
                if not t["red_green"]:
                    t["estrategia"] = "control"
        self.grant()
        self.assertEqual(self.run_batch()["estado"], "espera_harness")
        (self.p / "test_local.py").write_text(
            'from app import norm\nimport sys\nif sys.argv[1]=="1":\n assert norm(" a ")=="a"\n'
            'else:\n assert norm("b")=="b"\n', encoding="utf8")
        self.commit("test_local.py")
        self.assertEqual(self.run_batch(1)["intentos"], [])
        red = self.run_batch(0, "--harness-revisado", self.git("rev-parse", "HEAD").decode().strip())
        self.assertEqual(red["intentos"][0]["clase"], "asercion_fallida")
        self.assertEqual(red["intentos"][0]["fase"], "harness")
        self.change("x.strip()")
        self.assertEqual(self.run_batch()["estado"], "cerrado")

    def test_recovery(self):
        self.data.update(test_verificacion.Local.make_plan(self, True))
        self.data["modificar"] = []
        (self.p / "case.py").write_text("from missing import value\nassert value == 7\n", encoding="utf8")
        self.commit("case.py")
        self.grant()
        report = self.run_batch()
        self.assertEqual(report["estado"], "espera_recuperacion")
        self.assertEqual(report["intentos"][0]["clase"], "importacion")
        (self.p / "missing.py").write_text("value=7\n", encoding="utf8")
        self.commit("missing.py")
        result = self.run_batch()
        self.assertEqual([e["fase"] for e in result["intentos"]], ["baseline", "recuperacion", "final"])
        self.assertEqual(result["resumen"]["incidentes_ejecucion"], 1)
        self.assertFalse(result["cobertura"][0]["red_green_verificado"])

    def test_greenfield_and_invalid_baseline(self):
        self.data["inventario"]["tipo"] = "nuevo"
        self.propose(code=1)
        self.data["inventario"]["tipo"] = "existente"
        self.data["inventario"]["codigo_existente"] = ["absent.py"]
        self.propose(code=1)
        self.data["inventario"]["codigo_existente"] = ["app.py"]
        (self.p / "app.py").write_bytes(b"")
        self.commit("app.py")
        self.propose(code=1)
        self.assertFalse((self.p / ".misav").exists())

    def test_reject_production_and_pre_g2_changes(self):
        a = self.propose()["propuesta"]
        self.assertFalse((self.p / ".misav").exists())
        a["acciones"].append("produccion")
        self.grant(a, code=1)
        a["acciones"].pop()
        self.change("x.strip()")
        self.grant(a, code=1)
        self.assertFalse((self.p / ".misav").exists())

    def test_plan_tamper(self):
        self.grant()
        (self.folder / "plan-verificacion.json").write_bytes(b"{}")
        self.assertEqual(self.run_batch(1)["integridad"], "no_verificable")
        self.assertEqual(m.read(self.folder / "evidencias.json"), [])

    def test_wrong_branch_and_revocation(self):
        self.grant()
        self.git("checkout", "-qb", "otra")
        self.assertEqual(self.run_batch(1)["intentos"], [])
        self.git("checkout", "-q", "revision-local")
        self.command("piloto-revocar")
        self.assertIn("revocada", self.run_batch(1)["accion"])
        self.assertEqual(m.read(self.folder / "evidencias.json"), [])

    def test_outside_scope_even_reverted(self):
        self.grant()
        self.run_batch()
        (self.p / "otro.py").write_bytes(b"pass\n")
        self.commit("otro.py")
        self.git("revert", "--no-edit", "HEAD")
        self.change("x.strip()")
        report = self.run_batch(1)
        self.assertEqual(len(report["intentos"]), 2)
        self.assertIn("fuera", report["accion"])

    def test_expired_and_missing_pdf(self):
        self.grant(self.propose(budget=8)["propuesta"])
        r = subprocess.run([sys.executable, "-S", str(test_flujo.ROOT / "tools/flujo.py"),
                            "piloto-informe", "--proyecto", str(self.p), "--cambio", self.name],
                           capture_output=True, encoding="utf8", cwd=self.p)
        self.assertEqual(json.loads(r.stdout)["pdf"], "opcional_no_disponible")
        deadline = datetime.fromisoformat(m.read(self.folder / "delegacion.json")["hasta"])
        time.sleep(max(0, (deadline - datetime.now(timezone.utc)).total_seconds()))
        self.assertIn("vencida", self.run_batch(1)["accion"])

    def test_import_is_never_red(self):
        (self.p / "test_local.py").write_bytes(b"import absent_synthetic_dep\nassert False\n")
        self.commit("test_local.py")
        self.grant()
        report = self.run_batch(1)
        self.assertEqual(report["resumen"]["clases"], {"importacion": 2})
        self.assertFalse(report["cobertura"][0]["red_green_verificado"])
        self.assertEqual(report["controles_tecnicos"]["G3"]["estado"], "pendiente")

    def test_pre_baseline_drift_and_simulation_mismatch(self):
        self.grant()
        self.assertEqual(self.command("piloto-estado")["estado"], "baseline")
        self.name = "CH-REAL"
        a = self.command("piloto-proponer", "--modo", "real", "--riesgo", "R1",
                         "--plan", self.plan, "--vence", stamp(3600), "--limite-segundos", 900)
        self.grant(a["propuesta"], code=1)
        self.assertFalse(self.folder.exists())
        self.name = "CH-EXISTENTE"
        self.change("x.strip()")
        self.assertEqual(self.run_batch(1)["intentos"], [])

    def test_green_baseline_cannot_fabricate_red(self):
        self.change("x.strip()")
        self.grant()
        result = self.run_batch(1)
        self.assertIn("Sin RED", result["accion"])
        self.assertEqual(result["resumen"]["clases"], {"aprobado": 2})
        self.assertEqual(result["resumen"]["matriz"]["no_ejecutado"], 2)
        self.assertTrue(result["autorizacion"]["propuesta"]["plan"]["pruebas"][0]["red_green"])

    def test_new_project_uses_traditional(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            subprocess.run(["git", "init", "-q", str(p)], check=True)
            subprocess.run(["git", "-C", str(p), "-c", "user.name=Fixture", "-c",
                            "user.email=test@example.invalid", "commit", "--allow-empty", "-qm", "inicio"], check=True)
            self.cli("iniciar", "--proyecto", p, "--cambio", "N", "--titulo", "nuevo", "--riesgo", "R1",
                     "--modo", "simulado", "--confirmar-aislado")
            d = p / ".misav/expedientes/N"
            self.assertTrue((d / "flujo.json").exists())
            self.assertFalse((d / "delegacion.json").exists())
