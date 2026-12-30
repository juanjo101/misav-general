"""Revisión correctiva. Marcadores y decisiones solo en proyectos sintéticos."""
import os
import subprocess
from pathlib import Path
import sys
import unittest

import test_verificacion
from tools import flujo, practicas, verificacion as v


class Revision(unittest.TestCase):
    fixture=test_verificacion.Local
    setUp=fixture.setUp
    tearDown=fixture.tearDown
    git=fixture.git
    cli=fixture.cli
    commit=fixture.commit
    folder=fixture.folder
    command=fixture.command
    prepare=fixture.prepare
    gate=fixture.gate
    stage=fixture.stage
    make_plan=fixture.make_plan
    run_case=fixture.run_case

    def test_legacy_and_new(self):
        plan=self.make_plan()
        for case in plan["pruebas"]:
            for key in ("estrategia","harness","fuentes"):
                case.pop(key,None)
        with self.assertRaises(ValueError):
            flujo.validate_plan(plan)
        legacy={"estado":"cumple","clase":"aprobado","estrategia":"declarada",
                "red_green_requerido":False}
        self.assertEqual(practicas.case_result(legacy,{}),"pendiente")

    def test_control_with_multiple_references(self):
        row={"etapa":"E2","archivo":"demo","estado":"cumple"}
        rows={"EV-0002":row,"EV-0003":dict(row,estado="informativo")}
        check=practicas.control_evidence
        self.assertEqual(check(rows,"EV-0002, EV-0003","EV-0002","E2"),row)
        for refs in ("EV-0002,EV-0002","EV-0002,EV-0004","EV-0003"):
            with self.assertRaises(ValueError):
                check(rows,refs,"EV-0002","E2")
        rows["EV-0003"]["etapa"]="E3"
        with self.assertRaises(ValueError):
            check(rows,"EV-0002,EV-0003","EV-0002","E2")

    def test_manual_not_green(self):
        (self.p/"case.py").write_text("assert True\n",encoding="utf8")
        self.commit("case.py")
        self.prepare(self.make_plan(True))
        (self.p/"missing.py").write_text("VALUE=1\n",encoding="utf8")
        # El plan exige una base. No se registra un resultado si hay deriva.
        self.command("ejecutar","--fase","baseline","--id-prueba","T-01","--confirmar-aislado",code=1)
        (self.p/"missing.py").unlink()
        self.run_case(code=1)
        (self.p/"missing.py").write_text("VALUE=1\n",encoding="utf8")
        self.commit("missing.py")
        self.run_case("recuperacion")
        self.stage("E5")
        self.command("prueba","--archivo",self.note,"--estado","cumple","--id-prueba","T-01",
                     "--comando","python -B case.py 1","--observado","texto arbitrario",
                     "--duracion-ms",1,"--codigo-salida",0,"--confirmar-sanitizado",code=1)
        self.stage("E6",code=1)
        self.gate("G3",code=1)
        self.run_case("final")
        d,s=flujo.locate(self.p,self.name)
        event=s["eventos"][-1]
        event.pop("fase")
        with self.assertRaises(ValueError):
            flujo.require_coverage(d,s,s["snapshot"]["head"])

    def test_pre_execution_scope(self):
        marker=self.p/".misav"/"marker.txt"
        (self.p/"case.py").write_text("from pathlib import Path\nPath("+repr(str(marker))+").touch()\nassert True\n",encoding="utf8")
        self.commit("case.py")
        plan=self.make_plan()
        for t in plan["pruebas"]:
            if t["aplicabilidad"]=="aplica":
                t.update(origen="nueva",estrategia="control",red_green=False)
        self.prepare(plan)
        head=self.git("rev-parse","HEAD").decode().strip()
        branch=self.git("symbolic-ref","HEAD").decode().strip()
        args=["ejecutar","--fase","harness","--id-prueba","T-01","--confirmar-aislado"]
        self.git("switch","-qc","otra")
        self.command(*args,code=1)
        self.assertFalse(marker.exists())
        self.git("switch","-q",branch.removeprefix("refs/heads/"))
        # Mismo árbol y reglas, misma rama, historia sin ancestro común.
        root=self.git("commit-tree","HEAD^{tree}","-m","otra raíz").decode().strip()
        self.git("update-ref",branch,root,head)
        self.command(*args,code=1)
        self.assertFalse(marker.exists())
        self.git("update-ref",branch,head,root)
        (self.p/"extra.py").write_text("pass\n",encoding="utf8")
        self.commit("extra.py")
        self.git("rm","-q","extra.py")
        self.git("commit","-qm","retirar cambio fuera de plan")
        self.command(*args,code=1)
        self.assertFalse(marker.exists())

    def test_protocol_without_assertion(self):
        for stream in ("stdout","stderr"):
            source=("import os,sys\nprint('\\nMISAV_RESULT aprobado script',file=sys."+stream+",flush=True)\nos._exit(0)\n")
            (self.p/"case.py").write_text(source,encoding="utf8")
            self.commit("case.py")
            rev=self.git("rev-parse","HEAD").decode().strip()
            result=v.run(self.p,rev,self.make_plan()["pruebas"][0])
            with self.subTest(stream=stream):
                self.assertEqual(result["codigo_salida"],0)
                self.assertNotEqual(result["clase"],"aprobado")

    def test_diagnostic_no_helpers(self):
        marker=self.p/".misav"/"marker.txt"
        helper=self.p/"helper.py"
        helper.write_text("from pathlib import Path\nPath("+repr(str(marker))+").touch()\n",encoding="utf8")
        (self.p/".gitattributes").write_text("app.py diff=demo\n",encoding="utf8")
        self.commit("helper.py",".gitattributes")
        old=self.git("rev-parse","HEAD").decode().strip()
        (self.p/"app.py").write_text("pass\n",encoding="utf8")
        self.commit("app.py")
        cmd='"'+Path(sys.executable).as_posix()+'" helper.py'
        self.git("config","diff.demo.textconv",cmd)
        self.git("config","diff.external",cmd)
        self.git("config","core.fsmonitor",cmd)
        proc=subprocess.run([sys.executable,str(Path(flujo.__file__).resolve()),"diagnostico",
                             "--proyecto",str(self.p)],capture_output=True,
                            env=dict(os.environ,GIT_EXTERNAL_DIFF=cmd,GIT_DIR=str(self.p/"ajeno")))
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertIn(b"diff --git",v.git(self.p,"diff","--binary",old,"HEAD"))
        self.assertFalse(marker.exists())
        self.git("config","filter.demo.clean",cmd)
        with self.assertRaises(ValueError):
            flujo.snapshot(self.p)
        self.assertFalse(marker.exists())
