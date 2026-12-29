# Diagnosticar y corregir un fallo funcional

**Etapa:** E1–E6.

Completa los campos entre corchetes antes de usar.

Incidente [ID], síntomas [descripción], contexto autorizado [referencias], resultado esperado [criterio], reproducción [pasos conocidos].  
Primero diagnostica de solo lectura: identifica hipótesis, evidencia, alcance y componente. No confundas correlación con causa confirmada. Reproduce en entorno aislado si es viable; no elimines controles de seguridad para corregir síntomas.  
Propón el cambio mínimo, las pruebas de reproducción y regresión y el plan de recuperación. Antes de modificar, valida riesgo y autorización G2.  
Entrega causa verificada o hipótesis pendiente, diff, resultado anterior/posterior realmente observado, riesgos y próximos pasos. Si no se reprodujo, dilo.

## Restricciones comunes
Usa únicamente fuentes y herramientas autorizadas. Identifica incertidumbres y no inventes resultados. No accedas a producción ni a secretos; no ejecutes cambios irreversibles. Detente y consulta si el entorno o el alcance no son verificables. Distingue propuestas, acciones ejecutadas y resultados observados.

## Expediente y continuidad MISAV 1.1
Consulta la política local y la plantilla por etapa en .misav/. Registra la evidencia tan pronto como se produzca: ID de cambio, etapa, versión, entorno, fecha, ejecutor, origen, esperado y observado, estado y referencia. Solo guarda copias sanitizadas autorizadas. No inventes pruebas ni aprobaciones. Antes del relevo, revisa AGENTS.md, actualiza el registro de continuidad y deja explícitos los pendientes. El informe generado es un borrador sujeto a revisión humana.
