"""Contratos v1 del coordinador tradicional. No proporciona aislamiento."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
UNIT = "unittest@1"
NODE = "node-test@1"
QUALITY = {"npm-lint@1": "lint", "npm-build@1": "build"}
EXTERNAL = "externo@1"
LIMIT = 65536


def digest(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
        return h.hexdigest()


def validate(t):
    key = t["adaptador"]
    entry = t["harness"][0]
    command = t["comando"]
    count = t.get("cantidad_esperada", 1)
    if (not isinstance(key, str) or type(count) is not int or not 1 <= count <= 1000
            or key in QUALITY and "cantidad_esperada" in t
            or count != 1 and (t["red_green"] or key != UNIT)
            or "raiz_alternativa" in t or not isinstance(command, str)):
        raise ValueError("Adaptador, cantidad o raíz incompatible")
    if "lock_sha256" in t and (key not in QUALITY or not re.fullmatch("[0-9a-f]{64}",str(t["lock_sha256"]))
                                or t.get("autorizar_ci_offline") is not True):
        raise ValueError("Falta autorización explícita para reconstruir dependencias sin red")
    if key == EXTERNAL:
        if (t["estrategia"] != "control" or not re.fullmatch(
                r"(?:python -m |externo )[A-Za-z][A-Za-z0-9_.-]{0,80}", command)
                or not re.fullmatch("[0-9a-f]{64}", str(t.get("informe_sha256","")))):
            raise ValueError("Declare lanzador y SHA del informe externo sin cobertura")
        return
    if key not in (UNIT,NODE,*QUALITY):
        raise ValueError("Adaptador desconocido. Use externo@1 como declaración")
    if t.get("revision_aislamiento_scripts_lock") is not True or not re.fullmatch(
            "[0-9a-f]{64}", str(t.get("runtime_sha256",""))):
        raise ValueError("Falta revisión externa de aislamiento, scripts, lock o runtime")
    if key == UNIT:
        match = re.fullmatch(r"python -m unittest ([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)", command)
        module = entry[:-3].replace("/", ".")
        if entry.endswith(".py") and match and (match[1] == module or match[1].startswith(module+".")):
            return
    elif key == NODE:
        if entry.endswith((".js",".mjs",".cjs")) and command == "node --test "+entry:
            return
    elif key in QUALITY:
        if (command == "npm run "+QUALITY[key] and t["estrategia"] == "control"
                and t["tipo"] in ("regresion","seguridad","integracion")
                and {"package.json","package-lock.json"} <= set(t["harness"])):
            return
    raise ValueError("Comando o categoría incompatible con adaptador")


def resolve(project, key, v):
    windows = os.name == "nt"
    root = Path(project).resolve()
    if HERE.is_relative_to(root):
        raise ValueError("Use kit externo")
    files = [Path(__file__), HERE/"verificacion.py"]
    if windows:
        files.append(HERE/"proceso_windows.py")
    identity = v.runtime(project)
    if key == UNIT:
        files.append(HERE/"unidad.py")
        argv = [sys.executable, "-I", "-B", "-S", str(files[-1])]
    else:
        node = Path(os.environ.get("MISAV_NODE", "/usr/bin/node"))
        if (os.pathsep in str(node.resolve()) or not node.is_absolute() or node.name.lower() != ("node.exe" if windows else "node") or not node.is_file()
                or node.resolve().is_relative_to(root) or node.is_relative_to(root)):
            raise ValueError("Falta Node externo de confianza. Configure MISAV_NODE absoluto")
        if windows and (not re.fullmatch("[A-Za-z]:",node.drive)
                        or any(v.is_link(path) for path in (node,*node.parents))):
            raise ValueError("Node requiere un volumen local sin enlaces ni reparse points")
        node = node.resolve()
        try:
            version = subprocess.check_output([str(node),"--version"], cwd=HERE,
                env=system_env(), timeout=5, stderr=subprocess.DEVNULL).decode().strip()
        except (OSError,subprocess.SubprocessError,UnicodeError):
            raise ValueError("Node externo no disponible") from None
        if not re.fullmatch(r"v(?:2[4-9]|[3-9]\d)\.\d+\.\d+",version):
            raise ValueError("Se requiere Node 24 o superior")
        identity["node"] = version
        files.append(node)
        argv = [str(node)]
        if key in QUALITY:
            npm = (node.parent if windows else node.parent.parent/"lib")/"node_modules/npm"
            cli = npm/"bin/npm-cli.js"
            manifest = npm/"package.json"
            if any(not x.is_file() or x.resolve().is_relative_to(root) for x in (cli,manifest)):
                raise ValueError("Falta npm externo junto a Node")
            if windows:
                for path in (cli,manifest):
                    v.ordinary(node.parent,path)
            version = json.loads(manifest.read_bytes())["version"]
            if not re.fullmatch(r"\d+\.\d+\.\d+",version):
                raise ValueError("Versión npm inválida")
            identity["npm"] = version
            files.extend([cli,manifest,Path(system_env()["COMSPEC"] if windows else "/bin/sh")])
            argv += [str(cli),"run",QUALITY[key]]
        else:
            files.append(HERE/"nodos.cjs")
            argv.append(str(files[-1]))
    identity.update(adaptador=key, archivos=[digest(x) for x in files],
                    rutas_sha256=v.fingerprint(argv))
    return argv, identity


def system_env():
    if os.name != "nt":
        return {}
    import ctypes
    buffer = ctypes.create_unicode_buffer(32768)
    if not ctypes.windll.kernel32.GetSystemDirectoryW(buffer,len(buffer)):
        raise ValueError("Directorio de sistema no disponible")
    system = Path(buffer.value)
    return dict(SystemRoot=str(system.parent),COMSPEC=str(system/"cmd.exe"),PATH=str(system))


def bounded(argv, root, env, timeout):
    if timeout <= 0:
        return None,None,"timeout"
    if os.name == "nt":
        if __package__:
            from . import proceso_windows
        else:
            import proceso_windows
        return proceso_windows.bounded(argv,root,env,timeout,LIMIT)
    end = time.monotonic()+timeout
    with subprocess.Popen(argv,cwd=root,env=env,start_new_session=True,
                          stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as proc, selectors.DefaultSelector() as sel:
        sel.register(proc.stdout,selectors.EVENT_READ)
        sel.register(proc.stderr,selectors.EVENT_READ)
        output = bytearray()
        remaining = LIMIT
        try:
            while sel.get_map():
                if time.monotonic() >= end:
                    return None, None, "timeout"
                for item,_ in sel.select(max(0,end-time.monotonic())):
                    chunk = os.read(item.fd,8192)
                    remaining -= len(chunk)
                    if remaining < 0:
                        return None, None, "limite_salida"
                    if not chunk:
                        sel.unregister(item.fd)
                    elif item.fileobj is proc.stdout:
                        output.extend(chunk)
            return proc.wait(timeout=max(0,end-time.monotonic())), output, None
        except subprocess.TimeoutExpired:
            return None, None, "timeout"
        finally:
            try:
                os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass


def classify(key, code, output):
    if key in QUALITY:
        return ("aprobado" if code == 0 else "fallo_"+QUALITY[key]), 0
    try:
        kind, n = json.loads(output)
        if (type(n) is int and n >= 0 and kind in ("aprobado","asercion_fallida",
                "infraestructura","importacion","coleccion","omitido","sin_pruebas","limite_salida")
                and code == int(kind != "aprobado")):
            return kind,n
    except (TypeError,ValueError,RecursionError):
        pass
    return "infraestructura",0


def offline_cache(v, project, root, t, pkg, lock):
    """Solo tarballs revisados. Nunca montar node_modules o la caché de usuario."""
    key = t["adaptador"]
    allowed = {"npm-build@1":"node node_modules/vite/bin/vite.js build",
               "npm-lint@1":"node node_modules/eslint/bin/eslint.js src"}
    if (pkg.get("scripts",{}).get(QUALITY[key]) != allowed[key]
            or lock.get("lockfileVersion") != 3
            or digest(root/"package-lock.json") != t["lock_sha256"]
            or set(pkg)-{"name","private","version","type","scripts","dependencies","devDependencies"}
            or not pkg.get("private")):
        raise ValueError("Revise manifiesto privado, script y lock autorizado")
    packages = lock["packages"]
    for group in ("dependencies","devDependencies"):
        deps = pkg.get(group,{})
        if deps != packages[""].get(group,{}) or any(
                not re.fullmatch(r"\d+\.\d+\.\d+",version) for version in deps.values()):
            raise ValueError("Fije dependencias exactas en ambos manifiestos")
    cache = Path(os.environ.get("MISAV_NPM_CACHE",""))
    if (not cache.is_absolute() or not cache.is_dir()
            or cache.resolve().is_relative_to(Path(project).resolve())
            or any(v.is_link(x) for x in (cache,*cache.parents))):
        raise ValueError("Se requiere una caché dedicada y externa sin enlaces")
    for name, item in packages.items():
        if not name:
            continue
        if (not re.fullmatch(r"(?:node_modules/(?:@[\w.-]+/)?[\w.-]+/?)+",name)
                or ".." in item.get("resolved","").split("/")
                or ".." in name.split("/") or "." in name.split("/") or item.get("link")
                or not re.fullmatch(r"https://registry\.npmjs\.org/[\w@./+-]+\.tgz",item.get("resolved",""))
                or not re.fullmatch(r"sha512-[A-Za-z0-9+/]{86}==",item.get("integrity",""))):
            raise ValueError("Solo paquetes oficiales npm con SHA-512")
        sha = base64.b64decode(item["integrity"][7:],validate=True).hex()
        relative = "_cacache/content-v2/sha512/"+sha[:2]+"/"+sha[2:4]+"/"+sha[4:]
        source = v.source_file(cache,relative)
        if not source.exists() and item.get("optional"):
            continue
        if not source.is_file() or source.stat().st_size > 64000000:
            raise ValueError("Dependencia ausente o excesiva en caché")
        data = source.read_bytes()
        if hashlib.sha512(data).hexdigest() != sha:
            raise ValueError("Integridad de dependencia incorrecta")
        target = root/".cache"/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)


def execute(v,p,root,t,entries,timeout,probe=False):
    key = t["adaptador"]
    if key == EXTERNAL:
        raise ValueError("Informe declarado no verificado. Se requiere otro adaptador para G3")
    argv, identity = resolve(p,key,v)
    if v.fingerprint(identity) != t["runtime_sha256"]:
        raise ValueError("Cambió el runtime aprobado")
    if key in (UNIT,NODE):
        argv.append(t["comando"].split()[-1])
    policy = dict(timeout=timeout, limite=LIMIT, cwd=".", red="denegada externa declarada",
                  argv_sha256=v.fingerprint(argv), adaptador=key)
    env = dict(HOME=str(root),TMPDIR=str(root),PATH="/usr/bin:/bin")
    env.update(system_env())
    if os.name == "nt":
        env.update(TEMP=str(root),TMP=str(root),USERPROFILE=str(root))
    if key in QUALITY:
        env.update(PATH=str(Path(argv[0]).parent)+os.pathsep+env["PATH"],npm_config_offline="true",
                   npm_config_ignore_scripts="true",npm_config_logs_max="0",npm_config_audit="false")
    kind, code, count = "archivo_ausente", None, 0
    start = time.monotonic()
    hashes = {n:digest(root/n) for n,oid in entries.items() if oid}
    if all(entries.values()):
        ready = True
        if key in QUALITY:
            pkg,lock = (json.loads((root/n).read_bytes()) for n in ("package.json","package-lock.json"))
            script = pkg.get("scripts",{}).get(QUALITY[key],"")
            if "lock_sha256" in t:
                offline_cache(v,p,root,t,pkg,lock)
                install = [*argv[:2],"ci","--offline","--ignore-scripts","--no-bin-links","--no-audit","--no-fund"]
                policy.update(ci_sha256=v.fingerprint(install),lock_sha256=t["lock_sha256"])
                env["npm_config_cache"] = str(root/".cache")
                if not probe:
                    code,_,error = bounded(install,root,env,max(0,timeout-(time.monotonic()-start)))
                    if error or code:
                        ready = False
                        kind = error or "dependencias"
            elif (not re.fullmatch(r"node [A-Za-z0-9_/.-]+\.(?:c|m)?js",script)
                    or script[5:] not in entries or script[5:].startswith("-")
                    or lock.get("lockfileVersion") != 3 or set(lock.get("packages",{})) != {""}
                    or any(pkg.get(k) for k in ("dependencies","devDependencies","workspaces",
                                                  "optionalDependencies","peerDependencies"))):
                raise ValueError("Revise script node explícito y lock v3 sin dependencias")
        if probe:
            # Validación estática de objetos y contrato. No contar como ejecución.
            kind,code = "preparado",0
        elif ready:
            code,output,error = bounded(argv,root,env,max(0,timeout-(time.monotonic()-start)))
            kind,count = (error,0) if error else classify(key,code,output)
        if kind in ("aprobado","asercion_fallida") and count != expected(t):
            kind = "coleccion"
        if any(not v.source_file(root,n).is_file() or digest(root/n)!=h for n,h in hashes.items()):
            kind = "infraestructura"
    return dict(clase=kind,codigo_salida=code,duracion_ms=int((time.monotonic()-start)*1000),
                salida_saneada=kind,stderr_saneado="",objetos=entries,fuentes_sha256=hashes,
                cantidad_observada=count,preflight=probe,raiz_importacion=None,runtime=identity,
                politica=policy,politica_sha256=v.fingerprint(policy),
                ambiente=[key,v.fingerprint(identity),v.fingerprint(policy)])


def expected(t):
    return 0 if t.get("adaptador") in QUALITY else t.get("cantidad_esperada",1)


if __name__ == "__main__":
    import verificacion
    parser = argparse.ArgumentParser()
    parser.add_argument("--proyecto", required=True)
    parser.add_argument("adaptador", choices=[UNIT,NODE,*QUALITY])
    args = parser.parse_args()
    try:
        print(verificacion.fingerprint(resolve(args.proyecto,args.adaptador,verificacion)[1]))
    except (ValueError,OSError,subprocess.SubprocessError):
        parser.error("Revise kit externo, Python y MISAV_NODE (Node 24+, npm junto a Node)")
