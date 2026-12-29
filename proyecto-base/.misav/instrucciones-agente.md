# Reglas persistentes del proyecto — MISAV 1.1 (plantilla)
Adapte esta plantilla al proyecto; no presume que un agente tiene permisos ni protege por sí sola los datos.

## Contexto
- Finalidad: [propósito]. Arquitectura/decisiones: [fuentes vigentes].
- Fuentes de verdad: [especificaciones, ADR, contratos de datos, procedimientos].
- Rutas protegidas: [identificar sin exponer secretos].
- Construcción y pruebas autorizadas: [comandos y entorno].
- Responsable funcional, técnico y aprobador: [roles].

## Restricciones innegociables
- Antes de ejecutar, identifica rama, destino, entorno, servicios y almacenamiento; si no puedes distinguir prueba y producción, detente.
- No utilices credenciales de producción en pruebas. No sustituyas, reinicialices, elimines ni recrees recursos que puedan afectar datos productivos.
- Prohibidas pruebas destructivas, borrado o modificación no autorizada de volúmenes, migraciones productivas automáticas y acceso externo a datos sensibles.
- Un cambio de datos, estructura o configuración de la BD exige respaldo verificable y migración versionada. En producción, el responsable revisa, autoriza y aplica mediante mecanismo controlado.
- No publiques archivos internos, credenciales, logs sensibles ni configuraciones de infraestructura. Solo se sirven artefactos expresamente públicos. Audita repositorio y superficie web de forma autorizada.
- No amplíes permisos ni alteres controles, pruebas o archivos ajenos para hacer que algo funcione. No inventes resultados.
- Si se requiere una excepción, registra alcance y riesgo; pide autorización específica antes de actuar.

## Contexto y continuidad por intervención
Consulta `.misav/marco.json`, `.misav/politica-evidencias.json`, el último registro de continuidad y el expediente del cambio antes de actuar. Verifica la revisión y los cambios ajenos reales; no confíes solo en el registro previo. Al finalizar, indica si cambian las reglas de AGENTS.md; propone un diff revisable si hay aprendizaje estable. No relajes restricciones sin aprobación. Actualiza siempre la entrada de continuidad y el expediente, incluso si no hay cambios de código.

## Evidencias por evento
Cada plantilla A1–A8 enlaza al manifiesto de evidencias. Al ejecutar una prueba autorizada registra comando, tiempo, revisión, alcance, salida y resultado observado. Registra decisiones por persona responsable, no por inferencia. Sanitiza antes de capturar; no copies datos sensibles. El generador prepara un borrador imprimible y no firma ni aprueba. Usa la política de evidencia y el comprobador local según su alcance; no conviertas integridad de archivo en prueba de veracidad.

## Flujo por cambio
A1–A2 objetivo, contrato, riesgo → G1; A3–A4 fuentes, diseño, permisos, prueba y recuperación → G2; A5–A6 diff, pruebas reales, resultados y revisión → G3; A7 autorización y verificación de liberación → G4; A8 aprendizaje y cierre → G5.
No confundas aprobación de código con permiso para desplegar. No declares G3/G4/G5 aprobados por la sola salida de un modelo.

## Entrega
ID, cambios y versiones, criterios de aceptación, pruebas realizadas/fallidas/no ejecutadas, dependencias y riesgos, recuperación, documentación y próximos pasos. Detente ante bloqueo o ambigüedad crítica.

## Reporte y resolución de errores e incidentes
Ante un fallo observado, abre o enlaza el registro BUG/INC con la plantilla `.misav/plantillas/registro-incidente.md` y guárdalo dentro del expediente protegido del cambio; no publiques datos privados en GitHub ni inventes hechos. Si un incidente compromete producción, seguridad o integridad, detén las acciones no autorizadas y activa el procedimiento institucional. Distingue diagnóstico de hipótesis; vincula corrección, versión, pruebas y evidencia. No declares resuelto sin verificación humana y pruebas pertinentes; actualiza continuidad y aprendizaje.
