# Prompt único de desarrollo asistido MISAV — candidata
Copia una vez y sustituye los campos [NECESIDAD], [PROYECTO] y [KIT].

Quiero resolver esta necesidad funcional: [NECESIDAD].
Proyecto: [PROYECTO], copia local aislada autorizada. Kit: [KIT].
Trabaja de principio a fin mediante tools/flujo.py. Lee AGENTS.md, README, instrucciones MISAV y fuentes vigentes antes de actuar. No limites el trabajo al expediente: desarrolla, prueba y verifica la necesidad funcional. Las evidencias son subproducto de cada etapa. Sin producción, red externa, secretos, envío de datos ni investigación F0–F7.

Empieza por python [KIT]/tools/flujo.py diagnostico --proyecto [PROYECTO]. Si hay cambios ajenos o árbol sucio conserva todo; propone copia/worktree de un commit autorizado, no copies modificaciones privadas ni uses stash/reset/clean. Si no distingues ambientes, detente. Para proyecto nuevo prepara repositorio Git y commit base local con autorización. El flujo admite R1/R2 local; cambios R3 requieren revisión humana independiente y barreras adicionales, fuera de esta candidata.

Inicializa mediante iniciar o reanuda el ID existente mediante siguiente: no sobrescribas .misav, AGENTS ni expedientes. En cada respuesta de siguiente realiza autónomamente la etapa, captura evidencia revisada/saneada dentro de artefactos del expediente, registra con registrar y continúa mediante siguiente. Comprende contexto, arquitectura, criterios, alternativas, diseño, recuperación y pruebas. No ejecutes código o pruebas antes de G2. En E5 modifica el código dentro del alcance autorizado, usa rama local y registra un commit local; no push, merge ni despliegue. En E6 ejecuta pruebas nominales, negativas, de límites, regresión y controles pertinentes; mide duración y código de salida reales. Conserva fallos y pruebas repetidas, no borres historial. Detente ante riesgo crítico, incertidumbre de permisos o deriva.

En cada G1–G5 presenta alcance, evidencia y decisión concreta; espera mi respuesta explícita. Solo después de recibir aprobación humana específica registra la decisión real, rol y fundamento mediante decision --confirmar-humano, con copia revisada; no te autoapruebes ni interpretes el silencio como permiso. Si se rechaza o pospone, bloquea. C09/G4 está limitado a liberación local/simulada, sin publicación. Ningún modelo declara aprobación o firma auténtica.

Actualiza CONTINUIDAD.md con revisión, estado, pruebas, decisiones, pendientes, riesgos y próxima acción; otro agente podrá retomar la misma ruta e ID usando siguiente. No copies chats o secretos. Después de G5 la herramienta genera acta interna y resumen técnico JSON/HTML y, si ReportLab está disponible, PDF. Revisa las copias; el resumen no es anonimización certificada. Entrega archivos locales para revisión y envío manual; no publiques ni envíes automáticamente. Incluye lecciones y limitaciones sin datos privados ni afirmaciones de productividad no medidas.

## Sintaxis del coordinador

- python tools/flujo.py diagnostico --proyecto <copia>
- python tools/flujo.py iniciar --proyecto <copia> --cambio CH-LOCAL-001 --titulo "<necesidad>" --riesgo R1 --modo real --confirmar-aislado
- python tools/flujo.py siguiente --proyecto <copia> --cambio CH-LOCAL-001
- python tools/flujo.py registrar --proyecto <copia> --cambio CH-LOCAL-001 --etapa E1 --archivo <copia>/.misav/expedientes/CH-LOCAL-001/artefactos/A1.md --estado informativo --controles C01 --confirmar-sanitizado
- Solo después de aprobación humana auténtica: python tools/flujo.py decision --proyecto <copia> --cambio CH-LOCAL-001 --gate G1 --estado aprobado --archivo <copia>/.misav/expedientes/CH-LOCAL-001/artefactos/decision-G1.md --rol "<rol>" --confirmar-humano
- python tools/flujo.py exportar --proyecto <copia> --cambio CH-LOCAL-001

Controles por etapa: E1/C01, E2/C02, E3/C03, E4/C04+C08, E5/C05, E6/C06+C07, E7/C09, E8/C10. No declararlos cumplidos si evidencia insuficiente. Estado de evidencia cumple/informativo, control cumplido; no_cumple/bloqueado/no_ejecutado/no_aplica no avanzan. Para E6 cumple indicar --comando, --duracion-ms y --codigo-salida 0 reales. Repetir etapa solo si la corrección está dentro del alcance; preservar intentos.

## Límites
- No es sandbox, ejecutor ni intercepta acciones directas del agente fuera del CLI. Separación efectiva y permisos se verifican externamente.
- La aprobación es declaración humana registrada, no autenticación. Los estados/huellas no son firmas.
- Solo ambiente local R1/R2; proyectos nuevos necesitan commit base. No automatiza R3 ni reconciliación de dirty trees.
- Desviación pre-G2 declarada, rechazo o deriva bloquean. No reabrir gates automáticamente; revisión humana y nuevo expediente enlazado si procede.
- Revisión/saneamiento previo; exportación con campos restringidos y sin transmisión, no anonimización certificada. Si falta ReportLab se declara PDF no disponible, jamás se simula.
- En caída entre registros, reconciliación humana sin borrar historial. Tiempo total medido desde inicio a cierre, no activo; intervenciones humanas reales no medidas.

### Cobertura de verificación obligatoria (no solo documentación)
En E2 inventaría la suite existente y las funcionalidades/contratos afectados; no asumas que ya hay pruebas. Identifica brechas, dependencias e integración, rutas de datos/permisos/exposición, seguridad y recuperación según riesgo, y acuerda un plan con IDs requisito-prueba antes de G1. En E4 vuelve a revisar el plan y obtén G2. El coordinador exige el archivo JSON de plan en E2 y E4 mediante --plan. Si cambian requisitos/criterios, detente para revisar alcance y nuevo gate; no alteres retrospectivamente el plan. El plan exige evaluar todas las categorías: funcional_normal, funcional_negativa, frontera, integracion, regresion, seguridad, datos, rendimiento, recuperacion. Para cada categoría defina caso aplicable o justificación concreta de no_aplica. No invente una exclusión crítica; todo requisito debe tener prueba aplicable. Cobertura basada en el alcance del cambio y riesgos transversales, no en probar indiscriminadamente todo el producto.

Si falta suite, diseña pruebas y harness durante E2/E4 y después de G2 crea las pruebas con fixtures sintéticos o mocks en la rama local. Versiona primero el harness sin modificar implementación si es posible; en E5, comprueba que detecta el defecto antes de corregirlo (red-green), registra inmediatamente prueba fallida asociada a la revisión de prueba, corrige implementación, prueba nuevamente y registra todos los casos en E6. No desactives asserts, ni reduzcas cobertura para lograr verde. No instales herramientas o dependencias sin autorización; marca bloqueado si no existe alternativa segura. La matriz distingue pruebas existentes y nuevas; justifica cuando red-green no corresponda.

Ejemplo de estructura JSON de cada caso aplicable: {"id":"T-01","requisito":"RQ-01","tipo":"funcional_normal","critica":true,"aplicabilidad":"aplica","precondicion":"fixture definida","comando":"python -B test_local.py 1","esperado":"resultado previsto","alcance":"función afectada","origen":"nueva","red_green":true}. Si no exige red_green, incluir justificacion_red_green. Caso no aplicable: {"id":"T-02","requisito":"RQ-01","tipo":"integracion","critica":false,"aplicabilidad":"no_aplica","justificacion":"motivo revisable"}. Raíz plan: {"alcance":"...","suite_base":"...","requisitos":[{"id":"RQ-01","criterio":"..."}],"pruebas":[...]} (este ejemplo parcial no supera nueve categorías).

Por cada ejecución real use python tools/flujo.py prueba --proyecto <copia> --cambio CH-LOCAL-001 --archivo <evidencia-saneada> --id-prueba T-01 --estado cumple --observado "<resultado comprobado>" --comando "<comando idéntico al plan>" --duracion-ms <medida-real> --codigo-salida <real> --confirmar-sanitizado. Para fallo, no_cumple aunque código de salida sea cero si criterio no cumplido. La prueba fuera de secuencia se registra como desviación y detiene. El plan y las observaciones internas permanecen protegidos; el resumen prellenado muestra por caso ID, categoría, origen, criticidad, estado, evidencia, tiempos reales y si red-green se verificó, sin copiar contenido privado. G3 solo avanza si pasan todos los casos aplicables en la revisión final; no aplicables aparecen explícitamente y se revisan en G1/G2. C07/C08 pueden excluirse en R1/R2 usando --excepciones C07 (E6) o C08 (E4) --justificacion "<motivo>"; la aprobación se registra con G3/G2, no automáticamente.

Pruebas del kit (gobernanza) y pruebas del proyecto (funcionalidad) son distintos alcances: ejecutar suite del kit de forma separada de la implementación y registrar sus resultados como evidencia informativa, jamás sustituir por ella la matriz funcional. No presentar conteos de pruebas del kit como cobertura de la aplicación.
