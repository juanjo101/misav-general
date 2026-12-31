"""Verifica solo estructura documental. No prueba hechos, seguridad ni autorización."""
import argparse
import re
import hashlib
import json
import sys
from pathlib import Path
if __package__:
    from . import verificacion as v
else:
    import verificacion as v

ARTIFACTS = tuple(f"A{i}" for i in range(1, 9))
CONTROLS = tuple(f"C{i:02}" for i in range(1, 11))
GATES = tuple(f"G{i}" for i in range(1, 6))

def filled(x):
    return isinstance(x, str) and bool(x.strip())

def check(data):
    errors = []
    if not isinstance(data, dict): return ["El expediente debe ser un objeto JSON."]
    for field in ("id", "version_marco", "objetivo", "responsable", "entorno"):
        if not filled(data.get(field)): errors.append(f"Falta {field}")
    risk = data.get("riesgo")
    if risk not in ("R1","R2","R3"): errors.append("Perfil de riesgo no válido")
    if data.get("modo") not in ("simulado","real"): errors.append("Indicar modo real o simulado")
    artifacts = data.get("artefactos") or {}
    if not isinstance(artifacts, dict): artifacts = {}; errors.append("Artefactos no válidos")
    for k in ARTIFACTS:
        if not filled(artifacts.get(k)): errors.append(f"Sin referencia de evidencia {k}")
    controls = data.get("controles") or {}
    if not isinstance(controls, dict): controls={}; errors.append("Controles no válidos")
    for k in CONTROLS:
        row = controls.get(k, {})
        if not isinstance(row, dict): errors.append(f"{k}: entrada no válida"); continue
        st = row.get("estado")
        if st == "cumplido":
            if not filled(row.get("evidencia")): errors.append(f"{k}: falta evidencia")
        elif st == "no_aplica":
            if not filled(row.get("justificacion")) or not filled(row.get("aprobador")): errors.append(f"{k}: no aplica sin justificación y aprobación")
            if k in {"C01","C02","C03","C04","C05","C06","C10"} or (risk=="R3" and k=="C07"): errors.append(f"{k}: control mínimo obligatorio")
        else: errors.append(f"{k}: no conforme o pendiente")
    gates = data.get("decisiones") or {}
    if not isinstance(gates, dict): gates={}; errors.append("Decisiones no válidas")
    for k in GATES:
        row=gates.get(k,{})
        if not isinstance(row,dict): errors.append(f"{k}: registro no válido"); continue
        if row.get("estado") != "aprobado": errors.append(f"{k}: decisión no aprobada")
        for f in ("responsable","fecha","evidencia"):
            if not filled(row.get(f)): errors.append(f"{k}: falta {f}")
    if (gates.get("G4") if isinstance(gates.get("G4"), dict) else {}).get("estado") == "aprobado" and (controls.get("C09") if isinstance(controls.get("C09"), dict) else {}).get("estado") != "cumplido":
        errors.append("C09: G4 aprobado requiere liberación controlada documentada")
    if risk=="R3" and isinstance(controls.get("C08"), dict) and controls["C08"].get("estado") == "no_aplica":
        impact = data.get("impacto")
        if not isinstance(impact, dict) or impact.get("datos") != "no" or impact.get("servicio") != "no" or not filled(impact.get("justificacion")):
            errors.append("C08: R3 requiere respaldo/recuperación o documentar que no hay impacto sobre datos ni servicio")
    if risk=="R3":
        impl, rev = data.get("implementador"), data.get("verificador")
        if not filled(impl) or not filled(rev) or impl.strip().casefold()==rev.strip().casefold():
            errors.append("R3: no consta separación declarada de implementador y verificador")
    return errors

EV_RE = re.compile(r"EV-[0-9]{4,}")
STATES = {"cumple", "no_cumple", "informativo", "no_ejecutado", "bloqueado", "no_aplica"}

def local_json(folder, name, kind):
    path = folder / name
    if v.is_link(path) or v.is_link(folder) or not path.is_file() or path.lstat().st_nlink!=1:
        raise ValueError(f"{name}: falta archivo local ordinario")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, kind):
        raise ValueError(f"{name}: tipo incorrecto")
    return value

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024), b""): h.update(b)
    return h.hexdigest()

def manifest_index(folder, metadata):
    errors=[]; index={}; paths=set()
    rows=local_json(folder,"evidencias.json",list)
    if not rows: errors.append("Manifiesto de evidencias vacío")
    for row in rows:
        if not isinstance(row,dict):
            errors.append("Entrada de manifiesto no válida"); continue
        eid=row.get("id")
        if not isinstance(eid,str) or not EV_RE.fullmatch(eid) or eid in index:
            errors.append("ID de evidencia inválido o duplicado"); continue
        index[eid]=row
        state=row.get("estado")
        if row.get("cambio") != metadata.get("id") or row.get("etapa") not in {f"E{i}" for i in range(1,9)} or not isinstance(state,str) or state not in STATES:
            errors.append(f"{eid}: cambio, etapa o estado inválido")
        for f in ("tipo","fecha","revision","entorno","origen","ejecutor","esperado","observado"):
            if not filled(row.get(f)): errors.append(f"{eid}: falta {f}")
        filename=row.get("archivo")
        if filename is None:
            if state not in ("no_ejecutado","bloqueado","no_aplica") or row.get("sha256") is not None:
                errors.append(f"{eid}: estado/huella sin archivo")
        else:
            if not isinstance(filename,str) or not re.fullmatch(r"evidencias/"+eid+r"\.[a-z0-9]+",filename):
                errors.append(f"{eid}: ruta de archivo inválida"); continue
            f=folder/filename
            if (filename in paths or v.is_link(f) or v.is_link(f.parent) or not f.is_file()
                    or f.lstat().st_nlink!=1):
                errors.append(f"{eid}: archivo faltante, duplicado o enlace"); continue
            paths.add(filename)
            if digest(f)!=row.get("sha256"):
                errors.append(f"{eid}: huella no coincide")
        if row.get("duracion_ms") is not None and (type(row["duracion_ms"]) is not int or row["duracion_ms"]<0):
            errors.append(f"{eid}: duración inválida")
        if row.get("codigo_salida") is not None and type(row["codigo_salida"]) is not int:
            errors.append(f"{eid}: salida inválida")
        if state in ("no_ejecutado","no_aplica") and (row.get("duracion_ms") is not None or row.get("codigo_salida") is not None):
            errors.append(f"{eid}: duración/salida de prueba no ejecutada")
    return index,errors

def check_linked(path):
    """Comprueba vínculo documental local, jamás autenticidad de lo declarado."""
    if path.name!="control-cambio.json" or any(v.is_link(x) for x in (path,path.parent,path.parent.parent)):
        return ["Use el control-cambio.json de un expediente local; ejemplos: --solo-estructura"]
    folder=path.parent.resolve()
    data=local_json(folder,"control-cambio.json",dict)
    meta=local_json(folder,"metadata.json",dict)
    errors=check(data)
    if __package__:
        from . import perfiles
    else:
        import perfiles
    try:
        perfiles.verified(folder)
    except (ValueError, OSError, KeyError, TypeError, AttributeError):
        errors.append("Perfil normativo incoherente")
    for key in ("id","version_marco","riesgo","modo","responsable"):
        if data.get(key)!=meta.get(key):
            errors.append(f"metadata/control: {key} no coincide")
    if data.get("objetivo")!=meta.get("titulo"):
        errors.append("metadata/control: objetivo/título no coincide")
    if meta.get("id")!=folder.name:
        errors.append("metadata/control: ID distinto de carpeta")
    if data.get("manifest_evidencias")!="evidencias.json" or data.get("registro_documentos")!="documentos.json":
        errors.append("Rutas de manifiestos no canónicas")
    index,manifest_errors=manifest_index(folder,meta)
    errors.extend(manifest_errors)
    def refs(label,value,stage=None,positive=False):
        if not filled(value):
            return
        ids=[v.strip() for v in value.split(",")]
        if len(ids)!=len(set(ids)) or any(not EV_RE.fullmatch(v) for v in ids):
            errors.append(f"{label}: utilice IDs EV exactos separados por coma"); return
        for eid in ids:
            r=index.get(eid)
            if r is None:
                errors.append(f"{label}: {eid} no existe en manifiesto"); continue
            if not r.get("archivo"):
                errors.append(f"{label}: {eid} no tiene artefacto")
            if stage and r.get("etapa")!=stage:
                errors.append(f"{label}: {eid} pertenece a otra etapa")
            if positive and r.get("estado") not in ("cumple","informativo"):
                errors.append(f"{label}: {eid} no sustenta una aprobación declarada")
    arts=data.get("artefactos")
    if isinstance(arts,dict):
        for k in ARTIFACTS: refs(k,arts.get(k),stage="E"+k[1:])
    controls=data.get("controles")
    if isinstance(controls,dict):
        for k in CONTROLS:
            r=controls.get(k)
            if isinstance(r,dict) and r.get("estado")=="cumplido": refs(k,r.get("evidencia"),positive=True)
    gates=data.get("decisiones")
    if isinstance(gates,dict):
        for k in GATES:
            r=gates.get(k)
            if isinstance(r,dict) and r.get("estado")=="aprobado": refs(k,r.get("evidencia"),stage={"G1":"E2","G2":"E4","G3":"E6","G4":"E7","G5":"E8"}[k],positive=True)
    # Actas y firmas, si existen, se cotejan con los registros y archivos.
    for name,prefix in (("documentos.json","actas/pendientes/"),("firmas.json","actas/firmadas/")):
        rows=local_json(folder,name,list); seen=set()
        for r in rows:
            if not isinstance(r,dict):
                errors.append(f"{name}: entrada inválida"); continue
            id_=r.get("id"); fn=r.get("archivo")
            key=(id_,fn.rsplit(".",1)[-1]) if filled(id_) and isinstance(fn,str) else None
            if not filled(id_) or key in seen or not isinstance(fn,str) or not fn.startswith(prefix) or "/" in fn[len(prefix):] or not fn.endswith((".html",".pdf")):
                errors.append(f"{name}: ID/ruta inválido o duplicado"); continue
            seen.add(key); f=folder/fn
            if any(v.is_link(x) for x in (f,f.parent,f.parent.parent)) or not f.is_file() or digest(f)!=r.get("sha256"):
                errors.append(f"{name}: copia faltante/modificada: {id_}")
    return errors

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expediente",type=Path)
    parser.add_argument("--solo-estructura", action="store_true", help="Revisar muestra aislada sin validar manifest ni aprobar cierre")
    a=parser.parse_args()
    try:
        if a.solo_estructura:
            data=json.loads(a.expediente.read_text(encoding="utf-8")); errors=check(data)
        else:
            errors=check_linked(a.expediente)
            data=local_json(a.expediente.parent,"control-cambio.json",dict) if not errors else {}
    except (OSError,ValueError,TypeError,KeyError) as e:
        print("No se pudo comprobar el expediente:",e);return 2
    if errors:
        print("Expediente documental incompleto o bloqueado:")
        for e in errors: print("-",e)
        return 1
    if a.solo_estructura:
        print("Solo estructura consistente; referencias NO verificadas; no habilita cierre.")
    else:
        print("Estructura, referencias, archivos e integridad documental consistentes; no certifica hechos, firmas, identidad, seguridad ni autorización.")
    if data.get("modo")=="simulado": print("MODO SIMULADO — no acredita despliegue o pruebas reales.")
    return 0
if __name__=="__main__":
    v.utf8_console()
    sys.exit(main())
