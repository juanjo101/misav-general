# Crear una implementación que todavía no existe

Esta guía corresponde al [piloto delegado](PILOTO_DELEGADO.md) en una copia aislada de un proyecto existente R1/R2. El flujo tradicional conserva sus pasos humanos. La creación de un producto desde cero sigue el recorrido tradicional.

## Distinguir tres situaciones

| Situación | Antes de programar | Resultado necesario |
|---|---|---|
| Comportamiento ya disponible | Ejecute el caso existente sobre la base. | La regresión puede pasar. Debe pasar de nuevo en la revisión final. |
| Falta una dependencia necesaria para un caso ya existente | Registre el incidente. Revise el manifiesto, el entorno, las fuentes y la recuperación acordada. | Exija una base ejecutable antes de implementar. Un fallo de importación nunca es RED. |
| La necesidad consiste en crear un módulo | Declare explícitamente su ausencia durante el harness y su presencia en la revisión final. Versione únicamente el nuevo caso antes de implementar. | La aserción sobre la ruta prevista debe ejecutarse y fallar. La versión final debe ejecutar el mismo caso y verificar también el comportamiento. |

## Ejemplo de plan y caso

En el plan del proyecto existente use el fragmento siguiente. Mantenga el inventario, los requisitos, el contexto justificado y las nueve categorías del plan completo. La ruta se repite en `modificar` y `fuentes` porque el permiso de cambio y los archivos que recibe una prueba tienen fines distintos.

```json
{
  "modificar": ["tools/runner.py"],
  "archivos_nuevos": [
    {"ruta": "tools/runner.py", "harness": "ausente", "final": "presente"}
  ]
}
```

En el caso aplicable, complete los campos del plan con una prueba de creación. Incluya los módulos auxiliares ya versionados que necesite el caso. Si varios casos verifican el mismo módulo, cada uno se declara con su ID y su propio resultado esperado.

```json
{
  "id": "T-01",
  "requisito": "RQ-01",
  "tipo": "funcional_normal",
  "aplicabilidad": "aplica",
  "critica": true,
  "alcance": "Nuevo normalizador local",
  "precondicion": "Texto sintético",
  "origen": "nueva",
  "estrategia": "defecto",
  "red_green": true,
  "comando": "python -B test_creacion.py",
  "harness": ["test_creacion.py"],
  "fuentes": ["tools/runner.py"],
  "esperado": "El archivo existe y normalizar devuelve x sin espacios en los extremos"
}
```

Ejemplo de `test_creacion.py` en un commit separado, después de la decisión y de verificar la base.

```python
from pathlib import Path
import runpy

assert Path("tools/runner.py").is_file()
module = runpy.run_path("tools/runner.py")
assert module["normalizar"](" x ") == "x"
```

Este adaptador de creación exige scripts Python y la forma directa `assert Path("ruta").is_file()` en una línea, con la ruta literal exacta. Comience con esa comprobación y cargue el módulo después. Use un caso por ruta a demostrar si hay varias. Los casos que mencionan una ruta nueva deben ser nuevos y exigir RED. Para casos existentes declare solo las fuentes de su base. La extensión de ausencia prevista no se aplica a pytest, rutas dinámicas, aserciones indirectas, casos de control, recuperaciones ni vínculos RED históricos. El uso habitual de pytest para casos sin archivos nuevos continúa disponible.

El primer fallo acredita que falta el archivo. Por sí solo no demuestra que todos los contratos del módulo fallasen antes de crearlo. Incluya aserciones funcionales específicas después de comprobar su existencia y revise el código del caso. La verificación de línea y objeto no evalúa la intención de un programa arbitrario. Mantenga el aislamiento externo y la revisión del harness.

## Secuencia de la CLI

1. Ejecute `python tools/flujo.py piloto-diagnostico --proyecto copia --plan plan.json` desde un kit externo de confianza. Revise las rutas ausentes y el alcance. Si el archivo ya existió en la historia alcanzable, se ignora, está en disco o es un enlace, revise la procedencia antes de continuar. Se requiere historia completa.
2. Use `piloto-proponer` y revise la lista de rutas, el plan, la acción `crear_despues_del_red` y los plazos. Una propuesta con creación utiliza la modalidad `delegado-existente-v3`. Obtenga una decisión humana acotada para ese plan y regístrela con `piloto-autorizar`. Espere su retorno exitoso antes del lote.
3. Ejecute `piloto-lote` en la base intacta. Resuelva incidentes dentro de la recuperación acordada. Al llegar a `espera_harness`, haga un commit solo con los casos nuevos y revise sus aserciones y dependencias.
4. Ejecute `python tools/flujo.py piloto-lote --proyecto copia --cambio CH-CREAR --harness-revisado SHA_COMPLETO`. Una preparación exitosa solo habilita la prueba. Durante el harness, el objeto de la ruta prevista es `null` y la copia temporal la omite por completo. Se registran la ruta comprobada y la aserción fallida, con código 1. La ausencia de una fuente diferente impide avanzar.
5. Solo en `espera_cambio` implemente el módulo. Versione el archivo y ejecute `piloto-lote`. G3 exige objetos Git presentes, archivos nuevos no vacíos, una matriz completa en la revisión final y el mismo harness y entorno del RED. Las correcciones de E6 repiten toda la matriz. El cierre es técnico local, con firma y liberación externa pendientes.

## Si el expediente anterior quedó bloqueado

No modifique su plan, decisión, pruebas, manifiestos ni evidencias. Un campo libre en un plan anterior no habilita una nueva política de ausencia. Conserve el incidente y el commit del harness. Para ampliar el permiso, prepare [un expediente enlazado](INCREMENTAL.md) con otra base revisada, otro ID y una nueva decisión para la propuesta completa. Si la base ya incluye el harness anterior, use un nombre nuevo para el caso revisado. No declare nuevo un archivo que ya existe. Repita la regresión y genere el RED en el nuevo expediente. Los resultados antiguos documentan lo sucedido y no se reclasifican.

## Configuración de integración continua

```text
python tools/flujo.py piloto-diagnostico --proyecto copia --workflow .github/workflows/validacion.yml
```

La consulta local admite un único nombre simple con extensión `.yml` o `.yaml` en ese directorio exacto. Devuelve la revisión, el identificador de objeto y la presencia en disco. No lee el contenido YAML para interpretarlo ni lo copia a la carpeta de prueba. No inicia acciones de CI. El resultado no concede permisos para editar la ruta.

**Pendiente de otro diseño** queda la modificación delegada de workflows. La lista de fuentes actual se materializa en la ejecución de pruebas. Ampliarla también permitiría tratar como entrada ejecutable una configuración que puede conceder permisos y lanzar tareas externas. Para autorizar estos cambios se necesita un ámbito de configuración independiente, con ruta, motivo, riesgo, objeto anterior y propuesto, y verificación estructural sin ejecución. Revise disparadores, permisos mínimos, dependencias, referencias inmutables, exposición de secretos y condiciones de publicación. Exija revisión independiente al elevar el riesgo y mantenga R3 fuera del piloto. Ni el inventario ni el GREEN del código sustituyen ese control.
