# Revisar un proyecto existente sin perder su historia

Use el [prompt único](../prompts/11-flujo-unico.md) y el [procedimiento delegado](PILOTO_DELEGADO.md) para un piloto local R1/R2 solicitado expresamente. Mantenga el kit de confianza fuera del proyecto y trabaje con barreras externas de aislamiento. Para crear un producto desde cero siga el flujo tradicional, con requisitos, arquitectura y diseño aprobados antes de programar. Para R3 solicite revisión independiente.

## Elegir el expediente

| Situación | Acción |
|---|---|
| Mismo objetivo, revisión permitida y decisión vigente | Lea CONTINUIDAD.md, consulte piloto-estado y continúe con piloto-lote en esa copia. |
| Expediente cerrado o bloqueado, un nuevo objetivo o cambios posteriores fuera del permiso | Conserve el anterior. Inspeccione los cambios, explique el impacto y proponga un ID nuevo con su propia base y decisión. |
| Cambios pendientes o archivos fuera de Git | Conserve el trabajo del usuario. Acuerde qué commit y qué archivos revisados usar en una copia limpia. Evite reset, stash, clean y copias masivas. |
| Antecedente alterado, inaccesible o sin relación de ascendencia | Detenga el enlace y contraste los registros y la historia con el responsable. |
| Decisión antigua sin permiso de diagnóstico ejecutable | Conserve sus resultados. Proponga otra decisión acotada antes de ejecutar con esta versión. |

En la misma copia autorizada, conserve AGENTS.md, las reglas de .misav y todos los expedientes. Una copia Git puede carecer de los expedientes locales. Compruebe la procedencia con el responsable antes de continuar. La CLI solo verifica antecedentes locales disponibles y no importa expedientes de otra copia automáticamente.

## Diagnóstico de solo lectura

Desde el kit, utilice el mismo Python externo de confianza en todas las fases. Puede invocarlo por su ruta de ejecutable local. El nombre python de los comandos del plan describe el formato y nunca selecciona el programa.

```text
python tools/flujo.py piloto-diagnostico --proyecto copia
python tools/flujo.py piloto-diagnostico --proyecto copia --plan plan.json
```

La primera consulta distingue versión instalada y del kit, rama, estado del árbol, archivos sin seguimiento, último expediente, control y revisión. Compare la lista de commits y rutas con el alcance anterior. Las rutas que no pasan el filtro de nombres se contabilizan por separado en el historial. Los manifiestos y archivos de bloqueo se identifican por objeto Git, sin instalar ni leer sus valores. La huella del intérprete incluye implementación, versión, plataforma, binario, ubicación y entorno virtual. Las rutas de instalación se representan por hash. La presencia local de venv o .venv se indica sin activarlos. Use un entorno externo revisado con las dependencias permitidas ya disponibles. La huella no garantiza la integridad de todas las bibliotecas instaladas.

La segunda consulta usa el [plan de ejemplo](../ejemplos/plan-delegado-sintetico.json) como referencia de formato. El análisis estático examina únicamente los módulos Python declarados y versionados. Para cada caso contraste las importaciones, inicializadores, conftest y posibles fixtures con el inventario. Complete fuentes y harness y repita la consulta hasta cubrir también las dependencias transitivas. Una importación dinámica o un fixture construido en ejecución puede escapar al análisis. La detección de pruebas por nombre es preliminar.

Por ejemplo, una regla `media/` puede excluir `src/demo/media/editor.py` y `src/demo/media/series.py`. Si el código declarado los importa, revise `ignoradas` y `posibles_ignoradas_ausentes`. El segundo campo indica coincidencias hipotéticas, incluso cuando ya se perdió el archivo en la copia. Verifique cada coincidencia. No se leen los contenidos ignorados. No incluya directorios completos, secretos, datos reales ni entornos virtuales. Seleccione una base reproducible o declare una recuperación específica permitida según la [guía del piloto](PILOTO_DELEGADO.md).

## Preparar un cambio posterior

Si un expediente quedó bloqueado porque su plan no distinguía una implementación futura de una dependencia omitida, conserve el incidente original. Consulte [creación de archivos y continuación segura](CREACION_ARCHIVOS.md). El enlace de procedencia no habilita la nueva acción de creación.

Agregue al nivel superior del plan el objeto siguiente, con el ID local verificado, una razón concreta y los casos aplicables que cubren el impacto.

```json
{
  "continuacion": {
    "origen": "CH-ANTERIOR",
    "motivo": "Cambió la normalización después del cierre. Verificar espacios y texto ya normalizado.",
    "impacto": ["T-01", "T-05"]
  }
}
```

Revise el diff autorizado y justifique cualquier expansión, incluidos commits revertidos. El enlace registra procedencia y huellas. Cada expediente conserva su propia autorización y sus resultados. No se reescriben planes ni se heredan aprobaciones o RED. Si un plan anterior pedía un fallo artificial, preserve el bloqueo y corrija la estrategia en la propuesta nueva.

- Fundamente `contexto_normativo` y `justificacion_contexto` según jurisdicción, sector, incidencia pública, uso de IA, impacto y datos. El ejemplo es ficticio. En modo real la clasificación debe estar completa. La evaluación legal y cualquier liberación externa siguen pendientes de revisión humana.
- Cubra requisitos, pruebas unitarias de la función, límites y errores, integración, seguridad, regresión y efectos sobre los consumidores según proceda. Evalúe las nueve categorías. Justifique las exclusiones de forma específica. La cobertura del acta corresponde a casos del plan y no mide líneas de código.
- Reserve `defecto` para una aserción funcional que debe fallar en la base comparable y pasar tras la corrección. Use `regresion` para un contrato existente y `control` para otras verificaciones, con fundamento cuando RED sea inaplicable. Si falta suite, declare casos nuevos y prepare el harness sintético en commit separado durante espera_harness.
- Declare un nodo por ID. Para `python -m pytest test_local.py::test_a` el selector opcional es `test_local.py::test_a` y `cantidad_esperada` vale 1. Divida cinco resultados esperados en cinco casos. Para scripts el selector es el primer archivo de harness. Revise también la correspondencia semántica de la aserción y el criterio.
- Si el empaquetado lo justifica, incluya `"raiz_alternativa": "src"` en el caso y declare los módulos bajo src en fuentes. La raíz solo cambia la búsqueda de importaciones en la copia temporal.

## Ejecutar y revisar

Presente la propuesta completa de piloto-proponer y siga la [secuencia de autorización](PILOTO_DELEGADO.md#una-decisión-y-controles-técnicos). Espere a que piloto-autorizar termine antes de lanzar piloto-lote. Obtenga una sola decisión informada para el alcance local. Compruebe la base antes de modificar el producto.

Para cada caso, el lote materializa solo objetos permitidos de la revisión en una carpeta temporal. Con Python ejecuta importaciones directas de nivel superior del script. Con pytest ejecuta colección y exige un único caso. Ambos pueden ejecutar código e importaciones transitivas. Use barreras externas para aislar procesos, sistema de archivos y red. El adaptador no protege frente a código hostil. Una importación fallida permite un reintento automático con la raíz alternativa acordada. Quedan registrados ambos intentos. Si falta una dependencia externa, verifique el Python y los manifiestos, detenga el lote y solicite un entorno autorizado. Si faltan módulos locales, contraste el análisis por caso y las rutas de recuperación. Si hace falta ampliar el plan, preserve el incidente y proponga otro alcance.

Un fallo de importación, colección, configuración o tiempo, incluidos códigos 1 y 2, por sí solo nunca demuestra RED. Revise `stderr_saneado`, que conserva categorías y sugerencias en lugar de la salida privada. El estado preparado solo habilita el intento del caso. G3 exige una matriz final completa en la revisión evaluada, con preparación comparable y observación real de cada caso aplicable. Una corrección dentro del alcance en E6 requiere repetir la matriz completa.

Use `carpeta` y `archivos` devueltos por la CLI para abrir la revisión correcta bajo `.misav/expedientes/ID/actas/pendientes/piloto-…/`. El JSON conserva el detalle, el HTML enlaza evidencias y el PDF es opcional. Los tiempos de preparación y prueba corresponden a subprocesos. Las preparaciones fallidas que impiden iniciar una prueba quedan separadas de los intentos de prueba. El agregado local omite identidades y rutas y queda pendiente de revisión. No hay envío, firma, certificación ni autorización de producción.
