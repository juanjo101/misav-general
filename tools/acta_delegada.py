"""Actas internas versionadas. El agregado solo contiene categorías cerradas y conteos."""
from collections import Counter
import html
import json
import os
from pathlib import Path
import tempfile

if __package__:
    from . import misav as m, verificacion as v
else:
    import misav as m
    import verificacion as v


def pdf(path, lines, theme):
    try:
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph
    except ImportError:
        return "opcional_no_disponible"
    styles = getSampleStyleSheet()
    body = [Paragraph(html.escape(line), styles["Heading2" if i == 0 else "BodyText"])
            for i, line in enumerate(lines)]
    footer = m.identidad.furniture(theme, "Piloto técnico · Uso interno · Firma pendiente")
    SimpleDocTemplate(str(path), title="MISAV | Piloto técnico local", author="MISAV",
                      topMargin=77, bottomMargin=54, leftMargin=48, rightMargin=48).build(
                          body, onFirstPage=footer, onLaterPages=footer)
    return "generado"


def emit(f, d, s, reason=None):
    state = "bloqueado" if reason else s["fase"]
    action = reason or s["accion"]
    theme = m.identidad.internal(d)
    document = {"version_marco": m.VERSION, "estado": state, "fecha": m.now(), "accion": action, "firma": "pendiente",
                "produccion_autorizada": False, "integridad": "verificada" if s else "no_verificable"}
    totals = {"version_marco": m.VERSION, "estado": state, "revision_manual_pendiente": True}
    lines = ["MISAV | Piloto técnico local · Firma pendiente", document["fecha"],
             "Estado del informe · " + state, action]
    if s:
        ref = m.perfiles.summary(d)
        document["perfil_normativo"] = ref
        decision = m.read(d / "autorizacion.json")
        a = decision["propuesta"]
        plan = a["plan"]
        rev = s["snapshot"]["head"]
        cases = f.plan_status(d, s, rev)
        rows = {r["id"]: r for r in m.read(d / "evidencias.json")}
        attempts = []
        for e in s["eventos"]:
            if "ev" not in e:
                continue
            row = rows[e["ev"]]
            attempts.append({**e, "actual": e["revision"] == rev and e["fase"] == "final",
                             **{k: row[k] for k in ("duracion_ms", "codigo_salida", "archivo", "sha256")}})
        gates = {k: s["controles"].get(k, {"estado": "pendiente"}) for k in f.GATE_STAGE}
        counts = Counter(x["estado"] for x in cases)
        totals.update(modo=s["modo"], riesgo=s["riesgo"], intentos=len(attempts),
                      casos_aplicables=len(cases)-counts["no_aplica"], matriz=dict(counts),
                      clases=dict(Counter(e["clase"] for e in attempts)),
                      incidentes_ejecucion=sum(e["clase"] in v.INCIDENTS for e in attempts),
                      bloqueos=len(s["incidencias"]), suma_duracion_ms=sum(e["duracion_ms"] for e in attempts))
        document.update(cambio=s["cambio"], revision_evaluada=rev, autorizacion=decision,
                        autorizacion_sha256=s["autorizacion_sha256"], vence_efectivo=s["hasta"],
                        controles_tecnicos=gates, cobertura=cases, intentos=attempts, resumen=totals,
                        incidencias=s["incidencias"], transiciones=[e for e in s["eventos"] if "ev" not in e])
        label = ("DECISIÓN SIMULADA DE PRUEBA, NO APROBACIÓN HUMANA" if s["modo"] == "simulado"
                 else "Autorización humana inicial declarada. Identidad sin autenticar")
        lines.extend([label, f'{s["cambio"]} · {s["riesgo"]} · {plan["alcance"]}',
                      f'Rol {decision["rol"]} · {decision["fecha"]} · hasta {s["hasta"]}',
                      "Decisión SHA-256 " + s["autorizacion_sha256"], "Plan SHA-256 " + s["plan_sha256"],
                      a["ambiente"] + " · " + " ".join(a["interprete"]),
                      a["base"]["rama"] + " · base " + a["base"]["head"], "Revisión evaluada " + rev,
                      "Inventario · " + json.dumps(plan["inventario"], ensure_ascii=False),
                      "Suite · " + plan["suite_base"], "Controles técnicos derivados de la decisión inicial"])
        lines.insert(-1, "Perfil normativo · " + m.perfiles.caption(ref))
        lines += [f'{k} · {g.get("control","")} · {g["estado"]} {g.get("fecha","")}' for k, g in gates.items()]
        lines += [r["id"] + " · " + r["criterio"] for r in plan["requisitos"]]
        for x, t in zip(cases, plan["pruebas"]):
            lines.append(f'{x["requisito"]} / {x["id"]} · {x["tipo"]} · {x["estado"]} · ' +
                         (t["justificacion"] if x["estado"] == "no_aplica" else
                          t["comando"] + (" · RED verificado " + str(x["red_green_verificado"])
                                          if t["red_green"] else "")))
        lines += [f'Casos aplicables {totals["casos_aplicables"]} · Conformes {counts["cumple"]} · '
                  f'Fallidos {counts["no_cumple"]} · Sin ejecutar {counts["no_ejecutado"]} · '
                  f'Exclusiones {counts["no_aplica"]}',
                  f'Intentos {len(attempts)} · Incidentes de ejecución {totals["incidentes_ejecucion"]} · '
                  f'Suma de tiempos medidos {totals["suma_duracion_ms"]} ms']
        for e in attempts:
            lines += [f'{e["ev"]} · {e["prueba_id"]} · {e["fase"]} · ' +
                      ("actual" if e["actual"] else "anterior") +
                      f' · {e["clase"]} · salida {e["codigo_salida"]} · {e["duracion_ms"]} ms',
                      e["revision"] + " · " + e["fecha"], e["archivo"] + " · SHA-256 " + e["sha256"]]
        lines += [e["resultado"] + " · " + e["nueva"] + " · " + ", ".join(e["rutas"])
                  for e in document["transiciones"]]
        lines += [i["fecha"] + " · " + i["motivo"] for i in s["incidencias"]]
    lines += ["Solo evaluación local. El aislamiento depende del entorno externo. Sin certificación, "
              "publicación, producción ni autorización de investigación.",
              "Revisión pendiente · Nombre __________________ Fecha __________ Firma __________________"]
    root = v.ordinary(d, "actas/pendientes")
    folder = Path(tempfile.mkdtemp(dir=root, prefix="piloto-"))
    m.write(folder / "agregado-local.json", totals)
    body = "".join("<p>" + html.escape(line) + "</p>" for line in lines)
    if s:
        body += "<h2>Evidencias locales</h2>" + " ".join(
            '<a href="../../../' + e["archivo"] + '">' + e["ev"] + "</a>" for e in attempts)
    (folder / "acta.html").write_text(
        m.identidad.page("Acta técnica MISAV", body, theme), encoding="utf8")
    try:
        document["pdf"] = pdf(folder / "acta.pdf", lines, theme)
    except Exception:
        document["pdf"] = "error_opcional_usar_html"
    m.write(folder / "acta.json", document)
    relative = folder.relative_to(d).as_posix()
    with tempfile.NamedTemporaryFile("w", dir=d, delete=False, encoding="utf8") as file:
        file.write("# Continuidad del piloto técnico\n\n" + "\n\n".join(lines[:5]) +
                   ("\n\nRevisión evaluada " + rev + " · Fase " + s["fase"] if s else "") +
                   "\n\nActa interna en " + relative +
                   "/acta.json. Retomar con piloto-estado y piloto-lote en la misma copia e ID.\n")
    os.replace(file.name, v.ordinary(d, "CONTINUIDAD.md"))
    return {"estado": state, "accion": action, "acta": relative, "pdf": document["pdf"],
            "resumen": totals}
