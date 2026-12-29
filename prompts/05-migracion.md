# Preparar migración de datos sin afectar producción

**Etapa:** R3, E3–E7.

Completa los campos entre corchetes antes de usar.

Cambio [ID], esquema origen [versión], destino [versión], reglas [fuentes autorizadas].  
Inspecciona definiciones de esquema en un entorno autorizado sin leer datos sensibles. Diseña migración versionada, precondiciones, compatibilidad con código, criterio de integridad, respaldo y recuperación. Usa datos sintéticos o una copia autorizada y aislada.  
No reemplaces ni reinicialices bases, no recrees contenedores o volúmenes que puedan afectar producción. No ejecutes la migración productiva. Si no se distingue entorno o persistencia, detente.  
Entrega script revisable, precondiciones, pruebas de migración y restauración con resultados reales o pendientes, versiones y procedimiento de aplicación por un responsable humano autorizado. G3/G4 humanos.

## Restricciones comunes
Usa únicamente fuentes y herramientas autorizadas. Identifica incertidumbres y no inventes resultados. No accedas a producción ni a secretos; no ejecutes cambios irreversibles. Detente y consulta si el entorno o el alcance no son verificables. Distingue propuestas, acciones ejecutadas y resultados observados.

## Expediente y continuidad MISAV 1.1
Consulta la política local y la plantilla por etapa en .misav/. Registra la evidencia tan pronto como se produzca: ID de cambio, etapa, versión, entorno, fecha, ejecutor, origen, esperado y observado, estado y referencia. Solo guarda copias sanitizadas autorizadas. No inventes pruebas ni aprobaciones. Antes del relevo, revisa AGENTS.md, actualiza el registro de continuidad y deja explícitos los pendientes. El informe generado es un borrador sujeto a revisión humana.
