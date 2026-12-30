"""Aceptación local. Todos los gates y roles son simulados."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import test_flujo
from tools import flujo, misav, verificacion as v


class Classifier(unittest.TestCase):
    def test_failure_not_from_exit(self):
        for code, output, kind in (
            (1, "AssertionError", "otro"), (2, "AssertionError", "infraestructura"),
            (2, "ModuleNotFoundError: demo", "importacion"), (2, "ERROR collecting", "coleccion"),
            (4, "usage: pytest", "configuracion"), (5, "no tests ran", "no_ejecutado"),
            (1, "ERROR at setup", "infraestructura"), (1, "NameError", "otro")
        ):
            with self.subTest(code=code, kind=kind):
                self.assertEqual(v.declared(code,output,"python -B caso.py","no_cumple"),kind)

    def test_no_run(self):
        self.assertEqual(v.declared(None,"","cmd","no_ejecutado"),"no_ejecutado")
        self.assertEqual(v.declared(0,"","cmd","cumple"),"aprobado")

    def test_timeout(self):
        with patch.object(v,"tree",return_value={"test.py":None}), \
                patch.object(subprocess,"run",side_effect=subprocess.TimeoutExpired([],1)):
            result=v.run(Path.cwd(),"dummy",{"harness":["test.py"],"fuentes":[],"comando":"python -B test.py"})
            self.assertEqual(result["clase"],"timeout")
            self.assertIsNone(result["codigo_salida"])

    def test_paths(self):
        for path in ("../demo.py","foo/../demo.py","C:/demo.py","/demo.py",".env",".env.test",
                     "passWord.py","private/demo.py","secret.json","a\\b.py","data.pem"):
            with self.subTest(path=path),self.assertRaises(ValueError):
                v.safe_name(path)

    def test_link_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"real").mkdir()
            if os.name=="nt":
                import _winapi
                try:
                    _winapi.CreateJunction(str(root/"real"),str(root/"alias"))
                except PermissionError:
                    # Windows con privilegios limitados. El caso Git prueba
                    # además un enlace real versionado sin materializarlo.
                    from types import SimpleNamespace
                    import stat
                    info=SimpleNamespace(st_mode=stat.S_IFDIR,st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
                    with patch.object(Path,"lstat",return_value=info),self.assertRaises(ValueError):
                        v.ordinary(root,"alias/case.py")
                    return
            else:
                (root/"alias").symlink_to(root/"real",target_is_directory=True)
            with self.assertRaises(ValueError):
                v.ordinary(root,"alias/case.py")

    def test_invalid_strategy(self):
        with self.assertRaises(ValueError):
            v.validate_case({"estrategia":"regresion","red_green":True})
        with self.assertRaises(ValueError):
            v.validate_case({"estrategia":"control","red_green":False,"harness":["test.py"],
                             "fuentes":[],"comando":"python -B test.py && echo"})


class Local(unittest.TestCase):
    git=test_flujo.TestFlujo.git
    cli=test_flujo.TestFlujo.cli
    tearDown=test_flujo.TestFlujo.tearDown

    def setUp(self):
        test_flujo.TestFlujo.setUp(self)
        misav.init(self.p)
        self.commit("AGENTS.md",".misav")
        self.name="A"

    def commit(self,*files):
        self.git("add",*files)
        self.git("commit","-qm","synthetic")

    @property
    def folder(self):
        return self.p/".misav/expedientes"/self.name

    def command(self,action,*args,code=0):
        return self.cli(action,"--proyecto",self.p,"--cambio",self.name,*args,code=code)

    def make_plan(self,regression=False):
        tests=[]
        for i,cat in enumerate(flujo.CATEGORIES,1):
            item=dict(id=f"T-{i:02}",tipo=cat,requisito="RQ-01",critica=False,
                      aplicabilidad="no_aplica",justificacion="función pura sintética")
            if i==1 or (i==5 and not regression):
                red=i==1 and not regression
                item.update(critica=True,aplicabilidad="aplica",precondicion="local",
                            comando=f"python -B case.py {i}",esperado="valor normalizado",
                            alcance="norm",origen="existente",red_green=red,
                            justificacion_red_green="regresión existente",harness=["case.py"],
                            fuentes=["app.py"],estrategia="defecto" if red else "regresion")
                if regression:
                    item.update(fuentes=["missing.py"],recuperar=["missing.py"])
            tests.append(item)
        return dict(alcance="norm",suite_base="sintética",pruebas=tests,
                    requisitos=[dict(id="RQ-01",criterio="normalizar")])

    def stage(self,step,code=0):
        args=[]
        if step in ("E2","E4"):
            args=["--plan",self.folder/"artefactos/plan.json"]
        if step=="E6":
            args=["--comando","casos sintéticos","--codigo-salida",0,"--duracion-ms",self.ms]
        return self.command("registrar","--etapa",step,"--estado","cumple","--archivo",self.note,
                            "--controles",*flujo.CONTROL[step],"--confirmar-sanitizado",*args,code=code)

    def gate(self,gate,code=0,doc=None):
        return self.command("decision","--gate",gate,"--estado","aprobado","--archivo",doc or self.note,
                            "--rol","simulado","--confirmar-humano",code=code)

    def prepare(self,plan,*args):
        self.command("iniciar","--titulo","fixture","--riesgo","R1","--modo","simulado",
                     "--confirmar-aislado",*args)
        self.ms=0
        self.note=self.folder/"artefactos/nota.txt"
        self.note.write_text("simulado",encoding="utf8")
        misav.write(self.folder/"artefactos/plan.json",plan)
        self.stage("E1")
        state=self.stage("E2")
        for gate in ("G1","G2"):
            doc=None
            if args:
                self.gate(gate,code=1)
                doc=self.folder/f"artefactos/{gate}.json"
                misav.write(doc,dict(state["revision_propuesta"],decision="aprobado",rol="simulado"))
            if gate=="G2":
                self.command("ejecutar","--id-prueba","T-01","--fase","baseline","--confirmar-aislado",code=1)
                self.assertEqual(self.command("siguiente")["paso"],"G2")
            self.gate(gate,doc=doc)
            if gate=="G1":
                self.stage("E3")
                state=self.stage("E4")

    def run_case(self,phase="baseline",tid="T-01",code=0):
        result=self.command("ejecutar","--fase",phase,"--id-prueba",tid,"--confirmar-aislado",code=code)
        self.ms+=result["duracion_ms"]
        return result

    def finish(self):
        self.gate("G3")
        self.stage("E7")
        self.gate("G4")
        self.stage("E8")
        result=self.gate("G5")
        self.assertFalse(result["transmision"])
        folder=Path(result["acta_practicas"]["carpeta"])
        acta=misav.read(folder/"acta.json")
        self.assertEqual(len(acta["practicas"]),11)
        self.assertEqual(acta["trazabilidad"][0]["resultado"],"conforme")
        self.assertEqual(acta["trazabilidad"][1]["resultado"],"no aplica justificado")
        self.assertEqual(acta["trazabilidad"][0]["revision"],acta["revision"])
        self.assertTrue(all(misav.digest(self.folder/r["archivo"])==r["sha256"] for r in acta["referencias"]))
        self.assertIn("Firma del responsable",(folder/"acta.md").read_text(encoding="utf8"))
        self.assertIn("../../evidencias/",(folder/"acta.html").read_text(encoding="utf8"))
        if result["pdf"]:
            self.assertTrue((folder/"acta.pdf").read_bytes().startswith(b"%PDF"))
        self.assertIn("red_historicos",Path(result["html"]).read_text(encoding="utf8"))
        if result["pdf"]:
            self.assertTrue(Path(result["pdf"]).read_bytes().startswith(b"%PDF"))
        self.assertEqual(result,self.command("exportar"))
        return misav.read(Path(result["json"]))

    def test_historical_red(self):
        (self.p/"case.py").write_text('from app import norm\nimport sys\nx=" x " if sys.argv[1]=="1" else "x"\nassert norm(x)=="x"\n',encoding="utf8")
        self.commit("case.py")
        self.prepare(self.make_plan())
        red=self.run_case(code=1)
        self.assertEqual(red["clase"],"asercion_fallida")
        source=self.folder
        def original():
            return {f.relative_to(source):f.read_bytes() for f in source.rglob("*") if f.is_file()}
        before=original()
        (self.p/"app.py").write_text("def norm(x): return x.strip()\n",encoding="utf8")
        self.commit("app.py")
        self.name="B"
        self.prepare(self.make_plan(),"--origen","A","--motivo","continuación sintética")
        self.run_case()
        self.run_case(tid="T-05")
        (self.p/"app.py").write_text("def norm(x):\n    return x.strip()\n",encoding="utf8")
        self.commit("app.py")
        self.stage("E5")
        args=["--origen","A","--ev",red["ev"],"--id-prueba","T-01"]
        self.command("revisar-red",*args[:-1],"T-05",code=1)
        self.command("revisar-red","--origen","../A",*args[2:],code=1)
        self.command("revisar-red","--origen","A","--ev","EV-0001",*args[4:],code=1)
        info=self.command("revisar-red",*args)
        self.assertEqual(before,original())
        file=self.folder/"artefactos/link.json"
        def approve(data,code=1):
            misav.write(file,dict(procedencia=data,decision="aprobado",rol="simulado",motivo="revisión"))
            return self.command("vincular-red",*args,"--archivo",file,"--confirmar-humano",code=code)
        for key in ("destino","ev","revision_red","revision_destino","prueba_id","caso_sha256","ambiente",
                    "harness","criterio","evidencia_sha256","manifiesto_sha256","plan_sha256"):
            with self.subTest(key=key):
                approve({**info,key:"ajeno"})
        linked=approve(info,0)
        self.assertNotEqual(linked["fecha_vinculo"],linked["fecha_original"])
        self.run_case("final")
        self.stage("E6",code=1)
        self.run_case("final","T-05")
        self.stage("E6")
        for f in (source/"evidencias"/(red["ev"]+".json"),source/"plan-verificacion.json",
                  source/"evidencias.json",source/"flujo.json",file.parent.parent/"evidencias"/(linked["ev"]+".json")):
            saved=f.read_bytes()
            try:
                f.write_bytes(saved+b" ")
                self.gate("G3",code=1)
            finally:
                f.write_bytes(saved)
        data=self.finish()
        self.assertEqual((data["ejecuciones_actuales"],data["ejecuciones_previas"],data["vinculos_historicos"],
                          data["total_incidentes"],len(data["pruebas_ejecutadas"])),(2,2,1,0,4))
        self.assertNotIn("case.py",json.dumps(data))
        self.assertEqual(before,original())

    def test_regression_import_recovery(self):
        (self.p/"case.py").write_text("import sys\ntry:\n import missing\nexcept ImportError as e:\n print(type(e).__name__)\n sys.exit(2)\nassert missing.VALUE==1\n",encoding="utf8")
        self.commit("case.py")
        self.prepare(self.make_plan(True))
        fail=self.run_case(code=1)
        self.assertEqual((fail["clase"],fail["codigo_salida"]),("importacion",2))
        (self.p/"missing.py").write_text("VALUE=1\n",encoding="utf8")
        self.commit("missing.py")
        self.stage("E5",code=1)
        self.command("ejecutar","--fase","baseline","--id-prueba","T-01","--confirmar-aislado",code=1)
        self.run_case("recuperacion")
        self.stage("E5")
        self.run_case("final")
        self.stage("E6")
        misav.write(self.p/".misav/identidad.local.json", {"nombre":"Entidad sintética reservada"})
        data=self.finish()
        self.assertEqual((data["total_incidentes"],data["ejecuciones_previas"],data["ejecuciones_actuales"]),(1,2,1))
        self.assertFalse(data["matriz_verificacion"][0]["red_green_verificado"])
        candidate=self.command("revisar-estudio")
        self.assertFalse((self.folder/"agregado-estudio.json").exists())
        doc=self.folder/"artefactos/estudio.json"
        args=["preparar-estudio","--archivo",doc]
        receipt=dict(decision="aprobado",rol="simulado",motivo="datos sintéticos",
                     revision_humana=candidate["revision_humana"])
        misav.write(doc,receipt)
        self.command(*args,code=1)
        misav.write(doc,{**receipt,"revision_humana":{}})
        self.command(*args,"--confirmar-humano",code=1)
        misav.write(doc,receipt)
        export=self.command(*args,"--confirmar-humano")
        self.assertFalse(export["transmision"])
        aggregate=misav.read(Path(export["archivo"]))
        self.assertEqual(aggregate,candidate["resumen"])
        self.assertNotIn("Entidad",json.dumps(aggregate))
        self.assertNotIn("Entidad",(self.folder/"exportacion/resumen-tecnico.html").read_text(encoding="utf8"))
        internal=self.folder/"actas/pendientes/FLUJO-INTERNO-HTML.html"
        self.assertIn("Entidad sintética reservada",internal.read_text(encoding="utf8"))
        self.assertEqual(set(aggregate),{"practicas","casos","tipo","version_marco"})
        self.assertEqual(aggregate["version_marco"],misav.VERSION)
        self.command(*args,"--confirmar-humano",code=1)
        ref=self.folder/"evidencias/EV-0001.txt"
        ref.write_bytes(b"tampered")
        self.command("practicas",code=1)

    def test_wrong_plan_requires_new_gates(self):
        (self.p/"case.py").write_text("import sys\nsys.exit(2)\n",encoding="utf8")
        self.commit("case.py")
        plan=self.make_plan()
        self.prepare(plan)
        result=self.run_case(code=1)
        self.assertEqual(result["clase"],"infraestructura")
        original=self.folder
        state=misav.read(original/"flujo.json")
        saved=(original/"plan-verificacion.json").read_bytes()
        plan["pruebas"][0].update(red_green=False,estrategia="regresion")
        misav.write(original/"plan-verificacion.json",plan)
        self.command("siguiente",code=1)
        (original/"plan-verificacion.json").write_bytes(saved)
        self.name="B"
        self.prepare(plan,"--origen","A","--motivo","corregir diseño sin retroactividad")
        self.assertEqual(state,misav.read(original/"flujo.json"))
        self.assertEqual(saved,(original/"plan-verificacion.json").read_bytes())
        self.assertEqual(self.command("siguiente")["paso"],"E5")
        self.assertEqual(self.command("siguiente")["matriz"][0]["intentos"],0)

    def test_preflight(self):
        oid=self.git("rev-parse","HEAD:app.py").decode().strip()
        self.git("update-index","--add","--cacheinfo","120000,"+oid+",alias.py")
        self.git("commit","-qm","git symlink")
        self.cli("preflight","--proyecto",self.p,"--ruta","alias.py",code=1)
        (self.p/"unknown.py").write_text("raise RuntimeError",encoding="utf8")
        (self.p/".gitignore").write_text("ignored.py\n.env\n",encoding="utf8")
        (self.p/"ignored.py").write_text("raise RuntimeError",encoding="utf8")
        (self.p/".env").write_text("SYNTHETIC_DO_NOT_READ",encoding="utf8")
        args=["preflight","--proyecto",self.p]
        for name in ("unknown.py","ignored.py","missing.py","app.py"):
            args+=["--ruta",name]
        info=self.cli(*args)
        self.assertEqual([(r["indice"],r["presente"],r["en_base"]) for r in info["rutas"]],
                         [("rastreado",True,True),("ignorado",True,False),
                          ("no_rastreado",False,False),("no_rastreado",True,False)])
        self.cli(*args,"--ruta",".env",code=1)
        with patch.object(Path,"read_bytes",side_effect=AssertionError),patch.object(Path,"read_text",side_effect=AssertionError):
            v.preflight(self.p,["unknown.py","ignored.py"])

    @unittest.skipUnless(importlib.util.find_spec("pytest"),"pytest opcional")
    def test_pytest_real(self):
        t=dict(comando="python -m pytest case.py",fuentes=[],harness=["case.py"])
        for body,kind,code in (("import missing_demo\n","importacion",2),
                               ("def test_x(): assert False\n","asercion_fallida",1),
                               ("def test_x(): assert True\n","aprobado",0)):
            (self.p/"case.py").write_text(body,encoding="utf8")
            self.commit("case.py")
            rev=self.git("rev-parse","HEAD").decode().strip()
            result=v.run(self.p,rev,t)
            self.assertEqual((result["clase"],result["codigo_salida"]),(kind,code))
