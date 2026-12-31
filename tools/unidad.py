"""Supervisor unittest de biblioteca estándar, con un único canal de resultado."""
import json
import os
import sys
import unittest

channel = os.dup(1)
os.dup2(2, 1)
sys.path.insert(0, os.getcwd())


class Result(unittest.TestResult):
    passed = 0

    def addSuccess(self, test):
        self.passed += 1

    def addFailure(self, test, err):
        # Una aserción de preparación o limpieza no demuestra el defecto.
        if err[0] is AssertionError and any(
                frame.f_code is unittest.TestCase._callTestMethod.__code__
                for frame, _ in traceback.walk_tb(err[2])):
            super().addFailure(test, err)
        else:
            self.addError(test, err)


import traceback
result = Result()
try:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromName(sys.argv[1])
    if loader.errors:
        kind = "importacion" if any("ImportError" in x or "ModuleNotFoundError" in x
                                    for x in loader.errors) else "coleccion"
    else:
        suite.run(result)
        if result.errors or result.expectedFailures or result.unexpectedSuccesses:
            kind = "infraestructura"
        elif result.skipped:
            kind = "omitido"
        elif not result.testsRun:
            kind = "sin_pruebas"
        elif len(result.failures) == result.testsRun == 1:
            kind = "asercion_fallida"
        elif result.passed == result.testsRun and result.wasSuccessful():
            kind = "aprobado"
        else:
            kind = "coleccion"
except ImportError:
    kind = "importacion"
except Exception:
    kind = "coleccion"
os.write(channel, json.dumps([kind, result.testsRun]).encode())
sys.exit(0 if kind == "aprobado" else 1)
