"""Verificación local de casos Python en una copia mínima de objetos Git."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time

INCIDENTS = {"infraestructura", "importacion", "coleccion", "configuracion", "timeout"}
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
            or Path(name).suffix.lower() not in {".py", ".json", ".txt", ".csv", ".js", ".ts", ".java", ".go", ".rs"}
            or re.search(r"(?i)secret|password|credential|credencial|private|token|\.env|(?:^|/)env[./]|clave|passwd", name)
            or any(re.fullmatch(r"(?i)(?:con|prn|aux|nul|com[0-9]|lpt[0-9])", part.split(".")[0])
                   for part in name.split("/"))):
        raise ValueError("Ruta no admitida. Declare solo código y fixtures sintéticos")
    return name


def validate_case(t):
    if "estrategia" not in t:
        if {"harness", "fuentes", "recuperar"} & t.keys():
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
    command = t["comando"]
    if not re.fullmatch(r"python (?:-B [\w./-]+(?: [\w]+)*|-m pytest [\w./-]+\.py(?:::\w+){0,2})", command):
        raise ValueError("Use python -B caso.py [argumentos] o python -m pytest caso.py::test")
    entry = command.split()[2 if command.startswith("python -B") else 3].split("::")[0]
    if entry != t["harness"][0] or not entry.endswith(".py"):
        raise ValueError("El comando no corresponde al harness")


def git(p, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(p), *args],
                                   stderr=subprocess.DEVNULL)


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


def preflight(p, names, revision=None):
    head = git(p, "rev-parse", "HEAD").decode().strip()
    revision = revision or head
    entries = tree(p, revision, names)
    result = []
    tracked = set(git(p, "ls-files", "-z", "--", *entries).decode().split("\0"))
    for name, oid in entries.items():
        f = ordinary(p, name)
        if f.exists() and not f.is_file():
            raise ValueError("Se requiere archivo ordinario")
        state = "rastreado"
        if name not in tracked:
            proc = subprocess.run(["git", "--no-optional-locks", "-C", str(p), "check-ignore", "-q", "--", name],
                                  stderr=subprocess.DEVNULL)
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


def run(p, rev, t, timeout=60):
    entries = tree(p, rev, t["harness"] + t["fuentes"])
    for name in entries:
        ordinary(p, name)
    with tempfile.TemporaryDirectory(prefix="misav-") as tmp:
        root = Path(tmp)
        for name, oid in entries.items():
            if oid:
                f = root / name
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(git(p, "cat-file", "blob", oid))
        # Solo el intérprete actual y el caso del plan. Sin shell, PYTHONPATH,
        # plugins externos de pytest ni herencia de variables privadas.
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
        env.update(HOME=tmp, USERPROFILE=tmp, TMP=tmp, TEMP=tmp, TMPDIR=tmp,
                   PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
        argv = [sys.executable, "-I", "-X", "utf8", "-B", str(Path(__file__).with_name("caso.py").resolve()),
                *t["comando"].split()[1:]]
        then = time.monotonic_ns()
        code, detail, engine = None, "infraestructura", ""
        try:
            proc = subprocess.run(argv, cwd=root, env=env, capture_output=True,
                                  stdin=subprocess.DEVNULL, timeout=timeout)
            code = proc.returncode
            # La salida sin filtrar nunca se persiste.
            text = (proc.stdout + b"\n" + proc.stderr).decode(errors="replace")
            marker = re.search(r"\nMISAV_RESULT (\w+) ([\w.+-]+)\s*\Z", text)
            detail = failure(code, text)
            if marker:
                outcome, engine = marker.groups()
                if code == 0 and outcome == "aprobado":
                    detail = "aprobado"
                elif code == 1 and outcome == "asercion_fallida" and detail == "otro":
                    detail = outcome
                elif outcome in INCIDENTS | {"no_ejecutado"}:
                    detail = outcome
        except subprocess.TimeoutExpired:
            detail = "timeout"
        except OSError:
            pass
        duration = (time.monotonic_ns() - then) // 1_000_000
    if not all(entries.values()) and detail in ("asercion_fallida", "aprobado"):
        detail = "infraestructura"
    return {"clase": detail, "codigo_salida": code, "duracion_ms": duration,
            "salida_saneada": detail, "objetos": entries,
            "ambiente": [sys.implementation.name, sys.version.split()[0], sys.platform, engine,
                         hashlib.sha256(Path(__file__).with_name("caso.py").read_bytes()).hexdigest()]}
