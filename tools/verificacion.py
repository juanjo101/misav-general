"""Verificación local de casos Python en una copia mínima de objetos Git."""
import hashlib
import ast
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time

if __package__:
    from . import adaptadores
else:
    import adaptadores

INCIDENTS = {"dependencias","archivo_ausente","limite_salida","omitido","sin_pruebas","fallo_build","fallo_lint","infraestructura", "importacion", "coleccion", "configuracion", "timeout"}
CLASSES = INCIDENTS | {"asercion_fallida", "aprobado", "no_ejecutado", "otro"}
SHA = re.compile("[0-9a-f]{40}(?:[0-9a-f]{24})?")


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def utf8_console():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def is_link(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return bool(stat.S_ISLNK(info.st_mode) or
                getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def ordinary(root, name):
    path = Path(name)
    if ".." in path.parts:
        raise ValueError("Ruta con retroceso")
    if not path.is_absolute():
        path = root / path
    current = root
    for part in path.relative_to(root).parts:
        current /= part
        if is_link(current):
            raise ValueError("No se admiten enlaces ni puntos de reanálisis")
    return current


def safe_name(name):
    if (not isinstance(name, str) or not re.fullmatch(r"(?:[\w-]+/)*[\w-]+(?:\.[\w-]+)*", name)
            or Path(name).suffix.lower() not in {".py", ".json", ".txt", ".csv", ".js", ".mjs", ".cjs", ".jsx", ".tsx", ".html", ".ts", ".java", ".go", ".rs"}
            or re.search(r"(?i)secret|password|credential|credencial|private|token|\.env|(?:^|/)env[./]|clave|passwd", name)
            or any(re.fullmatch(r"(?i)(?:con|prn|aux|nul|com[0-9]|lpt[0-9])", part.split(".")[0])
                   for part in name.split("/"))):
        raise ValueError("Ruta no admitida. Declare solo código y fixtures sintéticos")
    return name


def validate_case(t):
    if "estrategia" not in t:
        if {"adaptador","harness", "fuentes", "recuperar"} & t.keys():
            raise ValueError("Falta estrategia")
        return
    strategy = t["estrategia"]
    if strategy not in ("defecto", "regresion", "control") or (strategy == "defecto") != t["red_green"]:
        raise ValueError("Estrategia incompatible con red_green")
    if strategy == "regresion" and t["origen"] != "existente":
        raise ValueError("La regresión baseline exige una prueba existente")
    for key in ("harness", "fuentes", "recuperar"):
        names = t.get(key, [] if key == "recuperar" else None)
        if not isinstance(names, list):
            raise ValueError("Declare las listas harness y fuentes")
        for name in names:
            safe_name(name)
    paths = t["harness"] + t["fuentes"]
    if not t["harness"] or len(set(x.casefold() for x in paths)) != len(paths):
        raise ValueError("Harness vacío o rutas duplicadas")
    if not set(t.get("recuperar", [])) <= set(t["fuentes"]):
        raise ValueError("Recuperación fuera de alcance")
    if "adaptador" in t:
        if any(re.search(r"(?i)(?:^|/)(?:node_modules|db|database|identidad|usuarios|users|clientes|keys?)(?:[./]|$)",n) for n in paths):
            raise ValueError("No incluir dependencias locales ni datos privados")
        return adaptadores.validate(t)
    command = t["comando"]
    if not re.fullmatch(r"python (?:-B [\w./-]+(?: [\w]+)*|-m pytest [\w./-]+\.py(?:::\w+){0,2})", command):
        raise ValueError("Use python -B caso.py [argumentos] o python -m pytest caso.py::test")
    entry = command.split()[2 if command.startswith("python -B") else 3].split("::")[0]
    if entry != t["harness"][0] or not entry.endswith(".py"):
        raise ValueError("El comando no corresponde al harness")


def inspect_git(p, *args, optional=False, line_endings=False, data=None):
    # No heredar GIT_DIR, índice, configuración inyectada, pagers ni helpers.
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR")
           if k in os.environ}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
               GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_ATTR_NOSYSTEM="1")
    if line_endings:
        # Consultar solo la política de fin de línea de la instalación.
        # No aplicar helpers ni configuración de usuario a inspecciones del árbol.
        del env["GIT_CONFIG_GLOBAL"],env["GIT_CONFIG_NOSYSTEM"]
    cmd = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
           "-c", "core.fsmonitor=false", "-c", "core.hooksPath="+os.devnull,
           "-c", "submodule.recurse=false", "-c", "log.showSignature=false", "-C", str(p)]
    if args[0] in ("diff","diff-tree","log"):
        args = (args[0],"--no-ext-diff","--no-textconv",*args[1:])
    if args[0] in ("status","diff"):
        endings=inspect_git(p,"config","--get-regexp",r"^core\.(autocrlf|eol)$",
                            optional=True,line_endings=True)
        for key,value in re.findall(rb"^(core\.(?:autocrlf|eol)) (true|false|input|native|lf|crlf)$",
                                    endings.stdout.lower(),re.M):
            cmd.extend(["-c",key.decode()+"="+value.decode()])
    proc = subprocess.run([*cmd,*args], env=env, input=data, stdin=subprocess.DEVNULL if data is None else None,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if proc.returncode and not (optional and proc.returncode == 1):
        raise ValueError("Inspección Git bloqueada: "+args[0])
    return proc


def git(p, *args):
    if args[0] in ("status","diff"):
        # Git puede ejecutar filtros clean/process incluso durante status.
        filters = inspect_git(p,"config","--includes","--name-only","--get-regexp",
                              r"^filter\..*\.(clean|process)$",optional=True)
        if not filters.returncode:
            raise ValueError("Filtros Git locales activos. Use una copia autorizada sin helpers")
    return inspect_git(p,*args).stdout


def check_history(p, base, head, allowed):
    """Comprobar cada salto, incluidos cambios revertidos antes del HEAD."""
    if not SHA.fullmatch(base) or not SHA.fullmatch(head):
        raise ValueError("Revisiones no válidas")
    if base == head:
        return
    span=base+".."+head
    current=head
    for line in git(p,"rev-list","--parents",span).decode().splitlines():
        pair=line.split()
        if len(pair)!=2 or pair[0]!=current:
            raise ValueError("Historia no lineal o revisión fuera de la base")
        current=pair[1]
    if current!=base:
        raise ValueError("La revisión no desciende de la base autorizada")
    touched=git(p,"log","--format=","--name-only","--no-renames","-z",span)
    paths=set(filter(None,touched.decode("utf8").split("\0")))
    if not paths or not paths<=set(allowed):
        raise ValueError("Commit con rutas fuera del plan aprobado")


def tree(p, revision, names):
    if not SHA.fullmatch(revision) or not names:
        raise ValueError("Indique revisión completa y rutas explícitas")
    paths = sorted({safe_name(n) for n in names})
    entries = {}
    for row in git(p, "ls-tree", "-z", revision, "--", *paths).split(b"\0"):
        if not row:
            continue
        header, path = row.split(b"\t", 1)
        mode, kind, oid = header.decode().split()
        if mode not in ("100644", "100755") or kind != "blob":
            raise ValueError("Git contiene un enlace o ruta no ordinaria")
        entries[path.decode()] = oid
    return {name: entries.get(name) for name in paths}


def source_file(p, name):
    path = ordinary(p, name)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return path
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("Se requiere un archivo ordinario sin enlaces físicos")
    return path


def preflight(p, names, revision=None):
    head = git(p, "rev-parse", "HEAD").decode().strip()
    revision = revision or head
    entries = tree(p, revision, names)
    result = []
    tracked = set(git(p, "ls-files", "-z", "--", *entries).decode().split("\0"))
    for name, oid in entries.items():
        f = source_file(p, name)
        state = "rastreado"
        if name not in tracked:
            proc = inspect_git(p,"check-ignore","-q","--",name,optional=True)
            if proc.returncode not in (0, 1):
                raise ValueError("No se pudo comprobar si la ruta se ignora")
            state = "ignorado" if not proc.returncode else "no_rastreado"
        result.append({"ruta": name, "en_base": bool(oid), "presente": f.is_file(), "indice": state})
    return {"baseline": revision, "head": head, "rutas": result,
            "accion": "Revisar faltantes y acordar recuperación en G1/G2. No copiar automáticamente."}


def failure(code, output):
    """Las señales de infraestructura tienen prioridad, incluso ante un assert ajeno."""
    if re.search(r"ModuleNotFoundError|ImportError|No module named", output):
        return "importacion"
    if re.search(r"(?i)error collecting|collection error|during collection|collected 0 items", output):
        return "coleccion"
    if code == 4 or re.search(r"(?i)usage: pytest|unrecognized arguments|configerror", output):
        return "configuracion"
    if code == 5 or re.search(r"(?i)no tests ran|0 passed.*skipped", output):
        return "no_ejecutado"
    if code in (2, 3, 126, 127) or re.search(r"FileNotFoundError|PermissionError|ERROR at (setup|teardown)", output):
        return "infraestructura"
    return "otro"


def declared(code, output, command, state):
    if state == "no_ejecutado":
        return "no_ejecutado"
    problem = failure(code, output)
    if problem != "otro":
        return problem
    if code == 0 and state == "cumple":
        return "aprobado"
    # Compatibilidad con la evidencia de scripts Python anteriores. Sin traza
    # completa del propio caso, un fallo declarado nunca satisface RED.
    parts = command.split()
    output = output.replace("\r\n", "\n")
    if (code == 1 and parts[:2] == ["python", "-B"] and len(parts) >= 3
            and "Traceback (most recent call last):" in output
            and re.search(r'File "(?:[^"\n]*[/\\])?' + re.escape(parts[2]) +
                          r'", line \d+, in [^\n]+\n\s+(?:if [^\n]+:\s*)?assert [^\n]+\n(?:[ ~^]+\n)?AssertionError(?::[^\n]*)?\s*\Z', output)):
        return "asercion_fallida"
    return "otro"


def observed_result(channel, code, text, root, command):
    problem = failure(code, text)
    try:
        outcome, reported, engine, observation = json.loads(channel)
        if (type(reported) is not int or reported != code or not isinstance(engine,str)
                or not re.fullmatch(r"[\w.+-]+",engine)):
            raise ValueError
        if outcome in INCIDENTS | {"no_ejecutado"}:
            return outcome,engine
        if outcome not in ("aprobado","asercion_fallida"):
            return problem,engine
        if command.startswith("python -B "):
            source=(root/command.split()[2]).read_bytes()
            lines={n.lineno for n in ast.walk(ast.parse(source)) if isinstance(n,ast.Assert)}
            if engine!="script" or type(observation) is not int or observation not in lines:
                raise ValueError
        else:
            node=command.split()[3]
            if not isinstance(observation,str) or observation.split("::")[0]!=node.split("::")[0]:
                raise ValueError
            if "::" in node and observation!=node:
                raise ValueError
        if (outcome,code) not in (("aprobado",0),("asercion_fallida",1)):
            raise ValueError
        return (problem if problem!="otro" else outcome),engine
    except (ValueError,TypeError,SyntaxError,OSError):
        return ("no_ejecutado" if problem=="otro" else problem),""


def runtime(project):
    """El ejecutable es el que inició la CLI, nunca una ruta aportada por el plan."""
    executable = Path(sys.executable).absolute()
    prefix = Path(sys.prefix).resolve()
    root = Path(project).resolve()
    if any(path.is_relative_to(root) for path in (prefix, executable, executable.resolve())):
        raise ValueError("Inicie el kit desde un Python de confianza externo al proyecto")
    with executable.open("rb") as stream:
        binary = hashlib.sha256()
        for block in iter(lambda:stream.read(1024*1024), b""):
            binary.update(block)
    return {"implementacion":sys.implementation.name, "version":sys.version.split()[0],
            "plataforma":sys.platform,"venv":sys.prefix != sys.base_prefix,
            "ejecutable_sha256":binary.hexdigest(),
            "ubicacion_sha256":fingerprint([str(executable),str(executable.resolve()),str(prefix)]),
            "supervisor_sha256":hashlib.sha256(Path(__file__).with_name("caso.py").read_bytes()).hexdigest()}


def diagnostic(text, kind, t):
    # Solo categorías fijas y nombres que ya aparecían en las rutas autorizadas.
    if kind in ("aprobado","preparado"):
        return ""
    match = re.search(r"No module named ['\"]([a-zA-Z_]\w*)",text)
    names = {Path(n).stem for n in t["harness"] + t["fuentes"]}
    names.update(part for n in t["fuentes"] for part in Path(n).parts[:-1])
    if match and match[1] in names | {"pytest"}:
        return "ModuleNotFoundError · " + match[1] + " · comprobar entorno externo y raíz de importación"
    return {"importacion":"ImportError · revisar dependencias, paquetes, fuentes y fixtures autorizados",
            "coleccion":"Colección fallida · revisar nodo, conftest y dependencias",
            "configuracion":"Configuración incompatible · revisar sintaxis y que se seleccione un único caso",
            "no_ejecutado":"Sin aserción verificable · revisar selector, omisiones y terminación",
            "asercion_fallida":"AssertionError en el caso · contrastar con el criterio",
            "timeout":"Tiempo de caso agotado · revisar presupuesto y dependencias",
            "infraestructura":"Fallo de infraestructura · revisar archivos de Git y entorno"}.get(
            kind,"Fallo no clasificado · revisión local necesaria")


def preparation(channel, code, text):
    try:
        state, reported, engine, count = json.loads(channel)
        if (not isinstance(engine,str) or not re.fullmatch(r"[\w.+-]+",engine)
                or reported != code or type(count) is not int):
            raise ValueError
        if code == 0 and state == "preparado" and count == 1:
            return "preparado",engine,count
        if code == 0:
            return "configuracion",engine,count
    except (ValueError,TypeError):
        pass
    problem = failure(code,text)
    return ("infraestructura" if problem=="otro" else problem),"",0


def file_assertion(source, line, names):
    """Asociar la línea observada a la comprobación positiva de la ruta exacta."""
    module = ast.parse(source)
    matches = [n for n in ast.walk(module) if isinstance(n, ast.Assert) and n.lineno==line]
    if len(matches)!=1:
        return None
    expr = matches[0].test
    if not (isinstance(expr, ast.Call) and not expr.args and not expr.keywords
            and isinstance(expr.func, ast.Attribute) and expr.func.attr=="is_file"):
        return None
    path = expr.func.value
    if (isinstance(path, ast.Call) and isinstance(path.func, ast.Name) and path.func.id=="Path"
            and not path.keywords and len(path.args)==1 and isinstance(path.args[0], ast.Constant)
            and path.args[0].value in names):
        return path.args[0].value
    return None


def run(p, rev, t, timeout=60, *, probe=False, alternate=None, expected_runtime=None,
        phase=None, new_files=()):
    validate_case({"estrategia":"control","red_green":False,**t})
    if "adaptador" in t:
        if alternate or new_files:
            raise ValueError("Raíz o creación incompatible con el adaptador")
        names = t["harness"]+t["fuentes"]
        if any(x["indice"]=="ignorado" for x in preflight(p,names,rev)["rutas"]):
            raise ValueError("Archivo ignorado")
    identity = runtime(p)
    if expected_runtime is not None and identity != expected_runtime:
        raise ValueError("Cambió el intérprete o el adaptador autorizado")
    if alternate is not None:
        safe_name(alternate+"/modulo.py")
        if alternate!=t.get("raiz_alternativa") or not any(
                x.startswith(alternate+"/") and x.endswith(".py") for x in t["fuentes"]):
            raise ValueError("Raíz alternativa no autorizada")
    entries = tree(p, rev, t["harness"] + t["fuentes"])
    planned = set(new_files)
    absent = planned if phase=="harness" else set()
    if planned and (phase not in ("harness","final") or not expected_runtime
                    or not planned <= set(t["fuentes"]) or t["origen"]!="nueva"
                    or t["estrategia"]!="defecto" or not t["comando"].startswith("python -B ")):
        raise ValueError("Declaración de archivos nuevos incompatible con la fase o el caso")
    for name, oid in entries.items():
        path = source_file(p, name)
        if name in absent and (oid or path.exists()):
            raise ValueError("Implementación prematura antes del RED")
        if oid and not path.is_file():
            raise ValueError("Falta un archivo versionado en la copia de trabajo")
        if planned and name not in absent and (not oid or not path.is_file()):
            raise ValueError("Falta un objeto obligatorio del caso. Revisar fuentes y fase")
    observed = None
    inputs = {}
    with tempfile.TemporaryDirectory(prefix="misav-") as tmp:
        root = Path(tmp)
        for name, oid in entries.items():
            if oid:
                f = root / name
                f.parent.mkdir(parents=True, exist_ok=True)
                raw = git(p, "cat-file", "blob", oid)
                if name in planned and not raw.strip():
                    raise ValueError("Implementación nueva vacía")
                if planned:
                    inputs[name] = hashlib.sha256(raw).digest()
                if "adaptador" in t and re.search(
                        rb"""(?i)BEGIN [A-Z ]*PRIVATE KEY|(?:password|token|api[_-]?key|secret)\s*["']?\s*[:=]|[\w.+-]+@[\w.-]+\.[a-z]{2,}|SQLite format""",raw):
                    raise ValueError("Posible secreto o identidad en las fuentes")
                f.write_bytes(raw)
        if "adaptador" in t:
            return adaptadores.execute(sys.modules[__name__],p,root,t,entries,timeout,probe)
        # Solo el intérprete actual y el caso del plan. Sin shell, PYTHONPATH,
        # plugins externos de pytest ni herencia de variables privadas.
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
        env.update(HOME=tmp, USERPROFILE=tmp, TMP=tmp, TEMP=tmp, TMPDIR=tmp,
                   PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
        if alternate:
            env["MISAV_RAIZ"] = alternate
        if probe:
            env["MISAV_COMPROBAR"] = "1"
        argv = [sys.executable, "-I", "-X", "utf8", "-B", str(Path(__file__).with_name("caso.py").resolve()),
                *t["comando"].split()[1:]]
        then = time.monotonic_ns()
        code, detail, engine, text, count = None, "infraestructura", "", "", 0
        try:
            proc = subprocess.run(argv, cwd=root, env=env, capture_output=True,
                                  stdin=subprocess.DEVNULL, timeout=timeout)
            code = proc.returncode
            # La salida sin filtrar nunca se persiste.
            text = proc.stderr.decode(errors="replace")
            if any(not source_file(root,n).is_file() or hashlib.sha256((root/n).read_bytes()).digest()!=digest
                   for n,digest in inputs.items()):
                detail = "infraestructura"
            elif probe:
                detail,engine,count = preparation(proc.stdout,code,text)
            else:
                detail,engine = observed_result(proc.stdout,code,text,root,t["comando"])
                count = int(detail in ("aprobado","asercion_fallida"))
                if absent and detail in ("asercion_fallida","aprobado"):
                    line = json.loads(proc.stdout)[3]
                    observed = file_assertion((root/t["harness"][0]).read_bytes(), line, absent)
                    if not observed or detail!="asercion_fallida":
                        detail = "otro"
        except subprocess.TimeoutExpired:
            detail = "timeout"
        except OSError:
            pass
        duration = (time.monotonic_ns() - then) // 1_000_000
        if any(ordinary(root, name).exists() for name in absent):
            detail = "infraestructura"
    if any(not oid and n not in absent for n,oid in entries.items()) and detail in (
            "asercion_fallida", "aprobado","preparado"):
        detail = "infraestructura"
    extra = {"ausencias_previstas":sorted(absent), "ruta_comprobada":observed} if planned else {}
    return {"clase": detail, "codigo_salida": code, "duracion_ms": duration,
            **extra,
            "salida_saneada": detail, "objetos": entries,
            "stderr_saneado":diagnostic(text,detail,t), "cantidad_observada":count,
            "preflight":probe,"raiz_importacion":alternate, "runtime":identity,
            "ambiente": [sys.implementation.name, sys.version.split()[0], sys.platform, engine,
                         identity["supervisor_sha256"],fingerprint([identity,alternate])]}
