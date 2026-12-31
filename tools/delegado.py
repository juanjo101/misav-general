"""Piloto delegado para adopción en proyectos existentes. Nunca despliega ni firma."""
import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

if __package__:
    from . import misav as m, verificacion as v, check_expediente as ce, acta_delegada, incremental
else:
    import misav as m
    import verificacion as v
    import check_expediente as ce
    import acta_delegada
    import incremental

OBSERVED = {"aprobado", "asercion_fallida"}
ACTIONS = ["diagnostico", "preflight_ejecutable", "reintento_raiz_declarada", "baseline", "recuperacion", "harness_revisado", "cambio_local",
           "commit_local", "matriz_final", "reconciliar_e6", "actas_locales"]
FORBIDDEN = ["red", "produccion", "datos_reales", "BD_real", "dependencias_nuevas", "push",
             "publicacion", "despliegue", "firma", "investigacion", "F0-F7", "envio"]
GATES = {"G1": "alcance e inventario", "G2": "plan y autorización local",
         "G3": "matriz final verificada", "G4": "entrega interna sin despliegue",
         "G5": "cierre técnico local"}


def now():
    return datetime.now(timezone.utc)


def instant(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.utcoffset() is None:
        raise ValueError("Fecha sin zona horaria")
    return dt.astimezone(timezone.utc)


def document(file):
    path = Path(file).absolute()
    v.source_file(Path(path.anchor), path)
    if path.suffix.lower() != ".json" or not path.is_file():
        raise ValueError("Se requiere documento JSON ordinario saneado")
    v.safe_name(path.name)
    raw = path.read_bytes()
    return raw, json.loads(raw.decode("utf8"))


def applicable(plan):
    return [t for t in plan["pruebas"] if t["aplicabilidad"] == "aplica"]


def verify_index(p, paths):
    tracked = v.git(p,"ls-files","-v","-z","--",*sorted(paths))
    if any(row and not row.startswith(b"H ") for row in tracked.split(b"\0")):
        raise ValueError("Índice con rutas no verificables. Revisar archivos omitidos o marcados sin cambios")


def inventory(p, plan, head):
    inv = plan.get("inventario", {})
    if (inv.get("tipo") != "existente" or
            not all(ce.filled(inv.get(k)) for k in ("arquitectura", "funcionalidades", "diagnostico"))):
        raise ValueError("Solo proyecto existente con diagnóstico, arquitectura y funcionalidades")
    cases = applicable(plan)
    for t in cases:
        if t.get("adaptador")==v.adaptadores.EXTERNAL:
            raise ValueError("Un informe externo no puede cerrar el piloto delegado")
        if "adaptador" in t and v.fingerprint(v.adaptadores.resolve(p,t["adaptador"],v)[1])!=t["runtime_sha256"]:
            raise ValueError("Runtime del adaptador distinto del plan")
    if "configuraciones" in plan or "workflows" in plan:
        raise ValueError("Los flujos CI requieren revisión independiente. Use piloto-diagnostico --workflow")
    sources = {n for t in cases for n in t["fuentes"]}
    harness = {n for t in cases for n in t["harness"]}
    new = {n for t in cases if t["origen"] == "nueva" for n in t["harness"]}
    recovery = {n for t in cases for n in t.get("recuperar", [])}
    existing = inv.get("codigo_existente")
    edits = plan.get("modificar")
    if not isinstance(existing, list) or not existing or not isinstance(edits, list):
        raise ValueError("Indique código existente y rutas concretas a modificar")
    for n in existing + edits:
        v.safe_name(n)
    if (not set(edits) <= sources or harness & (sources | set(existing))
            or any(n in new for t in cases if t["origen"] == "existente" for n in t["harness"])
            or any(t.get("recuperar") for t in cases if t["origen"] == "nueva")):
        raise ValueError("Separe código, recuperación de casos existentes y harness")
    paths = sources | harness | set(existing)
    if len({n.casefold() for n in paths}) != len(paths):
        raise ValueError("Rutas ambiguas entre plataformas")
    entries = v.tree(p, head, paths)
    created = incremental.creation_paths(plan)
    if (not created <= sources or created & (recovery | harness | set(existing))
            or any(created.intersection(t["fuentes"]) and (
                t["origen"]!="nueva" or t["estrategia"]!="defecto" or
                not t["comando"].startswith("python -B ")) for t in cases)):
        raise ValueError("Los archivos nuevos requieren fuentes de un script nuevo de defecto, sin recuperación")
    undeclared = {n for n in sources if not entries[n]} - recovery - created
    if undeclared:
        raise ValueError("Fuente ausente sin declarar en recuperar o archivos_nuevos. Consulte piloto-diagnostico")
    incremental.assert_new(p,head,created)
    if created:
        verify_index(p,paths)
    for n in existing:
        if (not entries[n] or Path(n).suffix.lower() not in {".py", ".js", ".jsx", ".tsx", ".mjs", ".cjs", ".ts", ".java", ".go", ".rs"}
                or not v.git(p, "cat-file", "blob", entries[n]).strip()):
            raise ValueError("Baseline sin código existente válido. Use el flujo tradicional")
    if any(not entries[n] for n in harness - new) or any(entries[n] for n in new | recovery):
        raise ValueError("Origen del harness o rutas de recuperación incompatibles con la base")
    check = v.preflight(p, sorted(paths), head)
    if any(r["presente"] != r["en_base"] or r["indice"] == "ignorado" for r in check["rutas"]):
        raise ValueError("Un archivo difiere de Git o está ignorado. Revise la copia")
    if any(t["red_green"] for t in cases) and not edits:
        raise ValueError("Defecto sin rutas para corregir. Revisar plan")
    return {**({"archivos_nuevos":sorted(created)} if created else {}),
            "modificar": sorted(set(edits)), "recuperar": sorted(recovery),
            "harness_nuevo": sorted(new), "objetos": entries, "diagnostico": check["rutas"]}


def proposal(f, p, c, raw, plan, risk, mode, expiry, budget, limit):
    if risk not in ("R1", "R2") or mode not in ("real", "simulado"):
        raise ValueError("Piloto local limitado a R1/R2")
    if (type(budget) != int or type(limit) != int or not 0 < limit <= budget
            or instant(expiry) <= now()):
        raise ValueError("Plazos vencidos o inválidos")
    base = f.snapshot(p)
    if (base["dirty"] or not base["rama"].startswith("refs/heads/")
            or base["rama"].lower() in {"refs/heads/main", "refs/heads/master"}):
        raise ValueError("Use copia aislada limpia con rama local de trabajo")
    scope = inventory(p, f.validate_plan(plan), base["head"])
    diagnosis = incremental.diagnose(f,p,plan,base)
    history = diagnosis["adopcion"]
    if history.get("requiere_enlace") and not plan.get("continuacion"):
        raise ValueError("Indique continuacion con origen, motivo y pruebas de impacto para el nuevo alcance")
    if any(case["fuera_de_git"] for case in diagnosis["analisis"]):
        raise ValueError("Fuentes fuera de Git. Consulte piloto-diagnostico y acuerde una base reproducible")
    profile = m.perfiles.resolve(plan.get("contexto_normativo"), risk)
    if "justificacion_contexto" in plan and not ce.filled(plan["justificacion_contexto"]):
        raise ValueError("Indique el fundamento de la clasificación en texto")
    ctx = profile["contexto"]
    diagnosis["perfil_pendiente"] = (not ctx["jurisdicciones"] or not plan.get("justificacion_contexto")
                                     or any(ctx[k]=="desconocido" for k in m.perfiles.FIELDS))
    creation = bool(scope.get("archivos_nuevos"))
    return {"perfil_normativo": profile, "perfil_sha256": m.perfiles.digest(profile),
            "preflight_estatico": diagnosis,
            "modalidad": "delegado-existente-v3" if creation else "delegado-existente-v2",
            "cambio": c, "modo": mode, "riesgo": risk,
            "base": base, "ambiente": "local aislado declarado, datos sintéticos",
            "interprete": [sys.implementation.name, sys.version.split()[0], sys.platform],
            "extras_detectados": {pkg: importlib.util.find_spec(pkg) is not None
                                  for pkg in ("pytest", "reportlab")},
            "plan": plan, "plan_sha256": hashlib.sha256(raw).hexdigest(), "rutas": scope,
            "acciones": ACTIONS + (["crear_despues_del_red"] if creation else []),
            "prohibido": FORBIDDEN, "vence": expiry,
            "limite_segundos": budget, "segundos_caso": limit}


def persist(d, s):
    s["sello"] = seal(d, s)
    m.write(d / "delegacion.json", s)


def seal(d, s):
    return v.fingerprint([{k: x for k, x in s.items() if k != "sello"},
                          [m.digest(v.source_file(d, n)) for n in
                           ("evidencias.json", "metadata.json", "autorizacion.json", "plan-verificacion.json")]])


def technical(s, *gates):
    for gate in gates:
        s["controles"][gate] = {"estado": "superado_tecnico", "fecha": m.now(), "control": GATES[gate],
                                "revision": s["snapshot"]["head"], "fuente": s["autorizacion_sha256"]}


def authorize(f, p, c, opts):
    raw, plan = document(opts.plan)
    original, decision = document(opts.archivo)
    if (set(decision) != {"propuesta", "decision", "rol", "fecha", "aislamiento_declarado"}
            or not ce.filled(decision["rol"]) or decision["aislamiento_declarado"] is not True):
        raise ValueError("Falta decisión específica, rol o declaración de aislamiento")
    a = decision["propuesta"]
    simulated = a["modo"] == "simulado"
    if ((simulated and (not opts.simulacion or decision["decision"] != "simulacion"))
            or (not simulated and (not opts.confirmar_humano or decision["decision"] != "autorizado"))):
        raise ValueError("Falta autorización explícita o modo incompatible")
    expected = proposal(f, p, c, raw, plan, a["riesgo"], a["modo"], a["vence"],
                        a["limite_segundos"], a["segundos_caso"])
    if v.fingerprint(expected) != v.fingerprint(a):
        raise ValueError("Propuesta, plan, revisión o alcance diferentes. Revisar de nuevo")
    if not simulated and expected["preflight_estatico"]["perfil_pendiente"]:
        raise ValueError("Justificar jurisdicciones, sector, uso, incidencia, impacto y datos antes de autorizar")
    date = instant(decision["fecha"])
    end = min(instant(a["vence"]), date + timedelta(seconds=a["limite_segundos"]))
    if not date <= now() < end:
        raise ValueError("Autorización futura o vencida")
    root = v.ordinary(p, ".misav")
    if not root.exists():
        shutil.copytree(m.ROOT / "proyecto-base" / ".misav", root)
    v.ordinary(p, Path(".misav") / "expedientes" / c)
    v.ordinary(root, "plantillas/etapas")
    d = m.create(p, c, plan["alcance"], a["riesgo"], decision["rol"], a["modo"],
                 plan.get("contexto_normativo"))
    for filename, data in (("plan-verificacion.json", raw), ("autorizacion.json", original)):
        with (d / filename).open("xb") as stream:
            stream.write(data)
    cur = f.snapshot(p)
    if any(cur[k] != val for k, val in a["base"].items() if k != "reglas") or any(
            cur["reglas"].get(k) != val for k, val in a["base"]["reglas"].items()):
        raise ValueError("Deriva antes de G2. Conservar expediente y revisar")
    s = dict(esquema=2, cambio=c, modo=a["modo"], riesgo=a["riesgo"], baseline=cur,
             snapshot=cur, plan_sha256=a["plan_sha256"], autorizacion_sha256=m.digest(d/"autorizacion.json"),
             hasta=end.isoformat(), eventos=[], diagnosticos=[], incidencias=[], controles={}, fase="baseline",
             accion="Ejecutar piloto-lote sobre la base intacta")
    active(d, s)
    verify_scope(f, p, a)
    technical(s, "G1", "G2")
    persist(d, s)
    return acta_delegada.emit(f, d, s)


def active(d, s):
    if v.ordinary(d, "revocado.json").exists():
        raise ValueError("Autorización revocada")
    remaining = (instant(s["hasta"]) - now()).total_seconds()
    if remaining <= 0:
        raise ValueError("Autorización vencida")
    return remaining


def checked(f, d, c):
    for name in ("delegacion.json", "evidencias", "artefactos", "metadata.json", "evidencias.json",
                 "autorizacion.json", "plan-verificacion.json"):
        v.ordinary(d, name)
    s = ce.local_json(d, "delegacion.json", dict)
    if s["cambio"] != c or s["sello"] != seal(d, s):
        raise ValueError("Expediente, decisión, plan o manifiesto alterado")
    a = ce.local_json(d, "autorizacion.json", dict)["propuesta"]
    bound = m.perfiles.verified(d)
    if bound != a.get("perfil_normativo") or (bound and a.get("perfil_sha256") != m.perfiles.digest(bound)):
        raise ValueError("Perfil diferente de la propuesta autorizada")
    if (a["cambio"] != c or a["riesgo"] not in ("R1", "R2") or f.load_plan(d, s) != a["plan"]
            or m.digest(d / "autorizacion.json") != s["autorizacion_sha256"]
            or s["controles"]["G2"]["fuente"] != s["autorizacion_sha256"]):
        raise ValueError("Ámbito o G2 inconsistente")
    if ce.local_json(d, "evidencias.json", list) or any("ev" in e for e in s["eventos"]):
        rows, errors = ce.manifest_index(d, ce.local_json(d, "metadata.json", dict))
        if errors or list(rows) != [e["ev"] for e in s["eventos"] if "ev" in e]:
            raise ValueError("Evidencia alterada o registro incompleto")
    return s, a


def verify_scope(f,p,a):
    before = a.get("preflight_estatico")
    if not before or before["entorno"] != v.runtime(p):
        raise ValueError("Entorno sin huella comparable. Usar el intérprete autorizado o abrir otro expediente")
    prior = before["adopcion"].get("origen")
    if prior and prior != incremental.origin(f,p,prior["id"]):
        raise ValueError("Cambió el expediente anterior. Preservar ambos y revisar la procedencia")
    if a.get("modalidad")=="delegado-existente-v3":
        paths = incremental.creation_paths(a["plan"])
        if (not paths or sorted(paths)!=a["rutas"].get("archivos_nuevos")
                or "crear_despues_del_red" not in a["acciones"]
                or any(a["rutas"]["objetos"][n] is not None for n in paths)):
            raise ValueError("Alcance de creación no autorizado")


def creations(a):
    # Un campo libre de una decisión antigua nunca amplía su alcance.
    if a.get("modalidad")=="delegado-existente-v3":
        return set(a["rutas"]["archivos_nuevos"])
    return set()


def inspect(f, p, d, s, a):
    if s["fase"] != "cerrado":
        active(d, s)
    if a.get("preflight_estatico"):
        verify_scope(f,p,a)
    cur = f.snapshot(p)
    if any(cur[k] != val for k, val in s["baseline"].items() if k != "head"):
        raise ValueError("Deriva de rama, copia, reglas o árbol sucio")
    if a["interprete"] != [sys.implementation.name, sys.version.split()[0], sys.platform]:
        raise ValueError("Intérprete distinto del acordado")
    before = s["snapshot"]["head"]
    if cur["head"] != before:
        allowed = {"espera_recuperacion": s.get("recuperar"), "espera_harness": a["rutas"]["harness_nuevo"],
                   "espera_cambio": a["rutas"]["modificar"], "final": a["rutas"]["modificar"]}
        if not allowed.get(s["fase"]):
            raise ValueError("Mutación prematura o fuera de fase")
        v.check_history(p, before, cur["head"], allowed[s["fase"]])
        entries = v.tree(p, cur["head"], allowed[s["fase"]])
        if not all(entries.values()):
            raise ValueError("Faltan archivos de la fase autorizada")
        for n in entries:
            v.source_file(p, n)
    created = creations(a)
    if created:
        verify_index(p,a["rutas"]["objetos"])
        implementing = s["fase"]=="espera_cambio" and cur["head"]!=before
        if s["fase"] in ("final","cerrado") or implementing:
            if not all(v.tree(p,cur["head"],created).values()) or any(
                    not v.source_file(p,n).is_file() for n in created):
                raise ValueError("Falta una implementación autorizada en la revisión final")
        else:
            incremental.assert_new(p,cur["head"],created)
    return cur


def run_cases(f, p, d, s, a, tests):
    phase = s["fase"]
    rev = s["snapshot"]["head"]
    outcomes = {}
    for t in tests:
        checked(f, d, s["cambio"])
        prior = [e for e in s["eventos"] if e.get("fase") == phase and e.get("revision") == rev
                 and e.get("prueba_id") == t["id"]]
        if prior:
            outcomes[t["id"]] = prior[-1]["clase"]
            continue
        if inspect(f, p, d, s, a) != s["snapshot"]:
            raise ValueError("Deriva durante el lote")
        runtime = a["preflight_estatico"]["entorno"]
        scope = dict(phase=phase, new_files=creations(a).intersection(t["fuentes"]), expected_runtime=runtime)
        for root in (None, t.get("raiz_alternativa")):
            timeout = min(a["segundos_caso"], active(d,s))
            result = v.run(p, rev, t, timeout=timeout, probe=True, alternate=root, **scope)
            checked(f,d,s["cambio"])
            s["diagnosticos"].append({**result, "fase":phase, "revision":rev, "prueba_id":t["id"],
                                      "fecha":m.now(), "comando":t["comando"],
                                      "operacion":"contrato_estatico" if "adaptador" in t else "coleccion" if t["comando"].startswith("python -m") else "importacion"})
            persist(d,s)
            if inspect(f,p,d,s,a) != s["snapshot"]:
                raise ValueError("Deriva durante el diagnóstico. Conservar el incidente")
            if result["clase"] == "preparado":
                timeout = min(a["segundos_caso"], active(d,s))
                result = v.run(p, rev, t, timeout=timeout, alternate=root, **scope)
                break
            if root or not t.get("raiz_alternativa") or result["clase"] != "importacion":
                break
        checked(f, d, s["cambio"])
        step = "E6" if phase == "final" else "E5"
        f.record_execution(p, s["cambio"], d, s, a["plan"], t, step, phase, rev, result)
        persist(d, s)
        outcomes[t["id"]] = result["clase"]
        if inspect(f, p, d, s, a) != s["snapshot"]:
            raise ValueError("Deriva durante el caso")
    return outcomes


def verify_creation_red(p,d,s,a):
    created = creations(a)
    if not created:
        return
    observed = set()
    for case in applicable(a["plan"]):
        expected = created.intersection(case["fuentes"])
        if not expected:
            continue
        events = [e for e in s["eventos"] if e.get("fase")=="harness" and e["prueba_id"]==case["id"]]
        if len(events)!=1 or events[0]["resultado"]!="prueba_ejecutada":
            raise ValueError("Falta ejecución de ausencia en el harness")
        event = events[0]
        rev = event["revision"]
        data = ce.local_json(d,"evidencias/"+event["ev"]+".json",dict)
        objects = v.tree(p,rev,case["harness"]+case["fuentes"])
        if (data["clase"]!="asercion_fallida" or data["codigo_salida"]!=1 or data["preflight"]
                or data["cantidad_observada"]!=1 or data["revision"]!=rev or data["objetos"]!=objects
                or data["runtime"]!=a["preflight_estatico"]["entorno"]
                or data["ruta_comprobada"] not in expected or data["ausencias_previstas"]!=sorted(expected)
                or {n for n,oid in objects.items() if not oid}!=expected
                or not any(x["fase"]=="harness" and x["revision"]==rev and x["prueba_id"]==case["id"]
                           and x["clase"]=="preparado" and x["objetos"]==objects
                           and x["ambiente"]==event["ambiente"] for x in s["diagnosticos"])):
            raise ValueError("RED de creación sin aserción de ausencia y preparación comparables")
        observed.add(data["ruta_comprobada"])
    if observed!=created:
        raise ValueError("Cada archivo nuevo requiere una comprobación de ausencia ejecutada")


def checkpoint(d, s, phase, action):
    s.update(fase=phase, accion=action)
    persist(d, s)


def batch(f, p, d, s, a, cur, reviewed):
    if not a.get("preflight_estatico"):
        raise ValueError("Decisión anterior sin preflight autorizado. Abrir un cambio enlazado")
    tests = applicable(a["plan"])
    existing = [t for t in tests if t["origen"] == "existente"]
    new = [t for t in tests if t["origen"] == "nueva"]
    if s["fase"] == "cerrado":
        return
    old = s["snapshot"]["head"]
    rev = cur["head"]
    if rev != old:
        if s["fase"] == "espera_harness" and reviewed != rev:
            raise ValueError("Revisar el commit del harness e indicar --harness-revisado con su SHA completo")
        event = "reconciliacion_e6" if s["fase"] == "final" else s["fase"]
        touched = v.git(p, "log", "--format=", "--name-only", "--no-renames", "-z", old+".."+rev)
        paths = sorted(set(filter(None, touched.decode("utf8").split("\0"))))
        s["eventos"].append(dict(resultado=event, anterior=old, nueva=rev, fecha=m.now(), rutas=paths,
                                 revision_harness_declarada=event == "espera_harness"))
        s["snapshot"] = cur
        phase = {"espera_recuperacion": "recuperacion", "espera_harness": "harness"}.get(s["fase"], "final")
        checkpoint(d, s, phase, "Reanudar piloto-lote")
    if s["fase"].startswith("espera_"):
        return
    if s["fase"] == "baseline":
        outcomes = run_cases(f, p, d, s, a, existing)
        incidents = [t for t in existing if outcomes[t["id"]] not in OBSERVED]
        if incidents:
            if any(not t.get("recuperar") for t in incidents):
                raise ValueError("Incidente sin recuperación autorizada. Consultar diagnóstico y stderr saneado. "
                                 "Revisar entorno, fuentes y selector. Crear plan enlazado si cambia el alcance")
            s["afectados"] = [t["id"] for t in incidents]
            s["recuperar"] = sorted({n for t in incidents for n in t["recuperar"]})
            return checkpoint(d, s, "espera_recuperacion", "Commit separado de recuperación y piloto-lote")
    if s["fase"] == "recuperacion":
        run_cases(f, p, d, s, a, [t for t in existing if t["id"] in s["afectados"]])
    if s["fase"] in ("baseline", "recuperacion"):
        if f.baseline_pending(d, s, cur):
            raise ValueError("Recuperación sin baseline reproducible. Revisar alcance")
        if new:
            return checkpoint(d, s, "espera_harness", "Revisar y versionar solo el harness nuevo. Reanudar piloto-lote")
    if s["fase"] == "harness":
        if any(x not in OBSERVED for x in run_cases(f, p, d, s, a, new).values()):
            raise ValueError("Harness sin ejecución funcional. Revisar importaciones y fuentes. Para una creación "
                             "compruebe la ruta literal con assert Path('ruta').is_file() antes de cargar el módulo")
    verify_creation_red(p,d,s,a)
    if s["fase"] != "final":
        for t in tests:
            if t["red_green"] and not any(e.get("prueba_id") == t["id"]
                                          and e["clase"] == "asercion_fallida" for e in s["eventos"]):
                raise ValueError("Sin RED funcional. Preservar plan y revisar estrategia")
        if a["rutas"]["modificar"]:
            return checkpoint(d, s, "espera_cambio", "Implementar y versionar dentro del plan. Reanudar piloto-lote")
        checkpoint(d, s, "final", "Ejecutar matriz final")
    outcomes = run_cases(f, p, d, s, a, tests)
    if any(x != "aprobado" for x in outcomes.values()):
        raise ValueError("G3 pendiente. Corregir dentro del alcance y repetir matriz sobre otro commit")
    checked(f, d, s["cambio"])
    for t in tests:
        final = next(e for e in reversed(s["eventos"]) if e.get("prueba_id")==t["id"]
                     and e["revision"]==rev and e["fase"]=="final")
        evidence = ce.local_json(d, "evidencias/"+final["ev"]+".json",dict)
        if creations(a).intersection(t["fuentes"]):
            red = next(e for e in s["eventos"] if e.get("fase")=="harness" and e["prueba_id"]==t["id"])
            if red["ambiente"]!=final["ambiente"] or red["harness"]!=final["harness"]:
                raise ValueError("El caso final no corresponde al harness y entorno del RED autorizado")
        runtime_ok = (v.fingerprint(evidence["runtime"])==t["runtime_sha256"]
                      if "adaptador" in t else evidence["runtime"]==a["preflight_estatico"]["entorno"])
        if (evidence.get("preflight") is not False or evidence.get("cantidad_observada")!=v.adaptadores.expected(t)
                or not runtime_ok
                or evidence["objetos"]!=v.tree(p,rev,t["harness"]+t["fuentes"])
                or evidence.get("ausencias_previstas")
                or not any(x["clase"]=="preparado" and x["fase"]=="final" and x["revision"]==rev
                           and x["prueba_id"]==t["id"] and x["ambiente"]==final["ambiente"]
                           and x["objetos"]==evidence["objetos"] for x in s["diagnosticos"])):
            raise ValueError("G3 sin preparación y ejecución verificables para "+t["id"])
    f.require_coverage(d, s, rev)
    if inspect(f, p, d, s, a) != cur:
        raise ValueError("Deriva antes del cierre")
    active(d, s)
    technical(s, "G3", "G4", "G5")
    checkpoint(d, s, "cerrado", "Revisar acta local. Firma pendiente y producción fuera de alcance")


ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError)


def handle(f, args):
    p = args.proyecto.resolve()
    if args.cmd == "piloto-diagnostico":
        plan = document(args.plan)[1] if args.plan else None
        result = {"estado":"solo_lectura",**incremental.diagnose(f,p,plan)}
        if args.workflow is not None:
            result["workflow"] = incremental.workflow(p,result["base"]["head"],args.workflow)
        return result
    c = m.ident(args.cambio)
    if args.cmd == "piloto-proponer":
        raw, plan = document(args.plan)
        return {"estado": "para_revision", "propuesta": proposal(
            f, p, c, raw, plan, args.riesgo, args.modo, args.vence, args.limite_segundos, args.segundos_caso)}
    if args.cmd in ("piloto-autorizar", "piloto-informe", "piloto-lote"):
        # Rechazar una configuración inválida antes de registrar o ejecutar.
        m.identidad.internal(v.ordinary(p, Path(".misav") / "expedientes" / c))
    if args.cmd == "piloto-autorizar":
        return authorize(f, p, c, args)
    d = m.dossier(p, c)
    if not v.ordinary(d, "delegacion.json").is_file():
        raise ValueError("Se requiere expediente delegado")
    if args.cmd == "piloto-revocar":
        with v.ordinary(d, "revocado.json").open("x", encoding="utf8") as fp:
            json.dump({"fecha": m.now(), "estado": "revocado"}, fp)
        return {"estado": "revocado"}
    if args.cmd == "piloto-estado":
        s, a = checked(f, d, c)
        cur = inspect(f, p, d, s, a)
        return dict(estado=s["fase"], accion=s["accion"], controles=s["controles"],
                    incidencias=s["incidencias"], ultimo_diagnostico=(s.get("diagnosticos") or [None])[-1],
                    rutas=a["rutas"], revision=cur["head"], recuperar=s.get("recuperar", []))
    with m.lock(v.ordinary(d, "artefactos")):
        try:
            s, a = checked(f, d, c)
            cur = inspect(f, p, d, s, a)
            if args.cmd == "piloto-lote":
                batch(f, p, d, s, a, cur, args.harness_revisado)
            elif cur != s["snapshot"]:
                raise ValueError("Revisión pendiente de piloto-lote. El acta cubre la revisión anterior")
            s, a = checked(f, d, c)
        except ERRORS as error:
            reason = str(error) if isinstance(error, ValueError) else "Revisar integridad y archivos del expediente"
            try:
                s, a = checked(f, d, c)
            except ERRORS:
                return acta_delegada.emit(f, d, None, "Integridad no verificable. Preservar y revisar")
            s["incidencias"].append({"fecha": m.now(), "motivo": reason})
            if s["fase"] in ("baseline","recuperacion","harness","final"):
                s["accion"] = reason
            persist(d, s)
            return acta_delegada.emit(f, d, s, reason)
        return acta_delegada.emit(f, d, s)


def main(f):
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = ap.add_subparsers(dest="cmd", required=True)
    for name in ("diagnostico", "proponer", "autorizar", "lote", "estado", "informe", "revocar"):
        parser = commands.add_parser("piloto-" + name, description=__doc__, allow_abbrev=False)
        parser.add_argument("--proyecto", type=Path, required=True)
        if name=="diagnostico":
            parser.add_argument("--plan",type=Path)
            parser.add_argument("--workflow", help="Solo metadatos Git de una ruta exacta de .github/workflows")
            continue
        parser.add_argument("--cambio", required=True)
        if name == "lote":
            parser.add_argument("--harness-revisado", help="SHA completo del commit revisado por el agente")
        if name in ("proponer", "autorizar"):
            parser.add_argument("--plan", type=Path, required=True)
        if name == "proponer":
            parser.add_argument("--riesgo", choices=["R1", "R2"], required=True)
            parser.add_argument("--modo", choices=["real", "simulado"], required=True)
            parser.add_argument("--vence", required=True, help="ISO 8601 con zona")
            parser.add_argument("--limite-segundos", type=int, required=True)
            parser.add_argument("--segundos-caso", type=int, default=60)
        if name == "autorizar":
            parser.add_argument("--archivo", type=Path, required=True)
            group = parser.add_mutually_exclusive_group(required=True)
            group.add_argument("--confirmar-humano", action="store_true")
            group.add_argument("--simulacion", action="store_true")
    try:
        result = handle(f, ap.parse_args())
    except ERRORS as exc:
        result = {"estado": "bloqueado", "motivo": str(exc) if isinstance(exc, ValueError)
                  else "Revise formato, ubicación, permisos o bloqueo de expediente"}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["estado"] == "bloqueado")
