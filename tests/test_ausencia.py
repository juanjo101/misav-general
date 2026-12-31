"""Proyectos temporales y decisiones simuladas. Sin aprobación humana ni ejecución de CI."""
import json
from pathlib import Path
from types import SimpleNamespace
import stat
from unittest.mock import patch
import unittest

import test_delegado
from tools import misav as m, verificacion as v, incremental, delegado, check_expediente as ce


TARGET = "tools/runner.py"
SCRIPT = """from pathlib import Path
import runpy
assert Path('tools/runner.py').is_file()
module = runpy.run_path('tools/runner.py')
assert module['normalizar'](' x ') == 'x'
"""


class Ausencia(unittest.TestCase):
    git = test_delegado.Delegado.git
    cli = test_delegado.Delegado.cli
    command = test_delegado.Delegado.command
    commit = test_delegado.Delegado.commit
    folder = test_delegado.Delegado.folder
    grant = test_delegado.Delegado.grant
    propose = test_delegado.Delegado.propose
    run_batch = test_delegado.Delegado.run_batch
    tearDown = test_delegado.Delegado.tearDown

    def setUp(self):
        test_delegado.Delegado.setUp(self)
        self.name = "CH-CREAR"
        self.data.update(alcance="Agregar normalizador local sin romper consumidor existente",
                         modificar=[TARGET], archivos_nuevos=[
                             dict(ruta=TARGET, harness="ausente", final="presente")])
        self.case = self.data["pruebas"][0]
        self.case.update(origen="nueva", harness=["test_creacion.py"], fuentes=[TARGET],
                         comando="python -B test_creacion.py", esperado="Existe el módulo y normaliza el texto")
        self.data["requisitos"][0]["criterio"] = "El módulo local normaliza espacios y conserva texto normalizado"

    def harness(self, source=SCRIPT):
        (self.p/"test_creacion.py").write_text(source,encoding="utf8")
        self.commit("test_creacion.py")
        return self.git("rev-parse","HEAD").decode().strip()

    def implement(self, value="s.strip()"):
        path=self.p/TARGET
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"def normalizar(s): return {value}\n",encoding="utf8")
        self.commit(TARGET)

    def test_new_file_red_green(self):
        self.grant()
        baseline=self.run_batch()
        self.assertEqual(baseline["estado"],"espera_harness")
        self.assertEqual([ev["clase"] for ev in baseline["intentos"]],["aprobado"])
        sha=self.harness()
        red=self.run_batch(0,"--harness-revisado",sha)
        self.assertEqual(red["estado"],"espera_cambio")
        self.assertFalse((self.p/TARGET).exists())
        self.assertEqual(red["intentos"][-1]["clase"],"asercion_fallida")
        self.assertEqual(red["intentos"][-1]["codigo_salida"],1)
        self.assertEqual(red["preparaciones"][-1]["clase"],"preparado")
        self.assertEqual(red["preparaciones"][-1]["ausencias_previstas"],[TARGET])
        self.assertIsNone(red["preparaciones"][-1]["objetos"][TARGET])
        self.assertEqual(red["controles_tecnicos"]["G3"]["estado"],"pendiente")
        self.implement()
        green=self.run_batch()
        self.assertEqual(green["estado"],"cerrado")
        self.assertEqual(green["resumen"]["matriz"],{"cumple":2,"no_aplica":7})
        self.assertTrue(green["cobertura"][0]["red_green_verificado"])
        self.assertFalse(green["produccion_autorizada"])
        self.assertEqual({gate["fuente"] for gate in green["controles_tecnicos"].values()},
                         {m.digest(self.decision)})
        self.assertEqual(green["autorizacion"]["decision"],"simulacion")
        self.assertEqual(green["preparaciones"][-2]["objetos"][TARGET],
                         self.git("rev-parse","HEAD:"+TARGET).decode().strip())
        report=self.command("piloto-informe")
        html=Path(report["archivos"]["acta.html"]).read_text(encoding="utf8")
        self.assertIn("Ausencia prevista sin sustitutos · "+TARGET,html)
        self.assertIn("data:image/svg+xml;base64,",html)
        self.assertNotIn(TARGET,Path(report["archivos"]["agregado-local.json"]).read_text(encoding="utf8"))
        self.assertEqual(green["intentos"][1]["ruta_comprobada"],TARGET)
        self.assertEqual(green["intentos"][-2]["ausencias_previstas"],[])

    def test_diagnostic_read_only(self):
        m.write(self.plan,self.data)
        scan=self.cli("piloto-diagnostico","--proyecto",self.p,"--plan",self.plan)
        self.assertEqual(scan["pruebas_ejecutadas"],0)
        self.assertEqual(scan["analisis"][0]["ausencias_previstas"],[TARGET])
        self.assertIn("is_file",scan["analisis"][0]["accion"])
        del self.data["archivos_nuevos"]
        m.write(self.plan,self.data)
        scan=self.cli("piloto-diagnostico","--proyecto",self.p,"--plan",self.plan)
        self.assertIn(TARGET,scan["analisis"][0]["bloqueo_plan"])
        self.propose(code=1)
        self.assertFalse((self.p/".misav").exists())

    def test_wrong_phase_scope_and_recovery(self):
        row=self.data["archivos_nuevos"][0]
        for key,value in (("ruta","../runner.py"),("ruta","app.py"),("harness","presente"),("final","ausente")):
            with self.subTest(key=key,value=value):
                self.data["archivos_nuevos"]=[{**row,key:value}]
                self.propose(code=1)
        self.data["archivos_nuevos"]=[row]
        self.data["pruebas"][4]["fuentes"].append(TARGET)
        self.propose(code=1)
        self.data["pruebas"][4]["fuentes"].remove(TARGET)
        self.case["recuperar"]=[TARGET]
        self.propose(code=1)
        self.assertFalse(self.folder.exists())

    def test_deleted_or_preexisting_never_new(self):
        self.implement()
        self.propose(code=1)
        self.git("rm",TARGET)
        self.git("commit","-qm","Retirada sintética")
        self.propose(code=1)
        self.assertFalse(self.folder.exists())

    def test_missing_other_file_blocks_before_execution(self):
        self.case["fuentes"].append("dependencia.py")
        self.propose(code=1)
        sha=self.harness()
        with self.assertRaisesRegex(ValueError,"obligatorio"):
            v.run(self.p,sha,self.case,phase="harness",new_files=[TARGET],expected_runtime=v.runtime(self.p))
        with self.assertRaisesRegex(ValueError,"obligatorio"):
            v.run(self.p,sha,self.case,phase="final",new_files=[TARGET],expected_runtime=v.runtime(self.p))

    def test_untrusted_assumptions_never_red(self):
        for source in ("assert False\n","raise AssertionError\n","import sys\nsys.exit(1)\n",
                       "from pathlib import Path\nassert Path('otro.py').is_file()\n",
                       "from pathlib import Path\nPath('test_creacion.py').write_text('')\n"+SCRIPT,
                       "from pathlib import Path\nPath('tools').mkdir()\nPath('tools/runner.py').touch()\nassert False\n"):
            with self.subTest(source=source):
                sha=self.harness(source)
                result=v.run(self.p,sha,self.case,phase="harness",new_files=[TARGET],expected_runtime=v.runtime(self.p))
                self.assertNotIn(result["clase"],delegado.OBSERVED)
        sha=self.harness()
        self.assertEqual(v.run(self.p,sha,self.case)["clase"],"infraestructura")
        with self.assertRaises(ValueError):
            v.run(self.p,sha,self.case,phase="baseline",new_files=[TARGET],expected_runtime=v.runtime(self.p))
        self.assertEqual(delegado.creations({"modalidad":"delegado-existente-v2",
                                          "rutas":{"archivos_nuevos":[TARGET]}}),set())

    def test_import_error_preserved_then_linked(self):
        self.grant()
        self.run_batch()
        sha=self.harness("import ausente_sintetico\n"+SCRIPT)
        failure=self.run_batch(1,"--harness-revisado",sha)
        self.assertEqual(failure["preparaciones"][-1]["clase"],"importacion")
        self.assertEqual(failure["intentos"][-1]["resultado"],"prueba_no_ejecutada")
        self.assertEqual(failure["controles_tecnicos"]["G3"]["estado"],"pendiente")
        old=self.folder
        def hashes():
            return {f.relative_to(old):m.digest(f) for f in old.rglob("*") if f.is_file()}
        frozen=hashes()
        self.data["continuacion"]=dict(origen=self.name,motivo="Revisar importación antes de cargar el módulo",
                                       impacto=["T-01","T-05"])
        self.name="CH-CONTINUAR"
        self.case.update(harness=["test_otro.py"],comando="python -B test_otro.py")
        decision=self.grant()
        self.assertEqual(decision["resumen"]["preparaciones"],0)
        self.assertNotEqual(m.digest(self.decision),failure["autorizacion_sha256"])
        self.assertEqual(self.run_batch()["estado"],"espera_harness")
        (self.p/"test_otro.py").write_text(SCRIPT,encoding="utf8")
        self.commit("test_otro.py")
        sha=self.git("rev-parse","HEAD").decode().strip()
        self.assertEqual(self.run_batch(0,"--harness-revisado",sha)["estado"],"espera_cambio")
        self.implement()
        self.assertEqual(self.run_batch()["estado"],"cerrado")
        self.assertEqual(hashes(),frozen)

    def test_premature_creation_even_if_reverted(self):
        self.grant()
        self.run_batch()
        self.implement()
        self.git("revert","--no-edit","HEAD")
        sha=self.harness()
        blocked=self.run_batch(1,"--harness-revisado",sha)
        self.assertEqual(len(blocked["preparaciones"]),1)
        self.assertEqual(blocked["controles_tecnicos"]["G3"]["estado"],"pendiente")

    def test_modified_red_evidence(self):
        self.grant()
        self.run_batch()
        red=self.run_batch(0,"--harness-revisado",self.harness())
        ev=self.folder/red["intentos"][-1]["archivo"]
        data=m.read(ev)
        data["objetos"][TARGET]="0"*40
        m.write(ev,data)
        self.implement()
        self.assertEqual(self.run_batch(1)["integridad"],"no_verificable")

    def test_hidden_drift_and_linked_evidence(self):
        self.grant()
        self.run_batch()
        recorded=m.read(self.folder/"evidencias.json")[0]
        file=self.folder/recorded["archivo"]
        original=Path.lstat
        def linked(path):
            if path==file:
                return SimpleNamespace(st_mode=stat.S_IFREG,st_nlink=2)
            return original(path)
        with patch.object(Path,"lstat",linked):
            _,errors=ce.manifest_index(self.folder,m.read(self.folder/"metadata.json"))
            self.assertTrue(any("enlace" in msg for msg in errors))
        self.git("update-index","--skip-worktree","app.py")
        (self.p/"app.py").unlink()
        sha=self.harness()
        blocked=self.run_batch(1,"--harness-revisado",sha)
        self.assertEqual(len(blocked["intentos"]),1)
        self.assertEqual(blocked["controles_tecnicos"]["G3"]["estado"],"pendiente")

    def test_existing_flags_block_proposal(self):
        self.git("update-index","--assume-unchanged","app.py")
        self.propose(code=1)
        self.assertFalse(self.folder.exists())

    def test_no_placeholder_green_and_reconcile(self):
        self.grant()
        self.run_batch()
        self.run_batch(0,"--harness-revisado",self.harness())
        self.implement("s")
        failure=self.run_batch(1)
        self.assertEqual(failure["controles_tecnicos"]["G3"]["estado"],"pendiente")
        self.assertEqual(failure["resumen"]["matriz"]["no_cumple"],1)
        self.implement()
        final=self.run_batch()
        self.assertEqual(final["estado"],"cerrado")
        self.assertEqual(len(final["intentos"]),6)
        self.assertEqual(sum(e["actual"] for e in final["intentos"]),2)

    def test_link_guards(self):
        original=Path.lstat
        for mode,count in ((stat.S_IFREG,2),(stat.S_IFLNK,1)):
            def altered(path):
                if path==self.p/TARGET:
                    return SimpleNamespace(st_mode=mode,st_nlink=count)
                return original(path)
            with patch.object(Path,"lstat",altered),self.assertRaises(ValueError):
                v.source_file(self.p,TARGET)
        self.git("update-index","--add","--cacheinfo","120000",self.git("rev-parse","HEAD:app.py").decode().strip(),TARGET)
        self.git("commit","-qm","Enlace en árbol sintético")
        with self.assertRaises(ValueError):
            v.tree(self.p,self.git("rev-parse","HEAD").decode().strip(),[TARGET])

    def test_opaque_workflow_metadata_only(self):
        for ext in ("yml","yaml"):
            name=".github/workflows/revision."+ext
            path=self.p/name
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_text("# CONTENIDO_NO_DIVULGAR\n",encoding="utf8")
            self.commit(name)
            state=self.cli("piloto-diagnostico","--proyecto",self.p,"--workflow",name)
            info=state["workflow"]
            self.assertEqual(info["objeto"],self.git("rev-parse","HEAD:"+name).decode().strip())
            self.assertFalse(any(info[k] for k in ("materializar","ejecutar","autoriza_cambio")))
            self.assertNotIn("CONTENIDO_NO_DIVULGAR",json.dumps(state))
            with self.assertRaises(ValueError):
                v.safe_name(name)
        self.data["modificar"].append(name)
        self.propose(code=1)
        for path in ("../x.yml",".github/workflows/*.yaml",".github/workflows/key/token.yml",
                     ".github/workflows/secret.yml",".github/workflows/x.py","ci.yaml"):
            with self.assertRaises(ValueError):
                incremental.workflow(self.p,state["base"]["head"],path)
        self.assertFalse((self.p/".misav").exists())
