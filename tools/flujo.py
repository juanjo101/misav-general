"""Flujo local incremental MISAV. Ejecutar y piloto-lote lanzan casos autorizados. No autentica personas,
no despliega, no envía datos. Las decisiones provienen de una aprobación humana externa."""
import argparse, hashlib, html, json, os, re, subprocess, sys
from contextlib import nullcontext
import tempfile
if __package__:
    from . import practicas
else:
    import practicas
from datetime import datetime, timezone
from pathlib import Path
try:
    from . import misav, check_expediente as ce, verificacion as v
except ImportError:
    import misav
    import check_expediente as ce
    import verificacion as v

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

git = v.git
def snapshot(p):
    root,gitdir,head,branch=os.fsdecode(git(p,"rev-parse","--show-toplevel","--absolute-git-dir",
                                           "HEAD","--symbolic-full-name","HEAD")).splitlines()
    root=Path(root).resolve()
    if root != p.resolve(): raise ValueError("Ejecute sobre la raíz del repositorio aislado")
    status=git(p,"status","--porcelain=v1","-z","--ignore-submodules=none","--untracked-files=all","--",".",":(exclude).misav",":(exclude).misav/**")
    tracked=any(x and not x.startswith(b"?? ") for x in status.split(b"\0"))
    diff=git(p,"diff","--no-ext-diff","--no-textconv","--binary","HEAD","--",".",":(exclude).misav",":(exclude).misav/**") if tracked else b""
    # Hash solo de salida Git; nunca se almacena diff ni lista de nombres, ni se leen
    # contenidos sin rastrear. Dirty se bloquea, no se borra ni se copia.
    rules={}
    for name in ("AGENTS.md",".misav/marco.json",".misav/instrucciones-agente.md",".misav/politica-evidencias.json",".misav/.gitignore"):
        f=v.ordinary(p,name)
        if f.is_file():rules[name]=ce.digest(f)
    return {"head":head,"firma":hashlib.sha256(status+b"\0"+diff).hexdigest(),"dirty":bool(status),"reglas":rules,
            "rama":branch,"worktree":v.fingerprint([str(root),str(Path(gitdir).resolve())])}
def locate(p,c):
    raw=v.ordinary(p,Path(".misav")/"expedientes"/misav.ident(c))
    for name in ("flujo.json","metadata.json","control-cambio.json","evidencias.json","plan-verificacion.json","evidencias","artefactos"):
        v.ordinary(raw,name)
    d=misav.dossier(p,c)
    misav.perfiles.verified(d)
    s=ce.local_json(d,"flujo.json",dict)
    if s.get("version")!=VERSION or s.get("cambio")!=c or type(s.get("paso")) is not int or s["paso"] not in range(len(ORDER)+1):
        raise ValueError("Encabezado de flujo incompatible; revisión humana")
    m=ce.local_json(d,"metadata.json",dict)
    if m.get("id")!=c or m.get("modo")!=s.get("modo") or m.get("riesgo")!=s.get("riesgo"):
        raise ValueError("Encabezado flujo/expediente incoherente")
    if (d/"control-cambio.json").is_symlink():raise ValueError("control no ordinario")
    if s["riesgo"] not in ("R1","R2") or s["modo"] not in ("real","simulado"):
        raise ValueError("Perfil fuera del flujo local")
    if ("integridad" in s or "proyecto" in s) and s.get("integridad")!=seal(d,s):
        raise ValueError("Estado, plan, control o manifiesto alterado. Conservar expediente y revisar")
    return d,s

def seal(d,s):
    files={n:ce.digest(d/n) for n in ("metadata.json","control-cambio.json","evidencias.json")}
    return v.fingerprint([files,{k:value for k,value in s.items() if k!="integridad"}])

def save(d,s):
    s["integridad"]=seal(d,s)
    misav.write(d/"flujo.json",s)
def next_step(s):return ORDER[s["paso"]] if s["paso"]<len(ORDER) else "EXPORTAR"
def guard(p,d,s,allow_drift=False,historical=False):
    cur=s["snapshot"] if historical else snapshot(p)
    step=next_step(s)
    if s.get("esquema")==2:
        if any(not cur.get(k) or cur[k]!=s["baseline"].get(k) for k in ("rama","worktree")):
            raise ValueError("Rama o worktree distinto del autorizado")
    elif not historical:
        cur={k:cur[k] for k in s["snapshot"]}
    if s.get("denegado"):raise ValueError("Gate denegado. Abrir revisión humana; no se reanuda automáticamente")
    if not allow_drift and step!="E5" and cur != s["snapshot"]:
        raise ValueError("Deriva del repositorio respecto al último estado autorizado")
    if s.get("plan_sha256"):load_plan(d,s)
    rows=ce.local_json(d,"evidencias.json",list)
    if rows:
        for row in rows:
            if row.get("archivo"):v.ordinary(d,row["archivo"])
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
    if not historical:
        if s.get("propuesta") and proposal(p,s["propuesta"]["origen"])!=s["propuesta"]:
            raise ValueError("Origen de la propuesta alterado")
        validate_links(p,d,s,rows,cur["head"])
    return cur
CATEGORIES=("funcional_normal","funcional_negativa","frontera","integracion","regresion","seguridad","datos","rendimiento","recuperacion")
def validate_plan(value, *, legacy=False, stored=False):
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
            v.validate_case(t)
            if not stored and not legacy and "estrategia" in t:
                if __package__:
                    from . import incremental
                else:
                    import incremental
                incremental.case_policy(t,criterion(value,t))
            covered.add(t["requisito"])
        else:raise ValueError("Aplicabilidad inválida")
    if cats!=set(CATEGORIES):raise ValueError("Plan debe examinar las nueve categorías, con exclusiones justificadas")
    if covered!=rid:raise ValueError("Requisito sin prueba aplicable")
    if not any(t["tipo"]=="funcional_normal" and t["aplicabilidad"]=="aplica" for t in tests):raise ValueError("Falta prueba funcional normal")
    applicable=[t for t in tests if t["aplicabilidad"]=="aplica"]
    if (not legacy or any("estrategia" in t for t in applicable)) and not all("estrategia" in t for t in applicable):
        raise ValueError("Completar estrategia en todos los casos aplicables")
    return value
def load_plan(d,s):
    path=d/"plan-verificacion.json"
    if not path.is_file() or path.is_symlink() or ce.digest(path)!=s.get("plan_sha256"):raise ValueError("Plan de verificación ausente o alterado")
    return validate_plan(ce.local_json(d,path.name,dict),legacy=s.get("esquema")!=2,stored=True)

def structured_green(d,s,plan,t,event,row,revision):
    if (s.get("esquema")!=2 or "estrategia" not in t or event.get("fase")!="final"
            or event.get("clase")!="aprobado" or event.get("revision")!=revision
            or row["tipo"]!="resultado-prueba" or row["etapa"]!="E6" or row["estado"]!="cumple"
            or row["codigo_salida"]!=0 or row["comando_declarado"]!=t["comando"]
            or row["requisito"]!=t["requisito"] or row["archivo"]!="evidencias/"+row["id"]+".json"):
        return False
    data=ce.local_json(d,row["archivo"],dict)
    expected={"fase":"final","clase":"aprobado","salida_saneada":"aprobado","codigo_salida":0,
              "duracion_ms":row["duracion_ms"],"revision":revision,"cambio":s["cambio"],
              "prueba_id":t["id"],"criterio":criterion(plan,t),"requisito":t["requisito"],
              "comando":t["comando"],"caso_sha256":v.fingerprint(t),"plan_sha256":s["plan_sha256"],
              "ambiente":event["ambiente"]}
    objects=data.get("objetos",{})
    if "adaptador" in t:
        if (t["adaptador"] == v.adaptadores.EXTERNAL
                or v.fingerprint(data.get("runtime")) != t["runtime_sha256"]
                or data.get("politica_sha256") != v.fingerprint(data.get("politica"))
                or event["ambiente"] != [t["adaptador"],t["runtime_sha256"],data["politica_sha256"]]
                or objects != v.tree(d.parents[2],revision,t["harness"]+t["fuentes"])
                or not all(objects.values())
                or data.get("fuentes_sha256") != {
                    name:hashlib.sha256(v.git(d.parents[2],"cat-file","blob",oid)).hexdigest()
                    for name,oid in objects.items()}
                or data.get("cantidad_observada") != v.adaptadores.expected(t)):
            return False
    return (not data.get("preflight") and data.get("cantidad_observada",1)==v.adaptadores.expected(t)
            and all(data.get(k)==val for k,val in expected.items()) and bool(event["ambiente"])
            and set(objects)==set(t["harness"]+t["fuentes"]) and all(objects.values())
            and event["harness"]=={name:objects[name] for name in t["harness"]})
def plan_status(d,s,revision):
    plan=load_plan(d,s);rows={r["id"]:r for r in ce.local_json(d,"evidencias.json",list)}
    result=[]
    for t in plan["pruebas"]:
        attempts=[(e,rows[e["ev"]]) for e in s["eventos"] if e.get("prueba_id")==t["id"] and e.get("ev") in rows and e["resultado"]=="prueba_ejecutada"]
        current=[(e,r) for e,r in attempts if r["revision"]==revision and e["paso"]=="E6"]
        last=current[-1][1] if current else None
        state="no_aplica" if t["aplicabilidad"]=="no_aplica" else last["estado"] if last else "no_ejecutado"
        links=[e for e in s["eventos"] if e["resultado"]=="red_vinculado" and e["prueba_id"]==t["id"]]
        final=current[-1][0] if current else {}
        verified=bool(last and structured_green(d,s,plan,t,final,last,revision))
        if state=="cumple" and not verified:
            state="declarado_no_verificado"
        if t.get("adaptador")==v.adaptadores.EXTERNAL and state!="no_aplica":
            state="declarado_no_verificado"
        red=any(r["estado"]=="no_cumple" and r["revision"]!=revision and r["codigo_salida"]==1
                and e.get("clase")=="asercion_fallida" and e.get("harness")==final.get("harness")
                and e.get("ambiente")==final.get("ambiente") for e,r in attempts)
        red_green_ok=bool(t.get("red_green") and verified and (red or links))
        result.append({"id":t["id"],"origen":t.get("origen"),"red_green_requerido":t.get("red_green",False),"red_green_verificado":red_green_ok,"requisito":t["requisito"],"tipo":t["tipo"],"critica":t["critica"],"estado":state,"ev":last["id"] if last else None,"codigo_salida":last["codigo_salida"] if last else None,"duracion_ms":last["duracion_ms"] if last else None,"intentos":len(attempts)})
        result[-1].update(estrategia=t.get("estrategia","declarada"),historicos=len(links),
                          clase=final.get("clase","sin_clasificar" if last else "no_ejecutado"))
        result[-1]["ejecucion_verificada"]=verified
        if state=="declarado_no_verificado":
            result[-1]["clase"]="sin_clasificar"
        if t["aplicabilidad"]=="no_aplica":
            result[-1].update(estrategia="no_aplica",origen=None,red_green_requerido=False)
    return result
def require_coverage(d,s,revision):
    if s.get("esquema")!=2:raise ValueError("Expediente legado no verificable. Abrir continuación con nuevo G1/G2")
    validate_plan(load_plan(d,s))
    if baseline_pending(d,s,s["snapshot"]):raise ValueError("Falta baseline reproducible o recuperación")
    incomplete=[t["id"] for t in plan_status(d,s,revision) if t["estado"] not in ("cumple","no_aplica") or (t["red_green_requerido"] and not t["red_green_verificado"])]
    if incomplete:raise ValueError("Verificación incompleta/fallida para la revisión actual: "+", ".join(incomplete))
def start(p,c,titulo,riesgo,modo,origin=None,reason=None,perfil=None):
    # No iniciar si hay cambios de usuario. Antes de escribir, caller confirma
    # ambiente aislado. No se ejecutan scripts de proyecto ni se editan AGENTS existentes.
    before=snapshot(p)
    if not before["rama"].startswith("refs/heads/"):raise ValueError("Seleccione una rama local autorizada")
    if before["dirty"]:return {"estado":"bloqueado_dirty","snapshot":before,"accion":"Preserve el árbol original. Cree y autorice un worktree/copia del commit; no stash, reset ni copiar secretos."}
    if riesgo=="R3":return {"estado":"bloqueado_r3","accion":"R3 requiere plan humano independiente y barreras verificadas; este piloto fluido local admite R1/R2 únicamente."}
    v.ordinary(p,Path(".misav")/"expedientes"/misav.ident(c))
    if origin:
        if not ce.filled(reason):raise ValueError("Indique motivo y nuevo alcance de la propuesta")
        prior=proposal(p,origin)
    misav.perfiles.resolve(perfil,riesgo)
    if not (p/".misav").exists():misav.init(p)
    else:misav.cfg(p)
    d=misav.create(p,c,titulo,riesgo,"Rol técnico autorizado",modo,perfil)
    ctl=ce.local_json(d,"control-cambio.json",dict)
    ctl["entorno"]="local, aislamiento declarado";misav.write(d/"control-cambio.json",ctl)
    s={"version":VERSION,"cambio":c,"riesgo":riesgo,"modo":modo,"inicio":misav.now(),"paso":0,"snapshot":snapshot(p),"baseline":before,"eventos":[],"denegado":False}
    s["proyecto"]=v.fingerprint(str(p.resolve()))
    s["esquema"]=2
    if origin:s.update(propuesta=prior,motivo=reason)
    save(d,s)
    return {"estado":"iniciado","paso":"E1","accion":GUIDE["E1"]}
def status(p,c):
    d,s=locate(p,c);cur=guard(p,d,s);step=next_step(s)
    return describe(d,s,cur,step)

def describe(d,s,cur,step):
    c=s["cambio"]
    state={"cambio":c,"paso":step,"accion":GUIDE.get(step,"Generar exportaciones locales"),"pausar_humano":step.startswith("G"),"eventos":len(s["eventos"]),"snapshot":cur}
    if s.get("plan_sha256"):
        state["matriz"]=plan_status(d,s,cur["head"])
        if step in ("G1","G2") and s.get("propuesta"):
            state["revision_propuesta"]=approval_fields(s,step)
        if step=="E5":
            pending=baseline_pending(d,s,cur)
            if pending:
                state.update(accion="Antes de implementar, ejecutar baseline o revisar incidente y alcance de recuperación",pendientes=pending)
        if step=="E6":
            state["pendientes"]=[r["id"] for r in state["matriz"] if r["estado"] not in ("cumple","no_aplica") or r["red_green_requerido"] and not r["red_green_verificado"]]
    return state
def append(d,s,step,result,eid=None):
    s["eventos"].append({"paso":step,"resultado":result,"ev":eid,"fecha":misav.now()})
    if result=="avanzado":s["paso"]+=1
    save(d,s)
def stage(p,c,step,file,state,controls,command,ms,exitcode,exceptions=(),justification="",plan_file=None):
    v.ordinary(p,file)
    if plan_file:v.ordinary(p,plan_file)
    d,s=locate(p,c);cur=guard(p,d,s);expected=next_step(s)
    if step!=expected or not step.startswith("E"):
        raise ValueError(f"Paso fuera de secuencia; siguiente {expected}")
    if state=="cumplido":raise ValueError("Vocabulario: evidencia cumple; control cumplido se asigna internamente")
    if step in ("E1","E2","E3","E4") and (command or ms is not None or exitcode is not None):
        row=misav.register(p,c,step,"desviacion-pre-G2","informativo",cur["head"],"local, aislamiento declarado","declaracion de ejecución previa","rol ejecutor","no ejecutar antes de G2","ejecución anticipada declarada",archivo=file,confirmed=True,command=command,duration_ms=ms,exit_code=exitcode)
        s["denegado"]=True;append(d,s,step,"desviacion_pre_G2",row["id"]);raise ValueError("Ejecución anterior a G2 declarada; registrada desviación, revisión humana obligatoria")
    new_plan=None
    if step in ("E2","E4") and state in ("cumple","informativo"):
        if not plan_file:raise ValueError("E2/E4 requieren plan de verificación revisable")
        pp=misav.source(p,plan_file,True);plan=validate_plan(json.loads(pp.read_text(encoding="utf8")))
        if plan.get("archivos_nuevos"):
            raise ValueError("La declaración de creación por fases requiere una propuesta delegada nueva")
        if step=="E4":
            if plan!=load_plan(d,s):raise ValueError("Plan E2 modificado; revisión de alcance y nuevo gate")
        elif (d/"plan-verificacion.json").exists():raise ValueError("Plan anterior existe; no sobrescribir")
        else:
            new_plan=plan
    if step=="E5":
        if baseline_pending(d,s,cur):raise ValueError("Baseline pendiente o incidente sin recuperación autorizada. Revisar siguiente o abrir nuevo G1/G2")
        if s.get("esquema")!=2:raise ValueError("Expediente legado. Abrir continuación antes de implementar")
        allowed={name for case in load_plan(d,s)["pruebas"] if case["aplicabilidad"]=="aplica"
                 for name in case["fuentes"]+(case["harness"] if case["origen"]=="nueva" else [])}
        v.check_history(p,s["baseline"]["head"],cur["head"],allowed)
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
    row=misav.register(p,c,step,"resultado-etapa",state,cur["head"],"local, aislamiento declarado","registro local revisable","rol ejecutor","entregable de etapa", "resultado declarado en copia",archivo=file,confirmed=True,command=command,duration_ms=ms,exit_code=exitcode)
    if state not in ("cumple","informativo") or (step=="E6" and state!="cumple"):
        append(d,s,step,"no_avanzado",row["id"]);return {"estado":"no_avanzado","paso":step,"ev":row["id"]}
    if new_plan is not None:
        misav.write(d/"plan-verificacion.json",new_plan);s["plan_sha256"]=ce.digest(d/"plan-verificacion.json")
    cdata=ce.local_json(d,"control-cambio.json",dict);cdata["artefactos"]["A"+step[1:]]=row["id"]
    for key in controls:cdata["controles"][key].update(estado="cumplido",evidencia=row["id"])
    for key in exceptions:cdata["controles"][key].update(estado="no_aplica",evidencia=row["id"],justificacion=justification,aprobador="")
    misav.write(d/"control-cambio.json",cdata)
    s["snapshot"]=cur;append(d,s,step,"avanzado",row["id"])
    return describe(d,s,cur,next_step(s))
def record_early_deviation(p,c,file,confirm):
    if not confirm:raise ValueError("Confirmación de revisión humana requerida")
    d,s=locate(p,c);cur=guard(p,d,s,allow_drift=True)
    if next_step(s) not in ("E1","E2","G1","E3","E4","G2") or cur==s["snapshot"]:
        raise ValueError("No consta deriva previa a G2 en este flujo; documentar incidente por separado")
    stage0=next_step(s) if next_step(s).startswith("E") else GATE_STAGE[next_step(s)]
    row=misav.register(p,c,stage0,"desviacion-mutacion-pre-g2","informativo",cur["head"],"local, aislamiento declarado","declaración revisada","rol ejecutor","no mutar antes de G2","deriva observada antes de registro G2; no convalidada",archivo=file,confirmed=True)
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
    git(p,"merge-base","--is-ancestor",prev["head"],cur["head"])
    revs=git(p,"rev-list","--reverse","--ancestry-path",prev["head"]+".."+cur["head"]).decode().splitlines()
    if not revs:raise ValueError("Sin commits nuevos")
    paths=set()
    for rev in revs:
        parents=git(p,"rev-list","--parents","-n","1",rev).decode().split()
        if len(parents)!=2:raise ValueError("Merge no permitido en reconciliación")
        paths.update(os.fsdecode(x) for x in git(p,"diff-tree","--no-commit-id","--name-only","--no-renames","-r","-z",rev).split(b"\0") if x)
    if not paths:raise ValueError("No hay rutas modificadas")
    for path in paths:
        v.ordinary(p,path)
        if any(x in (".misav","AGENTS.md",".git","..") for x in Path(path).parts) or path.startswith("/") or (p/path).is_symlink():
            raise ValueError("Ruta protegida o enlace; revisar en nuevo expediente")
    diff=git(p,"diff","--no-ext-diff","--no-textconv","--binary",prev["head"],cur["head"])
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
    row=misav.register(p,c,"E5","reconciliacion-e6","informativo",cur["head"],"local, aislamiento declarado","revisión posterior declarada","rol aprobador","revisión y alcance reconciliados", "desviación por nueva revisión; continuidad autorizada sin retroactividad",archivo=file,confirmed=True)
    ctl["artefactos"]["A5"]=row["id"];ctl["controles"]["C05"].update(estado="cumplido",evidencia=row["id"])
    for k in ("C06","C07"):ctl["controles"][k].update(estado="pendiente",evidencia="",justificacion="",aprobador="")
    misav.write(d/"control-cambio.json",ctl)
    s["snapshot"]=cur;s["eventos"].append({"paso":"E5","resultado":"reconciliacion_e6","ev":row["id"],"fecha":misav.now(),"anterior":info["revision_anterior"],"nueva":info["revision_nueva"],"diff_sha256":info["diff_sha256"]});save(d,s)
    return {"estado":"reconciliado","paso":"E6","ev":row["id"],"revision":cur["head"],"accion":"Reejecutar TODAS las pruebas aplicables en la revisión nueva; no usar cobertura previa. G1/G2 históricos conservados."}

def test_event(p,c,file,command,ms,exitcode,test_id,result_state,observed):
    d,s=locate(p,c);cur=guard(p,d,s);step=next_step(s)
    if not command.strip() or (result_state!="no_ejecutado" and (ms is None or ms<0 or exitcode is None)):raise ValueError("Comando y duración de prueba reales requeridos")
    if step not in ("E5","E6"):
        stage0=step if step.startswith("E") else GATE_STAGE.get(step,"E8")
        row=misav.register(p,c,stage0,"desviacion-prueba-fuera-secuencia","informativo",cur["head"],"local, aislamiento declarado","ejecución declarada","rol ejecutor","ejecutar solo E5/E6","prueba fuera de secuencia",archivo=file,confirmed=True,command=command,duration_ms=ms,exit_code=exitcode)
        s["denegado"]=True;append(d,s,step,"desviacion_prueba_fuera_secuencia",row["id"]);raise ValueError("Prueba fuera de secuencia documentada; revisión humana")
    plan=load_plan(d,s);test=next((t for t in plan["pruebas"] if t["id"]==test_id),None)
    if not test or test["aplicabilidad"]!="aplica" or command!=test["comando"] or not observed.strip():
        raise ValueError("ID, comando, aplicabilidad u observado fuera del plan")
    if result_state=="cumple" and exitcode!=0:raise ValueError("Salida no cero no puede declararse cumple")
    if s.get("esquema")==2 or "estrategia" in test:raise ValueError("Plan automatizado. Use ejecutar para capturar el resultado")
    if result_state not in ("cumple","no_cumple","no_ejecutado"):raise ValueError("Resultado de ejecución inválido")
    if cur["firma"]!=s["snapshot"]["firma"] or cur["reglas"]!=s["snapshot"]["reglas"]:
        raise ValueError("No atribuir pruebas con deriva a un commit")
    evidence=misav.source(p,v.ordinary(p,file),True)
    output=evidence.read_text(encoding="utf8",errors="replace") if evidence.suffix in (".log",".txt",".md") else ""
    kind=v.declared(exitcode,output,command,result_state)
    if result_state=="cumple" and kind!="aprobado":raise ValueError("Salida incompatible con resultado aprobado")
    harness=None
    if command.startswith("python -B ") and len(command.split())>=3:
        entry=command.split()[2]
        harness=v.tree(p,cur["head"],[entry])
        if kind=="asercion_fallida" and not harness[entry]:kind="otro"
    row=misav.register(p,c,step,"resultado-prueba",result_state,cur["head"],"local, aislamiento declarado","ejecución declarada","rol ejecutor",test["esperado"],test_id+": "+observed,archivo=file,confirmed=True,requirement=test["requisito"],command=command,duration_ms=ms,exit_code=exitcode)
    s["eventos"].append({"paso":step,"resultado":"prueba_ejecutada","ev":row["id"],"fecha":misav.now(),"prueba_id":test_id,"clase":kind,"harness":harness,"criterio":criterion(plan,test)});save(d,s)
    return {"estado":"registrado","paso":step,"ev":row["id"],"codigo_salida":exitcode,"clase":kind}
def gate(p,c,step,decision,file,role,confirm):
    v.ordinary(p,file)
    if not confirm:raise ValueError("Registre exclusivamente confirmación humana explícita previa")
    d,s=locate(p,c);cur=guard(p,d,s)
    if step!=next_step(s) or not step.startswith("G"):raise ValueError("Gate fuera de secuencia")
    if not ce.filled(role):raise ValueError("Falta rol humano")
    if decision=="aprobado" and step in ("G1","G2") and s.get("propuesta"):
        approval=misav.read(misav.source(p,v.ordinary(p,file),True))
        if approval!={**approval_fields(s,step),"decision":decision,"rol":role}:
            raise ValueError("Decisión ajena a la nueva propuesta, gate o plan")
    if step=="G3" and decision=="aprobado":require_coverage(d,s,cur["head"])
    if decision not in ("aprobado","rechazado","pospuesto"):raise ValueError("Decisión inválida")
    # El archivo de decisión ya revisado contiene la aprobación/excepción real;
    # este programa no autentica su emisor ni autoriza por sí mismo.
    row=misav.register(p,c,GATE_STAGE[step],"decision-humana-declarada","informativo",cur["head"],"local, aislamiento declarado","decisión humana declarada","rol aprobador","decisión explícita","decisión "+decision,archivo=file,confirmed=True)
    ctl=ce.local_json(d,"control-cambio.json",dict);ctl["decisiones"][step].update(estado=decision,responsable=role,fecha=misav.now(),evidencia=row["id"])
    if decision=="aprobado":
        for key in {"G2":("C08",),"G3":("C07",)}.get(step,()):
            if ctl["controles"][key]["estado"]=="no_aplica":ctl["controles"][key]["aprobador"]=role+" — "+row["id"]
    misav.write(d/"control-cambio.json",ctl)
    if decision!="aprobado":
        s["denegado"]=True;append(d,s,step,decision,row["id"]);return {"estado":"bloqueado","paso":step,"ev":row["id"]}
    append(d,s,step,"avanzado",row["id"])
    if step=="G5":return export(p,c)
    return describe(d,s,cur,next_step(s))
def practice_data(d,s):
    plan=load_plan(d,s) if s.get("plan_sha256") else {"requisitos":[],"pruebas":[]}
    matrix=plan_status(d,s,s["snapshot"]["head"]) if plan["pruebas"] else []
    return practicas.build(d,s,plan,matrix)

def practice_report(p,c,action,file=None,confirm=False):
    d,s=locate(p,c)
    cur=guard(p,d,s)
    if cur!=s["snapshot"]:
        raise ValueError("Registrar la revisión antes de presentar el informe")
    if action=="practicas":
        return practicas.issue(d,practice_data(d,s))
    if next_step(s)!="EXPORTAR" or ce.check_linked(d/"control-cambio.json"):
        raise ValueError("Agregado solo después de G5 y verificación documental")
    require_coverage(d,s,cur["head"])
    return practicas.study(d,practice_data(d,s),file,confirm)

def export(p,c):
    d,s=locate(p,c);guard(p,d,s)
    if next_step(s)!="EXPORTAR":raise ValueError("No se exporta cierre antes de G5")
    errors=ce.check_linked(d/"control-cambio.json")
    if errors:raise ValueError("Cierre documental bloqueado: "+"; ".join(errors))
    previous=v.ordinary(d,"exportacion/integridad-exportacion.json")
    if s.get("esquema")!=2 and previous.exists():
        # Los cierres anteriores se leen sin reinterpretar ni regenerar su matriz.
        folder=previous.parent
        hashes=ce.local_json(folder,previous.name,dict)
        paths={fmt:v.ordinary(folder,"resumen-tecnico."+fmt) for fmt in ("json","html","pdf")}
        if (not {paths["json"].name,paths["html"].name}<=set(hashes)
                or set(hashes)!={f.name for f in paths.values() if f.is_file()}
                or any(ce.digest(folder/k)!=val for k,val in hashes.items())):
            raise ValueError("Exportación histórica alterada")
        return {"estado":"exportado_borrador","transmision":False,
                "pdf_estado":"disponible" if paths["pdf"].exists() else "no_disponible",
                **{fmt:str(f) if f.exists() else None for fmt,f in paths.items()}}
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
    if v.is_link(internal):raise ValueError("Matriz interna no admite enlace")
    if internal.exists():
        if ce.local_json(d,internal.name,list)!=full_matrix:raise ValueError("Matriz interna anterior incoherente")
    else:misav.write(internal,full_matrix)
    # Allowlist only categorical fields. No objective, command, outputs, names,
    # filenames, hashes, revisions, timestamps, raw evidence, or free text.
    summary={"tipo":"prueba_tecnica_formativa_no_investigacion","version_flujo":VERSION,"version_marco":misav.VERSION,"perfil":s["riesgo"],"modo":s["modo"],"estado":"borrador_para_revision_manual","etapas":[{"etapa":k,"estado":"registrada","ev":v} for k,v in ctl["artefactos"].items()],"controles":[{"id":k,"estado":v["estado"]} for k,v in ctl["controles"].items()],"decisiones":[{"gate":k,"estado":v["estado"]} for k,v in ctl["decisiones"].items()],"evidencias":[{"id":r["id"],"etapa":r["etapa"],"estado":r["estado"],"duracion_ms":r["duracion_ms"],"codigo_salida":r["codigo_salida"]} for r in rows],"numero_gates_aprobados_declarados":5,"intervenciones_humanas_reales":"no_medidas","tiempo_activo_ms":None,"eventos_flujo":len(s["eventos"]),"desviaciones_registradas":sum(e["resultado"].startswith("desviacion") or e["resultado"]=="reconciliacion_e6" for e in s["eventos"]),"matriz_verificacion":plan_status(d,s,s["snapshot"]["head"]),"cobertura_no_aplica_justificacion":"Las exclusiones y sus motivos concretos se conservan en la matriz interna; revisar antes de compartir.","pruebas_ejecutadas":[{"id":r["id"],"etapa":r["etapa"],"estado":r["estado"],"duracion_ms":r["duracion_ms"],"codigo_salida":r["codigo_salida"]} for r in rows if r["tipo"]=="resultado-prueba"],"elapsed_seconds":int((datetime.fromisoformat(s["eventos"][-1]["fecha"])-datetime.fromisoformat(s["inicio"])).total_seconds()),"mejoras_propuestas":(["Revisar las causas de las etapas no avanzadas y mejorar criterios/plantillas antes de repetir."] if any(e["resultado"]=="no_avanzado" for e in s["eventos"]) else ["Revisar carga documental y claridad de los puntos de decisión con el usuario; no hay medición de esfuerzo activo."]),"limite":"No prueba identidad, autoridad, verdad, eficacia o anonimato; revisar antes de compartir. Sin transmisión automática."}
    events={e["ev"]:e for e in s["eventos"]}
    if set(ctl["artefactos"])!=set(ce.ARTIFACTS) or set(ctl["controles"])!=set(ce.CONTROLS) or set(ctl["decisiones"])!=set(ce.GATES):
        raise ValueError("Campos adicionales en el resumen. Revisar control")
    if any(x["clase"] not in v.CLASSES|{"sin_clasificar"} for x in statusrows):
        raise ValueError("Clase de prueba no válida")
    executions=summary["pruebas_ejecutadas"]
    for item in executions:
        event=events[item["id"]]
        kind=event.get("clase","sin_clasificar")
        if kind not in v.CLASSES|{"sin_clasificar"}:raise ValueError("Clase no permitida")
        if event.get("fase","declarada") not in ("baseline","harness","recuperacion","final","declarada") or not re.fullmatch(r"T-[0-9]{2,}",event["prueba_id"]):
            raise ValueError("Fase o ID fuera de catálogo")
        item.update(clase=kind,prueba=event["prueba_id"],fase=event.get("fase","declarada"),
                    actual=byid[item["id"]]["revision"]==s["snapshot"]["head"] and event["paso"]=="E6")
    summary["no_ejecutadas"]=[x for x in executions if x["clase"]=="no_ejecutado"]
    executions[:]=[x for x in executions if x["clase"]!="no_ejecutado"]
    summary["red_historicos"]=[{"ev":e["ev"],"prueba":e["prueba_id"]} for e in events.values() if e["resultado"]=="red_vinculado"]
    summary["incidentes"]=[x for x in executions if x["clase"] in v.INCIDENTS]
    summary["ejecuciones_actuales"]=sum(x["actual"] for x in executions)
    summary["ejecuciones_previas"]=len(executions)-summary["ejecuciones_actuales"]
    summary["vinculos_historicos"]=len(summary["red_historicos"])
    summary["total_incidentes"]=len(summary["incidentes"])
    out=d/"exportacion";out.mkdir(exist_ok=True)
    if v.is_link(out):raise ValueError("Exportación no puede ser enlace")
    j=out/"resumen-tecnico.json";h=out/"resumen-tecnico.html";pdf=out/"resumen-tecnico.pdf"
    # Reanudación: no sobrescribir revisión ya generada; la primera exportación es inmutable.
    manifest=out/"integridad-exportacion.json"
    if any(v.is_link(f) for f in (j,h,pdf,manifest)):raise ValueError("Exportación no admite enlaces")
    if manifest.exists():
        hashes=ce.local_json(out,manifest.name,dict)
        if not {j.name,h.name}<=set(hashes) or set(hashes)!={f.name for f in (j,h,pdf) if f.is_file()}:
            raise ValueError("Manifiesto de exportación inválido")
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
        for group in ("etapas","controles","decisiones","matriz_verificacion","evidencias","pruebas_ejecutadas","red_historicos","incidentes","no_ejecutadas"):
            yield(group,"")
            for row in summary[group]:yield(" / ".join(row.keys())," / ".join(str(x) for x in row.values()))
    if not h.exists():
        body='<h1>Resumen técnico</h1><table>'+''.join(
            '<tr><th>'+html.escape(a)+'</th><td>'+html.escape(b)+'</td></tr>' for a,b in lines())+'</table>'
        h.write_text(misav.identidad.page("Resumen MISAV",body,misav.identidad.public()),encoding="utf8")
    pdf_state="disponible" if pdf.exists() else "no_disponible"
    if not manifest.exists() and not pdf.exists():
        try:
            from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
            from reportlab.lib.styles import getSampleStyleSheet
            styles=getSampleStyleSheet()
        except ImportError:pass
        else:
            story=[Paragraph(html.escape(a)+": "+html.escape(b),styles["BodyText"]) for a,b in lines()]
            footer=misav.identidad.furniture(misav.identidad.public(),"Resumen técnico · Revisión pendiente")
            SimpleDocTemplate(str(pdf),title="MISAV resumen técnico",topMargin=misav.identidad.PDF_TOP,bottomMargin=54).build(
                story,onFirstPage=footer,onLaterPages=footer)
            pdf_state="disponible"
    if not manifest.exists():misav.write(manifest,{f.name:ce.digest(f) for f in (j,h,pdf) if f.is_file()})
    report=practicas.issue(d,practice_data(d,s))
    return {"estado":"exportado_borrador","json":str(j),"html":str(h),"pdf":str(pdf) if pdf_state=="disponible" else None,"pdf_estado":pdf_state,"transmision":False,"acta_practicas":report}
def criterion(plan, case):
    return next(q["criterio"] for q in plan["requisitos"] if q["id"]==case["requisito"])


def get_case(plan, test_id):
    case=next((t for t in plan["pruebas"] if t["id"]==test_id), None)
    if not case or case["aplicabilidad"]!="aplica" or "estrategia" not in case:
        raise ValueError("Caso fuera del plan de ejecución")
    return case


def proposal(p, origin):
    folder, old=locate(p,origin)
    if old.get("proyecto",v.fingerprint(str(p.resolve())))!=v.fingerprint(str(p.resolve())):
        raise ValueError("Origen de otro proyecto")
    if old.get("plan_sha256"):load_plan(folder,old)
    if old["eventos"]:
        _,errors=ce.manifest_index(folder,ce.local_json(folder,"metadata.json",dict))
        if errors:raise ValueError("Expediente previo inconsistente")
    return {"origen":origin,"flujo_sha256":ce.digest(folder/"flujo.json"),
            "manifiesto_sha256":ce.digest(folder/"evidencias.json"),
            "control_sha256":ce.digest(folder/"control-cambio.json"),
            "plan_sha256":old.get("plan_sha256")}


def approval_fields(s,step):
    return {"cambio":s["cambio"],"gate":step,"plan_sha256":s["plan_sha256"],
            "propuesta":s["propuesta"],"motivo":s["motivo"],"baseline":s["baseline"]["head"]}


def generated(p,c,d,data,**fields):
    v.ordinary(d,"artefactos")
    with tempfile.TemporaryDirectory(dir=d/"artefactos") as tmp:
        target=Path(tmp)/"registro.json"
        misav.write(target,data)
        return misav.register(p,c,archivo=target,confirmed=True,environment="local, aislamiento declarado",**fields)


def needs_base(t):
    return "estrategia" in t and t.get("origen")=="existente" and t.get("adaptador")!=v.adaptadores.EXTERNAL


def baseline_pending(d,s,cur):
    pending=[]
    for t in load_plan(d,s)["pruebas"]:
        if not needs_base(t) or t["aplicabilidad"]!="aplica":continue
        cases=[e for e in s["eventos"] if e.get("prueba_id")==t["id"] and e.get("fase")=="baseline"]
        if not cases:
            pending.append({"id":t["id"],"accion":"ejecutar --fase baseline antes de mutar"})
            continue
        base=cases[-1]
        if base["clase"] in ("aprobado","asercion_fallida"):continue
        recoveries=[e for e in s["eventos"] if e.get("prueba_id")==t["id"] and e.get("fase")=="recuperacion"]
        recovered=bool(recoveries and recoveries[-1]["clase"] in ("aprobado","asercion_fallida"))
        if recovered and recoveries[-1]["revision"]!=cur["head"]:
            git(d.parents[2],"merge-base","--is-ancestor",recoveries[-1]["revision"],cur["head"])
        if not recovered:
            pending.append({"id":t["id"],"incidente":base["ev"],"clase":base["clase"],
                            "accion":"Recuperar solo rutas autorizadas y ejecutar --fase recuperacion" if t.get("recuperar") else "Nuevo alcance y G1/G2"})
    return pending


def execute(p,c,test_id,phase,confirm):
    if not confirm:raise ValueError("Confirme aislamiento externo y ejecución autorizada")
    d,s=locate(p,c)
    if s.get("esquema")!=2 or phase not in ("baseline","recuperacion","harness","final"):
        raise ValueError("Se requiere un expediente nuevo con fase y ámbito de ejecución autorizados")
    step=next_step(s)
    if step!=("E6" if phase=="final" else "E5") or not any(
            e["paso"]=="G2" and e["resultado"]=="avanzado" for e in s["eventos"]):
        raise ValueError("Esperar a que G2 conste y siguiente indique E5. Final solo en E6")
    cur=guard(p,d,s)
    if cur["firma"]!=s["snapshot"]["firma"] or cur["reglas"]!=s["snapshot"]["reglas"]:
        raise ValueError("Cambios sin commit o reglas alteradas")
    rev=cur["head"]
    plan=load_plan(d,s)
    t=get_case(plan,test_id)
    baseline=s["baseline"]["head"]
    if phase=="baseline":
        if cur!=s["snapshot"] or rev!=baseline or not needs_base(t):
            raise ValueError("Baseline solo sobre Git original sin mutación y caso existente")
    if phase=="recuperacion":
        todo=baseline_pending(d,s,cur)
        if (not t.get("recuperar") or rev==baseline or any("incidente" not in r for r in todo)
                or not any(r["id"]==test_id for r in todo)):
            raise ValueError("Recuperación sin incidente, alcance o baseline completo")
        v.check_history(p,baseline,rev,t["recuperar"])
        v.preflight(p,t["harness"]+t["fuentes"],rev)
    if phase=="harness" and (t["origen"]!="nueva" or baseline_pending(d,s,cur)):
        raise ValueError("Harness nuevo solo después de baseline")
    if phase=="harness":
        recovered=[e["revision"] for e in s["eventos"] if e.get("fase")=="recuperacion"
                   and e["clase"] in ("aprobado","asercion_fallida")]
        start_rev=recovered[-1] if recovered else baseline
        if rev==start_rev:raise ValueError("Versione primero el harness nuevo autorizado")
        allowed={path for case in plan["pruebas"] if case.get("origen")=="nueva"
                 and case["aplicabilidad"]=="aplica" for path in case["harness"]}
        v.check_history(p,start_rev,rev,allowed)
    result=v.run(p,rev,t)
    if snapshot(p)!=cur:raise ValueError("Deriva durante ejecución. Revisar incidente")
    data=record_execution(p,c,d,s,plan,t,step,phase,rev,result)
    save(d,s)
    return {"estado":"registrado" if data["clase"]=="aprobado" else "no_avanzado",
            "ev":s["eventos"][-1]["ev"],**data}


def record_execution(p,c,d,s,plan,t,step,phase,rev,result):
    test_id=t["id"]
    kind=result["clase"]
    data={**result,"fase":phase,"revision":rev,"cambio":c,"prueba_id":test_id,
          "comando":t["comando"],"criterio":criterion(plan,t),"requisito":t["requisito"],
          "caso_sha256":v.fingerprint(t),"plan_sha256":s["plan_sha256"]}
    preparation=result.get("preflight",False)
    row=generated(p,c,d,data,stage=step,kind="incidente-preflight" if preparation else "resultado-prueba",
                  state="cumple" if kind=="aprobado" else "no_cumple",revision=rev,
                  origin="ejecución local, aislamiento declarado, fase "+phase,actor="coordinador local",
                  expected=t["esperado"],observed=test_id+": "+kind,requirement=t["requisito"],
                  command=t["comando"],duration_ms=result["duracion_ms"],exit_code=result["codigo_salida"])
    event={"paso":step,"resultado":"prueba_no_ejecutada" if preparation else "prueba_ejecutada","ev":row["id"],"fecha":row["fecha"],
           "prueba_id":test_id,"fase":phase,"clase":kind,"revision":rev,"ambiente":result["ambiente"],
           "harness":{name:result["objetos"][name] for name in t["harness"]}}
    event.update(preflight=preparation,stderr_saneado=result.get("stderr_saneado",""),
                 cantidad_observada=result.get("cantidad_observada"))
    if "ausencias_previstas" in result:
        event.update(ausencias_previstas=result["ausencias_previstas"],ruta_comprobada=result["ruta_comprobada"])
    s["eventos"].append(event)
    return data


def provenance(p,d,s,origin,eid,test_id,revision):
    if origin.casefold()==s["cambio"].casefold() or not ce.EV_RE.fullmatch(eid):
        raise ValueError("Se exige otro expediente y EV exacto")
    folder,old=locate(p,origin)
    if s.get("esquema")==2 and (old.get("esquema")!=2 or
            old["baseline"].get("worktree")!=s["baseline"]["worktree"]):
        raise ValueError("RED sin esquema compatible o de otro worktree")
    if (old.get("proyecto")!=v.fingerprint(str(p.resolve())) or old.get("proyecto")!=s.get("proyecto")
            or old["modo"]!=s["modo"] or "integridad" not in old):
        raise ValueError("Proyecto, modo o integridad de origen incompatible")
    guard(p,folder,old,historical=True)
    plan=load_plan(d,s)
    case=get_case(plan,test_id)
    former=load_plan(folder,old)
    if (not case["red_green"] or case!=get_case(former,test_id)
            or criterion(plan,case)!=criterion(former,case)):
        raise ValueError("Caso, criterio, requisito o harness no equivalente")
    events=old["eventos"]
    i=next((i for i,e in enumerate(events) if e["ev"]==eid),None)
    if i is None or not any(e["paso"]=="G2" and e["resultado"]=="avanzado" for e in events[:i]):
        raise ValueError("EV inexistente o sin G2 previo")
    event=events[i]
    row=next(r for r in ce.local_json(folder,"evidencias.json",list) if r["id"]==eid)
    if (event.get("resultado")!="prueba_ejecutada" or event.get("clase")!="asercion_fallida"
            or event.get("prueba_id")!=test_id or row["tipo"]!="resultado-prueba"
            or row["estado"]!="no_cumple" or row["codigo_salida"]!=1
            or row["revision"]!=event.get("revision") or row["comando_declarado"]!=case["comando"]
            or row["requisito"]!=case["requisito"]
            or row["entorno"]!=("local, aislamiento declarado" if old.get("esquema")==2 else "local aislado")
            or row["archivo"]!="evidencias/"+eid+".json"):
        raise ValueError("Se requiere aserción ejecutada y fallida con evidencia estructurada")
    data=ce.local_json(folder,row["archivo"],dict)
    sha=row["revision"]
    objects=v.tree(p,sha,case["harness"]+case["fuentes"])
    expected={"prueba_id":test_id,"cambio":origin,"revision":sha,"clase":"asercion_fallida",
              "salida_saneada":"asercion_fallida","codigo_salida":1,"duracion_ms":row["duracion_ms"],
              "comando":case["comando"],"criterio":criterion(plan,case),"requisito":case["requisito"],
              "objetos":objects,"caso_sha256":v.fingerprint(case),"plan_sha256":old["plan_sha256"],
              "ambiente":event["ambiente"],"fase":event["fase"]}
    # Dos formatos exactos. Un RED del adaptador nuevo debe tener la observación
    # y la huella completas, sin aceptar una preparación como ejecución.
    if "preflight" in event or len(event["ambiente"])==6:
        runtime=v.runtime(p)
        if (event.get("preflight") is not False or event.get("cantidad_observada")!=1
                or len(event["ambiente"])!=6
                or event["ambiente"][4:]!=[runtime["supervisor_sha256"],v.fingerprint([runtime,None])]):
            raise ValueError("Entorno u observación del RED no comparable")
        expected.update(preflight=False, cantidad_observada=1, runtime=runtime,
                        raiz_importacion=None, stderr_saneado=event["stderr_saneado"])
    if data!=expected or not all(objects.values()) or sha==revision:
        raise ValueError("Evidencia o revisión no comparable")
    git(p,"merge-base","--is-ancestor",sha,revision)
    harness=v.tree(p,revision,case["harness"])
    if harness!=event["harness"] or any(objects[k]!=value for k,value in harness.items()):
        raise ValueError("Harness distinto en revisión final")
    return {"origen":origin,"ev":eid,"destino":s["cambio"],"prueba_id":test_id,"revision_red":sha,
            "baseline_destino":s["baseline"]["head"],"plan_destino":s["plan_sha256"],
            "requisito":case["requisito"],"criterio":data["criterio"],"caso_sha256":data["caso_sha256"],
            "harness":harness,"ambiente":data["ambiente"],"fecha_original":row["fecha"],
            "evidencia_sha256":row["sha256"],"plan_sha256":old["plan_sha256"],
            "manifiesto_sha256":ce.digest(folder/"evidencias.json"),
            "flujo_sha256":ce.digest(folder/"flujo.json"),"control_sha256":ce.digest(folder/"control-cambio.json")}


def validate_links(p,d,s,rows,revision):
    for event in s["eventos"]:
        if event["resultado"]!="red_vinculado":continue
        row=next(r for r in rows if r["id"]==event["ev"])
        approval=ce.local_json(d,row["archivo"],dict)
        source=approval["procedencia"]
        expected=provenance(p,d,s,source["origen"],source["ev"],event["prueba_id"],revision)
        expected["revision_destino"]=row["revision"]
        if (row["tipo"]!="vinculo-red" or expected!=source or approval["decision"]!="aprobado"
                or not all(ce.filled(approval[k]) for k in ("rol","motivo"))):
            raise ValueError("Vínculo o aprobación alterados")
        finals=[e for e in s["eventos"] if e.get("prueba_id")==event["prueba_id"]
                and e.get("fase")=="final" and e["revision"]==revision]
        if finals and finals[-1]["clase"]=="aprobado" and finals[-1]["ambiente"]!=source["ambiente"]:
            raise ValueError("Entorno de ejecución no comparable")


def link(p,c,origin,eid,test_id,file=None,confirm=False):
    d,s=locate(p,c)
    if s.get("esquema")!=2:raise ValueError("Vínculos nuevos requieren expediente de esquema 2")
    cur=guard(p,d,s)
    if next_step(s)!="E6":raise ValueError("Revisar vínculo en E6 del destino")
    info=provenance(p,d,s,origin,eid,test_id,cur["head"])
    info["revision_destino"]=cur["head"]
    if file is None:return info
    if not confirm:raise ValueError("Revisión humana explícita requerida")
    approved=misav.read(misav.source(p,v.ordinary(p,file),True))
    if (approved.get("procedencia")!=info or approved.get("decision")!="aprobado"
            or set(approved)!={"procedencia","decision","rol","motivo"}
            or not all(ce.filled(approved.get(k)) for k in ("rol","motivo"))):
        raise ValueError("Decisión no corresponde a destino, revisión, EV, caso o huellas")
    if any(e["resultado"]=="red_vinculado" and e["prueba_id"]==test_id for e in s["eventos"]):
        raise ValueError("Caso ya vinculado")
    row=generated(p,c,d,approved,stage="E6",kind="vinculo-red",state="informativo",
                  revision=cur["head"],origin="revisión histórica declarada",actor=approved["rol"],
                  expected="equivalencia de caso",observed="vínculo sin nueva ejecución ni autorización heredada",
                  requirement=info["requisito"])
    s["eventos"].append({"paso":"E6","resultado":"red_vinculado","prueba_id":test_id,
                         "fecha":datetime.now(timezone.utc).isoformat(),"ev":row["id"]})
    save(d,s)
    return {"estado":"vinculado","ev":row["id"],"fecha_vinculo":s["eventos"][-1]["fecha"],
            "fecha_original":info["fecha_original"]}

def main():
    if len(sys.argv)>1 and sys.argv[1].startswith("perfil-"):
        return misav.perfiles.main(sys.modules[__name__])
    if len(sys.argv)>1 and sys.argv[1].startswith("piloto-"):
        if __package__:
            from . import delegado
        else:
            import delegado
        return delegado.main(sys.modules[__name__])
    a=argparse.ArgumentParser(description=__doc__,epilog=(
        "Tradicional por defecto. Solo para proyectos existentes R1/R2 en copia aislada, "
        "consulte piloto-diagnostico --help y piloto-proponer --help. Para proyectos nuevos use el flujo tradicional. Perfiles opcionales en perfil-prever --help."))
    sub=a.add_subparsers(dest="cmd",required=True)
    for name in ("diagnostico","iniciar","siguiente","registrar","prueba","decision","exportar","revisar-deriva","reconciliar-e6","registrar-desviacion-g2","preflight","ejecutar","revisar-red","vincular-red","practicas","revisar-estudio","preparar-estudio"):
        p=sub.add_parser(name);p.add_argument("--proyecto",type=Path,required=True)
        if name!="diagnostico":p.add_argument("--cambio",required=name!="preflight")
        if name=="preflight":p.add_argument("--ruta",action="append",default=[])
        if name=="ejecutar":
            p.add_argument("--fase",choices=["baseline","harness","recuperacion","final"],required=True)
            p.add_argument("--id-prueba",required=True)
            p.add_argument("--confirmar-aislado",action="store_true")
        if name in ("revisar-red","vincular-red"):
            p.add_argument("--origen",required=True)
            p.add_argument("--ev",required=True)
            p.add_argument("--id-prueba",required=True)
        if name in ("vincular-red","preparar-estudio"):
            p.add_argument("--archivo",required=True)
            p.add_argument("--confirmar-humano",action="store_true")
        if name=="iniciar":
            p.add_argument("--perfil",type=Path)
            p.add_argument("--origen")
            p.add_argument("--motivo")
            p.add_argument("--titulo",required=True);p.add_argument("--riesgo",choices=["R1","R2","R3"],required=True);p.add_argument("--modo",choices=["real","simulado"],required=True);p.add_argument("--confirmar-aislado",action="store_true")
        if name=="registrar":
            p.add_argument("--etapa",required=True);p.add_argument("--archivo",required=True);p.add_argument("--estado",required=True);p.add_argument("--controles",nargs="*",default=[]);p.add_argument("--plan");p.add_argument("--excepciones",nargs="*",default=[]);p.add_argument("--justificacion",default="");p.add_argument("--comando",default="");p.add_argument("--duracion-ms",type=int);p.add_argument("--codigo-salida",type=int);p.add_argument("--confirmar-sanitizado",action="store_true")
        if name=="prueba":
            p.add_argument("--archivo",required=True);p.add_argument("--id-prueba",required=True);p.add_argument("--estado",choices=["cumple","no_cumple","no_ejecutado"],required=True);p.add_argument("--observado",required=True);p.add_argument("--comando",required=True);p.add_argument("--duracion-ms",type=int);p.add_argument("--codigo-salida",type=int);p.add_argument("--confirmar-sanitizado",action="store_true")
        if name=="registrar-desviacion-g2":
            p.add_argument("--archivo",required=True);p.add_argument("--confirmar-humano",action="store_true")
        if name=="reconciliar-e6":
            p.add_argument("--archivo",required=True);p.add_argument("--ruta",action="append",required=True);p.add_argument("--confirmar-humano",action="store_true")
        if name=="decision":
            p.add_argument("--gate",required=True);p.add_argument("--estado",required=True);p.add_argument("--archivo",required=True);p.add_argument("--rol",required=True);p.add_argument("--confirmar-humano",action="store_true")
    o=a.parse_args();p=o.proyecto.resolve()
    try:
        serial=o.cmd in ("decision","ejecutar","registrar","prueba","vincular-red","reconciliar-e6","registrar-desviacion-g2","exportar","practicas","preparar-estudio")
        with misav.lock(v.ordinary(p,".misav/expedientes")) if serial else nullcontext():
            return dispatch(o,p)
    except (ValueError,OSError,KeyError,TypeError,AttributeError,StopIteration,subprocess.CalledProcessError) as e:
        print("BLOQUEADO:",e,file=sys.stderr);return 1

def dispatch(o,p):
    if o.cmd in ("practicas","revisar-estudio","preparar-estudio"):
        r=practice_report(p,o.cambio,o.cmd,getattr(o,"archivo",None),getattr(o,"confirmar_humano",False))
    elif o.cmd=="preflight":
        revision=None
        if o.cambio:
            d,s=locate(p,o.cambio)
            revision=s["baseline"]["head"]
            for t in load_plan(d,s)["pruebas"]:
                if t["aplicabilidad"]=="aplica":
                    o.ruta.extend(t.get("harness",[])+t.get("fuentes",[]))
        r=v.preflight(p,o.ruta,revision)
    elif o.cmd=="ejecutar":
        r=execute(p,o.cambio,o.id_prueba,o.fase,o.confirmar_aislado)
    elif o.cmd in ("revisar-red","vincular-red"):
        r=link(p,o.cambio,o.origen,o.ev,o.id_prueba,getattr(o,"archivo",None),getattr(o,"confirmar_humano",False))
    else:
        if o.cmd=="diagnostico":r=snapshot(p)
        elif o.cmd=="iniciar":
            if not o.confirmar_aislado:raise ValueError("Confirme ambiente aislado autorizado")
            r=start(p,o.cambio,o.titulo,o.riesgo,o.modo,o.origen,o.motivo,misav.perfiles.context(o.perfil))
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
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return 1 if r.get("estado","").startswith(("bloqueado","no_avanzado")) else 0
if __name__=="__main__":
    v.utf8_console()
    sys.exit(main())
