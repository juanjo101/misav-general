"""Verifica solo estructura documental. No prueba hechos, seguridad ni autorización."""
import json
import sys
from pathlib import Path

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
    if risk=="R3":
        impl, rev = data.get("implementador"), data.get("verificador")
        if not filled(impl) or not filled(rev) or impl.strip().casefold()==rev.strip().casefold():
            errors.append("R3: no consta separación declarada de implementador y verificador")
    return errors

def main():
    if len(sys.argv)!=2:
        print("Uso: python tools/check_expediente.py expediente.json");return 2
    try:
        data=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("No se pudo leer el expediente:", e);return 2
    errors=check(data)
    if errors:
        print("Expediente documental incompleto o bloqueado:")
        for e in errors: print("-", e)
        return 1
    print("Estructura documental consistente; no certifica evidencias, seguridad, identidades ni autorización.")
    if data.get("modo")=="simulado": print("MODO SIMULADO — no acredita despliegue o pruebas reales.")
    return 0
if __name__=="__main__":sys.exit(main())
