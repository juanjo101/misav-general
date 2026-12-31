"""MISAV 1.1: herramientas locales de documentación. No ejecuta pruebas,
no certifica evidencias, no autoriza despliegues ni firma documentos."""
import argparse, hashlib, html, json, os, re, shutil, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path
if __package__:
    from . import verificacion as v, identidad, perfiles
else:
    import verificacion as v, identidad, perfiles
ROOT=Path(__file__).resolve().parents[1]
VERSION=identidad.VERSION_MARCO
STAGES={f"E{i}" for i in range(1,9)}
STATES={"cumple","no_cumple","no_ejecutado","bloqueado","no_aplica","informativo"}
ID_RE=re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}\Z")
SAFE_SUFFIX={".txt",".md",".json",".csv",".pdf",".png",".jpg",".jpeg",".log",".html",".xml"}
def now():return datetime.now(timezone.utc).isoformat(timespec="seconds")
def ident(v):
    if not ID_RE.fullmatch(v):raise ValueError("Identificador inválido")
    return v
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def read(p):
    if v.is_link(p):raise ValueError("Registro enlazado")
    return json.loads(p.read_text(encoding="utf-8"))
def write(p,data):
    if v.is_link(p) or v.is_link(p.parent):raise ValueError("Destino enlazado")
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=p.parent,delete=False) as f:
        json.dump(data,f,ensure_ascii=False,indent=2);f.write("\n");n=f.name
    os.replace(n,p)
def under(p,root):
    v.ordinary(root,p)
    p=p.resolve();root=root.resolve()
    if not p.is_relative_to(root):raise ValueError("El archivo debe pertenecer al ámbito autorizado")
    return p
def cfg(project):
    p=Path(project).resolve()
    v.ordinary(p,".misav/marco.json")
    q=under(p/".misav",p)
    if not (q/"marco.json").is_file():raise ValueError("Inicialice el proyecto MISAV primero")
    return q
def dossier(project,change):
    q=cfg(project);raw=q/"expedientes"/ident(change)
    if raw.is_symlink() or raw.parent.is_symlink():raise ValueError("Expediente no puede ser un enlace")
    p=under(raw,q)
    if not p.is_dir():raise ValueError("Expediente inexistente")
    return p
def lock(p):
    # lock exclusive, simple local workflow. Never silently break a stale lock.
    from contextlib import contextmanager
    @contextmanager
    def cm():
        l=p/".lock"
        fd=os.open(l,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        try:yield
        finally:os.close(fd);l.unlink()
    return cm()
def init(project):
    p=Path(project).resolve();p.mkdir(parents=True,exist_ok=True)
    q=p/".misav"
    if q.exists() or v.is_link(q):raise ValueError(".misav ya existe: no se sobreescribe")
    q.mkdir(mode=0o700)
    shutil.copytree(ROOT/"proyecto-base"/".misav",q,dirs_exist_ok=True)
    if os.name=="posix":q.chmod(0o700)
    a=p/"AGENTS.md"
    if not a.exists() and not v.is_link(a):
        a.write_text("# Instrucciones del proyecto\n\nConsulte .misav/marco.json, .misav/instrucciones-agente.md, .misav/politica-evidencias.json y el expediente del cambio. Adapte y valide los controles técnicos antes de actuar.\n",encoding="utf-8")
    else:
        print("AGENTS.md existente conservado. Integre manualmente las referencias a .misav/.")
    return q
def create(project,change,titulo,riesgo,responsable,modo,perfil=None):
    q=cfg(project)
    p=under(q/"expedientes"/ident(change),q)
    if p.exists() or p.is_symlink():raise ValueError("El expediente existe: no se sobreescribe")
    if riesgo not in {"R1","R2","R3"} or modo not in {"real","simulado"}:raise ValueError("Riesgo o modo inválido")
    if not titulo.strip() or not responsable.strip():raise ValueError("Título y responsable obligatorios")
    profile=perfiles.resolve(perfil,riesgo)
    p.mkdir(parents=True)
    for x in ("evidencias","actas/pendientes","actas/firmadas","artefactos"): (p/x).mkdir(parents=True)
    m={"id":change,"version_marco":VERSION,"titulo":titulo,"riesgo":riesgo,"responsable":responsable,"modo":modo,"creado":now(),"estado":"borrador"}
    m["perfil_normativo"]=perfiles.bind(p,profile)
    write(p/"metadata.json",m);write(p/"evidencias.json",[]);write(p/"documentos.json",[]);write(p/"firmas.json",[])
    c=read(q/"plantillas/control-cambio.json")
    c.update({"perfil_normativo":m["perfil_normativo"],"id":change,"version_marco":VERSION,"objetivo":titulo,"riesgo":riesgo,"responsable":responsable,"modo":modo})
    write(p/"control-cambio.json",c)
    for f in (q/"plantillas/etapas").glob("A*.md"):
        shutil.copy2(f,p/"artefactos"/f.name)
    shutil.copy2(q/"plantillas/expediente-cambio.md",p/"expediente.md")
    return p
def source(project,name,confirmed):
    if not confirmed:raise ValueError("Confirme que se revisó/sanitizó la copia y está autorizada")
    p=Path(project).resolve();raw=Path(name)
    if not raw.is_absolute():raw=p/raw
    f=under(raw,p)
    if not f.is_file():raise ValueError("Archivo de evidencia inexistente")
    base=f.name.casefold()
    if base.startswith(".env") or any(w in base for w in ("secret","password","credential","credencial","private_key")) or f.suffix.casefold() not in SAFE_SUFFIX:
        raise ValueError("Archivo no permitido por la política de referencia")
    return f
def register(project,change,stage,kind,state,revision,environment,origin,actor,expected,observed,archivo=None,confirmed=False,requirement="",command="",duration_ms=None,exit_code=None):
    p=dossier(project,change)
    if stage not in STAGES or state not in STATES:raise ValueError("Etapa/estado inválidos")
    if not all(isinstance(x,str) and x.strip() for x in (kind,revision,environment,origin,actor,expected,observed)):raise ValueError("Complete metadatos; use 'no disponible' si corresponde")
    if state in {"cumple","no_cumple","informativo"} and not archivo:raise ValueError("Resultado observado exige un artefacto")
    if not archivo and state not in {"no_ejecutado","bloqueado","no_aplica"}:raise ValueError("Falta evidencia")
    if duration_ms is not None and duration_ms<0:raise ValueError("Duración negativa")
    if state in {"no_ejecutado","no_aplica"} and (duration_ms is not None or exit_code is not None):raise ValueError("No se registran duración ni salida de pruebas no ejecutadas")
    f=source(project,archivo,confirmed) if archivo else None
    with lock(p):
        rows=read(p/"evidencias.json")
        n=f"EV-{len(rows)+1:04}"
        row={"id":n,"cambio":change,"etapa":stage,"tipo":kind,"fecha":now(),"revision":revision,"entorno":environment,"origen":origin,"ejecutor":actor,"estado":state,"esperado":expected,"observado":observed,"archivo":None,"sha256":None,"requisito":requirement or None,"comando_declarado":command or None,"duracion_ms":duration_ms,"codigo_salida":exit_code}
        if f:
            dest=under(p/"evidencias"/(n+f.suffix.lower()),p)
            if dest.exists():raise ValueError("No sobrescribir evidencia")
            shutil.copy2(f,dest);row.update({"archivo":str(dest.relative_to(p)).replace(os.sep,"/"),"sha256":digest(dest)})
        rows.append(row);write(p/"evidencias.json",rows)
    return row
def check_rows(p,rows):
    out=[]
    for row in rows:
        f=row.get("archivo")
        if not f:out.append((row["id"],"SIN ARCHIVO; estado declarado"));continue
        try:
            a=under(p/f,p)
            st="ÍNTEGRO" if a.is_file() and digest(a)==row["sha256"] else "FALTANTE O MODIFICADO"
        except (OSError,ValueError,KeyError):st="REFERENCIA NO VÁLIDA"
        out.append((row["id"],st))
    return out
def rows_for_report(p):
    m=read(p/"metadata.json");rows=read(p/"evidencias.json");status=dict(check_rows(p,rows));c=read(p/"control-cambio.json")
    lines=[("Cambio",m["id"]),("Objetivo",m["titulo"]),("Versión marco",m["version_marco"]),("Riesgo / modo",f'{m["riesgo"]} / {m["modo"]}'),("Responsable declarado",m["responsable"]),("Generado",now()),("Estado","BORRADOR PARA REVISIÓN Y FIRMA"),("Aviso","La huella y la existencia comprueban estructura e integridad de la copia, no la veracidad del hecho, la ejecución de la prueba, la identidad del firmante ni la autorización del cambio.")]
    return m,rows,status,c,lines
def report(project,change,doc,fmt,gate="expediente"):
    p=dossier(project,change);ident(doc)
    if fmt not in ("html","pdf"):raise ValueError("Formato no válido")
    if gate not in ("expediente","G1","G2","G3","G4","G5"):raise ValueError("Tipo de acta inválido")
    with lock(p):
        target=under(p/"actas/pendientes"/f"{doc}.{fmt}",p)
        if target.exists():raise ValueError("La revisión documental existe: no se sobrescribe")
        m,rows,status,c,lines=rows_for_report(p)
        if m.get("version_marco")!=VERSION or c.get("version_marco")!=VERSION:
            raise ValueError("Versión de marco incompatible. Conservar los documentos anteriores")
        theme=identidad.internal(p)
        ref=perfiles.summary(p)
        lines.append(("Perfil normativo",perfiles.caption(ref)))
        lines.insert(0,("Documento",doc));lines.insert(1,("Tipo",gate))
        # A1-A8 and G1-G5 are shown as user-entered declarations, not verified decisions.
        arts=c.get("artefactos") if isinstance(c.get("artefactos"),dict) else {}
        gs=c.get("decisiones") if isinstance(c.get("decisiones"),dict) else {}
        for k in [f"A{i}" for i in range(1,9)]:lines.append((f"{k} referencia declarada",str(arts.get(k) or "Pendiente")))
        for k in [f"G{i}" for i in range(1,6)]:
            g=gs.get(k) if isinstance(gs.get(k),dict) else {}
            lines.append((f"{k} decisión declarada",f'{g.get("estado") or "Pendiente"} | responsable: {g.get("responsable") or "Pendiente"} | evidencia: {g.get("evidencia") or "Pendiente"}'))
        controls=c.get("controles") if isinstance(c.get("controles"),dict) else {}
        for k in [f"C{i:02}" for i in range(1,11)]:
            v=controls.get(k) if isinstance(controls.get(k),dict) else {}
            lines.append((f"{k} control declarado",f'{v.get("estado") or "Pendiente"} | evidencia: {v.get("evidencia") or "Pendiente"}'))
        for e in sorted(STAGES):
            rr=[r for r in rows if r.get("etapa")==e]
            lines.append((f"{e} evidencias registradas",f"{len(rr)}: "+(", ".join(x["id"] for x in rr) if rr else "ninguna; verificar aplicabilidad")))
        record_lines=[]
        for r in rows:
            record_lines.append((f'{r["id"]} — {r["etapa"]} / {r["tipo"]}',[
              ("Estado / integridad",f'{r["estado"]} | {status[r["id"]]}'),("Fecha / revisión / entorno",f'{r["fecha"]} | {r["revision"]} | {r["entorno"]}'),("Origen / ejecutor",f'{r["origen"]} | {r["ejecutor"]}'),("Requisito / comando declarado",f'{r.get("requisito") or "No indicado"} | {r.get("comando_declarado") or "No indicado"}'),("Duración / código de salida",f'{r.get("duracion_ms") if r.get("duracion_ms") is not None else "No indicado"} ms | {r.get("codigo_salida") if r.get("codigo_salida") is not None else "No indicado"}'),("Esperado",r["esperado"]),("Observado",r["observado"]),("Archivo / SHA-256",f'{r["archivo"] or "Sin archivo"} | {r["sha256"] or "No aplica"}')]))
        if fmt=="html":
            E=lambda x:html.escape(str(x),quote=True)
            s=['<h1>Expediente para revisión</h1><dl>']
            s += [f"<dt>{E(a)}</dt><dd>{E(b)}</dd>" for a,b in lines];s.append("</dl><h2>Registro de evidencias</h2>")
            if not rows:s.append("<p>Sin evidencias registradas.</p>")
            for title,rr in record_lines:
                s.append(f"<section><h3>{E(title)}</h3><dl>");s.extend(f"<dt>{E(a)}</dt><dd>{E(b)}</dd>" for a,b in rr);s.append("</dl></section>")
            s.append('<section><h2>Decisión del responsable (completar)</h2><p>Aprobar / devolver / posponer / rechazar; alcance y condiciones:</p><p>__________________________________________________________</p><p>Nombre, cargo, fecha y firma:</p><div class="firma"></div><p>Verificador independiente cuando aplique:</p><div class="firma"></div><p>El presente documento no está firmado por el generador. Vincular la copia firmada con su versión original.</p></section>')
            target.write_text(identidad.page('Acta MISAV',''.join(s),theme),encoding="utf-8")
        else:
            try:
                from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
                from reportlab.lib import colors
                from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
                from reportlab.lib.enums import TA_LEFT
                from reportlab.lib.pagesizes import letter
                from xml.sax.saxutils import escape
            except ImportError:raise ValueError("Instale la dependencia opcional de requirements-pdf.txt o use HTML")
            style=getSampleStyleSheet()
            q=ParagraphStyle("CellMISAV",parent=style["BodyText"],fontName="Helvetica",fontSize=8.5,leading=11,spaceAfter=2,wordWrap="CJK")
            a=ParagraphStyle("LabelMISAV",parent=q,fontName="Helvetica-Bold")
            h=ParagraphStyle("TitleMISAV",parent=style["Heading1"],textColor=colors.HexColor("#203D49"),fontSize=18,leading=22)
            b=ParagraphStyle("SubtitleMISAV",parent=style["Heading2"],textColor=colors.HexColor("#203D49"),fontSize=12,leading=15)
            para=lambda x,sty=q:Paragraph(escape(str(x)).replace("\n","<br/>"),sty)
            def table(rr):
                t=Table([[para(x,a),para(y)] for x,y in rr],colWidths=[132,366],hAlign="LEFT")
                t.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("BACKGROUND",(0,0),(0,-1),colors.HexColor("#edf2f3")),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#b6c6ca")),("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6)]))
                return t
            story=[para("MISAV — expediente para revisión",h),table(lines),Spacer(1,12),para("Registro de evidencias",b)]
            if not rows:story.append(para("Sin evidencias registradas."))
            for title,rr in record_lines:story.extend([para(title,b),table(rr),Spacer(1,8)])
            story.append(KeepTogether([para("Decisión del responsable (completar)",b),para("Aprobar / devolver / posponer / rechazar; alcance y condiciones:"),Spacer(1,18),para("__________________________________________________________"),para("Nombre, cargo, fecha y firma:"),Spacer(1,52),para("__________________________________________________________"),para("Verificador independiente cuando aplique:"),Spacer(1,52),para("__________________________________________________________"),para("Documento generado sin firma. Vincule la copia firmada con la versión original.")]))
            footer=identidad.furniture(theme,"Uso interno · Borrador sin firma")
            SimpleDocTemplate(str(target),pagesize=letter,leftMargin=57,rightMargin=57,topMargin=identidad.PDF_TOP,bottomMargin=54,title=f"MISAV {doc}").build(story,onFirstPage=footer,onLaterPages=footer)
        docs=read(p/"documentos.json")
        docs.append({"perfil_normativo":ref,"version_marco":VERSION,"id":doc,"tipo":gate,"archivo":str(target.relative_to(p)).replace(os.sep,"/"),"sha256":digest(target),"fecha":now(),"manifest_sha256":digest(p/"evidencias.json"),"control_sha256":digest(p/"control-cambio.json"),"estado":"borrador"})
        write(p/"documentos.json",docs)
        return target
def archive(project,change,doc,archivo,mode,actor,verification,confirmed):
    p=dossier(project,change)
    if mode not in ("digital","fisica") or not actor.strip() or not verification.strip():raise ValueError("Modalidad, responsable y referencia de verificación requeridos")
    f=source(project,archivo,confirmed)
    if f.suffix.casefold()!=".pdf":raise ValueError("Use una copia PDF del documento firmado")
    with lock(p):
        ds=[r for r in read(p/"documentos.json") if r["id"]==doc and r["archivo"].endswith(".pdf")]
        if len(ds)!=1:raise ValueError("Debe existir exactamente una revisión PDF original")
        d=ds[0];original=under(p/d["archivo"],p)
        if digest(original)!=d["sha256"]:raise ValueError("La revisión original fue modificada")
        rows=read(p/"firmas.json");n=f"F-{len(rows)+1:04}"
        target=under(p/"actas/firmadas"/f"{n}-{ident(doc)}.pdf",p)
        if target.exists():raise ValueError("No sobrescribir copia firmada")
        shutil.copy2(f,target)
        row={"id":n,"documento":doc,"original_sha256":d["sha256"],"archivo":str(target.relative_to(p)).replace(os.sep,"/"),"sha256":digest(target),"modalidad_declarada":mode,"responsable_de_registro":actor,"verificacion_externa_declarada":verification,"fecha":now(),"alcance":"Registro documental; no verifica firmas digitales ni identidades."}
        rows.append(row);write(p/"firmas.json",rows)
        return row
def verify(project,change):
    p=dossier(project,change)
    rows=read(p/"evidencias.json")
    out=check_rows(p,rows)
    if not rows:out.append(("MANIFIESTO","SIN EVIDENCIAS"))
    else:
        try:
            from .check_expediente import manifest_index
        except ImportError:
            from check_expediente import manifest_index
        _,errors=manifest_index(p,read(p/"metadata.json"))
        out.extend(("MANIFIESTO","REFERENCIA NO VÁLIDA: "+error) for error in errors)
    for file in ("documentos.json","firmas.json"):
        for r in read(p/file):
            try:
                a=under(p/r["archivo"],p);v="ÍNTEGRO" if a.is_file() and digest(a)==r["sha256"] else "FALTANTE O MODIFICADO"
            except (OSError,ValueError,KeyError):v="REFERENCIA NO VÁLIDA"
            out.append((r["id"],v))
    return out
def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest="cmd",required=True)
    for cmd in ("init","crear","registrar","informe","archivar","verificar"):
        s=sub.add_parser(cmd);s.add_argument("--proyecto",required=True)
        if cmd=="init":s.add_argument("--adoptar",action="store_true")
        if cmd!="init":s.add_argument("--cambio",required=True)
        if cmd=="crear":
            s.add_argument("--perfil",type=Path)
            s.add_argument("--titulo",required=True);s.add_argument("--riesgo",required=True,choices=["R1","R2","R3"]);s.add_argument("--responsable",required=True);s.add_argument("--modo",required=True,choices=["real","simulado"])
        if cmd=="registrar":
            for arg in ("etapa","tipo","estado","revision","entorno","origen","ejecutor","esperado","observado"):s.add_argument("--"+arg,required=True)
            s.add_argument("--archivo");s.add_argument("--confirmar-sanitizado",action="store_true");s.add_argument("--requisito",default="");s.add_argument("--comando",default="");s.add_argument("--duracion-ms",type=int);s.add_argument("--codigo-salida",type=int)
        if cmd=="informe":
            s.add_argument("--documento",required=True);s.add_argument("--formato",choices=["html","pdf"],default="html");s.add_argument("--tipo",choices=["expediente","G1","G2","G3","G4","G5"],default="expediente")
        if cmd=="archivar":
            for arg in ("documento","archivo","modalidad","responsable","verificacion"):s.add_argument("--"+arg,required=True)
            s.add_argument("--confirmar-sanitizado",action="store_true")
    a=ap.parse_args()
    try:
        if a.cmd=="init":
            root=Path(a.proyecto).resolve()
            if a.adoptar:
                if v.git(root,"ls-files","--",".misav/expedientes",".misav/continuidad"):
                    raise ValueError("Evidencia rastreada. Revisar antes de adoptar")
                if (root/".misav").exists():
                    cfg(root)
                    if os.name=="posix" and (root/".misav").stat().st_mode & 0o077:
                        raise ValueError("Revise permisos de .misav existente")
                else:
                    init(root)
                for probe in (".misav/expedientes/A/ev.json",".misav/continuidad/A.json",".misav/A.local.json"):
                    if v.inspect_git(root,"check-ignore","-q","--",probe,optional=True).returncode:
                        raise ValueError("Revise exclusiones Git antes de usar .misav")
                r={"adopcion":"configurada","auditoria":False}
            else:r=init(a.proyecto)
        elif a.cmd=="crear":r=create(a.proyecto,a.cambio,a.titulo,a.riesgo,a.responsable,a.modo,perfiles.context(a.perfil))
        elif a.cmd=="registrar":r=register(a.proyecto,a.cambio,a.etapa,a.tipo,a.estado,a.revision,a.entorno,a.origen,a.ejecutor,a.esperado,a.observado,a.archivo,a.confirmar_sanitizado,a.requisito,a.comando,a.duracion_ms,a.codigo_salida)
        elif a.cmd=="informe":r=report(a.proyecto,a.cambio,a.documento,a.formato,a.tipo)
        elif a.cmd=="archivar":r=archive(a.proyecto,a.cambio,a.documento,a.archivo,a.modalidad,a.responsable,a.verificacion,a.confirmar_sanitizado)
        else:
            r=verify(a.proyecto,a.cambio)
            print(json.dumps(r,ensure_ascii=False,indent=2))
            return 1 if any(v.startswith(("FALTANTE","REFERENCIA","SIN EVIDENCIAS")) for _,v in r) else 0
        print(json.dumps(r,ensure_ascii=False,indent=2) if isinstance(r,dict) else str(r));return 0
    except (ValueError,OSError,KeyError,TypeError,AttributeError,json.JSONDecodeError) as e:print("No completado:",e,file=sys.stderr);return 1
if __name__=="__main__":
    v.utf8_console()
    sys.exit(main())
