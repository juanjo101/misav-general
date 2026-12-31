"""Repositorios efímeros. Gates simulados y sin acceso a servicios."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_flujo
import test_verificacion
from tools import adaptadores as a, flujo, misav, verificacion as v

JS = bool(os.getenv("MISAV_NODE"))
BASE = "import unittest\nclass A(unittest.TestCase):\n def test_x(self): "
PASS = "require('node:test')('uno',()=>{})"


class Multi(unittest.TestCase):
    fixture = test_verificacion.Local
    setUp = fixture.setUp
    tearDown = fixture.tearDown
    git = fixture.git
    cli = fixture.cli
    commit = fixture.commit
    folder = fixture.folder
    command = fixture.command
    prepare = fixture.prepare
    gate = fixture.gate
    stage = fixture.stage
    make_plan = fixture.make_plan
    run_case = fixture.run_case

    def save(self, files):
        for path,text in files.items():
            (self.p/path).write_text(text,encoding="utf8")
        self.commit(*files)
        return self.git("rev-parse","HEAD").decode().strip()

    def case(self,key=a.UNIT):
        entry,command = ("unit.py","python -m unittest unit") if key==a.UNIT else ("suite.js","node --test suite.js")
        paths = [entry]
        if key in a.QUALITY:
            paths = ["package.json","package-lock.json","check.js"]
            command = "npm run "+a.QUALITY[key]
        return dict(adaptador=key,comando=command,harness=paths,fuentes=[],
                    estrategia="control",red_green=False,tipo="regresion",
                    runtime_sha256=v.fingerprint(a.resolve(self.p,key,v)[1]),
                    revision_aislamiento_scripts_lock=True)

    @unittest.skipUnless(JS and os.getenv("MISAV_NPM_CACHE") and os.getenv("MISAV_TEST_OFFLINE"),
                         "requiere caché oficial revisada y aislamiento externo")
    def test_frontend(self):
        fixture=Path(__file__).parent/"frontend"
        (self.p/"src").mkdir()
        files={p.relative_to(fixture).as_posix():p.read_text(encoding="utf8")
               for p in fixture.rglob("*") if p.is_file() and "node_modules" not in p.parts}
        rev=self.save(files)
        for key,name in a.QUALITY.items():
            t=self.case(key)
            t.update(harness=["package.json","package-lock.json","eslint.config.js"],
                     fuentes=["src/main.jsx","index.html"],autorizar_ci_offline=True,
                     lock_sha256=misav.digest(fixture/"package-lock.json"))
            self.assertEqual(v.run(self.p,rev,t)["clase"],"aprobado")
            with self.assertRaises(ValueError):
                v.run(self.p,rev,dict(t,lock_sha256="a"*64))
            with patch.dict(os.environ,MISAV_NPM_CACHE=""):
                with self.assertRaises(ValueError):
                    v.run(self.p,rev,t)
        rev=self.save({"src/main.jsx":"const unused = 1;\n"})
        self.assertEqual(v.run(self.p,rev,dict(t,**self.quality_fields("npm-lint@1")))["clase"],"fallo_lint")
        rev=self.save({"src/main.jsx":"const broken = ("})
        self.assertEqual(v.run(self.p,rev,dict(t,**self.quality_fields("npm-build@1")))["clase"],"fallo_build")

    def quality_fields(self,key):
        case=self.case(key)
        return {k:case[k] for k in ("adaptador","runtime_sha256","comando")}

    def test_unittest_launcher(self):
        source = BASE+"pass\ndef load_tests(loader, tests, pattern):\n return unittest.TestSuite([A('test_x')])"
        rev=self.save({"unit.py":source})
        self.assertEqual(v.run(self.p,rev,self.case())["clase"],"aprobado")
        rev=self.save({"unit.py":source.replace("A('test_x')","")})
        self.assertEqual(v.run(self.p,rev,self.case())["clase"],"sin_pruebas")

    def test_launcher_marker(self):
        rev=self.save({"unit.py":"print('[\\\"aprobado\\\",1]')\nraise SystemExit(0)"})
        self.assertEqual(v.run(self.p,rev,self.case())["clase"],"infraestructura")

    def test_unit(self):
        t=self.case()
        for body,kind in [("pass","aprobado"),("self.fail()","asercion_fallida"),
                          ("self.skipTest('x')","omitido"),("1/0","infraestructura"),
                          ("print('oculto'*20000)","limite_salida"),
                          ("import time; time.sleep(3)","timeout")]:
            rev=self.save({"unit.py":BASE+body})
            self.assertEqual(v.run(self.p,rev,t,timeout=1)["clase"],kind)
        for source,kind in [("print('[1,1]')","sin_pruebas"),("import missing_local_xyz","importacion"),
                            ("def bad(","coleccion")]:
            rev=self.save({"unit.py":source})
            self.assertEqual(v.run(self.p,rev,t)["clase"],kind)

    def test_suite_selection(self):
        rev=self.save({"unit.py":BASE+"pass\n def test_y(self): pass"})
        t=self.case()
        self.assertEqual(v.run(self.p,rev,t)["clase"],"coleccion")
        self.assertEqual(v.run(self.p,rev,dict(t,cantidad_esperada=2))["clase"],"aprobado")
        self.assertEqual(v.run(self.p,rev,dict(t,comando=t["comando"]+".A.test_x"))["cantidad_observada"],1)

    @unittest.skipUnless(JS,"configure MISAV_NODE")
    def test_node(self):
        t=self.case(a.NODE)
        rev=self.save({"suite.js":"setInterval(()=>{}, 500)"})
        self.assertEqual(v.run(self.p,rev,t,timeout=1)["clase"],"timeout")
        for source,kind in [(PASS,"aprobado"),(PASS.replace("{}","require('node:assert').ok(false)"),"asercion_fallida"),
                            (PASS.replace(")('uno'",").skip('uno'"),"omitido"),
                            ("console.log('[\\\"aprobado\\\",1]')","sin_pruebas"),
                            (PASS.replace("{}","{throw Error('x')}"),"infraestructura")]:
            rev=self.save({"suite.js":source})
            self.assertEqual(v.run(self.p,rev,t)["clase"],kind)

    @unittest.skipUnless(JS,"configure MISAV_NODE")
    def test_quality(self):
        pkg={"scripts":{k:"node check.js" for k in ("build","lint")}}
        for code in (0,1):
            rev=self.save({"package.json":json.dumps(pkg),"package-lock.json":'{"lockfileVersion":3,"packages":{"":{}}}',
                           "check.js":f"process.exit({code})"})
            for key,name in a.QUALITY.items():
                result=v.run(self.p,rev,self.case(key))
                self.assertEqual(result["clase"],"fallo_"+name if code else "aprobado")
                self.assertEqual(result["cantidad_observada"],0)
        pkg["scripts"]["lint"]+="; echo bad"
        rev=self.save({"package.json":json.dumps(pkg)})
        with self.assertRaises(ValueError):
            v.run(self.p,rev,self.case("npm-lint@1"))

    def test_external(self):
        plan=self.make_plan()
        plan["pruebas"][0].update(adaptador="externo@1",comando="python -m app.run_tests",
                                  informe_sha256="a"*64,estrategia="control",red_green=False)
        self.prepare(plan)
        d,s=flujo.locate(self.p,self.name)
        head=s["snapshot"]["head"]
        self.assertEqual(flujo.plan_status(d,s,head)[0]["estado"],"declarado_no_verificado")
        with self.assertRaises(ValueError):
            flujo.require_coverage(d,s,head)

    def test_missing_ignored(self):
        rev=self.save({"unit.py":BASE+"pass",".gitignore":"local.py"})
        t=self.case()
        self.assertEqual(v.run(self.p,rev,dict(t,fuentes=["missing.py"]))["clase"],"archivo_ausente")
        with self.assertRaises(ValueError):
            v.run(self.p,rev,dict(t,fuentes=["local.py"]))

    def test_security(self):
        t=self.case()
        with patch.dict(os.environ,MISAV_NODE=str(self.p/"npm.cmd")):
            with self.assertRaises(ValueError):
                a.resolve(self.p,"npm-build@1",v)
        with patch.dict(os.environ,MISAV_NODE=str(self.p/"node")):
            with self.assertRaises(ValueError):
                a.resolve(self.p,a.NODE,v)
        rev=self.save({"unit.py":BASE+"pass"})
        for delta in (dict(comando=t["comando"]+";exit"),dict(runtime_sha256="0"*64),
                      dict(fuentes=["../a.py"]),dict(fuentes=["token.json"]),dict(fuentes=["db.json"])):
            with self.assertRaises(ValueError):
                v.run(self.p,rev,dict(t,**delta))
        if os.name=="nt":
            os.link(self.p/"unit.py",self.p/"alias.py")
        else:
            (self.p/"alias.py").symlink_to("unit.py")
        with self.assertRaises(ValueError):
            v.run(self.p,rev,dict(t,fuentes=["alias.py"]))
        (self.p/"alias.py").unlink()
        rev=self.save({"unit.py":"password='synthetic'"})
        with self.assertRaises(ValueError):
            v.run(self.p,rev,t)

    @unittest.skipUnless(os.getenv("MISAV_TEST_OFFLINE"),"requiere filtro externo")
    def test_offline(self):
        rev=self.save({"unit.py":BASE+"\n  import socket,os\n  self.assertNotIn('MISAV_TEST_OFFLINE',os.environ)\n  with self.assertRaises(PermissionError): socket.create_connection(('127.0.0.1',1))"})
        self.assertEqual(v.run(self.p,rev,self.case())["clase"],"aprobado")

    @unittest.skipUnless(JS,"configure MISAV_NODE")
    def test_mixed_cli(self):
        self.save({"unit.py":BASE+"from app import norm; self.assertEqual(norm(' x '),'x')","suite.js":PASS})
        plan=self.make_plan()
        first,second=plan["pruebas"][0],plan["pruebas"][4]
        first.update(self.case())
        first.update(estrategia="defecto",red_green=True,tipo="funcional_normal",fuentes=["app.py"])
        second.update(self.case(a.NODE))
        self.prepare(plan)
        self.assertEqual(self.run_case(code=1)["clase"],"asercion_fallida")
        self.run_case(tid="T-05")
        self.save({"app.py":"def norm(x): return x.strip()"})
        self.stage("E5")
        data=self.run_case("final")
        self.assertEqual(data["caso_sha256"],v.fingerprint(first))
        self.stage("E6",code=1)
        self.run_case("final","T-05")
        self.stage("E6")
        self.gate("G3")
        d,s=flujo.locate(self.p,self.name)
        self.assertTrue(flujo.plan_status(d,s,s["snapshot"]["head"])[0]["red_green_verificado"])
        misav.write(d/"plan-verificacion.json",{})
        with self.assertRaises(ValueError):
            flujo.load_plan(d,s)


class Adoption(unittest.TestCase):
    setUp=test_flujo.TestFlujo.setUp
    tearDown=test_flujo.TestFlujo.tearDown
    git=test_flujo.TestFlujo.git

    def test_adopt(self):
        rules=self.p/"AGENTS.md"
        rules.write_text("previo")
        for _ in range(2):
            subprocess.check_output([sys.executable,str(misav.ROOT/"tools/misav.py"),"init",
                                     "--proyecto",str(self.p),"--adoptar"])
            self.assertEqual(rules.read_text(),"previo")
            self.git("check-ignore",".misav/expedientes/A/test.txt")


@unittest.skipUnless(JS,"configure MISAV_NODE")
class DelegatedMulti(unittest.TestCase):
    import test_delegado
    fixture = test_delegado.Delegado
    setUp = fixture.setUp
    tearDown = fixture.tearDown
    git = fixture.git
    cli = fixture.cli
    commit = fixture.commit
    folder = fixture.folder
    command = fixture.command
    grant = fixture.grant
    propose = fixture.propose
    run_batch = fixture.run_batch
    change = fixture.change
    case = Multi.case
    save = Multi.save

    def test_one_grant(self):
        self.save({"unit.py":BASE+"from app import norm; self.assertEqual(norm(' x '),'x')","suite.js":PASS})
        first,second=self.data["pruebas"][0],self.data["pruebas"][4]
        first.update(self.case())
        first.update(estrategia="defecto",red_green=True,tipo="funcional_normal",fuentes=["app.py"])
        second.update(self.case(a.NODE))
        proposal=self.propose()["propuesta"]
        self.grant(proposal)
        self.assertEqual(self.run_batch()["estado"],"espera_cambio")
        self.change("x.strip()")
        result=self.run_batch()
        self.assertEqual(result["estado"],"cerrado")
        self.assertTrue(result["cobertura"][0]["red_green_verificado"])
        self.assertEqual({x["fuente"] for x in result["controles_tecnicos"].values()},
                         {misav.digest(self.decision)})
        self.assertFalse(result["produccion_autorizada"])
