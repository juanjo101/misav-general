# Cambios
## Candidata de pilotaje — 2026-12-29
- Protocolo 0.2: añade F0, revisión C01–C10 y F6 ampliada, registro de privacidad y entrega manual, herramientas sintéticas de captura y emisión de códigos.
- Seis pruebas de adopción sintética documentadas; 31 pruebas automatizadas del kit. Sin estudio, despliegue ni datos personales.
- Protocolo y kit aún pendientes de revisión humana y congelación definitiva; no habilita recolección formal.

## Candidata técnica — 2026-12-29
- Validación vinculada a manifiesto local, referencias EV por etapa, integridad SHA-256, metadatos y gates; rechazo de manifiesto vacío y decisiones incompatibles.
- Diagnóstico explícito de ejemplos sin manifiesto; migración manual conservadora de expedientes existentes; nuevas pruebas sintéticas adversas. No modifica el marco ni el estudio.

## 1.1 de trabajo — mantenimiento 2026-12-29
- Formularios estructurados de GitHub para errores, incidentes operativos y mejoras; canal separado para seguridad.
- Registro local BUG/INC en el kit y el proyecto base, integrado en las reglas del agente y el ciclo de resolución verificable. El marco 1.1 permanece sin cambios.

## 1.1 de trabajo — 2026-12-28
- Desarrollo explicativo de las ocho etapas y continuidad entre agentes.
- Carpeta .misav/, política de evidencia, 8 plantillas de etapas, acta y registro de continuidad.
- Herramientas locales para iniciar, registrar, generar informes HTML/PDF, archivar copias y comprobar integridad.
- Dos prompts adicionales y plan de pilotaje.
- No representa validación empírica ni integración automática con proveedores.

## 1.0 de trabajo — 2026-12-28
- Marco inicial: 7 principios, 3 perfiles, 10 controles, 8 etapas, 5 decisiones.
- Plantillas, prompts y rúbrica.
- Comprobador documental inicial y ejemplos sintéticos; no verifica controles técnicos ni prueba conformidad.

## Candidata de flujo fluido (rama de revisión; sin release)
- Prompt único y orquestación incremental de desarrollo, pruebas, decisiones y cierre.
- Bloqueo de secuencia, riesgo R3, deriva de repositorio/reglas, manifiesto alterado y pasos sin evidencia.
- Exportación interna borrador y resumen técnico de campos mínimos en JSON/HTML/PDF opcional, sin transmisión.
- Pruebas sintéticas y limitaciones expresas; no autenticación, sandbox ni eficacia empírica.

## Candidata sucesora — reconciliación E6 (rama de revisión)
- Revisión de deriva de solo lectura, nueva revisión descendiente lineal y rutas exactas; autorización posterior vinculada a diff y alcance/riesgo.
- Conserva gates y evidencia histórica, registra reconciliación E5/E6 y exige reejecución de todas las pruebas aplicables en nueva revisión.
- Bloquea cambios sucios, reglas alteradas, merge, rechazo u omisión de autorización. Registra y bloquea mutación previa a G2 sin retroactividad.
- Pruebas de regresión sintéticas; sin release ni validación científica.
