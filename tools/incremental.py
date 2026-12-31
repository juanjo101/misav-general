"""Inventario incremental. Solo metadatos y fuentes Python explícitas de Git, sin importar el proyecto."""
import ast
import hashlib
from pathlib import Path
import re
import sys

if __package__:
    from . import misav as m, verificacion as v, check_expediente as ce
else:
    import misav as m
    import verificacion as v
    import check_expediente as ce

MANIFESTS = {"pyproject.toml", "requirements.txt", "requirements-dev.txt", "uv.lock", "poetry.lock",
             "Pipfile", "Pipfile.lock", "setup.cfg", "setup.py", "pytest.ini", "tox.ini", "pdm.lock"}
CLOSED = {"cerrado", "EXPORTAR"}


def visible(path):
    try:
        v.safe_name(path)
        return not set(path.casefold().split("/")) & {"venv","env","datos","backups","node_modules","__pycache__"}
    except ValueError:
        return False


def inventory(p, rev):
    result = {}
    for line in v.git(p, "ls-tree", "-r", "-z", rev).split(b"\0"):
        if not line:
            continue
        info, raw = line.split(b"\t", 1)
        path = raw.decode("utf8", "replace")
        mode, kind, oid = info.decode().split()
        if mode not in ("100644", "100755") or kind != "blob":
            continue
        if visible(path) or (Path(path).name in MANIFESTS and visible(path+".txt")):
            result[path] = oid
    return result


def modules(path, node):
    if isinstance(node, ast.Import):
        return [x.name for x in node.names]
    if not isinstance(node, ast.ImportFrom):
        return []
    parent = path.split("/")[:-node.level] if node.level else []
    name = ".".join(parent + ([node.module] if node.module else []))
    return [name] + [".".join(filter(None, [name,x.name])) for x in node.names]


def analyze(p, files, t):
    """Solo leer blobs autorizados. Sugerir otras rutas por nombre para una revisión posterior."""
    declared = set(t["harness"] + t["fuentes"])
    for path in declared:
        if not visible(path):
            raise ValueError("Declare solo módulos y fixtures sintéticos permitidos")
    candidates, unresolved, external, tests = set(), set(), set(), set()
    missing_modules = set()
    absent = declared - files.keys()
    invalid = []
    for path in sorted(declared):
        if not path.endswith(".py") or path not in files:
            continue
        v.ordinary(p, path)
        if int(v.git(p, "cat-file", "-s", files[path])) > 2_000_000:
            raise ValueError("Módulo demasiado grande para inspección estática")
        try:
            code = v.git(p, "cat-file", "blob", files[path]).decode("utf-8-sig")
            parsed = ast.parse(code)
        except (ValueError, SyntaxError, RecursionError):
            invalid.append(path)
            continue
        for folder in Path(path).parents:
            for auxiliary in ("__init__.py", "conftest.py"):
                extra = (folder/auxiliary).as_posix()
                if extra in files and (auxiliary != "conftest.py" or path in t["harness"]):
                    candidates.add(extra)
        for node in ast.walk(parsed):
            if (isinstance(node, (ast.FunctionDef,ast.AsyncFunctionDef)) and node.name.startswith("test")
                    and path in t["harness"]):
                tests.add(path+"::"+node.name)
            if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant):
                text = node.args[0].value
                if (isinstance(text,str) and visible(text)
                        and getattr(node.func,"id",None) in ("open","Path")):
                    if text in files:
                        candidates.add(text)
                    else:
                        absent.add(text)
            names = modules(path,node)
            for name in names:
                if not name or name.split(".")[0] in sys.stdlib_module_names:
                    continue
                stem = name.replace(".", "/")
                paths = {prefix + stem + suffix for prefix in ("", "src/", Path(path).parent.as_posix()+"/")
                         for suffix in (".py","/__init__.py")}
                found = paths & files.keys()
                candidates.update(found)
                if not found:
                    absent.update(guess for guess in paths if visible(guess))
                    if "." in name and visible(stem+".py"):
                        missing_modules.add(stem+".py")
                if not found and (isinstance(node, ast.Import) or name == names[0]):
                    top = name.split(".")[0]
                    if visible(top+".py"):
                        external.add(top)
    for path in absent:
        if v.ordinary(p,path).is_file():
            unresolved.add(path)
    ignored = set()
    if absent:
        # Un clon limpio pudo perder módulos por una regla sobre un directorio.
        # Preguntar solo por nombres deducidos, sin enumerar el directorio ignorado.
        names = b"".join(x.encode("utf8")+b"\0" for x in sorted(absent))
        output = v.inspect_git(p,"check-ignore","--stdin","-z",data=names,optional=True).stdout
        ignored = set(filter(None,output.decode("utf8").split("\0")))
    missing = sorted(candidates - declared)
    return {"caso": t["id"], "posibles_dependencias": missing,
            "fuera_de_git": sorted(unresolved), "ignoradas":sorted(ignored & unresolved),
            "posibles_ignoradas_ausentes":sorted(ignored - unresolved),
            "posibles_modulos_ausentes":sorted(missing_modules),
            "importaciones_por_verificar": sorted(external),
            "pruebas_detectadas": sorted(tests), "sintaxis_por_revisar": invalid,
            "fuentes_ausentes": sorted(declared - files.keys()),
            "accion": "Revisar y añadir módulos transitivos y fixtures necesarios a fuentes o harness y repetir diagnóstico."}


def case_policy(t, criterion):
    if any(k in t for k in ("python","ejecutable","interpreter","interprete","venv","env","argv","cwd")):
        raise ValueError("Use el intérprete externo de la CLI. No se admiten ejecutables ni entornos en el plan")
    amount = t.get("cantidad_esperada", 1)
    expected = amount if t.get("adaptador")=="unittest@1" else 1
    if type(amount) is not int or amount != expected:
        raise ValueError("Cada ID ejecuta exactamente un caso. Separe la suite en nodos individuales")
    selector = t["comando"].split()[3] if t["comando"].startswith("python -m pytest ") else t["harness"][0]
    if t.get("selector", selector) != selector:
        raise ValueError("Selector distinto del comando autorizado")
    if not all(isinstance(x,str) and x.strip() for x in (criterion,t["esperado"])):
        raise ValueError("Criterio o resultado vacío")
    for value in (t["esperado"], criterion):
        for count in re.findall(r"(?i)\b(\d+)\s*(?:passed|aprobadas?|aprobados?|pruebas? superadas?|tests? passed)\b",value):
            if int(count) != expected:
                raise ValueError("Selector y resultado incompatibles. Use un ID por nodo y un resultado verificable")
    alt = t.get("raiz_alternativa")
    if alt is not None and (not isinstance(alt,str) or not visible(alt+"/modulo.py")
                            or not any(n.startswith(alt+"/") and n.endswith(".py") for n in t["fuentes"])):
        raise ValueError("Raíz de importación fuera de las fuentes revisadas")


def workflow(p, rev, name):
    """Consulta independiente. Nunca añadir YAML al material de una prueba."""
    match = re.fullmatch(r"\.github/workflows/([A-Za-z0-9_-]{1,80})\.ya?ml",name)
    if not match:
        raise ValueError("Indique .github/workflows/nombre.yml o .yaml sin comodines")
    v.safe_name(match[1]+".txt")  # Nombres reservados y posibles secretos.
    path = v.source_file(p,name)
    raw = v.git(p,"ls-tree","-z",rev,"--",name)
    oid = None
    if raw:
        meta, entry = raw.rstrip(b"\0").split(b"\t",1)
        mode, kind, oid = meta.decode().split()
        if mode!="100644" or kind!="blob" or entry.decode()!=name:
            raise ValueError("Se requiere configuración ordinaria sin permisos de ejecución")
    return {"ruta":name,"revision":rev,"objeto":oid,"presente":path.is_file(),
            "estado":"solo_inventario","autoriza_cambio":False,"materializar":False,"ejecutar":False,
            "siguiente":"Solicitar revisión independiente de disparadores, permisos, acciones y secretos. "
                        "La modificación de CI queda fuera del piloto delegado."}


def creation_paths(plan):
    declarations = plan.get("archivos_nuevos", [])
    if not isinstance(declarations, list):
        raise ValueError("archivos_nuevos requiere una lista de rutas con expectativa por fase")
    paths = set()
    for row in declarations:
        if (not isinstance(row, dict) or set(row)!={"ruta","harness","final"}
                or row["harness"]!="ausente" or row["final"]!="presente"):
            raise ValueError("Para cada archivo nuevo declare ruta, harness ausente y final presente")
        name = v.safe_name(row["ruta"])
        if not visible(name) or name in paths or name not in plan.get("modificar", []):
            raise ValueError("Archivo nuevo duplicado o fuera de modificar")
        paths.add(name)
    return paths


def assert_new(p, rev, paths):
    if not paths:
        return
    if v.git(p,"rev-parse","--is-shallow-repository").strip()!=b"false":
        raise ValueError("Historial incompleto. Revisar en una copia con la historia completa")
    specs = [":(icase,literal)"+name for name in sorted(paths)]
    if v.git(p,"log","--full-history","-1","--format=%H",rev,"--",*specs):
        raise ValueError("La ruta nueva ya figura en la historia. Revisar la base o la recuperación")
    if any(v.source_file(p,name).exists() for name in paths):
        raise ValueError("Implementación nueva presente antes de la fase autorizada")


def static_plan(f, p, files, plan):
    if any(key in plan for key in ("ejecutable","python","interprete","venv","interpreter","env","argv","cwd")):
        raise ValueError("El plan no puede seleccionar el ejecutable")
    results = []
    created = creation_paths(plan)
    for t in f.validate_plan(plan,stored=True)["pruebas"]:
        if t["aplicabilidad"]=="aplica":
            case = analyze(p,files,t)
            expected = sorted(created.intersection(t["fuentes"]))
            unexplained = set(case["fuentes_ausentes"]) - set(expected) - set(t.get("recuperar",[]))
            if t["origen"]=="nueva":
                unexplained.difference_update(t["harness"])
            if expected:
                case["ausencias_previstas"] = expected
                case["accion"] = ("En el harness use assert Path('ruta').is_file() con la ruta literal. "
                                  "Cargue el módulo después. En final se exige el objeto Git y GREEN.")
            if unexplained:
                case["bloqueo_plan"] = ("Faltan rutas sin declarar. Revise recuperar o archivos_nuevos para "
                                        "implementaciones posteriores al harness: " + ", ".join(sorted(unexplained)))
            try:
                case_policy(t, f.criterion(plan,t))
            except ValueError as error:
                # El inventario admite examinar un plan rechazado. Proponer y G3 exigen validación estricta.
                case["bloqueo_plan"] = str(error)
            results.append(case)
    return results


def history(d):
    header = ce.local_json(d,"metadata.json",dict)
    if header.get("id") != d.name:
        raise ValueError("ID de expediente anterior incorrecto")
    fields = ("metadata.json","control-cambio.json","plan-verificacion.json","evidencias.json",
              "flujo.json","delegacion.json","autorizacion.json","perfil.json","revocado.json")
    hashes = {name:m.digest(d/name) for name in fields if v.source_file(d,name).is_file()}
    mode = "delegacion.json" if "delegacion.json" in hashes else "flujo.json" if "flujo.json" in hashes else None
    state = ce.local_json(d,mode,dict) if mode else {}
    snapshot = state.get("snapshot",{})
    step = state.get("fase","manual")
    last_gate = next((gate for gate in ("G5","G4","G3","G2","G1")
                      if gate in state.get("controles",{})), None)
    if mode=="flujo.json":
        step = "denegado" if state.get("denegado") else "tradicional"
        last_gate = next((event["paso"] for event in reversed(state["eventos"])
                          if event.get("paso") in ("G1","G2","G3","G4","G5")), None)
    if mode=="delegacion.json" and "revocado.json" in hashes:
        step = "revocado"
    return {"id":d.name,"creado":header["creado"],"version":header["version_marco"],
            "revision":snapshot.get("head"),"rama":snapshot.get("rama"),"estado":step,
            "ultimo_control_registrado":last_gate,
            "incidencias":len(state.get("incidencias",[])), "tipo":mode, "huellas":hashes}


def origin(f,p,name):
    folder = m.dossier(p,name)
    data = history(folder)
    if data["tipo"] == "delegacion.json":
        if __package__:
            from . import delegado
        else:
            import delegado
        state, auth = delegado.checked(f,folder,name)
        allowed = sorted({n for field in ("modificar","recuperar","harness_nuevo") for n in auth["rutas"][field]})
    elif data["tipo"] == "flujo.json":
        _, state = f.locate(p,name)
        f.guard(p,folder,state,historical=True)
        data["estado"] = "denegado" if state.get("denegado") else f.next_step(state)
        allowed = []
    else:
        raise ValueError("Origen sin revisión verificable. Preservar y revisar por separado")
    data["rutas_anteriores"] = allowed
    return data


def delta(p,previous,rev):
    start = previous["revision"]
    if not start or not v.SHA.fullmatch(start):
        raise ValueError("Falta la revisión del antecedente")
    v.git(p,"merge-base","--is-ancestor",start,rev)
    span = start+".."+rev
    commits = v.git(p,"rev-list","--reverse",span).decode().splitlines()
    raw = v.git(p,"log","-m","--format=","--name-only","-z","--no-renames",span)
    changed = set(filter(None,raw.decode("utf8","replace").split("\0")))
    shown = sorted(x for x in changed if visible(x))
    return {"commits_posteriores":commits,"rutas":shown,"otras_rutas":len(changed)-len(shown),
            "huella_rutas":hashlib.sha256(raw).hexdigest(),
            "excede_alcance_anterior":bool(changed - set(previous["rutas_anteriores"]))}


def adoption(f,p,snap,plan=None):
    root = v.ordinary(p,".misav/expedientes")
    prior = []
    if root.is_dir():
        for d in root.iterdir():
            if v.is_link(d):
                raise ValueError("Expediente enlazado. Inspeccionar la copia")
            if d.is_dir() and m.ID_RE.fullmatch(d.name) and v.ordinary(d,"metadata.json").is_file():
                prior.append(history(d))
    prior.sort(key=lambda item:(item["creado"],item["id"]))
    link = plan.get("continuacion") if plan else None
    installed = v.ordinary(p,".misav/marco.json")
    result = {"incorporado":installed.is_file(),
              "version_instalada":ce.local_json(installed.parent,installed.name,dict).get("version_marco")
                                   if installed.is_file() else None,
              "version_kit":m.VERSION, "expedientes":len(prior),
              "ultimo":prior[-1] if prior else None, "hereda_autorizacion":False}
    if link is not None:
        if (not isinstance(link,dict) or set(link)!={"origen","motivo","impacto"}
                or not ce.filled(link["motivo"]) or not isinstance(link["impacto"],list)
                or not link["impacto"] or not set(link["impacto"]) <= {
                    t["id"] for t in plan["pruebas"] if t["aplicabilidad"]=="aplica"}):
            raise ValueError("La continuación requiere origen, motivo e IDs de pruebas aplicables de impacto")
        selected = origin(f,p,m.ident(link["origen"]))
    elif prior and prior[-1]["tipo"]:
        selected = origin(f,p,prior[-1]["id"])
    else:
        return result
    if prior and selected["id"]==prior[-1]["id"]:
        result["ultimo"] = selected
    result["origen"] = selected
    result["cambios"] = delta(p,selected,snap["head"])
    result["requiere_enlace"] = bool(result["cambios"]["commits_posteriores"] or
                                     selected["incidencias"] or selected["estado"] in CLOSED | {"denegado","revocado"})
    return result


def diagnose(f,p,plan=None,base=None):
    snap = base or f.snapshot(p)
    files = inventory(p,snap["head"])
    tests = sorted(path for path in files if path.endswith(".py") and
                   (Path(path).name.startswith("test_") or path.endswith("_test.py")))
    tracked = {path:oid for path,oid in files.items() if Path(path).name in MANIFESTS}
    dirty = v.git(p,"status","--porcelain=v1","--no-renames","--untracked-files=all","-z",
                  "--",".",":(exclude).misav",":(exclude).misav/**")
    names = [(item[:2],item[3:].decode("utf8","replace")) for item in dirty.split(b"\0") if item]
    cases = static_plan(f,p,files,plan) if plan else []
    local = []
    for folder in (".venv","venv"):
        path = p/folder
        if not v.is_link(path) and path.is_dir() and not v.is_link(path/"pyvenv.cfg") and (path/"pyvenv.cfg").is_file():
            local.append(folder)
    warnings = [x["caso"] for x in cases if x.get("bloqueo_plan") or x["fuera_de_git"]
                or x["posibles_ignoradas_ausentes"] or x["posibles_dependencias"] or x["sintaxis_por_revisar"]]
    return {"base":snap, "adopcion":adoption(f,p,snap,plan), "entorno":v.runtime(p),
            "entornos_locales_no_activados":local, "manifiestos_git":tracked, "suite_detectada":tests,
            "cambios_pendientes":[name for _,name in names if visible(name)],
            "no_rastreados":[name for status,name in names if status==b"??" and visible(name)],
            "analisis":cases, "revisar_casos":warnings, "pruebas_ejecutadas":0,
            "siguiente":("Preservar cambios. Acordar una copia y base Git con las rutas revisadas." if snap["dirty"]
                         else "Revisar selectores y dependencias indicados y repetir el diagnóstico." if warnings
                         else "Diseñar harness sintético y versionarlo por separado tras G2." if not tests
                         else "Revisar módulos, fixtures, perfil e impacto antes de piloto-proponer.")}
