# Auditoría defensiva de seguridad y publicación

**Etapa:** E6, alcance definido.

Completa los campos entre corchetes antes de usar.

Objetivo [alcance autorizado], entorno [prueba o revisión solo lectura], componentes [inventario], controles [A4 y criterios].  
Revisa de forma autorizada permisos, exposición de artefactos, raíz web y configuraciones, dependencias, secretos y trazabilidad. No ataques sistemas externos ni ejecutes pruebas intrusivas en producción. No recopiles credenciales ni material restringido.  
Distingue hallazgo observado, evidencia, hipótesis, impacto, riesgo, propuesta y comprobación pendiente. Comprueba en entorno autorizado que los archivos internos no son públicos. Clasifica riesgo residual; no afirmes intrusión ni cierre sin evidencia.  
Entrega matriz de hallazgos, correcciones acotadas propuestas, responsables, pruebas de cierre y condiciones de parada. Requiere autorización antes de remediar.

## Restricciones comunes
Usa únicamente fuentes y herramientas autorizadas. Identifica incertidumbres y no inventes resultados. No accedas a producción ni a secretos; no ejecutes cambios irreversibles. Detente y consulta si el entorno o el alcance no son verificables. Distingue propuestas, acciones ejecutadas y resultados observados.

## Expediente y continuidad MISAV 1.1
Consulta la política local y la plantilla por etapa en .misav/. Registra la evidencia tan pronto como se produzca: ID de cambio, etapa, versión, entorno, fecha, ejecutor, origen, esperado y observado, estado y referencia. Solo guarda copias sanitizadas autorizadas. No inventes pruebas ni aprobaciones. Antes del relevo, revisa AGENTS.md, actualiza el registro de continuidad y deja explícitos los pendientes. El informe generado es un borrador sujeto a revisión humana.
