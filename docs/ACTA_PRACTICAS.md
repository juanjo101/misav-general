# Acta del cambio y revisión de buenas prácticas

## Qué se genera

El coordinador reutiliza las copias EV, el plan aprobado, las etapas A1–A8, los controles C01–C10 y las decisiones G1–G5. No hace falta rellenar otra ficha. El acta muestra la última fecha del expediente, la versión del marco, la base y revisión de Git, la persona o rol declarado, ambiente, criterios y resultados. Cada caso enlaza el diseño A4 y el cambio A5 del expediente, sus ejecuciones, controles y decisiones. Si varios requisitos comparten diseño, se muestra esa referencia común. Para conocer el detalle de un ADR, una migración o una revisión hay que consultar la copia EV indicada.

```text
python tools/flujo.py practicas --proyecto proyecto --cambio CH-B
```

El comando verifica el estado y produce una instantánea interna. G5 también la genera automáticamente. Una nueva revisión documental recibe otra carpeta dentro de `.misav/expedientes/CH-B/informes/`. Conserve el árbol junto con las evidencias para que funcionen los enlaces relativos. El informe incluye:

- `acta.json` y `acta.md` como fuentes de consulta.
- `acta.html` imprimible con enlaces al registro de copias de evidencia. El PDF requiere ReportLab.
- `integridad.json` con las huellas SHA-256 de los formatos generados.

No edite las instantáneas. Para verificar una revisión vigente, repita el comando. Una huella distinta, una copia ausente o una ruta insegura bloquean la verificación. Un PDF o una copia impresa aislados no comprueban la integridad actual. Revise contenido y alcance antes de presentar resultados. Firme fuera del generador, conservando el original intacto. Para usar el archivo de firmas de `misav.py archivar`, utilice el PDF de expediente registrado en documentos.json y adjunte la matriz de prácticas como anexo. El anexo no se registra como firma ni sustituye una decisión.

## Cómo leer la matriz

| Evidencia consultada | Práctica que se debe revisar |
| --- | --- |
| A1, A2, G1 | Alcance, criterios y requisitos verificables |
| A3, G2 y huellas de reglas | AGENTS.md, fuentes y continuidad entre agentes |
| A4, G2 | Decisiones de diseño, ADR si procede, permisos, ambientes y datos |
| A4, C08, G2 | Respaldo, migración y plan de reversión según impacto |
| A5, G3 | Commit local, revisión del cambio y versión de referencia |
| A6, C06, C07, G3 | Matriz funcional, tipos pertinentes, controles de seguridad y revisión humana |
| A7, G4 | Liberación local o simulada, verificación y recuperación |
| A8, G5 | Lecciones, continuidad y acciones pendientes |

Las dos filas de diseño y aislamiento comparten C04 y A4. Los once renglones describen diez controles. El estado refleja la declaración del control y la etapa, con las verificaciones técnicas que permite el expediente. Una declaración compartida no demuestra por separado el contenido de cada práctica. El revisor debe examinar la evidencia, la independencia del ambiente y cualquier excepción.

El campo de evidencias de un control admite varios EV separados por comas si incluyen el artefacto principal de la etapa. Cada copia debe existir, pertenecer a esa etapa y coincidir con su huella. Se rechazan duplicados y referencias ajenas. Los artefactos y decisiones del coordinador conservan su identificador principal único. Otros formatos históricos requieren revisión sin reescribirlos. Una declaración manual de éxito no constituye una ejecución verificada y queda pendiente.

- **Conforme** requiere evidencia de cumplimiento declarada y decisión correspondiente aprobada. Un resultado de prueba indica el estado del caso. La aceptación técnica sigue dependiendo de G3.
- **No conforme** indica fallo, rechazo o ausencia de un RED exigido para un GREEN.
- **No aplica justificado** exige fundamento y aprobación correspondiente. Las exclusiones del plan requieren G1 y G2. Las de controles requieren la decisión vinculada.
- **No ejecutado** identifica la falta de una ejecución válida de un caso aplicable en la revisión final.
- **Pendiente** identifica información insuficiente, evidencia solo informativa o decisión pendiente. No se convierte en conforme por completitud estructural.

Conserve la historia de fallos, incluso cuando la última ejecución pasa. La huella garantiza comparación con una copia local de referencia. No autentica a las personas, no certifica prácticas o normas y no protege frente a quien puede reescribir todo el expediente. Use mecanismos institucionales para custodia y firmas.

## Estudio y privacidad

El acta y los registros operativos son internos. El borrador técnico de cierre también necesita revisión. No comparta las carpetas del expediente. Para preparar exclusivamente recuentos categóricos después de G5:

```text
python tools/flujo.py revisar-estudio --proyecto proyecto --cambio CH-B
python tools/flujo.py preparar-estudio --proyecto proyecto --cambio CH-B --archivo artefactos/revision-estudio.json --confirmar-humano
```

La primera orden muestra el agregado y el objeto interno `revision_humana` sin escribir archivos. El responsable revisa la minimización, el riesgo de identificación por grupos pequeños, la pertinencia del uso y los permisos. Solo tras decisión expresa guarde en el expediente un JSON con ese objeto íntegro, `decision` igual a `aprobado`, `rol` y `motivo`. La ruta de esta aprobación se interpreta respecto al expediente. La segunda orden separa `revision-estudio.json` protegido de `agregado-estudio.json`, que únicamente contiene los recuentos de prácticas y casos y una etiqueta fija. Sin autorización específica no se emite ese archivo. No se garantiza anonimato ni se activa la recolección del estudio. No hay envío automático.

## Ejemplo sintético reproducible

En una copia del kit, ejecute `python -m unittest discover -s tests -p test_practicas.py -v` y `python -m unittest discover -s tests -p test_verificacion.py -v`. Las pruebas usan repositorios temporales. Cubren estados pendientes, exclusiones, una aserción real, un incidente de importación, repetición de la matriz, aprobación específica del agregado y rechazo de alteraciones. Los roles de las pruebas son ficticios.
