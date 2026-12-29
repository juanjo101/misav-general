# Crear un proyecto desde cero con límites verificables

**Etapa:** E1–E4, G1–G2.

Completa los campos entre corchetes antes de usar.

Necesidad: [problema]. Personas usuarias: [actores]. Restricciones: [datos, tecnología, presupuesto, acceso, calidad]. Fuentes: [documentos].  
Antes de generar código, convierte la necesidad en requisitos y criterios de aceptación, identifica decisiones pendientes, propone alternativas de arquitectura y registra pros/contras. Selecciona el entorno local aislado, datos ficticios y una estrategia de persistencia y pruebas.  
Propón estructura del repositorio, Dockerfile/Docker Compose si son adecuados (separar artefactos públicos, secretos y almacenamiento persistente), documentación e instrucciones del agente. No uses datos reales, no publiques, no crees servicios externos ni otorgues credenciales.  
Entrega A1–A4 y un plan por incrementos, riesgos, criterios de prueba y recuperación. Espera G1/G2 según corresponda antes de implementar.

## Restricciones comunes
Usa únicamente fuentes y herramientas autorizadas. Identifica incertidumbres y no inventes resultados. No accedas a producción ni a secretos; no ejecutes cambios irreversibles. Detente y consulta si el entorno o el alcance no son verificables. Distingue propuestas, acciones ejecutadas y resultados observados.

## Expediente y continuidad MISAV 1.1
Consulta la política local y la plantilla por etapa en .misav/. Registra la evidencia tan pronto como se produzca: ID de cambio, etapa, versión, entorno, fecha, ejecutor, origen, esperado y observado, estado y referencia. Solo guarda copias sanitizadas autorizadas. No inventes pruebas ni aprobaciones. Antes del relevo, revisa AGENTS.md, actualiza el registro de continuidad y deja explícitos los pendientes. El informe generado es un borrador sujeto a revisión humana.
