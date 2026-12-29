# Lista de verificación de la primera prueba técnica
Marcar solo lo observado. Un bloqueo no es un fracaso del participante.

## Adopción segura
- [ ] Copia/clon o worktree local aislado, ruta y rama confirmadas; árbol de trabajo ajeno preservado.
- [ ] Datos sintéticos, sin credenciales ni endpoints de producción; dependencia de servicios externos revisada.
- [ ] AGENTS.md conservado y reglas MISAV integradas con autorización humana, sin pérdida de restricciones previas.
- [ ] .misav/ inicializado si no existe; expedientes/ y continuidad/ no se publican y quedan protegidos.
- [ ] Cambio pequeño seleccionado, riesgo R1/R2 y criterio verificable; responsable autoriza alcance.
- [ ] Si implica BD, respaldo verificable de la copia y migración versionada; ningún acceso a producción.

## Ejecución
- [ ] Expediente CH identificable; A1–A8 completos o marcados pendientes con explicación.
- [ ] Reglas, permisos, versiones y pruebas antes/después registrados; pruebas no ejecutadas identificadas.
- [ ] Evidencias de pruebas ligadas a versión, codificadas y saneadas; no hay logs sensibles ni capturas innecesarias.
- [ ] Revisión de diff, casos negativos, regresiones, integridad y exposición, según aplicabilidad.
- [ ] Relevo: otro agente o una nueva sesión recupera el estado con AGENTS.md, continuidad y expediente, sin recurrir al chat original.
- [ ] Decisiones aprobadas por personas; verificación técnica y liberación de prueba/simulada documentadas, no afirmar despliegue productivo.
- [ ] Si hay fallo o incidente, registrar BUG/INC, causa confirmada o hipótesis, impacto, contención, corrección y prueba. Usar GitHub Issues del General solo para problemas del kit que se puedan compartir saneados.

## Cierre
Genera el expediente local con la CLI; verifica estructura y huellas. El expediente original permanece protegido. Completa `piloto-tecnico/INFORME_TECNICO.html` con el código de prueba, objetivo genérico, entorno aislado, estado final, métricas realmente observadas (dejar sin valor si no se midieron), controles, pruebas, hallazgos, obstáculos, continuidad, recomendaciones y evidencia referenciada sin identificadores.

**Entrega manual voluntaria:** JSON descargado y PDF guardado mediante imprimir/guardar como PDF. Revisa ambos archivos antes de adjuntarlos al correo; nunca compartas repositorio institucional, .misav completo, adjuntos privados o datos de personas. No usar formularios de investigación F0–F7 en esta prueba técnica; no se publicará ningún resultado como evidencia científica sin autorización específica.

**Criterio de cierre:** el responsable técnico puede reproducir la incorporación, explicar los cambios, distinguir resultados de pruebas pendientes, revisar el reporte y continuar el trabajo. Si se bloquea, conservar el estado y explicar motivo y siguiente paso.
