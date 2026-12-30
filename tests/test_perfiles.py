"""Revisión exclusivamente sintética. Nunca autoriza un despliegue."""
import base64
import copy
from datetime import timedelta
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import test_delegado
import test_flujo
from tools import misav as m, perfiles as n, practicas


def gov(**overrides):
    return dict({"jurisdicciones": ["DO"], "sector": "gobierno", "uso_ia": "decisiones_derechos",
                 "datos": "sensibles", "impacto_ia": "alto", "incidencia_publica": "si"}, **overrides)


def dates():
    return dict(fecha=n.today().isoformat(), vence=(n.today()+timedelta(days=7)).isoformat())


class Rules(unittest.TestCase):
    def test_addition_and_risk(self):
        for risk in ("R1","R2","R3"):
            profile = n.resolve(gov(), risk)
            self.assertEqual(profile["riesgo_tecnico"], risk)
            self.assertEqual(set(profile["perfiles"]), {"DO-GOV", "DO-GOV-IA-HIGH"})
            self.assertEqual(len(profile["nucleo"]["controles"]), 10)
            self.assertTrue({"DIGEIG","EIED","DISENO","SASI","CIBER","RIESGOS"} <=
                            profile["controles_adicionales"].keys())
            self.assertNotIn("vencimiento",profile["fuentes"]["DECRETO"])
        self.assertEqual(n.resolve(None, "R1")["nucleo"], n.CORE)

    def test_coding_is_not_exempt(self):
        profile = n.resolve(gov(uso_ia="coding-only", impacto_ia="no_alto"),"R1")
        self.assertIn("AMBITO-IA",profile["controles_adicionales"])
        self.assertNotIn("EIED",profile["controles_adicionales"])

    def test_private_and_academic(self):
        for sector in ("personal","academico","privado"):
            data=n.resolve(gov(sector=sector, uso_ia="producto", incidencia_publica="no",
                               impacto_ia="no_alto",datos="publicos"),"R3")
            self.assertEqual(set(data["perfiles"]), {"DO-PRIVATE" if sector=="privado" else "DO-PERSONAL"})
            self.assertEqual(data["contexto"]["datos"],"publicos")

    def test_international_references(self):
        result=n.resolve(gov(jurisdicciones=["DO","EU","US","UK","CA","PE","CO","UY"]),"R2")
        self.assertEqual(len(result["informativas"]),10)
        self.assertTrue(all(x["informativa"] for x in result["informativas"].values()))
        self.assertIn("EU",result["otras_jurisdicciones_sin_perfil"])
        self.assertNotIn("AI-ACT",result["fuentes"])

    def test_never_subtract_or_override(self):
        for ctx in (gov(nucleo=False),gov(perfiles=[]),gov(adicionales=["OCULTO"]),
                    gov(uso_ia="omitir"),gov(version="9")):
            with self.assertRaises(ValueError):
                n.resolve(ctx, "R2")
        combined=n.resolve(gov(adicionales=["DO-PRIVATE","DO-PERSONAL"]),"R1")
        self.assertEqual(len(combined["perfiles"]),4)
        self.assertEqual(list(combined["controles_adicionales"]).count("PRIVACIDAD"),1)

    def test_missing_source_and_wrong_version(self):
        catalog=n.read(n.ROOT/"perfiles/catalogo-1.0.0.json")
        for mutation in ("fuente","version"):
            broken=copy.deepcopy(catalog)
            if mutation=="fuente":
                broken["fuentes"]["A6"]["url"]=""
            else:
                broken["perfiles"]["DO-GOV"]["version"]="99"
            with patch.object(n,"read",return_value=broken), self.assertRaises(ValueError):
                n.resolve(gov(),"R1")

    def test_same_version_cannot_remove_eied(self):
        catalog=n.read(n.ROOT/"perfiles/catalogo-1.0.0.json")
        catalog["perfiles"]["DO-GOV-IA-HIGH"]["controles"].remove("EIED")
        with patch.object(n,"read",return_value=catalog), self.assertRaises(ValueError):
            n.resolve(gov(),"R2")


class RealCli(unittest.TestCase):
    git=test_flujo.TestFlujo.git
    cli=test_flujo.TestFlujo.cli
    tearDown=test_flujo.TestFlujo.tearDown

    def setUp(self):
        test_flujo.TestFlujo.setUp(self)
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source=Path(tmp.name).resolve()/"contexto.json"
        self.d=self.p/".misav/expedientes/CH-N"
        self.args=("--proyecto",self.p,"--cambio","CH-N")
        self.review=self.d/"artefactos/revision.json"

    def start(self, **overrides):
        m.write(self.source,gov(**overrides))
        expected=self.cli("perfil-prever","--riesgo","R1","--perfil",self.source)
        self.assertFalse(self.d.exists())
        self.cli("iniciar",*self.args,"--perfil",self.source,"--riesgo","R1","--modo","simulado",
                 "--titulo","Ensayo normativo sintético","--confirmar-aislado")
        self.assertEqual(expected["sha256"],m.digest(self.d/"perfil.json"))
        self.assertEqual(m.read(self.d/"control-cambio.json")["perfil_normativo"]["sha256"],expected["sha256"])
        result=self.cli("perfil-evaluar",*self.args)
        self.assertFalse(result["produccion_autorizada"])
        return result["plantilla"]

    def register(self,doc,code=0):
        m.write(self.review,doc)
        return self.cli("perfil-registrar",*self.args,"--archivo","revision.json","--confirmar-humano",code=code)

    def reviewed(self, **kwargs):
        doc=self.start(**kwargs)
        doc.update(revisor="Prueba simulada",**dates())
        for row in doc["fuentes"].values():
            row.update(responsable="Prueba simulada",**dates())
        return doc

    def test_unknown_no_g4_and_report(self):
        self.start()
        result=self.cli("perfil-g4",*self.args,code=1)
        self.assertEqual(set(x["estado"] for x in result["controles"]),{"desconocido"})
        report=self.cli("perfil-informe",*self.args)
        folder=Path(report["carpeta"])
        text=(folder/"perfil.html").read_text(encoding="utf8")
        self.assertIn(m.identidad.PIE,text)
        self.assertIn("data:image/svg+xml;base64,",text)
        self.assertIn("DIGEIG",text)
        self.assertIn(m.digest(self.d/"perfil.json"),text)
        self.assertFalse(m.read(folder/"perfil-evaluado.json")["evaluacion"]["produccion_autorizada"])
        import importlib.util
        if importlib.util.find_spec("reportlab"):
            self.assertTrue((folder/"perfil.pdf").read_bytes().startswith(b"%PDF"))

    def test_no_approval_by_exemption(self):
        doc=self.reviewed()
        for entry in doc["controles"].values():
            entry.update(estado="no_aplica_justificado",responsable="Prueba",motivo="Exclusión sintética")
        result=self.register(doc)
        self.assertEqual(result["g4_real"],"bloqueado")
        states={x["id"]:x["estado"] for x in result["controles"]}
        self.assertTrue(all(states[k]=="fallido" for k in n.PROTECTED))
        self.assertEqual(states["DISENO"],"no_aplica_justificado")
        self.assertFalse(result["produccion_autorizada"])

    def test_conflicts_and_expired_source(self):
        doc=self.reviewed(conflictos=["Retención incompatible"])
        doc["fuentes"]["A6"]["vence"]="2001-01-01"
        del doc["fuentes"]["DATOS"]
        result=self.register(doc)
        self.assertIn("Retención incompatible",result["bloqueos"])
        self.assertIn("Fuente pendiente o vencida: A6",result["bloqueos"])
        self.assertIn("Fuente pendiente o vencida: DATOS",result["bloqueos"])
        with patch.object(n,"today",return_value=n.today()+timedelta(days=9)):
            outcome=n.evaluate(self.d,n.verified(self.d),doc["ambito"]["revision"],doc,{})
            self.assertTrue(all(x["estado"]=="desconocido" for x in outcome["controles"]))

    def test_technical_satisfaction_retains_prior_copy(self):
        doc=self.reviewed()
        item=doc["controles"]["DISENO"]
        attachment=self.d/"artefactos/AN-DISENO.json"
        m.write(attachment,{"ambito":doc["ambito"],"control":"DISENO","constancia":"Diseño sintético",
                            "responsable":"Revisor","referencia":"Ejemplo","estado":"cumple"})
        original=attachment.read_bytes()
        item.update(estado="satisfecho_tecnicamente",ev="AN-DISENO",responsable="Revisor",
                    referencia="Ejemplo",sha256=m.digest(attachment))
        result=self.register(doc)
        self.assertIn("satisfecho_tecnicamente",{x["estado"] for x in result["controles"]})
        receipt=self.d/"revisiones-normativas"/result["registro"]
        self.assertEqual(base64.b64decode(m.read(receipt)["anexos_base64"]["AN-DISENO"]),original)
        attachment.write_bytes(original+b" ")
        after=self.cli("perfil-g4",*self.args,code=1)
        self.assertIn("DISENO · fallido",after["bloqueos"])
        receipt.write_bytes(b"{}")
        self.assertIn("alterada",self.cli("perfil-g4",*self.args,code=1)["motivo"])

    def test_foreign_review(self):
        doc=self.reviewed()
        doc["ambito"]["revision"]="0"*40
        self.register(doc,code=1)
        self.assertFalse((self.d/"revisiones-normativas").exists())

    def test_template_never_overwritten(self):
        template=self.start()
        self.cli("perfil-evaluar",*self.args,"--archivo","revision.json")
        self.assertEqual(m.read(self.review),template)
        before=self.review.read_bytes()
        self.cli("perfil-evaluar",*self.args,"--archivo","revision.json",code=1)
        self.cli("perfil-evaluar",*self.args,"--archivo","../otro.json",code=1)
        self.assertEqual(self.review.read_bytes(),before)

    def test_digeig_unlinked_declaration_does_not_count(self):
        doc=self.reviewed()
        item=doc["controles"]["DIGEIG"]
        item.update(estado="satisfecho_tecnicamente",ev="AN-DIGEIG",autoridad="DIGEIG",
                    decision="aprobado",responsable="Simulación",referencia="Prueba",**dates())
        path=self.d/"artefactos/AN-DIGEIG.json"
        m.write(path,{"ambito":doc["ambito"],"control":"DIGEIG","constancia":"Ejercicio",
                      "responsable":"Simulación","referencia":"Prueba","estado":"cumple"})
        item["sha256"]=m.digest(path)
        self.assertIn("EIED",self.register(doc,code=1)["motivo"])

    def test_legacy_preserved_without_inferred_profile(self):
        self.start()
        with tempfile.TemporaryDirectory() as tmp:
            older=Path(tmp).resolve()
            for name in ("control-cambio.json","metadata.json"):
                value=m.read(self.d/name)
                del value["perfil_normativo"]
                m.write(older/name,value)
            self.assertIsNone(n.verified(older))
            self.assertFalse((older/"perfil.json").exists())

    def test_tamper_blocks_flow_and_profile(self):
        self.start()
        target=self.d/"perfil.json"
        original=target.read_bytes()
        target.write_bytes(original+b" ")
        self.cli("perfil-g4",*self.args,code=1)
        self.cli("siguiente",*self.args,code=1)
        target.write_bytes(original)
        ctl=m.read(self.d/"control-cambio.json")
        ctl["perfil_normativo"]["version"]="0.0"
        m.write(self.d/"control-cambio.json",ctl)
        self.cli("perfil-evaluar",*self.args,code=1)

    def test_manual_r3(self):
        m.init(self.p)
        m.write(self.source,gov())
        r=subprocess.run([sys.executable,str(n.ROOT/"tools/misav.py"),"crear",*map(str,self.args),
                          "--titulo","Ejemplo","--responsable","Prueba","--riesgo","R3","--modo","simulado",
                          "--perfil",str(self.source)],capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn("R3 exige revisión independiente fuera del piloto",
                      self.cli("perfil-g4",*self.args,code=1)["bloqueos"])

    def test_digeig_needs_linked_eied_and_responsible(self):
        doc=self.reviewed()
        doc["controles"]["DIGEIG"].update(estado="satisfecho_tecnicamente",responsable="Prueba",
            referencia="sin constancia",autoridad="DIGEIG",decision="aprobado",**dates())
        doc["controles"]["EIED"].update(estado="satisfecho_tecnicamente")
        result=self.register(doc)
        self.assertIn("EIED · fallido",result["bloqueos"])
        self.assertIn("DIGEIG · fallido",result["bloqueos"])

    def test_practices_and_aggregate(self):
        self.start()
        report=self.cli("practicas",*self.args)
        folder=Path(report["carpeta"])
        data=m.read(folder/"acta.json")
        self.assertIn("DO-GOV",data["perfil_normativo"]["perfiles"])
        self.assertIn(m.digest(self.d/"perfil.json"),(folder/"acta.html").read_text(encoding="utf8"))
        summary=practicas.study(self.d,data)["resumen"]
        self.assertNotIn("DO-GOV",json.dumps(summary))
        self.assertNotIn("sensibles",json.dumps(summary))


class Delegated(unittest.TestCase):
    def test_high_impact_local_only(self):
        fx=test_delegado.Delegado("test_complete_and_reconcile")
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        self.addCleanup(fx.tearDown)
        fx.data["contexto_normativo"]=gov()
        initial=fx.grant()
        report=m.read(fx.folder/initial["acta"]/"acta.json")
        self.assertEqual(report["perfil_normativo"]["sha256"],m.digest(fx.folder/"perfil.json"))
        self.assertNotIn("DO-GOV",json.dumps(initial["resumen"]))
        self.assertEqual(fx.run_batch()["estado"],"espera_cambio")
        result=fx.command("perfil-g4",code=1)
        self.assertIn("Piloto delegado exclusivamente local",result["bloqueos"])
        (fx.folder/"perfil.json").write_bytes(b"{}")
        self.assertEqual(fx.run_batch(1)["integridad"],"no_verificable")
