"""Flujo local incremental MISAV. No ejecuta código del proyecto, no autentica personas,
no despliega, no envía datos. Las decisiones provienen de una aprobación humana externa."""
import argparse, hashlib, html, json, os, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
try:
    from . import misav, check_expediente as ce
except ImportError:
    import misav
    import check_expediente as ce

VERSION="1.1-flujo-candidata"
ORDER=("E1","E2","G1","E3","E4","G2","E5","E6","G3","E7","G4","E8","G5")
CONTROL={"E1":("C01",),"E2":("C02",),"E3":("C03",),"E4":("C04","C08"),"E5":("C05",),"E6":("C06","C07"),"E7":("C09",),"E8":("C10",)}
GATE_STAGE={"G1":"E2","G2":"E4","G3":"E6","G4":"E7","G5":"E8"}
GUIDE={
"E1":"Entender necesidad funcional, alcance, valor y exclusiones; inspección de solo lectura.",
"E2":"Definir requisitos y criterios funcionales/negativos/regresión. No ejecutar pruebas aún.",
"G1":"Solicitar confirmación humana de alcance, criterios y riesgo.",
"E3":"Consultar AGENTS, arquitectura, dependencias, contexto y continuidad. Solo lectura.",
"E4":"Diseñar cambio, plan de prueba, recuperación, controles; no ejecutar código ni pruebas.",
"G2":"Solicitar permiso humano para implementación/pruebas aisladas y commit local.",
"E5":"Implementar cambio concreto en rama local autorizada, conservar archivos ajenos.",
"E6":"Ejecutar pruebas reales autorizadas, registrar fallidas y repetición, revisar diff y seguridad.",
"G3":"Solicitar aceptación técnica humana; pruebas y evidencias deben estar disponibles.",
"E7":"Preparar liberación simulada/local sin despliegue; documentar no producción, estado y recuperación.",
"G4":"Solicitar autorización humana de liberación exclusivamente simulada/local; no desplegar.",
"E8":"Registrar aprendizaje, mejoras, pendientes y continuidad reproducible.",
"G5":"Solicitar cierre humano y revisar exportación de métricas sin contenido privado."}

def git(p,*args):
    return subprocess.check_output(["git","-C",str(p),*args],stderr=subprocess.DEVNULL)
def snapshot(p):
    root=Path(os.fsdecode(git(p,"rev-parse","--show-toplevel")).strip()).resolve()
    if root != p.resolve(): raise ValueError("Ejecute sobre la raíz del repositorio aislado")
    head=git(p,"rev-parse","HEAD").decode().strip()
    status=git(p,"status","--porcelain=v1","-z","--untracked-files=all","--",".",":(exclude).misav",":(exclude).misav/**")
    diff=git(p,"diff","--binary","HEAD","--",".",":(exclude).misav",":(exclude).misav/**")
    # Hash solo de salida Git; nunca se almacena diff ni lista de nombres, ni se leen
    # contenidos sin rastrear. Dirty se bloquea, no se borra ni se copia.
    rules={}
    for name in ("AGENTS.md",".misav/marco.json",".misav/instrucciones-agente.md",".misav/politica-evidencias.json",".misav/.gitignore"):
        f=p/name
        if f.is_symlink() or any(a.is_symlink() for a in f.parents if a!=p.parent and a.is_relative_to(p)):
            raise ValueError("Reglas del proyecto no pueden ser enlaces")
        if f.is_file():rules[name]=ce.digest(f)
    return {"head":head,"firma":hashlib.sha256(status+b"\0"+diff).hexdigest(),"dirty":bool(status),"reglas":rules}
def locate(p,c):
    d=misav.dossier(p,c)
    s=ce.local_json(d,"flujo.json",dict)
    if s.get("version")!=VERSION or s.get("cambio")!=c or type(s.get("paso")) is not int or s["paso"] not in range(len(ORDER)+1):
        raise ValueError("Encabezado de flujo incompatible; revisión humana")
    m=ce.local_json(d,"metadata.json",dict)
    if m.get("id")!=c or m.get("modo")!=s.get("modo") or m.get("riesgo")!=s.get("riesgo"):
        raise ValueError("Encabezado flujo/expediente incoherente")
    if (d/"control-cambio.json").is_symlink():raise ValueError("control no ordinario")
    return d,s
def save(d,s):misav.write(d/"flujo.json",s)
def next_step(s):return ORDER[s["paso"]] if s["paso"]<len(ORDER) else "EXPORTAR"
def guard(p,d,s,allow_drift=False):
    cur=snapshot(p);step=next_step(s)
    if s.get("denegado"):raise ValueError("Gate denegado. Abrir revisión humana; no se reanuda automáticamente")
    if not allow_drift and step!="E5" and cur != s["snapshot"]:
        raise ValueError("Deriva del repositorio respecto al último estado autorizado")
    if s.get("plan_sha256"):load_plan(d,s)
    rows=ce.local_json(d,"evidencias.json",list)
    if rows:
        _,errors=ce.manifest_index(d,ce.local_json(d,"metadata.json",dict))
        if errors:raise ValueError("Integridad documental: "+"; ".join(errors))
    events=s.get("eventos")
    if not isinstance(events,list) or [e["paso"] for e in events if e.get("resultado")=="avanzado"]!=list(ORDER[:s["paso"]]):
        raise ValueError("Historial de pasos incoherente")
    if {r["id"] for r in rows}!={e["ev"] for e in events if e.get("ev")}:
        raise ValueError("Registros fuera del flujo o transacción incompleta: revisión humana")
    c=ce.local_json(d,"control-cambio.json",dict)
    reopened=[e for e in events if e.get("resultado")=="reconciliacion_e6"]
    latest_e5=reopened[-1]["ev"] if reopened else None
    for event in s["eventos"]:
        if event.get("resultado")=="avanzado":
            step0=event["paso"];eid=event["ev"]
            if not any(row["id"]==eid and row.get("archivo") for row in rows):
                raise ValueError("Evidencia histórica ausente")
            if step0.startswith("E") and c["artefactos"].get("A"+step0[1:])!=(latest_e5 if step0=="E5" and latest_e5 else eid):
                raise ValueError("Referencia de etapa alterada")
            if step0.startswith("G") and (c["decisiones"][step0].get("evidencia")!=eid or c["decisiones"][step0].get("estado")!="aprobado"):
                raise ValueError("Decisión histórica alterada")
    if reopened:
        if c["artefactos"].get("A5")!=latest_e5 or c["controles"]["C05"].get("evidencia")!=latest_e5:
            raise ValueError("Referencia de reconciliación alterada")
        for e in reopened:
            matches=[r for r in rows if r["id"]==e["ev"] and r["etapa"]=="E5" and r["tipo"]=="reconciliacion-e6"]
            if len(matches)!=1 or matches[0]["revision"]!=e.get("nueva"):
                raise ValueError("Historial de reconciliación incoherente")
    return cur
CATEGORIES=("funcional_normal","funcional_negativa","frontera","integracion","regresion","seguridad","datos","rendimiento","recuperacion")
def validate_plan(value):
    if not isinstance(value,dict) or not isinstance(value.get("alcance"),str) or not value["alcance"].strip() or not isinstance(value.get("suite_base"),str) or not value["suite_base"].strip():
        raise ValueError("Plan requiere alcance del cambio e inventario/suite base")
    req=value.get("requisitos");tests=value.get("pruebas")
    if not isinstance(req,list) or not req or not isinstance(tests,list) or not tests:raise ValueError("Plan requiere requisitos y pruebas")
    rid=set();tid=set();cats=set();covered=set()
    for q in req:
        if not isinstance(q,dict) or not isinstance(q.get("id"),str) or not re.fullmatch(r"RQ-[0-9]{2,}",q["id"]) or q["id"] in rid or not ce.filled(q.get("criterio")):raise ValueError("Requisito inválido/duplicado")
        rid.add(q["id"])
    for t in tests:
        if not isinstance(t,dict) or not isinstance(t.get("id"),str) or not re.fullmatch(r"T-[0-9]{2,}",t["id"]) or t["id"] in tid or t.get("requisito") not in rid or t.get("tipo") not in CATEGORIES or type(t.get("critica")) is not bool:
            raise ValueError("Prueba inválida/duplicada o requisito/tipo no válido")
        tid.add(t["id"]);cats.add(t["tipo"])
        if t.get("aplicabilidad")=="no_aplica":
            if t["critica"] or not ce.filled(t.get("justificacion")):raise ValueError("Prueba crítica no puede excluirse; no aplica requiere justificación")
        elif t.get("aplicabilidad")=="aplica":
            if not all(ce.filled(t.get(k)) for k in ("precondicion","comando","esperado","alcance")):raise ValueError("Prueba aplicable requiere precondición, comando, esperado y alcance")
            if t.get("origen") not in ("existente","nueva") or type(t.get("red_green")) is not bool or (not t["red_green"] and not ce.filled(t.get("justificacion_red_green"))):
                raise ValueError("Prueba necesita origen y criterio red-green o justificación")
            covered.add(t["requisito"])
        else:raise ValueError("Aplicabilidad inválida")
    if cats!=set(CATEGORIES):raise ValueError("Plan debe examinar las nueve categorías, con exclusiones justificadas")
    if covered!=rid:raise ValueError("Requisito sin prueba aplicable")
    if not any(t["tipo"]=="funcional_normal" and t["aplicabilidad"]=="aplica" for t in tests):raise ValueError("Falta prueba funcional normal")
    return value
def load_plan(d,s):
    path=d/"plan-verificacion.json"
    if not path.is_file() or path.is_symlink() or ce.digest(path)!=s.get("plan_sha256"):raise ValueError("Plan de verificación ausente o alterado")
    return validate_plan(ce.local_json(d,path.name,dict))
def plan_status(d,s,revision):
    plan=load_plan(d,s);rows={r["id"]:r for r in ce.local_json(d,"evidencias.json",list)}
    result=[]
    for t in plan["pruebas"]:
        attempts=[(e,rows[e["ev"]]) for e in s["eventos"] if e.get("prueba_id")==t["id"] and e.get("ev") in rows]
        current=[(e,r) for e,r in attempts if r["revision"]==revision]
        last=current[-1][1] if current else None
        state="no_aplica" if t["aplicabilidad"]=="no_aplica" else last["estado"] if last else "no_ejecutado"
        red_green_ok=bool(last and last["estado"]=="cumple" and any(r["estado"]=="no_cumple" and r["revision"]!=revision for _,r in attempts))
        result.append({"id":t["id"],"origen":t.get("origen"),"red_green_requerido":t.get("red_green",False),"red_green_verificado":red_green_ok,"requisito":t["requisito"],"tipo":t["tipo"],"critica":t["critica"],"estado":state,"ev":last["id"] if last else None,"codigo_salida":last["codigo_salida"] if last else None,"duracion_ms":last["duracion_ms"] if last else None,"intentos":len(attempts)})
    return result
def require_coverage(d,s,revision):
    incomplete=[t["id"] for t in plan_status(d,s,revision) if t["estado"] not in ("cumple","no_aplica") or (t["red_green_requerido"] and not t["red_green_verificado"])]
    if incomplete:raise ValueError("Verificación incompleta/fallida para la revisión actual: "+", ".join(incomplete))
def start(p,c,titulo,riesgo,modo):
    # No iniciar si hay cambios de usuario. Antes de escribir, caller confirma
    # ambiente aislado. No se ejecutan scripts de proyecto ni se editan AGENTS existentes.
    before=snapshot(p)
    if before["dirty"]:return {"estado":"bloqueado_dirty","snapshot":before,"accion":"Preserve el árbol original. Cree y autorice un worktree/copia del commit; no stash, reset ni copiar secretos."}
    if riesgo=="R3":return {"estado":"bloqueado_r3","accion":"R3 requiere plan humano independiente y barreras verificadas; este piloto fluido local admite R1/R2 únicamente."}
    if not (p/".misav").exists():misav.init(p)
    else:misav.cfg(p)
    d=misav.create(p,c,titulo,riesgo,"Rol técnico autorizado",modo)
    ctl=ce.local_json(d,"control-cambio.json",dict)
    ctl["entorno"]="local aislado";misav.write(d/"control-cambio.json",ctl)
    s={"version":VERSION,"cambio":c,"riesgo":riesgo,"modo":modo,"inicio":misav.now(),"paso":0,"snapshot":snapshot(p),"baseline":before,"eventos":[],"denegado":False}
    save(d,s)
    return {"estado":"iniciado","paso":"E1","accion":GUIDE["E1"]}
def status(p,c):
    d,s=locate(p,c);cur=guard(p,d,s);step=next_step(s)
    return {"cambio":c,"paso":step,"accion":GUIDE.get(step,"Generar exportaciones locales"),"pausar_humano":step.startswith("G"),"eventos":len(s["eventos"]),"snapshot":cur}
def append(d,s,step,result,eid=None):
    s["eventos"].append({"paso":step,"resultado":result,"ev":eid,"fecha":misav.now()})
    if result=="avanzado":s["paso"]+=1
    save(d,s)
def stage(p,c,step,file,state,controls,command,ms,exitcode,exceptions=(),justification="",plan_file=None):
    d,s=locate(p,c);cur=guard(p,d,s);expected=next_step(s)
    if step!=expected or not step.startswith("E"):
        raise ValueError(f"Paso fuera de secuencia; siguiente {expected}")
    if state=="cumplido":raise ValueError("Vocabulario: evidencia cumple; control cumplido se asigna internamente")
    if step in ("E1","E2","E3","E4") and (command or ms is not None or exitcode is not None):
        row=misav.register(p,c,step,"desviacion-pre-G2","informativo",cur["head"],"local aislado","declaracion de ejecución previa","rol ejecutor","no ejecutar antes de G2","ejecución anticipada declarada",archivo=file,confirmed=True,command=command,duration_ms=ms,exit_code=exitcode)
        s["denegado"]=True;append(d,s,step,"desviacion_pre_G2",row["id"]);raise ValueError("Ejecución anterior a G2 declarada; registrada desviación, revisión humana obligatoria")
    new_plan=None
    if step in ("E2","E4") and state in ("cumple","informativo"):
        if not plan_file:raise ValueError("E2/E4 requieren plan de verificación revisable")
        pp=misav.source(p,plan_file,True);plan=validate_plan(json.loads(pp.read_text(encoding="utf8")))
        if step=="E4":
            if plan!=load_plan(d,s):raise ValueError("Plan E2 modificado; revisión de alcance y nuevo gate")
        elif (d/"plan-verificacion.json").exists():raise ValueError("Plan anterior existe; no sobrescribir")
        else:
            new_plan=plan
    if step=="E5":
        # Este flujo requiere commit local aislado para fijar revisión; archivos de
        # documentación creados por init pueden permanecer sin rastrear.
        if cur["head"]==s["baseline"]["head"]:raise ValueError("E5: no consta nuevo commit local de implementación")
        if cur["firma"]!=s["snapshot"]["firma"] or cur["reglas"]!=s["snapshot"]["reglas"]:
            raise ValueError("E5: cambios no registrados por commit local o modificación de reglas; revisión humana")
    if step=="E6" and state=="cumple":require_coverage(d,s,cur["head"])
    if step=="E6" and state=="cumple" and (not command or ms is None or exitcode!=0):
        raise ValueError("E6: aprobación técnica requiere comando declarado, duración observada y salida 0")
    if len(set(controls))!=len(controls) or any(x not in CONTROL[step] for x in controls):
        raise ValueError("Controles no correspondientes a la etapa")
    allowed_exceptions={"E4":{"C08"},"E6":{"C07"}}.get(step,set())
    if set(exceptions)-allowed_exceptions or set(controls)&set(exceptions) or (exceptions and not justification.strip()):
        raise ValueError("Excepción no permitida, duplicada o sin justificación")
    if state in ("cumple","informativo") and set(controls)|set(exceptions)!=set(CONTROL[step]):
        raise ValueError("Indique explícitamente controles de etapa evaluados; no se autodeclaran")
    row=misav.register(p,c,step,"resultado-etapa",state,cur["head"],"local aislado","registro local revisable","rol ejecutor","entregable de etapa", "resultado declarado en copia",archivo=file,confirmed=True,command=command,duration_ms=ms,exit_code=exitcode)
    if state not in ("cumple","informativo") or (step=="E6" and state!="cumple"):
        append(d,s,step,"no_avanzado",row["id"]);return {"estado":"no_avanzado","paso":step,"ev":row["id"]}
    if new_plan is not None:
        misav.write(d/"plan-verificacion.json",new_plan);s["plan_sha256"]=ce.digest(d/"plan-verificacion.json")
    cdata=ce.local_json(d,"control-cambio.json",dict);cdata["artefactos"]["A"+step[1:]]=row["id"]
    for key in controls:cdata["controles"][key].update(estado="cumplido",evidencia=row["id"])
    for key in exceptions:cdata["controles"][key].update(estado="no_aplica",evidencia=row["id"],justificacion=justification,aprobador="")
    misav.write(d/"control-cambio.json",cdata)
    s["snapshot"]=cur;append(d,s,step,"avanzado",row["id"])
    return status(p,c)
def record_early_deviation(p,c,file,confirm):
    if not confirm:raise ValueError("Confirmación de revisión humana requerida")
    d,s=locate(p,c);cur=guard(p,d,s,allow_drift=True)
    if next_step(s) not in ("E1","E2","G1","E3","E4","G2") or cur==s["snapshot"]:
        raise ValueError("No consta deriva previa a G2 en este flujo; documentar incidente por separado")
    stage0=next_step(s) if next_step(s).startswith("E") else GATE_STAGE[next_step(s)]
    row=misav.register(p,c,stage0,"desviacion-mutacion-pre-g2","informativo",cur["head"],"local aislado","declaración revisada","rol ejecutor","no mutar antes de G2","deriva observada antes de registro G2; no convalidada",archivo=file,confirmed=True)
    s["denegado"]=True;append(d,s,next_step(s),"desviacion_mutacion_pre_G2",row["id"])
    return {"estado":"bloqueado","ev":row["id"],"accion":"Conservar el expediente; abrir nuevo ID enlazado y nueva revisión/permiso con baseline autorizado. No retroactivar G2."}

def review_drift(p,c):
    """Read-only; do not change the protected historical baseline."""
    d,s=locate(p,c);cur=guard(p,d,s,allow_drift=True)
    if next_step(s)!="E6":raise ValueError("Reconciliación solo en E6 antes del cierre técnico/G3")
    if s["riesgo"] not in ("R1","R2"):raise ValueError("Riesgo fuera del flujo")
    prev=s["snapshot"]
    if cur["head"]==prev["head"]:raise ValueError("No hay revisión nueva; no se puede convalidar cambios sucios")
    if cur["firma"]!=prev["firma"] or cur["reglas"]!=prev["reglas"]:
        raise ValueError("Dirty/deriva de reglas: no reconciliar; preserve cambios ajenos")
    subprocess.check_call(["git","-C",str(p),"merge-base","--is-ancestor",prev["head"],cur["head"]],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    revs=git(p,"rev-list","--reverse","--ancestry-path",prev["head"]+".."+cur["head"]).decode().splitlines()
    if not revs:raise ValueError("Sin commits nuevos")
    paths=set()
    for rev in revs:
        parents=git(p,"rev-list","--parents","-n","1",rev).decode().split()
        if len(parents)!=2:raise ValueError("Merge no permitido en reconciliación")
        paths.update(os.fsdecode(x) for x in git(p,"diff-tree","--no-commit-id","--name-only","--no-renames","-r","-z",rev).split(b"\0") if x)
    if not paths:raise ValueError("No hay rutas modificadas")
    for path in paths:
        if any(x in (".misav","AGENTS.md",".git","..") for x in Path(path).parts) or path.startswith("/") or (p/path).is_symlink():
            raise ValueError("Ruta protegida o enlace; revisar en nuevo expediente")
    diff=git(p,"diff","--binary",prev["head"],cur["head"])
    return {"revision_anterior":prev["head"],"revision_nueva":cur["head"],"diff_sha256":hashlib.sha256(diff).hexdigest(),"rutas":sorted(paths),"commits":revs,"estado":"requiere_revision_y_autorizacion_humana","advertencia":"Cambio ya ocurrido; no implica permiso retroactivo. Toda prueba aplicable se repite en nueva revisión."}

def reconcile(p,c,file,confirm,approved_paths):
    if not confirm:raise ValueError("Se exige autorización humana específica para reconciliar")
    d,s=locate(p,c)
    info=review_drift(p,c)
    if set(approved_paths)!=set(info["rutas"]) or len(approved_paths)!=len(set(approved_paths)):
        raise ValueError("Rutas modificadas no coinciden con las autorizadas")
    source=misav.source(p,file,True);approval=json.loads(source.read_text(encoding="utf8"))
    fields=("revision_anterior","revision_nueva","diff_sha256","rutas")
    if any(approval.get(k)!=info[k] for k in fields) or approval.get("decision")!="aprobado" or approval.get("alcance_y_riesgo_sin_cambio") is not True or not ce.filled(approval.get("motivo")) or not ce.filled(approval.get("rol")):
        raise ValueError("Decisión no corresponde a diff/revisión/rutas o alcance/riesgo cambiado; nuevo expediente")
    # Se documenta el hecho y una decisión posterior de continuación, jamás se retrodata.
    cur=snapshot(p);previous=s["snapshot"];ctl=ce.local_json(d,"control-cambio.json",dict)
    if cur["head"]!=info["revision_nueva"] or cur["firma"]!=previous["firma"] or cur["reglas"]!=previous["reglas"]:
        raise ValueError("Deriva durante revisión; repetir diagnóstico")
    row=misav.register(p,c,"E5","reconciliacion-e6","informativo",cur["head"],"local aislado","revisión posterior declarada","rol aprobador","revisión y alcance reconciliados", "desviación por nueva revisión; continuidad autorizada sin retroactividad",archivo=file,confirmed=True)
    ctl["artefactos"]["A5"]=row["id"];ctl["controles"]["C05"].update(estado="cumplido",evidencia=row["id"])
    for k in ("C06","C07"):ctl["controles"][k].update(estado="pendiente",evidencia="",justificacion="",aprobador="")
    misav.write(d/"control-cambio.json",ctl)
    s["snapshot"]=cur;s["eventos"].append({"paso":"E5","resultado":"reconciliacion_e6","ev":row["id"],"fecha":misav.now(),"anterior":info["revision_anterior"],"nueva":info["revision_nueva"],"diff_sha256":info["diff_sha256"]});save(d,s)
    return {"estado":"reconciliado","paso":"E6","ev":row["id"],"revision":cur["head"],"accion":"Reejecutar TODAS las pruebas aplicables en la revisión nueva; no usar cobertura previa. G1/G2 históricos conservados."}

def test_event(p,c,file,command,ms,exitcode,test_id,result_state,observed):
    d,s=locate(p,c);cur=guard(p,d,s);step=next_step(s)
    if not command.strip() or ms<0:raise ValueError("Comando y duración de prueba reales requeridos")
    if step not in ("E5","E6"):
        stage0=step if step.startswith("E") else GATE_STAGE.get(step,"E8")
        row=misav.register(p,c,stage0,"desviacion-prueba-fuera-secuencia","informativo",cur["head"],"local aislado","ejecución declarada","rol ejecutor","ejecutar solo E5/E6","prueba fuera de secuencia",archivo=file,confirmed=True,command=command,duration_ms=ms,exit_code=exitcode)
        s["denegado"]=True;append(d,s,step,"desviacion_prueba_fuera_secuencia",row["id"]);raise ValueError("Prueba fuera de secuencia documentada; revisión humana")
    plan=load_plan(d,s);test=next((t for t in plan["pruebas"] if t["id"]==test_id),None)
    if not test or test["aplicabilidad"]!="aplica" or command!=test["comando"] or not observed.strip():
        raise ValueError("ID, comando, aplicabilidad u observado fuera del plan")
    if result_state=="cumple" and exitcode!=0:raise ValueError("Salida no cero no puede declararse cumple")
    if result_state not in ("cumple","no_cumple"):raise ValueError("Resultado de ejecución inválido")
    row=misav.register(p,c,step,"resultado-prueba",result_state,cur["head"],"local aislado","ejecución declarada","rol ejecutor",test["esperado"],test_id+": "+observed,archivo=file,confirmed=True,requirement=test["requisito"],command=command,duration_ms=ms,exit_code=exitcode)
    s["eventos"].append({"paso":step,"resultado":"prueba_ejecutada","ev":row["id"],"fecha":misav.now(),"prueba_id":test_id});save(d,s)
    return {"estado":"registrado","paso":step,"ev":row["id"],"codigo_salida":exitcode}
def gate(p,c,step,decision,file,role,confirm):
    if not confirm:raise ValueError("Registre exclusivamente confirmación humana explícita previa")
    d,s=locate(p,c);cur=guard(p,d,s)
    if step!=next_step(s) or not step.startswith("G"):raise ValueError("Gate fuera de secuencia")
    if step=="G3" and decision=="aprobado":require_coverage(d,s,cur["head"])
    if decision not in ("aprobado","rechazado","pospuesto"):raise ValueError("Decisión inválida")
    # El archivo de decisión ya revisado contiene la aprobación/excepción real;
    # este programa no autentica su emisor ni autoriza por sí mismo.
    row=misav.register(p,c,GATE_STAGE[step],"decision-humana-declarada","informativo",cur["head"],"local aislado","decisión humana declarada","rol aprobador","decisión explícita","decisión "+decision,archivo=file,confirmed=True)
    ctl=ce.local_json(d,"control-cambio.json",dict);ctl["decisiones"][step].update(estado=decision,responsable=role,fecha=misav.now(),evidencia=row["id"])
    if decision=="aprobado":
        for key in {"G2":("C08",),"G3":("C07",)}.get(step,()):
            if ctl["controles"][key]["estado"]=="no_aplica":ctl["controles"][key]["aprobador"]=role+" — "+row["id"]
    misav.write(d/"control-cambio.json",ctl)
    if decision!="aprobado":
        s["denegado"]=True;append(d,s,step,decision,row["id"]);return {"estado":"bloqueado","paso":step,"ev":row["id"]}
    append(d,s,step,"avanzado",row["id"])
    if step=="G5":return export(p,c)
    return status(p,c)
def export(p,c):
    d,s=locate(p,c);guard(p,d,s)
    if next_step(s)!="EXPORTAR":raise ValueError("No se exporta cierre antes de G5")
    errors=ce.check_linked(d/"control-cambio.json")
    if errors:raise ValueError("Cierre documental bloqueado: "+"; ".join(errors))
    # Acta interna no saneada automáticamente, separada del resumen seguro por diseño.
    for fmt in ("html","pdf"):
        doc="FLUJO-INTERNO-"+fmt.upper()
        target=d/"actas/pendientes"/f"{doc}.{fmt}"
        if target.exists():continue
        try:misav.report(p,c,doc,fmt,"expediente")
        except ValueError:
            if fmt!="pdf":raise
            try:import reportlab
            except ImportError:continue
            raise
    ctl=ce.local_json(d,"control-cambio.json",dict);rows=ce.local_json(d,"evidencias.json",list)
    byid={r["id"]:r for r in rows}
    plan=load_plan(d,s);statusrows=plan_status(d,s,s["snapshot"]["head"])
    full_matrix=[]
    for t,res in zip(plan["pruebas"],statusrows):
        rr=byid.get(res["ev"],{})
        full_matrix.append({**t,**res,"observado":rr.get("observado"),"revision":rr.get("revision")})
    internal=d/"matriz-interna.json"
    if internal.is_symlink():raise ValueError("Matriz interna no admite enlace")
    if internal.exists():
        if ce.local_json(d,internal.name,list)!=full_matrix:raise ValueError("Matriz interna anterior incoherente")
    else:misav.write(internal,full_matrix)
    # Allowlist only categorical fields. No objective, command, outputs, names,
    # filenames, hashes, revisions, timestamps, raw evidence, or free text.
    summary={"tipo":"prueba_tecnica_formativa_no_investigacion","version_flujo":VERSION,"version_marco":misav.VERSION,"perfil":s["riesgo"],"modo":s["modo"],"estado":"borrador_para_revision_manual","etapas":[{"etapa":k,"estado":"registrada","ev":v} for k,v in ctl["artefactos"].items()],"controles":[{"id":k,"estado":v["estado"]} for k,v in ctl["controles"].items()],"decisiones":[{"gate":k,"estado":v["estado"]} for k,v in ctl["decisiones"].items()],"evidencias":[{"id":r["id"],"etapa":r["etapa"],"estado":r["estado"],"duracion_ms":r["duracion_ms"],"codigo_salida":r["codigo_salida"]} for r in rows],"numero_gates_aprobados_declarados":5,"intervenciones_humanas_reales":"no_medidas","tiempo_activo_ms":None,"eventos_flujo":len(s["eventos"]),"desviaciones_registradas":sum(e["resultado"].startswith("desviacion") or e["resultado"]=="reconciliacion_e6" for e in s["eventos"]),"matriz_verificacion":plan_status(d,s,s["snapshot"]["head"]),"cobertura_no_aplica_justificacion":"Las exclusiones y sus motivos concretos se conservan en la matriz interna; revisar antes de compartir.","pruebas_ejecutadas":[{"id":r["id"],"etapa":r["etapa"],"estado":r["estado"],"duracion_ms":r["duracion_ms"],"codigo_salida":r["codigo_salida"]} for r in rows if r["tipo"]=="resultado-prueba"],"elapsed_seconds":int((datetime.fromisoformat(s["eventos"][-1]["fecha"])-datetime.fromisoformat(s["inicio"])).total_seconds()),"mejoras_propuestas":(["Revisar las causas de las etapas no avanzadas y mejorar criterios/plantillas antes de repetir."] if any(e["resultado"]=="no_avanzado" for e in s["eventos"]) else ["Revisar carga documental y claridad de los puntos de decisión con el usuario; no hay medición de esfuerzo activo."]),"limite":"No prueba identidad, autoridad, verdad, eficacia o anonimato; revisar antes de compartir. Sin transmisión automática."}
    out=d/"exportacion";out.mkdir(exist_ok=True)
    if out.is_symlink():raise ValueError("Exportación no puede ser enlace")
    j=out/"resumen-tecnico.json";h=out/"resumen-tecnico.html";pdf=out/"resumen-tecnico.pdf"
    # Reanudación: no sobrescribir revisión ya generada; la primera exportación es inmutable.
    manifest=out/"integridad-exportacion.json"
    if any(f.is_symlink() for f in (j,h,pdf,manifest)):raise ValueError("Exportación no admite enlaces")
    if manifest.exists():
        hashes=ce.local_json(out,manifest.name,dict)
        if set(hashes)-{j.name,h.name,pdf.name}:raise ValueError("Manifiesto de exportación inválido")
        for name,digest in hashes.items():
            f=out/name
            if not f.is_file() or ce.digest(f)!=digest:raise ValueError("Exportación previamente generada alterada")
    elif j.exists() or h.exists() or pdf.exists():
        raise ValueError("Exportación previa parcial sin manifiesto; revisión humana, no sobrescribir")
    if j.exists():
        if ce.local_json(out,j.name,dict)!=summary:raise ValueError("Resumen anterior incoherente con estado actual")
    else:misav.write(j,summary)
    def lines():
        yield ("MISAV — Prueba técnica","Borrador para revisión manual; sin datos de estudio.")
        for k,v in summary.items():
            if not isinstance(v,(list,dict)):yield(k,str(v))
        for group in ("etapas","controles","decisiones","matriz_verificacion","evidencias"):
            yield(group,"")
            for row in summary[group]:yield(" / ".join(row.keys())," / ".join(str(x) for x in row.values()))
    if not h.exists():
        h.write_text('<!doctype html><html lang="es"><meta charset="utf-8"><title>MISAV</title><h1>MISAV — resumen técnico</h1><table>'+''.join('<tr><th>'+html.escape(a)+'</th><td>'+html.escape(b)+'</td></tr>' for a,b in lines())+'</table>',encoding="utf8")
    pdf_state="disponible" if pdf.exists() else "no_disponible"
    if not pdf.exists():
        try:
            from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
            from reportlab.lib.styles import getSampleStyleSheet
            styles=getSampleStyleSheet()
        except ImportError:pass
        else:
            story=[Paragraph(html.escape(a)+": "+html.escape(b),styles["BodyText"]) for a,b in lines()]
            SimpleDocTemplate(str(pdf),title="MISAV resumen técnico").build(story);pdf_state="disponible"
    misav.write(manifest,{f.name:ce.digest(f) for f in (j,h,pdf) if f.is_file()})
    return {"estado":"exportado_borrador","json":str(j),"html":str(h),"pdf":str(pdf) if pdf_state=="disponible" else None,"pdf_estado":pdf_state,"transmision":False}
def main():
    a=argparse.ArgumentParser(description=__doc__)
    sub=a.add_subparsers(dest="cmd",required=True)
    for name in ("diagnostico","iniciar","siguiente","registrar","prueba","decision","exportar","revisar-deriva","reconciliar-e6","registrar-desviacion-g2"):
        p=sub.add_parser(name);p.add_argument("--proyecto",type=Path,required=True)
        if name!="diagnostico":p.add_argument("--cambio",required=True)
        if name=="iniciar":
            p.add_argument("--titulo",required=True);p.add_argument("--riesgo",choices=["R1","R2","R3"],required=True);p.add_argument("--modo",choices=["real","simulado"],required=True);p.add_argument("--confirmar-aislado",action="store_true")
        if name=="registrar":
            p.add_argument("--etapa",required=True);p.add_argument("--archivo",required=True);p.add_argument("--estado",required=True);p.add_argument("--controles",nargs="*",default=[]);p.add_argument("--plan");p.add_argument("--excepciones",nargs="*",default=[]);p.add_argument("--justificacion",default="");p.add_argument("--comando",default="");p.add_argument("--duracion-ms",type=int);p.add_argument("--codigo-salida",type=int);p.add_argument("--confirmar-sanitizado",action="store_true")
        if name=="prueba":
            p.add_argument("--archivo",required=True);p.add_argument("--id-prueba",required=True);p.add_argument("--estado",choices=["cumple","no_cumple"],required=True);p.add_argument("--observado",required=True);p.add_argument("--comando",required=True);p.add_argument("--duracion-ms",type=int,required=True);p.add_argument("--codigo-salida",type=int,required=True);p.add_argument("--confirmar-sanitizado",action="store_true")
        if name=="registrar-desviacion-g2":
            p.add_argument("--archivo",required=True);p.add_argument("--confirmar-humano",action="store_true")
        if name=="reconciliar-e6":
            p.add_argument("--archivo",required=True);p.add_argument("--ruta",action="append",required=True);p.add_argument("--confirmar-humano",action="store_true")
        if name=="decision":
            p.add_argument("--gate",required=True);p.add_argument("--estado",required=True);p.add_argument("--archivo",required=True);p.add_argument("--rol",required=True);p.add_argument("--confirmar-humano",action="store_true")
    o=a.parse_args();p=o.proyecto.resolve()
    try:
        if o.cmd=="diagnostico":r=snapshot(p)
        elif o.cmd=="iniciar":
            if not o.confirmar_aislado:raise ValueError("Confirme ambiente aislado autorizado")
            r=start(p,o.cambio,o.titulo,o.riesgo,o.modo)
        elif o.cmd=="siguiente":r=status(p,o.cambio)
        elif o.cmd=="registrar":
            if not o.confirmar_sanitizado:raise ValueError("Revisión/saneamiento previo obligatorio")
            r=stage(p,o.cambio,o.etapa,o.archivo,o.estado,o.controles,o.comando,o.duracion_ms,o.codigo_salida,o.excepciones,o.justificacion,o.plan)
        elif o.cmd=="prueba":
            if not o.confirmar_sanitizado:raise ValueError("Revisión/saneamiento previo obligatorio")
            r=test_event(p,o.cambio,o.archivo,o.comando,o.duracion_ms,o.codigo_salida,o.id_prueba,o.estado,o.observado)
        elif o.cmd=="registrar-desviacion-g2":r=record_early_deviation(p,o.cambio,o.archivo,o.confirmar_humano)
        elif o.cmd=="revisar-deriva":r=review_drift(p,o.cambio)
        elif o.cmd=="reconciliar-e6":r=reconcile(p,o.cambio,o.archivo,o.confirmar_humano,o.ruta)
        elif o.cmd=="decision":r=gate(p,o.cambio,o.gate,o.estado,o.archivo,o.rol,o.confirmar_humano)
        else:r=export(p,o.cambio)
        print(json.dumps(r,ensure_ascii=False,indent=2));return 1 if r.get("estado","").startswith(("bloqueado","no_avanzado")) else 0
    except (ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError) as e:
        print("BLOQUEADO:",e,file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
