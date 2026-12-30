"""Actas internas derivadas. Sin inferencia de identidad, firma ni certificación."""
from collections import Counter
from html import escape
import json
from pathlib import Path
import tempfile

if __package__:
    from . import misav, check_expediente as ce, verificacion as v
else:
    import misav, check_expediente as ce, verificacion as v

# Criterios documentales derivados de A1–A8. No atribuir a un archivo
# informativo ni a una decisión por sí sola el resultado de una prueba.
PRACTICES = (
    ("C01", "Alcance y problema", "A1", "G1"),
    ("C02", "Requisitos y criterios de aceptación", "A2", "G1"),
    ("C03", "AGENTS.md, fuentes y continuidad entre agentes", "A3", "G2"),
    ("C04", "Arquitectura, decisiones y ADR cuando corresponda", "A4", "G2"),
    ("C04", "Separación de ambientes, permisos y datos", "A4", "G2"),
    ("C05", "Git, versión y revisión del cambio", "A5", "G3"),
    ("C06", "Calidad y pruebas aplicables", "A6", "G3"),
    ("C07", "Seguridad y revisión técnica", "A6", "G3"),
    ("C08", "Respaldo, migración y reversión según impacto", "A4", "G2"),
    ("C09", "Liberación controlada local o simulada", "A7", "G4"),
    ("C10", "Lecciones, continuidad y acciones pendientes", "A8", "G5"),
)
STATES = ("conforme", "no conforme", "no aplica justificado", "no ejecutado", "pendiente")
NOTICE = ("Uso interno. Conformidad documental declarada, sujeta a revisión del contenido. "
          "La integridad no prueba la ejecución, independencia, identidad ni autorización. "
          "Sin firma automática, certificación normativa ni autorización de producción.")


def case_result(test, gates):
    if test["estado"] == "no_aplica":
        return STATES[2] if all(gates[g]["estado"] == "aprobado" for g in ("G1","G2")) else STATES[4]
    if test["estado"] == "no_ejecutado" or test["clase"] == "no_ejecutado":
        return STATES[3]
    if (test["estado"]=="declarado_no_verificado" or test.get("estrategia")=="declarada"
            or (test["estado"]=="cumple" and not test.get("ejecucion_verificada"))):
        return STATES[4]
    if test["estado"] != "cumple":
        return STATES[1]
    if test["red_green_requerido"] and not test["red_green_verificado"]:
        return STATES[1]
    if test["clase"] != "aprobado":
        return STATES[4]
    return STATES[0]


def assessment(control, gate, row, results):
    if control["estado"] == "no_aplica":
        if (ce.filled(control.get("justificacion")) and ce.filled(control.get("aprobador"))
                and row and gate["estado"] == "aprobado" and gate["evidencia"] in control["aprobador"]):
            return STATES[2]
        return STATES[4]
    if gate["estado"] == "rechazado" or (row and row["estado"] == "no_cumple"):
        return STATES[1]
    if row and row["estado"] == "no_ejecutado":
        return STATES[3]
    for bad in (STATES[1], STATES[3], STATES[4]):
        if bad in results:
            return bad
    if (gate["estado"] != "aprobado" or control["estado"] != "cumplido"
            or not row or row["estado"] != "cumple"):
        return STATES[4]
    return STATES[0]


def control_evidence(rows, refs, artifact, stage):
    if not refs:
        return None
    ids=[item.strip() for item in refs.split(",")]
    if (len(set(ids))!=len(ids) or artifact not in ids or
            any(eid not in rows or rows[eid]["etapa"]!=stage or not rows[eid].get("archivo") for eid in ids)):
        raise ValueError("Referencias de control incoherentes")
    # manifest_index ya verificó cada ruta y SHA. Conservar la referencia principal
    # sin ocultar un resultado negativo o no ejecutado de una copia adicional.
    for state in ("no_cumple","bloqueado","no_ejecutado"):
        for eid in ids:
            if rows[eid]["estado"]==state:
                return rows[eid]
    return rows[artifact]


def build(d, s, plan, matrix):
    ctl = ce.local_json(d,"control-cambio.json",dict)
    meta = ce.local_json(d,"metadata.json",dict)
    gates, arts = ctl["decisiones"], ctl["artefactos"]
    evidence = ce.local_json(d,"evidencias.json",list)
    rows = {r["id"]:r for r in evidence}
    if evidence:
        _, errors = ce.manifest_index(d,meta)
        if errors:
            raise ValueError("No presentar conformidad. Revisar integridad de evidencia")
    head = s["snapshot"]["head"]
    cases, practices = [], []
    specs = {t["id"]:t for t in plan["pruebas"]}
    criteria = {q["id"]:q["criterio"] for q in plan["requisitos"]}
    for test in matrix:
        spec = specs[test["id"]]
        case = {"requisito":test["requisito"], "criterio":criteria[test["requisito"]],
                "caso":test["id"], "tipo":test["tipo"], "resultado":case_result(test,gates),
                "ev":test["ev"],"clase":test["clase"],"esperado":spec.get("esperado"),
                "justificacion":spec.get("justificacion") if test["estado"]=="no_aplica" else None,
                "red_green_requerido":test["red_green_requerido"],
                "red_green_verificado":test["red_green_verificado"],
                "historial":[e["ev"] for e in s["eventos"] if e.get("prueba_id")==test["id"]],
                "diseno":arts["A4"],"cambio":arts["A5"],"revision":rows.get(arts["A5"],{}).get("revision"),
                "controles":["C02","C04","C05","C06","C07"],
                "decisiones":{g:gates[g]["evidencia"] for g in ("G1","G2","G3")}}
        cases.append(case)
    for key, title, artifact, gate in PRACTICES:
        control = ctl["controles"][key]
        ev = control["evidencia"]
        row = control_evidence(rows,ev,arts[artifact],"E"+artifact[1:])
        relevant = [x for x in cases if key=="C06" or (key=="C07" and x["tipo"]=="seguridad")]
        results = [x["resultado"] for x in relevant]
        status = assessment(control,gates[gate],row,results)
        if key=="C06" and not relevant:
            status=STATES[3]
        if key=="C03" and not s["snapshot"]["reglas"].get("AGENTS.md") and status==STATES[0]:
            status=STATES[4]
        if key=="C05" and (not row or row["revision"]!=head):
            status=STATES[4]
        practices.append({"practica":title,"control":key,"estado":status,"artefacto":artifact,
                          "ev":ev,"gate":gate,"decision":gates[gate]["evidencia"],
                          "justificacion":control["justificacion"],"aprobador":control["aprobador"],
                          "pruebas":[x["caso"] for x in relevant]})
    decisions = [{"gate":g,**gates[g]} for g in ce.GATES]
    counts = Counter(x["estado"] for x in practices)
    result = "revisión pendiente"
    if counts[STATES[1]]:
        result = STATES[1]
    elif (not any(counts[k] for k in STATES[3:]) and all(x["estado"]=="aprobado" for x in decisions)
          and cases and all(x["resultado"] in (STATES[0],STATES[2]) for x in cases)):
        result = "conforme documentalmente según declaraciones"
    events = {e["ev"]:e for e in s["eventos"]}
    refs = []
    for row in evidence:
        event = events[row["id"]]
        ref = {key:row[key] for key in ("id","tipo","etapa","fecha","revision","estado","archivo","sha256",
                                        "entorno","ejecutor","duracion_ms","codigo_salida")}
        ref.update(caso=event.get("prueba_id"),fase=event.get("fase"),clase=event.get("clase"))
        if event["resultado"]=="red_vinculado":
            origin = ce.local_json(d,row["archivo"],dict)["procedencia"]
            ref.update(origen=origin["origen"],ev_original=origin["ev"],fecha_original=origin["fecha_original"],
                       revision_original=origin["revision_red"],sha256_original=origin["evidencia_sha256"])
        refs.append(ref)
    return {"aviso":NOTICE,"cambio":meta["id"],"objetivo":meta["titulo"],"version":meta["version_marco"],
            "modo":meta["modo"],"riesgo":meta["riesgo"],"responsable":meta["responsable"],
            "entorno":ctl["entorno"],"fecha":s["eventos"][-1]["fecha"] if s["eventos"] else s["inicio"],
            "base":s["baseline"]["head"],"revision":head,"resultado":result,"reglas":s["snapshot"]["reglas"],
            "plan_sha256":s.get("plan_sha256"),"manifiesto_sha256":ce.digest(d/"evidencias.json"),
            "control_sha256":ce.digest(d/"control-cambio.json"),"practicas":practices,
            "trazabilidad":cases,"decisiones":decisions,"referencias":refs}


def sections(data):
    yield "Identificación", [(key,str(data[key])) for key in
          ("cambio","objetivo","version","modo","riesgo","responsable","entorno","fecha","resultado","base","revision")]
    yield "Matriz de buenas prácticas", [
        (f'{p["control"]} · {p["practica"]}',
         f'{p["estado"]} · {p["artefacto"]} {p["ev"] or "pendiente"} · {p["gate"]} {p["decision"] or "pendiente"}'
         + (" · "+", ".join(p["pruebas"]) if p["pruebas"] else "")
         + (" · "+p["justificacion"]+" · "+p["aprobador"] if p["justificacion"] else ""))
        for p in data["practicas"]]
    yield "Trazabilidad por requisito y prueba", [
        (f'{t["requisito"]} · {t["caso"]} · {t["tipo"]}',
         f'{t["criterio"]} · {t["resultado"]} · {t["justificacion"] or t["clase"]} · '
         f'Diseño {t["diseno"] or "pendiente"} · Cambio {t["cambio"] or "pendiente"} · '
         f'Revisión {t["revision"] or "pendiente"} · Prueba final {t["ev"] or "sin ejecución"} · '
         + ", ".join(t["controles"])+" · "
         + " · ".join(f'{g} {ev or "pendiente"}' for g,ev in t["decisiones"].items())
         + " · Historial "+(", ".join(t["historial"]) or "sin registros"))
        for t in data["trazabilidad"]] or [("Plan","pendiente")]
    yield "Revisión y decisiones humanas", [
        (g["gate"]," · ".join(str(g[k] or "pendiente") for k in ("estado","evidencia","fecha","responsable")))
        for g in data["decisiones"]]
    yield "Integridad · SHA-256", [(k,str(data[k] or "pendiente")) for k in
                                   ("plan_sha256","manifiesto_sha256","control_sha256")]+list(data["reglas"].items())
    yield "Evidencias y resultados", [
        (f'{r["id"]} · {r["etapa"]} · {r["tipo"]}',
         " · ".join(str(r[k]) for k in ("fecha","revision","entorno","ejecutor","estado","caso","fase","clase",
                       "origen","ev_original","fecha_original","revision_original","sha256_original","archivo","sha256")
                    if r.get(k) is not None))
        for r in data["referencias"]] or [("Evidencias","pendiente")]
    yield "Revisión y firma", [("Decisión y condiciones","________________________________________"),
                               ("Nombre, rol y fecha","________________________________________"),
                               ("Firma del responsable","________________________________________"),
                               ("Verificación independiente, si aplica","________________________________________")]


def render(data, folder):
    misav.write(folder/"acta.json",data)
    md = ["# MISAV · Acta de revisión", "", NOTICE, ""]
    html = ['<!doctype html><html lang="es"><meta charset="utf-8"><title>Acta MISAV</title>',
            '<style>body{max-width:960px;margin:2rem auto;font:11pt/1.4 system-ui;color:#183343}'
            'h1,h2{break-after:avoid;color:#145c63}dl{margin:0;padding:9px;display:grid;'
            'grid-template-columns:30% 1fr;break-inside:avoid;border-top:1px solid #b5c7cb}'
            'dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}a{color:#145c63}'
            '@media print{body{font-size:9pt;margin:0}}@page{margin:16mm}</style>',
            '<h1>MISAV · Acta de revisión</h1><p>'+escape(NOTICE)+'</p>']
    for title, entries in sections(data):
        html.append("<h2>"+escape(title)+"</h2>")
        md.append("## "+title+"\n")
        for key,value in entries:
            html.append("<dl><dt>"+escape(key)+"</dt><dd>"+escape(value)+"</dd></dl>")
            md.append("- **"+escape(key)+"** — "+escape(value).replace("\n"," ")+"\n")
    for ref in data["referencias"]:
        if ref["archivo"]:
            path = "../../"+ref["archivo"]
            html.append(f'<a href="{path}">{ref["id"]}</a> ')
            md.append(f'[{ref["id"]}]({path}) ')
    (folder/"acta.html").write_text("".join(html)+"</html>",encoding="utf8")
    (folder/"acta.md").write_text("\n".join(md),encoding="utf8")
    try:
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
    except ImportError:
        return
    styles=getSampleStyleSheet()
    heading=ParagraphStyle("entry",parent=styles["Heading3"],fontSize=10,leading=12,spaceBefore=6,spaceAfter=1,
                           keepWithNext=True)
    body=ParagraphStyle("detail",parent=styles["BodyText"],fontSize=9,leading=12,spaceBefore=1)
    story=[Paragraph("MISAV · Acta de revisión",styles["Title"]),Paragraph(NOTICE,body)]
    for title, entries in sections(data):
        story.append(Paragraph(escape(title),styles["Heading2"]))
        for key,value in entries:
            story.append(Paragraph(escape(key),heading))
            if title=="Revisión y firma":
                story.append(Spacer(1,24))
            story.append(Paragraph(escape(value),body))
    def footer(canvas, doc):
        canvas.setFont("Helvetica",8)
        canvas.drawString(48,23,"MISAV | "+data["cambio"]+" | Uso interno | Sin firma")
        canvas.drawRightString(doc.pagesize[0]-48,23,str(doc.page))
    SimpleDocTemplate(str(folder/"acta.pdf"),title="Acta MISAV",leftMargin=48,rightMargin=48,
                      topMargin=38,bottomMargin=44).build(story,onFirstPage=footer,onLaterPages=footer)


def issue(d,data):
    root=v.ordinary(d,"informes")
    root.mkdir(exist_ok=True)
    folder=v.ordinary(root,v.fingerprint(data)[:16])
    if not folder.exists():
        with tempfile.TemporaryDirectory(dir=root) as temp:
            ready=Path(temp)/"documento"
            ready.mkdir()
            render(data,ready)
            misav.write(ready/"integridad.json",{f.name:ce.digest(f) for f in ready.iterdir()})
            ready.rename(folder)
    hashes=ce.local_json(folder,"integridad.json",dict)
    if (not {"acta.json","acta.html","acta.md"}<=set(hashes)
            or set(hashes)-{"acta.json","acta.html","acta.md","acta.pdf"}
            or any(ce.digest(v.ordinary(folder,k))!=val for k,val in hashes.items())
            or ce.local_json(folder,"acta.json",dict)!=data):
        raise ValueError("Acta anterior alterada. Conservar para revisión")
    return {"resultado":data["resultado"],"carpeta":str(folder),"archivos":hashes,"transmision":False}


def study(d,data,file=None,confirm=False):
    # Sólo recuentos. No se incluyen IDs, texto libre, nombres, rutas ni fechas.
    summary={"practicas":dict(Counter(x["estado"] for x in data["practicas"])),
             "casos":dict(Counter(x["resultado"] for x in data["trazabilidad"])),
             "tipo":"borrador_agregado_sin_envio"}
    scope={"cambio":data["cambio"],"revision":data["revision"],"resumen_sha256":v.fingerprint(summary),
           "acta_sha256":v.fingerprint(data)}
    if file is None:
        return {"resumen":summary,"revision_humana":scope,"transmision":False}
    approval=misav.read(misav.source(d,v.ordinary(d,file),True))
    if (not confirm or approval.get("revision_humana")!=scope or approval.get("decision")!="aprobado"
            or not ce.filled(approval.get("rol")) or not ce.filled(approval.get("motivo"))):
        raise ValueError("Revisión humana específica del agregado requerida")
    receipt=v.ordinary(d,"revision-estudio.json")
    out=v.ordinary(d,"agregado-estudio.json")
    if receipt.exists() or out.exists():
        raise ValueError("Agregado ya emitido o parcial. No sobrescribir")
    misav.write(receipt,{"aprobacion":approval,"fecha":misav.now()})
    misav.write(out,summary)
    return {"archivo":str(out),"transmision":False,"estado":"aprobado_para_revision_local"}
