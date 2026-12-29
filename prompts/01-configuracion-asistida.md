# Configurar el agente y contexto del proyecto

**Etapa:** G1–G2, A3–A4.

Completa los campos entre corchetes antes de usar.

Objetivo: prepara reglas persistentes para [proyecto] según su arquitectura [fuentes], política de seguridad [fuente] y entornos [descripción].  
Inspecciona de solo lectura la estructura del repo autorizado. Identifica documentación vigente, herramientas, permisos efectivos, comandos de prueba y áreas protegidas. No leas secretos ni actives permisos nuevos.  
Propón un AGENTS.md corto y documentación por módulos. Distingue reglas críticas que requieren barreras técnicas de convenciones de estilo. Incluye stop conditions, manejo de datos, cambios de BD, migraciones, aislamiento, versionado, revisiones y publicación web segura.  
Entrega los archivos propuestos, matriz de autoridad por entorno, decisiones pendientes y evidencia que permitiría confirmar cada control. No apliques ni habilites la configuración hasta autorización humana correspondiente.

## Restricciones comunes
Usa únicamente fuentes y herramientas autorizadas. Identifica incertidumbres y no inventes resultados. No accedas a producción ni a secretos; no ejecutes cambios irreversibles. Detente y consulta si el entorno o el alcance no son verificables. Distingue propuestas, acciones ejecutadas y resultados observados.

## Expediente y continuidad MISAV 1.1
Consulta la política local y la plantilla por etapa en .misav/. Registra la evidencia tan pronto como se produzca: ID de cambio, etapa, versión, entorno, fecha, ejecutor, origen, esperado y observado, estado y referencia. Solo guarda copias sanitizadas autorizadas. No inventes pruebas ni aprobaciones. Antes del relevo, revisa AGENTS.md, actualiza el registro de continuidad y deja explícitos los pendientes. El informe generado es un borrador sujeto a revisión humana.
