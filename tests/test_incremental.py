"""Aceptación incremental en copias locales sintéticas de un proyecto ya existente."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_delegado
from tools import incremental as inc, misav as m, verificacion as v


def hashes(root):
    return {str(f.relative_to(root)): m.digest(f) for f in root.rglob("*") if f.is_file()}


class Incremental(unittest.TestCase):
    setUp = test_delegado.Delegado.setUp
    tearDown = test_delegado.Delegado.tearDown
    git = test_delegado.Delegado.git
    cli = test_delegado.Delegado.cli
    command = test_delegado.Delegado.command
    commit = test_delegado.Delegado.commit
    folder = test_delegado.Delegado.folder
    grant = test_delegado.Delegado.grant
    propose = test_delegado.Delegado.propose
    run_batch = test_delegado.Delegado.run_batch
    change = test_delegado.Delegado.change

    def diagnostic(self):
        m.write(self.plan,self.data)
        return self.cli("piloto-diagnostico","--proyecto",self.p,"--plan",self.plan)

    def regression(self):
        self.data["modificar"]=[]
        first=self.data["pruebas"][0]
        first.update(estrategia="regresion",red_green=False,justificacion_red_green="Contrato preexistente")
        return first

    def link(self, name):
        old=self.name
        self.name=name
        self.data.update(continuacion=dict(origen=old,motivo="Cambios posteriores en servicio sintético",
                                            impacto=["T-01","T-05"]))

    def test_ignored_sources_safe_diagnostic(self):
        (self.p/".gitignore").write_text("media/\n.env\n.venv/\n",encoding="utf8")
        fixture=self.p/"src/demo/media"
        fixture.mkdir(parents=True)
        for filename in ("editor.py","series.py"):
            (fixture/filename).write_bytes(b"\xff\xfeIGNORADO_CONTROL")
        (self.p/".env").write_text("IGNORADO_CONTROL",encoding="utf8")
        (self.p/".venv").mkdir()
        (self.p/".venv/pyvenv.cfg").write_text("IGNORADO_CONTROL",encoding="utf8")
        (self.p/"pyproject.toml").write_text("# IGNORADO_CONTROL\n",encoding="utf8")
        (self.p/"uv.lock").write_text("IGNORADO_CONTROL",encoding="utf8")
        marker=self.p/"ejecutado"
        (self.p/"app.py").write_text("from pathlib import Path\nPath("+repr(str(marker))+").touch()\n"
                                     "from demo.media import editor, series\n",encoding="utf8")
        self.commit("app.py",".gitignore","pyproject.toml","uv.lock")
        result=self.diagnostic()
        self.assertEqual(result["pruebas_ejecutadas"],0)
        self.assertEqual(result["analisis"][0]["ignoradas"],
                         ["src/demo/media/editor.py","src/demo/media/series.py"])
        self.assertEqual(result["entornos_locales_no_activados"],[".venv"])
        self.assertEqual(set(result["manifiestos_git"]),{"pyproject.toml","uv.lock"})
        self.assertNotIn("IGNORADO_CONTROL",json.dumps(result))
        self.assertNotIn(".env",json.dumps(result))
        self.propose(code=1)
        # Otra vista de la misma base, sin los dos archivos ignorados.
        fixture.rename(self.plan.parent/"fuentes-apartadas")
        clean = self.diagnostic()
        self.assertFalse(clean["base"]["dirty"])
        self.assertEqual(clean["analisis"][0]["ignoradas"],[])
        self.assertTrue(set(result["analisis"][0]["ignoradas"]) <=
                        set(clean["analisis"][0]["posibles_ignoradas_ausentes"]))
        self.assertFalse(marker.exists())
        self.assertFalse((self.p/".misav").exists())

    def test_dirty_preservation(self):
        (self.p/"edicion.py").write_text("sin commit",encoding="utf8")
        (self.p/"app.py").write_text("sin terminar",encoding="utf8")
        before=m.digest(self.p/"app.py")
        data=self.diagnostic()
        self.assertTrue(data["base"]["dirty"])
        self.assertIn("edicion.py",data["no_rastreados"])
        self.assertIn("app.py",data["cambios_pendientes"])
        self.propose(code=1)
        self.assertEqual(m.digest(self.p/"app.py"),before)
        self.assertFalse(self.folder.exists())

    def test_transitive_import_fallback(self):
        self.regression()
        (self.p/"src").mkdir()
        (self.p/"src/auxiliar_demo.py").write_text("VALUE=8\n",encoding="utf8")
        (self.p/"app.py").write_text("from auxiliar_demo import VALUE\ndef norm(x): return x.strip()\n",encoding="utf8")
        self.commit("app.py","src/auxiliar_demo.py")
        self.assertIn("src/auxiliar_demo.py",self.diagnostic()["analisis"][0]["posibles_dependencias"])
        for t in self.data["pruebas"]:
            if t["aplicabilidad"]=="aplica":
                t["fuentes"].append("src/auxiliar_demo.py")
                t["raiz_alternativa"]="src"
        initial=self.grant()
        self.assertTrue(Path(initial["carpeta"]).is_dir())
        self.assertEqual(initial["resumen"]["preparaciones"],0)
        result=self.command("piloto-lote")
        self.assertEqual(result["estado"],"cerrado")
        report=m.read(Path(result["archivos"]["acta.json"]))
        self.assertEqual(report["resumen"]["preparaciones_fallidas"],4)
        self.assertEqual(report["resumen"]["intentos_de_prueba"],4)
        self.assertEqual(report["preparaciones"][0]["clase"],"importacion")
        self.assertEqual(report["preparaciones"][1]["clase"],"preparado")
        self.assertEqual(report["preparaciones"][1]["raiz_importacion"],"src")
        self.assertEqual(report["resumen"]["matriz"]["cumple"],2)
        self.assertFalse(report["cobertura"][0]["red_green_verificado"])

    def test_blocked_then_linked_scope(self):
        (self.p/"app.py").write_text("from modulo_auxiliar import norm\n",encoding="utf8")
        (self.p/"modulo_auxiliar.py").write_text("def norm(x): return x.strip()\n",encoding="utf8")
        self.commit("app.py","modulo_auxiliar.py")
        self.grant()
        report=self.run_batch(1)
        self.assertEqual(report["resumen"]["sin_iniciar_por_preflight"],2)
        self.assertEqual(report["resumen"]["intentos_de_prueba"],0)
        self.assertTrue(all(t["estado"] in ("no_ejecutado","no_aplica") for t in report["cobertura"]))
        self.assertEqual(report["controles_tecnicos"]["G3"]["estado"],"pendiente")
        info=self.command("piloto-estado")
        self.assertIn("Revisar entorno",info["accion"])
        self.assertEqual(info["ultimo_diagnostico"]["clase"],"importacion")
        folder=self.folder
        before=hashes(folder)
        self.link("CH-NUEVO")
        self.regression()
        for t in self.data["pruebas"]:
            if t["aplicabilidad"]=="aplica":
                t["fuentes"].append("modulo_auxiliar.py")
        self.grant()
        new=self.run_batch()
        self.assertEqual(new["estado"],"cerrado")
        self.assertFalse(new["alcance_incremental"]["hereda_autorizacion"])
        self.assertNotEqual(report["autorizacion_sha256"],new["autorizacion_sha256"])
        self.assertEqual(hashes(folder),before)

    def test_closed_new_commits_and_link(self):
        (self.p/"AGENTS.md").write_text("Reglas sintéticas.\n",encoding="utf8")
        self.commit("AGENTS.md")
        self.grant()
        self.run_batch()
        self.change("x.strip()")
        self.assertEqual(self.run_batch()["estado"],"cerrado")
        old=self.folder
        frozen=hashes(old)
        rules=m.digest(self.p/"AGENTS.md")
        (self.p/"otro.py").write_text("FLAG=True\n",encoding="utf8")
        self.commit("otro.py")
        self.git("revert","--no-edit","HEAD")
        self.change("x")
        data=self.diagnostic()["adopcion"]
        self.assertEqual(data["ultimo"]["estado"],"cerrado")
        self.assertEqual(data["version_instalada"],m.VERSION)
        self.assertEqual(data["ultimo"]["ultimo_control_registrado"],"G5")
        self.assertTrue(data["cambios"]["excede_alcance_anterior"])
        self.assertIn("otro.py",data["cambios"]["rutas"])
        self.assertEqual(len(data["cambios"]["commits_posteriores"]),3)
        self.propose(code=1)
        self.link("CH-DOS")
        self.grant()
        self.assertEqual(self.run_batch()["estado"],"espera_cambio")
        self.change("x.strip()")
        result=self.run_batch()
        self.assertEqual(result["estado"],"cerrado")
        self.assertTrue(result["cobertura"][0]["red_green_verificado"])
        self.assertEqual(hashes(old),frozen)
        self.assertEqual(m.digest(self.p/"AGENTS.md"),rules)

    def test_changed_origin_blocks_before_import(self):
        self.grant()
        old=self.folder
        self.link("CH-OTRO")
        self.grant()
        (old/"plan-verificacion.json").write_bytes(b"{}")
        report=self.run_batch(1)
        self.assertEqual(report["estado"],"bloqueado")
        self.assertEqual(report["preparaciones"],[])
        self.assertEqual(report["intentos"],[])
        self.assertEqual(report["controles_tecnicos"]["G3"]["estado"],"pendiente")

    def test_venv_identity_and_unauthorized_executable(self):
        env=v.runtime(self.p)
        with patch.object(sys,"prefix",str(self.plan.parent/"venv")):
            other=v.runtime(self.p)
        self.assertNotEqual(env["ubicacion_sha256"],other["ubicacion_sha256"])
        self.assertTrue(other["venv"])
        with patch.object(sys,"executable",str(self.p/"hostil.exe")),self.assertRaises(ValueError):
            v.runtime(self.p)
        self.data["interprete"]="hostil.exe"
        self.propose(code=1)
        del self.data["interprete"]
        proposal=self.propose()["propuesta"]
        self.assertEqual(proposal["preflight_estatico"]["entorno"],env)
        proposal["preflight_estatico"]["entorno"]["ejecutable_sha256"]="0"*64
        self.grant(proposal,code=1)
        self.assertFalse(self.folder.exists())

    def test_import_redacted_never_red(self):
        (self.p/"app.py").write_text("raise ImportError('fixture-privada-775 /ruta/oculta')\n",encoding="utf8")
        self.commit("app.py")
        self.grant()
        result=self.run_batch(1)
        self.assertEqual(result["preparaciones"][0]["codigo_salida"],1)
        self.assertIn("ImportError",result["preparaciones"][0]["stderr_saneado"])
        self.assertNotIn("fixture-privada-775",json.dumps(result))
        self.assertFalse(result["cobertura"][0]["red_green_verificado"])
        self.assertEqual(result["controles_tecnicos"]["G3"]["estado"],"pendiente")

    def test_selector_count_mismatch(self):
        case=self.data["pruebas"][0]
        case.update(comando="python -m pytest test_local.py::test_a",esperado="5 passed")
        self.assertIn("bloqueo_plan",self.diagnostic()["analisis"][0])
        self.propose(code=1)
        case.update(esperado="1 passed",cantidad_esperada=5)
        self.propose(code=1)
        case.update(cantidad_esperada=1,selector="test_local.py::otro")
        self.propose(code=1)
        self.assertFalse(self.folder.exists())

    def test_profile_and_scope(self):
        self.data["justificacion_contexto"]=" "
        self.propose(code=1)
        self.data.update(justificacion_contexto="Ejemplo personal local sin usuarios reales, IA solo para código.",
                         contexto_normativo=dict(jurisdicciones=["DO"],sector="personal",uso_ia="coding-only",
                         impacto_ia="no_alto",datos="sinteticos",incidencia_publica="no"))
        self.assertFalse(self.propose()["propuesta"]["preflight_estatico"]["perfil_pendiente"])
        self.data["contexto_normativo"]["sector"]="desconocido"
        self.assertTrue(self.propose()["propuesta"]["preflight_estatico"]["perfil_pendiente"])
        self.data["pruebas"][0]["raiz_alternativa"]="../externa"
        self.propose(code=1)

    def test_runtime_drift_prevents_subprocess(self):
        t=self.data["pruebas"][0]
        head=self.git("rev-parse","HEAD").decode().strip()
        with self.assertRaises(ValueError),patch.object(subprocess,"run",side_effect=AssertionError):
            v.run(self.p,head,t,expected_runtime={"version":"otra"})

    def test_preflight_status_is_never_green(self):
        marker=json.dumps(["preparado",0,"script",1])
        self.assertNotEqual(v.observed_result(marker,0,"",self.p,"python -B test_local.py")[0],"aprobado")
        self.assertEqual(v.preparation(b"",2,"ImportError: sin datos")[0],"importacion")
        self.assertNotEqual(v.preparation(b"",2,"AssertionError")[0],"asercion_fallida")

    @unittest.skipUnless(importlib.util.find_spec("pytest"),"pytest opcional")
    def test_pytest_collection_and_empty_test(self):
        t=self.regression()
        t["comando"]="python -m pytest test_local.py"
        (self.p/"test_local.py").write_text("def test_a(): pass\ndef test_b(): assert True\n",encoding="utf8")
        self.commit("test_local.py")
        head=self.git("rev-parse","HEAD").decode().strip()
        self.assertEqual(v.run(self.p,head,t,probe=True)["clase"],"configuracion")
        t["comando"]+="::test_a"
        self.assertEqual(v.run(self.p,head,t,probe=True)["clase"],"preparado")
        self.assertNotEqual(v.run(self.p,head,t)["clase"],"aprobado")
