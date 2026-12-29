# Gestión de errores e incidentes en MISAV General

## Dos ámbitos, un mismo método
Las incidencias públicas del kit se registran en [GitHub Issues](https://github.com/juanjo101/misav-general/issues/new/choose). Los errores o incidentes de un proyecto concreto se registran en su expediente MISAV y en el sistema interno autorizado. No publiques información restringida. Los incidentes de seguridad siguen [SECURITY.md](SECURITY.md) y el procedimiento institucional.

## Ciclo de resolución
1. **Recibido:** asignar identificador BUG/INC, versión, síntoma y alcance; enlazar el issue saneado si existe.
2. **Clasificado:** validar duplicados, reproducibilidad, severidad (crítica/alta/media/baja), impacto y responsable. Un caso de seguridad se deriva inmediatamente a un canal privado. Una sospecha no es un hecho confirmado.
3. **Diagnosticado:** registrar reproducción autorizada, causa confirmada o hipótesis, evidencia y criterio de aceptación. En incidentes, documentar contención y recuperación.
4. **En corrección:** crear/enlazar un expediente CH; seguir E1–E5, mantener alcance limitado y no tocar producción sin autorización. Relacionar commits y cambios.
5. **En verificación:** aplicar E6, registrar pruebas, casos negativos y regresiones, estado real y evidencias; en incidentes, comprobar recuperación e integridad.
6. **Liberado y cerrado:** registrar la versión que corrige, autorización aplicable, evidencia y aprendizaje E7–E8. No cerrar como resuelto si no se verificó. Si se reabre, preservar el historial. Si no se reproduce, registrar pruebas y estado distinto a resuelto.

Estados recomendados: recibido, clasificado, diagnosticado, en corrección, en verificación, bloqueado, resuelto/verificado, no reproducido, duplicado, reabierto. Prioridad y severidad no sustituyen la clasificación de riesgo R1–R3 del cambio.

La [plantilla de registro local](plantillas/registro-incidente.md) está incluida en los proyectos inicializados. Mantén el registro real en el expediente protegido; GitHub es un canal de coordinación, no un almacén de evidencia sensible. Los reportes de uso normales no son datos del estudio. Cualquier utilización científica de datos requiere el procedimiento y consentimiento correspondientes.
