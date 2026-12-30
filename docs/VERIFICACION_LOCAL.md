# Verificación local y continuidad

Este procedimiento es para un repositorio Git aislado R1 o R2. Mantenga un solo escritor y use la misma raíz local. Prepare permisos, aislamiento de procesos y red, y datos sintéticos antes de ejecutar. El directorio temporal separa los archivos de trabajo. El código que se ejecuta conserva los permisos del usuario del sistema. No ejecute proyectos no confiables. La herramienta no autentica aprobadores y los hashes locales no sustituyen firmas ni controles de acceso.

## Inicio y reanudación

Use el intérprete del entorno autorizado con Git en PATH. Los ejemplos llaman a ese intérprete `python`. Las rutas de ejemplo corresponden a una carpeta de proyecto y otra de kit. Adapte solo esos valores. No guarde secretos en rutas, argumentos, evidencias ni planes.

```text
python tools/flujo.py diagnostico --proyecto proyecto
python tools/flujo.py preflight --proyecto proyecto --ruta tests/caso.py --ruta src/app.py --ruta tests/datos.json
python tools/flujo.py siguiente --proyecto proyecto --cambio CH-B
```

Si el ID ya existe, continúe según el paso, los pendientes y la matriz. Si está denegado, falta una copia o se detecta alteración, preserve los registros y solicite revisión. Un bloqueo persistente requiere investigación humana. Nunca borre el bloqueo para continuar automáticamente. Solo para un ID nuevo en una copia limpia use `iniciar` con título, riesgo, modo y confirmación de aislamiento. El flujo registra etapas mediante `registrar` y decisiones externas mediante `decision`, según el [prompt inicial](../prompts/11-flujo-unico.md).

## Plan en E2 y E4

Conserve el alcance, el inventario de suite, los requisitos y las nueve categorías del plan. Ejemplo de un solo caso dentro de `pruebas`:

```json
{
  "id": "T-01", "requisito": "RQ-01", "tipo": "funcional_normal",
  "critica": true, "aplicabilidad": "aplica", "origen": "existente",
  "precondicion": "Solo datos sintéticos", "esperado": "El texto pierde los espacios exteriores",
  "alcance": "normalización", "estrategia": "defecto", "red_green": true,
  "comando": "python -B tests/caso.py 1",
  "harness": ["tests/caso.py", "tests/datos.json"],
  "fuentes": ["src/app.py"], "recuperar": ["src/app.py"]
}
```

- Para un defecto, elija `defecto` y exija RED por una aserción del caso ejecutada y fallida, más GREEN en una revisión posterior. Mantenga el mismo harness, fixtures y ambiente.
- Para una prueba preexistente de regresión, use `regresion`, `red_green: false` y `justificacion_red_green`. Registre una base reproducible, que puede pasar, y exija GREEN final. Para otros controles sin defecto conocido use `control` con justificación. No provoque fallos artificiales.
- Declare la estrategia de todos los casos aplicables. El primer archivo de harness identifica la prueba. Liste también sus dependencias de prueba y fixtures. En fuentes incluya solo código autorizado. La lista opcional recuperar delimita qué fuentes pueden incorporarse o corregirse en un commit aislado para recuperar la base. Ninguna ruta se copia del árbol original.
- Use rutas relativas con barras normales y archivos individuales. No se admiten enlaces, directorios, rutas privadas o patrones de búsqueda. El filtro de nombres es auxiliar. Revise el contenido de las rutas autorizadas en origen antes de aprobarlas.
- Ejecución integrada disponible para scripts con aserciones en líneas propias, o `python -m pytest tests/caso.py::test_normalizar` con un único caso. Se usa el intérprete actual, sin shell, con Python aislado y sin plugins externos automáticos. Instale pytest en ese entorno solo si está autorizado. Adaptadores específicos de otros lenguajes quedan fuera de este ejecutor.
- Los expedientes nuevos se identifican automáticamente con `esquema: 2` y requieren estrategia en cada caso aplicable. Solo una ejecución estructurada en fase final en la revisión de cierre puede cubrir el caso. La declaración manual `prueba` permanece disponible para planes declarativos anteriores. Una declaración de éxito conserva la evidencia, figura como `declarado_no_verificado` y queda pendiente en el acta. Para continuar hasta G3 abra otro expediente con plan explícito y decisiones nuevas. No edite los registros anteriores.

### Límites de ejecución

El coordinador fija la rama local y el worktree al inicio. Una revisión de E5 debe descender linealmente del commit de base. Se examinan las rutas de cada commit, incluidos los cambios revertidos, antes de lanzar el caso. La fase de recuperación solo admite las rutas de recuperación del caso. La creación del harness requiere su propio commit y solo admite archivos de harness nuevos desde la base o desde la recuperación confirmada. La implementación debe mantenerse en las fuentes y harness nuevos declarados. Si necesita ampliar el alcance, obtenga G1 y G2 en un expediente nuevo.

La inspección local descarta variables de Git heredadas, desactiva conversores de texto, diffs externos y monitor de sistema de archivos, y bloquea filtros locales de limpieza o proceso. Respeta la política de finales de línea. Si se bloquea por configuración, preserve el repositorio y solicite una copia autorizada sin esos helpers. No rebaje la política del equipo.

El supervisor separa el protocolo del texto que emite la prueba y comprueba la terminación y la observación del caso. Una salida 0 sin informe del adaptador, incluso con un marcador impreso, no acredita GREEN. El adaptador comparte proceso con el código probado. **No es una barrera contra código hostil.** No impide iniciar subprocesos, usar la red o acceder al sistema de archivos. El aislamiento es declarado y debe comprobarse externamente. El resultado no es evidencia independiente contra un ejecutor malicioso.

Tras E2, repita `preflight --proyecto proyecto --cambio CH-B`. Compara rutas con el árbol Git de base y distingue presencia local, índice e ignorados. No abre los archivos de trabajo, no ejecuta tests ni copia archivos ignorados. La base de un worktree nuevo puede carecer de módulos presentes en el proyecto original. Compare los dos diagnósticos explícitos. No haga stash, reset ni limpieza de archivos ajenos.

## Ejecución y recuperación

Espere la aprobación humana G2, la persistencia completa de `decision` con salida 0 y el paso E5 en `siguiente`. No programe esas operaciones en paralelo. El coordinador toma un bloqueo compartido por los escritores del proyecto. Un intento prematuro de `ejecutar` se rechaza antes de lanzar el caso.

```text
python tools/flujo.py ejecutar --proyecto proyecto --cambio CH-B --fase baseline --id-prueba T-01 --confirmar-aislado
python tools/flujo.py siguiente --proyecto proyecto --cambio CH-B
```

Ejecute primero todos los casos existentes sobre el commit original. Para casos nuevos cree y versione el harness autorizado tras la base, y use la fase `harness` antes de corregir la implementación. La ejecución materializa únicamente objetos Git de la lista aprobada en una carpeta temporal. Tiempo máximo de 60 segundos por caso. La evidencia interna guarda revisión, identificadores, comando lógico, duración, código, huellas, criterio, ambiente y diagnóstico categórico. No se guarda la salida cruda. El código del coordinador es 0 para aprobado y 1 para un resultado adverso o bloqueo. Consulte el JSON y el código real del proceso hijo.

Una importación fallida, colección, configuración, timeout, infraestructura o ausencia de ejecución no cuentan como RED. Ante faltantes, conserve el incidente y confirme que la recuperación está dentro de lo aprobado. Complete todos los intentos de base, registre exclusivamente la corrección autorizada en un commit separado y ejecute el caso con `--fase recuperacion`. Si cambia el alcance, solicite un nuevo plan. No retroactive G2.

Tras implementar y registrar E5, repita cada caso aplicable con `--fase final`. E6 y G3 comprueban la matriz completa. Un cambio de revisión durante E6 exige [revisión de deriva](RECONCILIACION_E6.md) y repetición completa. Los resultados de revisiones anteriores no cubren la nueva.

## Cambio de plan y RED de otro expediente

Si se exigió RED por error, preserve el plan aprobado. Abra un nuevo expediente con una propuesta enlazada y registre sus decisiones independientes.

```text
python tools/flujo.py iniciar --proyecto proyecto --cambio CH-B --titulo "Continuación" --riesgo R1 --modo simulado --confirmar-aislado --origen CH-A --motivo "Revisar alcance y distinguir regresión existente"
```

Repita E1–E4. Para cada decisión G1 y G2 use una copia JSON revisada del objeto `revision_propuesta` emitido en ese paso y añada únicamente `decision` y `rol`, con los valores humanos reales que se registrarán. La decisión incluye expediente, gate, base, motivo, huellas del origen y plan nuevo. El nuevo expediente comienza sin ejecuciones ni permisos heredados.

Para usar un RED auténtico en un caso que conserva el mismo contrato, en E6 del destino:

```text
python tools/flujo.py revisar-red --proyecto proyecto --cambio CH-B --origen CH-A --ev EV-0007 --id-prueba T-01
python tools/flujo.py vincular-red --proyecto proyecto --cambio CH-B --origen CH-A --ev EV-0007 --id-prueba T-01 --archivo .misav/expedientes/CH-B/artefactos/revision.json --confirmar-humano
```

La primera orden es de lectura. El archivo de la segunda debe contener cuatro claves. Use `procedencia` con el objeto íntegro devuelto por la primera, `decision` con valor `aprobado` solo tras aprobación expresa, `rol` y `motivo`. El revisor debe verificar también equivalencia semántica, datos y dependencias. Se exige un RED estructurado de este proyecto local en el mismo modo, con G2 propio y revisión antecesora, mismo caso, requisito, criterio, comando, harness y ambiente comparable. El vínculo fija los hashes del expediente original y vuelve a comprobarlos. Alterar o ampliar el expediente de origen después de vincularlo impide avanzar. La fecha del vínculo se conserva por separado. La evidencia vinculada no cuenta como ejecución ni reemplaza el GREEN final.

Para un enlace nuevo, origen y destino deben tener sello de integridad válido, esquema compatible y el mismo ámbito local. No se promete importar evidencia sin sello o de otro worktree, aunque provenga del mismo repositorio remoto. Si falta procedencia verificable, conserve la documentación y solicite una nueva evaluación.

## Informe y pruebas del kit

Después de las decisiones humanas G3–G5, `exportar` verifica el resumen JSON/HTML y el PDF opcional. Las actas internas y la matriz completa permanecen privadas. El resumen separa ejecuciones finales y previas, incidentes, no ejecutadas y referencias históricas. Los incidentes son un subconjunto de los intentos, no pruebas adicionales. Revise toda salida antes de compartirla. No se envía automáticamente.

Para reproducir la validación del kit en una copia de trabajo con permisos normales:

```text
python -m unittest discover -s tests -v
python -m pip install -r requirements-pdf.txt "pytest>=8.4,<10"
python -m unittest discover -s tests -v
```

La instalación intermedia es opcional y requiere un entorno autorizado. La matriz de CI ejecuta los tres sistemas hospedados. En WSL repita los comandos desde la distribución y en su sistema de archivos. Sin permiso de enlaces en Windows se valida el modo de enlace de Git y se simula el atributo de punto de reanálisis. No se requieren privilegios elevados.
