"""Adaptador hijo. Un resultado positivo requiere que termine el caso elegido."""
from pathlib import Path
import ast
import json
import os
import runpy
import sys
import traceback


def finish(kind, status, engine="script", observation=None):
    # El supervisor reserva la tubería original. Ninguna línea impresa por
    # el caso en stdout/stderr es parte del protocolo.
    if type(status) is int:
        os.write(channel,json.dumps([kind,status,engine,observation]).encode("ascii"))
    raise SystemExit(status)


def script(args):
    sys.argv = args
    if not Path(args[0]).is_file():
        finish("infraestructura", 1)
    try:
        nodes = ast.walk(ast.parse(Path(args[0]).read_bytes()))
        assertions = {n.lineno for n in nodes if isinstance(n, ast.Assert)}
    except SyntaxError:
        finish("configuracion", 1)
    executed = set()

    def trace(frame, event, arg):
        if frame.f_code.co_filename != args[0]:
            return None
        if event == "line" and frame.f_lineno in assertions:
            executed.add(frame.f_lineno)
        return trace

    try:
        sys.settrace(trace)
        runpy.run_path(args[0], run_name="__main__")
    except AssertionError as error:
        traceback.print_exc()
        frame = traceback.extract_tb(error.__traceback__)[-1]
        own = Path(frame.filename).resolve() == Path(args[0]).resolve()
        finish("asercion_fallida" if own and frame.lineno in executed and frame.line.startswith("assert ") else "otro",
               1, observation=frame.lineno)
    except SystemExit as error:
        finish("no_ejecutado" if not error.code else "otro", error.code)
    except Exception:
        traceback.print_exc()
        finish("otro", 1)
    finally:
        sys.settrace(None)
    finish("aprobado" if executed else "no_ejecutado", 0, observation=min(executed,default=None))


class Observer:
    def __init__(self):
        self.results = []
        self.error = False
        self.nodes = []
        self.asserted = set()

    def pytest_collection_finish(self, session):
        self.nodes = [item.nodeid for item in session.items]

    def pytest_runtest_call(self, item):
        path = Path(item.path)
        lines = {n.lineno for n in ast.walk(ast.parse(path.read_bytes())) if isinstance(n, ast.Assert)}
        def trace(frame, event, arg):
            if event == "line" and frame.f_lineno in lines and frame.f_code.co_filename == str(path):
                self.asserted.add(item.nodeid)
            return trace
        sys.settrace(trace)

    def pytest_runtest_makereport(self, item, call):
        if call.when == "call":
            sys.settrace(None)
            outcome = "aprobado" if item.nodeid in self.asserted else "no_ejecutado"
            if call.excinfo:
                own = Path(str(call.excinfo.traceback[-1].path)) == item.path
                outcome = ("asercion_fallida" if own and call.excinfo.type is AssertionError
                           and item.nodeid in self.asserted else "otro")
            self.results.append((item.nodeid, outcome))

    def pytest_runtest_logreport(self, report):
        if report.skipped or (report.when != "call" and report.failed) or hasattr(report, "wasxfail"):
            self.error = True


def pytest_case(node, probe):
    import pytest
    observer = Observer()
    pytest.hookimpl(tryfirst=True)(Observer.pytest_runtest_call)
    args = ["--collect-only"] if probe else []
    code = int(pytest.main(["-q", "-p", "no:cacheprovider", "--rootdir=.", "--confcutdir=.", *args, node],
                           plugins=[observer]))
    if probe:
        valid = len(observer.nodes)==1 and (observer.nodes[0]==node or observer.nodes[0].startswith(node+"::"))
        finish("preparado" if not code and valid else "configuracion" if not code else "otro",
               code, pytest.__version__, len(observer.nodes))
    kind = "otro"
    if observer.error:
        kind = "infraestructura" if code else "no_ejecutado"
    elif len(observer.results) == 1 and (observer.results[0][0] == node or
                                        observer.results[0][0].startswith(node+"::")):
        kind = observer.results[0][1]
    elif code == 0:
        kind = "no_ejecutado"
    finish(kind, code, pytest.__version__,observer.results[0][0] if len(observer.results)==1 else None)


if __name__ == "__main__":
    channel=os.dup(sys.stdout.fileno())
    os.set_inheritable(channel,False)
    os.dup2(sys.stderr.fileno(),sys.stdout.fileno())
    probe = os.environ.pop("MISAV_COMPROBAR", "") == "1"
    root = os.environ.pop("MISAV_RAIZ", "")
    if sys.argv[1] != "-B":
        import pytest  # Solo la instalación externa del intérprete seleccionado.
    sys.path.insert(0, str(Path.cwd()))
    if root:
        sys.path.insert(0, str(Path.cwd()/root))
    if sys.argv[1] == "-B":
        if probe:
            path = Path(sys.argv[2])
            source = ast.parse(path.read_bytes(), filename=str(path))
            imports = [node for node in source.body if isinstance(node,(ast.Import,ast.ImportFrom))]
            exec(compile(ast.Module(body=imports,type_ignores=[]), str(path), "exec"), {})
            finish("preparado",0,observation=1)
        script(sys.argv[2:])
    else:
        pytest_case(sys.argv[3],probe)
