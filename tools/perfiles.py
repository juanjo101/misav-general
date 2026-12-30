"""Perfiles aditivos de documentación. No implementa autorización ni despliegue."""
import argparse
from contextlib import nullcontext
import base64
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import re

if __package__:
    from . import verificacion as v, identidad
else:
    import verificacion as v, identidad

VERSION = "1.0.0"
CATALOG_SHA256 = "06488fa0876fa003c61f9b223eb527ca55460daa319412c736b575742b158f5c"
ROOT = Path(__file__).resolve().parents[1]
CORE = {"marco": identidad.VERSION_MARCO, "etapas": [f"E{i}" for i in range(1, 9)],
        "controles": [f"C{i:02}" for i in range(1, 11)], "gates": [f"G{i}" for i in range(1, 6)]}
FIELDS = {"sector": ("personal", "academico", "privado", "gobierno", "desconocido"),
          "uso_ia": ("ninguno", "coding-only", "producto", "decisiones_derechos", "desconocido"),
          "impacto_ia": ("alto", "no_alto", "desconocido", "sin_ia"),
          "datos": ("sinteticos", "publicos", "internos", "personales", "sensibles", "desconocido"),
          "incidencia_publica": ("si", "no", "desconocido")}
PROTECTED = {"EIED", "DIGEIG", "REGISTRO"}


def today():
    return datetime.now(timezone.utc).date()


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False)+"\n").encode("utf8")


def digest(data):
    return hashlib.sha256(encode(data)).hexdigest()


def read(path):
    def pairs(items):
        if len(dict(items)) != len(items):
            raise ValueError("Campo repetido")
        return dict(items)
    path = Path(path).absolute()
    v.ordinary(Path(path.anchor), path)
    if path.suffix != ".json" or not path.is_file() or path.stat().st_size > 2_000_000:
        raise ValueError("Se requiere JSON local ordinario")
    data = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=pairs)
    if type(data) is not dict:
        raise ValueError("Objeto JSON requerido")
    return data


def context(path):
    if path is None:
        return None
    v.safe_name(Path(path).name)
    return read(path)


def labels(items):
    if not isinstance(items, list) or any(not isinstance(x, str) or not x.strip() for x in items):
        raise ValueError("Lista no válida")
    return sorted(set(items))


def resolve(ctx, risk):
    if ctx is None:
        ctx = {**dict.fromkeys(FIELDS, "desconocido"), "jurisdicciones": []}
    if (not isinstance(ctx, dict) or risk not in ("R1", "R2", "R3")
            or set(ctx) - (set(FIELDS) | {"jurisdicciones", "adicionales", "conflictos"})
            or any(ctx.get(k) not in choices for k, choices in FIELDS.items())):
        raise ValueError("Contexto incompleto o intento de reemplazar el núcleo")
    countries = sorted({"GB" if x == "UK" else x for x in labels(ctx["jurisdicciones"])})
    if any(not re.fullmatch("[A-Z]{2}", country) for country in countries):
        raise ValueError("Use códigos de dos letras, por ejemplo DO o EU")
    conflicts = labels(ctx.get("conflictos", []))
    profiles = set(labels(ctx.get("adicionales", [])))
    catalog = read(ROOT / "perfiles" / f"catalogo-{VERSION}.json")
    if digest(catalog) != CATALOG_SHA256:
        raise ValueError("Catálogo modificado. Revisar fuentes y versión antes de continuar")
    if catalog["version"] != VERSION or not profiles <= catalog["perfiles"].keys():
        raise ValueError("Catálogo o perfil desconocido")
    government = ctx["sector"] == "gobierno" or ctx["incidencia_publica"] == "si"
    if "DO" in countries:
        if ctx["sector"] in ("personal", "academico"):
            profiles.add("DO-PERSONAL")
        if ctx["sector"] == "privado":
            profiles.add("DO-PRIVATE")
        if government:
            profiles.add("DO-GOV")
    if "DO-GOV-IA-HIGH" in profiles:
        profiles.add("DO-GOV")
    if "DO-GOV" in profiles and (ctx["impacto_ia"] == "alto" or ctx["uso_ia"] == "decisiones_derechos"):
        profiles.add("DO-GOV-IA-HIGH")
    if (ctx["uso_ia"] == "ninguno") != (ctx["impacto_ia"] == "sin_ia"):
        conflicts.append("Clasificación de IA contradictoria")
    if ctx["uso_ia"] == "decisiones_derechos" and ctx["impacto_ia"] == "no_alto":
        conflicts.append("Revisar impacto declarado sobre derechos")
    if profiles and "DO" not in countries:
        conflicts.append("Perfil dominicano sin jurisdicción DO")
    if ctx["impacto_ia"] == "alto" and ctx["sector"] != "gobierno" and not government:
        conflicts.append("Revisar alto impacto fuera del perfil público")
    applied, rules, sources = {}, {}, {}
    for name in sorted(profiles):
        item = catalog["perfiles"][name]
        if item["version"] != VERSION or not item["controles"]:
            raise ValueError("Versión o perfil inválido")
        applied[name] = item["version"]
        for key in item["controles"]:
            rule = catalog["controles"][key]
            source = catalog["fuentes"][rule["fuente"]]
            if (not source["url"].startswith("https://") or source["informativa"]
                    or not all(source.get(k) for k in ("tipo","edicion","ambito","jurisdiccion"))
                    or not all(rule.get(k) for k in ("evidencia","obligacion","responsable","condicion"))
                    or rule["gate"] not in CORE["gates"]):
                raise ValueError("Control sin fuente oficial o incompleto")
            rules[key] = rule
            sources[rule["fuente"]] = source
    info = {k: row for k, row in catalog["fuentes"].items()
            if row["informativa"] and row["jurisdiccion"] in countries + ["INT"]}
    return {"version": VERSION, "nucleo": CORE, "contexto": ctx, "riesgo_tecnico": risk,
            "perfiles": applied, "controles_adicionales": rules, "fuentes": sources,
            "informativas": info, "conflictos": sorted(set(conflicts)),
            "otras_jurisdicciones_sin_perfil": sorted(set(countries)-{"DO"})}


def bind(d, data):
    with (d/"perfil.json").open("xb") as stream:
        stream.write(encode(data))
    return {"version": VERSION, "archivo": "perfil.json", "sha256": digest(data),
            "perfiles": data["perfiles"]}


def verified(d):
    meta = read(v.ordinary(d, "metadata.json"))
    ctl = read(v.ordinary(d, "control-cambio.json"))
    ref = ctl.get("perfil_normativo")
    file = v.ordinary(d, "perfil.json")
    if ref is None and not file.exists() and "perfil_normativo" not in meta:
        return None  # Expediente previo, sin inferir autorizaciones.
    data = read(file)
    if (ref != meta.get("perfil_normativo") or ref != {"version": VERSION, "archivo": file.name,
            "sha256": hashlib.sha256(file.read_bytes()).hexdigest(), "perfiles": data["perfiles"]}
            or ref["sha256"] != digest(data) or meta["id"] != d.name or ctl["id"] != d.name
            or data["nucleo"] != CORE or data["version"] != VERSION
            or data["riesgo_tecnico"] != meta["riesgo"] or ctl["riesgo"] != meta["riesgo"]):
        raise ValueError("Perfil, núcleo, versión o huella de control alterados")
    return data


def summary(d):
    data = verified(d)
    if not data:
        return None
    return {"version": VERSION, "sha256": digest(data), "perfiles": data["perfiles"],
            "jurisdicciones": data["contexto"]["jurisdicciones"], "riesgo_tecnico": data["riesgo_tecnico"],
            "datos": data["contexto"]["datos"], "impacto_ia": data["contexto"]["impacto_ia"],
            "obligaciones": sorted(data["controles_adicionales"]), "produccion_autorizada": False}


def caption(ref):
    if not ref:
        return "Expediente anterior sin perfil registrado"
    names = ", ".join(k+" "+val for k, val in ref["perfiles"].items()) or "Solo núcleo"
    return f'{names} · Catálogo {ref["version"]} · SHA-256 {ref["sha256"]} · Sin autorización de producción'


def scope(d, data, head):
    return {"cambio": d.name, "perfil_sha256": digest(data), "revision": head,
            "expediente_sha256": v.fingerprint([str(d.resolve()), read(d/"metadata.json")["creado"]]),
            "modo": read(d/"metadata.json")["modo"], "version": VERSION}


def filled(value):
    return type(value) is str and bool(value.strip())


def period(row):
    try:
        return date.fromisoformat(row["fecha"]) <= today() <= date.fromisoformat(row["vence"])
    except (ValueError, TypeError, KeyError):
        return False


def evaluate(d, data, head, review, rows):
    target = scope(d, data, head)
    if review and (review.get("ambito") != target or not filled(review.get("revisor"))
                   or set(review) != {"ambito","fecha","vence","revisor","fuentes","controles","conflictos"}):
        raise ValueError("Revisión ajena, incompleta o de otro alcance")
    problems = data["conflictos"] + labels(review.get("conflictos", []))
    if data != resolve(data["contexto"], data["riesgo_tecnico"]):
        problems.append("Catálogo diferente del registrado. Revisar fuentes y edición")
    if any(data["contexto"][k] == "desconocido" for k in FIELDS) or not data["perfiles"]:
        problems.append("Aplicabilidad o clasificación por determinar")
    if data["otras_jurisdicciones_sin_perfil"]:
        problems.append("Jurisdicciones adicionales sin perfil revisado")
    if data["riesgo_tecnico"] == "R3":
        problems.append("R3 exige revisión independiente fuera del piloto")
    if target["modo"] != "real":
        problems.append("Simulación sin validez para producción")
    valid = period(review)
    if not valid:
        problems.append("Revisión humana ausente, futura o vencida")
    sources = review.get("fuentes", {})
    checks = review.get("controles", {})
    if (not isinstance(sources, dict) or not isinstance(checks, dict)
            or not sources.keys() <= data["fuentes"].keys()
            or not checks.keys() <= data["controles_adicionales"].keys()):
        raise ValueError("Fuente o control fuera del perfil")
    stale = set()
    for key, doc in data["fuentes"].items():
        record = sources.get(key, {})
        if (not period(record) or not filled(record.get("responsable"))
                or record.get("edicion") != doc["edicion"] or record.get("url") != doc["url"]):
            stale.add(key)
            problems.append("Fuente pendiente o vencida: "+key)
    results = []
    used = set()
    for key, rule in data["controles_adicionales"].items():
        item = checks.get(key, {})
        if not isinstance(item,dict) or any(not isinstance(value,str) for value in item.values()):
            raise ValueError("Los campos de revisión de cada control deben ser texto")
        state = item.get("estado", "pendiente")
        if state not in ("pendiente", "desconocido", "fallido", "no_aplica_justificado", "satisfecho_tecnicamente"):
            raise ValueError("Estado no reconocido")
        responsible = filled(item.get("responsable"))
        protected = "DO-GOV-IA-HIGH" in data["perfiles"] and key in PROTECTED
        if (state == "no_aplica_justificado" and
                (protected or not responsible or not filled(item.get("motivo")))):
            state = "fallido"
        if state == "satisfecho_tecnicamente":
            row = rows.get(item.get("ev"), {})
            if (not responsible or not row or not row.get("archivo") or row.get("revision") != head
                    or row.get("sha256") != item.get("sha256") or row.get("estado") != "cumple"
                    or row.get("tipo") != "perfil-"+key or not filled(item.get("referencia"))):
                state = "fallido"
            elif protected:
                if (row["id"] != "AN-"+key or row["id"] in used or target["modo"] != "real" or
                        (key == "DIGEIG" and (item.get("autoridad") != "DIGEIG" or
                          item.get("decision") != "aprobado" or not period(item)
                          or item.get("eied_sha256") != checks.get("EIED", {}).get("sha256")))):
                    state = "fallido"
                used.add(row["id"])
        if state != "fallido" and (not valid or rule["fuente"] in stale):
            state = "desconocido"
        if state not in ("satisfecho_tecnicamente","no_aplica_justificado"):
            problems.append(key+" · "+state)
        results.append({"id": key, "estado": state, "gate": rule["gate"], "ev": item.get("ev"),
                        "responsable": item.get("responsable"), "motivo": item.get("motivo")})
    return {"ambito": target, "controles": results, "bloqueos": sorted(set(problems)),
            "revision_documental": {key:review.get(key) for key in ("revisor","fecha","vence")},
            "g4_real": "bloqueado" if problems else "requiere_decision_humana_externa",
            "produccion_autorizada": False, "certificacion": False, "transmision": False}


def template(d, data, head):
    return {"ambito": scope(d, data, head), "revisor": "", "fecha": "", "vence": "", "conflictos": [],
            "fuentes": {k: {"url": x["url"], "edicion": x["edicion"], "responsable": "",
                            "fecha": "", "vence": ""} for k,x in data["fuentes"].items()},
            "controles": {k: {"estado": "pendiente", "responsable": "", "ev": "", "sha256": "",
                              "motivo": "", "referencia": "",
                              **({"autoridad":"","decision":"","eied_sha256":"","fecha":"","vence":""}
                                 if k=="DIGEIG" else {})} for k in data["controles_adicionales"]}}


def evidence(f, d, data, head, review):
    rows = {}
    if f.ce.local_json(d,"evidencias.json",list):
        rows, errors = f.ce.manifest_index(d, read(d/"metadata.json"))
        if errors:
            raise ValueError("Evidencia principal alterada")
    # Anexos normativos independientes. No son ejecución, control C01-C10 ni voto de gate.
    for key, entry in review.get("controles", {}).items():
        if key not in data["controles_adicionales"]:
            raise ValueError("Control desconocido")
        if entry.get("ev") != "AN-"+key:
            continue
        name = "artefactos/AN-"+key+".json"
        path = v.ordinary(d, name)
        payload = read(path)
        if (payload.get("ambito") != scope(d, data, head) or payload.get("control") != key
                or not filled(payload.get("constancia")) or payload.get("responsable") != entry.get("responsable")
                or payload.get("referencia") != entry.get("referencia")):
            raise ValueError("Constancia ajena, incompleta o de otra revisión")
        if key == "DIGEIG" and any(not payload.get(k) or payload[k] != entry.get(k) for k in
                                   ("autoridad", "decision", "eied_sha256","fecha","vence")):
            raise ValueError("Aprobación sin vínculo a la EIED")
        rows["AN-"+key] = {"id": "AN-"+key, "tipo": "perfil-"+key, "revision": head,
                           "sha256": f.ce.digest(path), "archivo": name, "estado": payload.get("estado")}
    return rows


def report(f, d, data, result):
    from html import escape
    import tempfile
    mark = f.misav.identidad
    theme = mark.internal(d)
    ref = summary(d)
    lines = ["Revisión del perfil normativo", caption(ref),
             "Ámbito · " + d.name + " · " + result["ambito"]["revision"],
             "Modo · " + result["ambito"]["modo"] + " · Riesgo técnico " + data["riesgo_tecnico"],
             "Evaluado · " + today().isoformat(), "G4 real · " + result["g4_real"],
             "Evaluación documental local. Sin autorización, certificación ni firma automática.",
             "Jurisdicciones · " + (", ".join(data["contexto"]["jurisdicciones"]) or "por definir"),
             "Sector · " + data["contexto"]["sector"] + " · Datos " + data["contexto"]["datos"],
             "Uso de IA · " + data["contexto"]["uso_ia"] + " · Impacto " + data["contexto"]["impacto_ia"],
             "Núcleo MISAV · E1 a E8, C01 a C10 y G1 a G5 permanecen activos."]
    review = result["revision_documental"]
    if review["revisor"]:
        lines.append(f'Revisión declarada · {review["revisor"]} · {review["fecha"]} a {review["vence"]}')
    if result.get("ultima_revision"):
        lines.append("Referencia interna · " + result["ultima_revision"])
    lines.append("Motivos de bloqueo")
    for problem in result["bloqueos"]:
        lines.append(problem)
    if not result["bloqueos"]:
        lines.append("Sin bloqueos documentales detectados. Requiere decisión humana externa.")
    lines.append("Obligaciones adicionales y evidencias")
    for item in result["controles"]:
        key = item["id"]
        rule = data["controles_adicionales"][key]
        lines.extend([f'{key} · {rule["gate"]} · {item["estado"]} · {rule["fuente"]}',
                      rule["condicion"] + " · " + rule["obligacion"],
                      "Evidencia prevista · " + rule["evidencia"],
                      "Responsable · " + (item["responsable"] or rule["responsable"]) +
                      " · Referencia " + (item["ev"] or "pendiente")])
        if item["motivo"]:
            lines.append("Justificación · " + item["motivo"])
    lines.append("Fuentes para revisión")
    for key, source in {**data["fuentes"], **data["informativas"]}.items():
        label = "Referencia informativa" if source["informativa"] else "Fuente para revisión"
        lines.extend([f'{label} · {key} · {source["edicion"]} · {source["tipo"]}',
                      source["ambito"], source["url"]])
    lines.append("Responsable de revisión __________________ Fecha __________ Firma __________")
    root = v.ordinary(d, "informes")
    root.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=root, prefix="normativa-"))
    f.misav.write(folder/"perfil-evaluado.json", {"perfil":data,"evaluacion":result,
                 "fecha":today().isoformat(),"version_marco":f.misav.VERSION})
    headings = {"Motivos de bloqueo", "Obligaciones adicionales y evidencias", "Fuentes para revisión"}
    body = "".join(f"<h2>{escape(x)}</h2>" if x in headings else f"<p>{escape(x)}</p>" for x in lines[1:])
    page = mark.page("Informe normativo MISAV", "<h1>"+lines[0]+"</h1>"+body, theme)
    (folder/"perfil.html").write_text(page,encoding="utf8")
    try:
        from reportlab.platypus import SimpleDocTemplate, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet
    except ImportError:
        pass
    else:
        footer = mark.furniture(theme, "Revisión normativa · Uso interno")
        styles = getSampleStyleSheet()
        story = [Paragraph(escape(line),styles["Heading2" if i==0 else "Heading3" if line in headings else "BodyText"])
                 for i,line in enumerate(lines)]
        SimpleDocTemplate(str(folder/"perfil.pdf"),title="MISAV | Perfil normativo",
                          topMargin=mark.PDF_TOP,bottomMargin=54).build(story,onFirstPage=footer,onLaterPages=footer)
    f.misav.write(folder/"integridad.json",{x.name:f.ce.digest(x) for x in folder.iterdir()})
    return str(folder)


def command(f, opt):
    if opt.cmd == "perfil-prever":
        data = resolve(context(opt.perfil), opt.riesgo)
        return {"perfil": data, "sha256": digest(data), "produccion_autorizada": False}
    p = opt.proyecto.resolve()
    d = f.misav.dossier(p, opt.cambio)
    data = verified(d)
    flow = None
    if v.ordinary(d, "flujo.json").is_file():
        _,flow = f.locate(p,opt.cambio)
    if not data:
        raise ValueError("Expediente histórico sin perfil. Conservar y abrir otra revisión")
    snap = f.snapshot(p)
    head = snap["head"]
    info = template(d, data, head)
    supplied = opt.archivo
    directory = v.ordinary(d, "revisiones-normativas")
    with f.misav.lock(d) if opt.cmd == "perfil-registrar" else nullcontext():
        previous = []
        if directory.exists():
            previous = sorted(directory.iterdir())
            for number,path in enumerate(previous,1):
                if (not re.fullmatch(f"{number:06d}-[0-9a-f]{{64}}.json", path.name)
                        or f.ce.digest(v.ordinary(d,path)) != path.stem[7:]):
                    raise ValueError("Revisión anterior alterada")
        record = read(previous[-1]) if previous else {}
        review = record.get("revision", {})
        if supplied:
            if supplied.name != str(supplied) or supplied.suffix != ".json":
                raise ValueError("Indique un nombre JSON simple dentro de artefactos")
            f.misav.ident(supplied.stem)
            v.safe_name(supplied.name)
            path = v.ordinary(d, Path("artefactos") / supplied)
        if opt.cmd == "perfil-registrar":
            if not opt.confirmar_humano or not supplied:
                raise ValueError("Falta decisión humana sobre la revisión documental")
            review = read(path)
            if not review or not period(review):
                raise ValueError("Revisión vacía, futura o vencida")
        elif supplied and opt.cmd != "perfil-evaluar":
            raise ValueError("Use perfil-registrar para guardar una revisión")
        elif review and review.get("ambito") != info["ambito"]:
            review = {}
        rows = evidence(f, d, data, head, review)
        result = evaluate(d, data, head, review, rows)
        if previous and opt.cmd != "perfil-registrar":
            result["ultima_revision"] = previous[-1].name
        if flow is not None and (flow["snapshot"] != snap or f.next_step(flow) != "EXPORTAR"):
            result["bloqueos"].append("Flujo tradicional abierto o revisión diferente")
        if f.ce.check_linked(d/"control-cambio.json"):
            result["bloqueos"].append("Núcleo MISAV sin cierre documental íntegro")
        if snap["dirty"]:
            result["bloqueos"].append("Árbol con cambios pendientes")
        if v.ordinary(d, "delegacion.json").is_file():
            result["bloqueos"].append("Piloto delegado exclusivamente local")
        if result["bloqueos"]:
            result["g4_real"] = "bloqueado"
        if opt.cmd == "perfil-registrar":
            directory.mkdir(exist_ok=True)
            copies = {}
            for key,row in rows.items():
                if key.startswith("AN-"):
                    raw = v.ordinary(d,row["archivo"]).read_bytes()
                    if len(raw)>65536 or hashlib.sha256(raw).hexdigest()!=row["sha256"]:
                        raise ValueError("Anexo alterado o mayor de 64 KiB")
                    copies[key] = base64.b64encode(raw).decode("ascii")
            receipt = {"revision": review, "resultado": result, "registrado": f.misav.now(),
                       "anexos_base64":copies}
            if len(encode(receipt)) > 2_000_000:
                raise ValueError("Reduzca la revisión y sus anexos")
            file = directory / f"{len(previous)+1:06d}-{digest(receipt)}.json"
            with file.open("xb") as handle:
                handle.write(encode(receipt))
            result["registro"] = file.name
        if opt.cmd == "perfil-informe":
            result["carpeta"] = report(f, d, data, result)
        if opt.cmd == "perfil-evaluar":
            if supplied:
                with path.open("xb") as handle:
                    handle.write(encode(info))
            result["plantilla"] = info
            result["perfil"] = data
        return result


def main(f):
    ap = argparse.ArgumentParser(description="Revisión normativa local. Sin autorización de producción.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("perfil-prever","perfil-evaluar","perfil-registrar","perfil-g4","perfil-informe"):
        parser = sub.add_parser(name, allow_abbrev=False)
        if name == "perfil-prever":
            parser.add_argument("--perfil", type=Path, required=True)
            parser.add_argument("--riesgo", choices=["R1","R2","R3"], required=True)
        else:
            parser.add_argument("--proyecto", type=Path, required=True)
            parser.add_argument("--cambio", required=True)
            parser.add_argument("--archivo", type=Path)
            parser.add_argument("--confirmar-humano", action="store_true")
    opt = ap.parse_args()
    try:
        result = command(f, opt)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return int(opt.cmd == "perfil-g4" and result["g4_real"] == "bloqueado")
    except (ValueError, KeyError, OSError, TypeError, AttributeError, RecursionError) as exc:
        print(json.dumps({"g4_real":"bloqueado","produccion_autorizada":False,
                          "motivo":str(exc) if isinstance(exc,ValueError) else "Revisar expediente y fuentes"}))
        return 1
