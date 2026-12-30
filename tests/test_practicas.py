"""Las plantillas y decisiones de este módulo usan exclusivamente datos de demostración."""
from pathlib import Path
import unittest

import test_flujo
from tools import misav, practicas


class Actas(unittest.TestCase):
    setUp=test_flujo.TestFlujo.setUp
    tearDown=test_flujo.TestFlujo.tearDown
    git=test_flujo.TestFlujo.git
    cli=test_flujo.TestFlujo.cli
    begin=test_flujo.TestFlujo.begin
    file=test_flujo.TestFlujo.file
    plan=test_flujo.TestFlujo.plan
    record=test_flujo.TestFlujo.record

    def test_pending_and_tamper(self):
        self.begin()
        self.record("E1")
        self.record("E2")
        cmd=["practicas","--proyecto",self.p,"--cambio","CH-T"]
        out=self.cli(*cmd)
        folder=Path(out["carpeta"])
        data=misav.read(folder/"acta.json")
        self.assertEqual(out["resultado"],"revisión pendiente")
        self.assertEqual(data["trazabilidad"][0]["resultado"],"no ejecutado")
        self.assertFalse(any(item["estado"]=="conforme" for item in data["practicas"]))
        self.assertEqual(self.cli(*cmd),out)
        self.cli("revisar-estudio","--proyecto",self.p,"--cambio","CH-T",code=1)
        (folder/"acta.md").write_bytes(b"altered")
        self.cli(*cmd,code=1)

    def test_exception_needs_reason_and_gate(self):
        gate={"estado":"aprobado","evidencia":"EV-0006"}
        control={"estado":"no_aplica","justificacion":"sin persistencia","aprobador":"simulado EV-0006"}
        row={"estado":"informativo"}
        self.assertEqual(practicas.assessment(control,gate,row,[]),"no aplica justificado")
        for key in ("justificacion","aprobador"):
            self.assertEqual(practicas.assessment({**control,key:""},gate,row,[]),"pendiente")
        self.assertEqual(practicas.assessment(control,{**gate,"estado":"pendiente"},row,[]),"pendiente")

    def test_control_not_enough(self):
        for state,want in (("informativo","pendiente"),("no_ejecutado","no ejecutado"),
                           ("no_cumple","no conforme"),("cumple","conforme")):
            result=practicas.assessment({"estado":"cumplido"},{"estado":"aprobado"},{"estado":state},[])
            self.assertEqual(result,want)
        for outcome in ("no ejecutado","pendiente","no conforme"):
            self.assertEqual(practicas.assessment({"estado":"cumplido"},{"estado":"aprobado"},
                                                 {"estado":"cumple"},[outcome]),outcome)
