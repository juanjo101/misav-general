# Prueba técnica formativa del flujo de desarrollo asistido MISAV

Esta guía evalúa el uso del kit candidato en una copia local aislada, con una necesidad funcional concreta pendiente. No es estudio con personas ni evidencia de eficacia. No use formularios de investigación ni recopile datos personales.

1. Obtenga el kit en una carpeta separada, compruebe el commit candidato y ejecute `python -m unittest discover -s tests -v`. Observe resultados reales; las pruebas del kit no sustituyen las del producto.
2. Seleccione una copia local autorizada de un proyecto nuevo o existente, con rama Git local, baseline identificable y datos sintéticos. Si el árbol contiene cambios ajenos, consérvelo y proponga nuevo worktree/copia del commit autorizado. No use reset, stash ni sobrescriba reglas o expedientes existentes. Verifique restricciones técnicas de aislamiento y ausencia de credenciales productivas.
3. Elija una necesidad funcional R1/R2 pendiente. Confirme primero que existe y acuerde alcance. Defina criterios, inventaríe suite, determine brechas y matriz de verificación de nueve categorías. Diseñe creación de pruebas faltantes con mocks/fixtures; no instale dependencias ni use recursos externos sin autorización.
4. Copie una vez [el prompt de lanzamiento](../prompts/11-flujo-unico.md), sustituyendo necesidad, ruta del proyecto y ruta del kit. El agente usa el coordinador para seleccionar las etapas y guardar evidencia. Las pausas G1–G5 son decisiones humanas específicas; nunca se autoaprueba el agente.
5. Después de G2, implemente una funcionalidad real en la rama local; cree pruebas faltantes y versione el harness antes de corregir un defecto cuando sea viable (red-green). Ejecute pruebas nominales, adversas, frontera, regresión y controles pertinentes. Registre cada ejecución con ID, revisión, esperado, observado, comando, duración y salida. El flujo bloquea E6/G3 si queda una prueba aplicable sin cumplir. No altere asserts para ocultar fallos.
6. G4 solo para liberación aislada/simulada. G5 genera el acta interna y el resumen técnico local en JSON/HTML, y PDF si ReportLab está disponible. Revise las copias antes de descargar o compartir. No envíe automáticamente, ni publique código, datos, expedientes internos o evidencia sensible.
7. Mantenga continuidad y permita que un segundo agente autorizado retome el expediente con el mismo ID y `siguiente`.

## Criterios de revisión
- Una instrucción de lanzamiento y cinco gates auténticos; registrar las pausas adicionales y sus motivos.
- Cambio funcional versionado y verificable; matriz completa para el alcance del cambio, casos aplicables y exclusiones justificadas.
- Pruebas del proyecto separadas de las del kit; evidencia de detección del defecto y corrección cuando corresponda.
- Preservación de reglas, datos y archivos ajenos; bloqueo ante desviaciones, defectos, deriva o ausencia de evidencia.
- Exportación local completa, legible y revisada; no transmisión automática.
- Registrar tiempos reales únicamente cuando se midan. Distinguir elapsed time, esfuerzo activo y número real de intervenciones; no inferir productividad, generalización causal ni eficacia científica.

El coordinador no es sandbox ni autentica decisiones humanas. La separación efectiva de entornos y las autorizaciones siguen siendo responsabilidades humanas. R3 queda fuera del flujo inicial; no se debe usar producción. Esta prueba técnica no integra el estudio de investigación.
