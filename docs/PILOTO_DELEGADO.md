# Piloto técnico delegado para proyectos existentes

## Cuándo elegirlo

Un responsable puede autorizar una sola vez una revisión o mejora R1/R2 en una copia aislada de un proyecto que ya tiene código en Git. La CLI exige una rama de trabajo limpia distinta de main/master, un inventario explicado, archivos de código no vacíos en el commit y un plan cerrado. Que esos archivos contengan una aplicación existente y que el entorno esté aislado requiere verificación externa. Un commit de arranque, una plantilla o unas pruebas sin aplicación no bastan.

Si está creando un producto, siga el [flujo tradicional](../prompts/11-flujo-unico.md). Requisitos, arquitectura y diseño requieren aprobación previa a la implementación. El piloto no define una nueva cantidad de autorizaciones para ese recorrido. R3 queda fuera. No se convierte un expediente tradicional en delegado ni se trasladan decisiones o resultados entre expedientes.

## Antes de autorizar

Si el cambio crea un módulo que todavía no existe, siga el [contrato por fase para archivos nuevos](CREACION_ARCHIVOS.md). Separe la creación de una implementación, la incorporación de un harness nuevo y la recuperación de una fuente que ya era necesaria. Compruebe el alcance nuevo antes de solicitar la decisión.

Empiece con [diagnóstico y continuidad incremental](INCREMENTAL.md). Use una instalación externa de confianza. En modo real se necesita contexto normativo completo y su justificación. El comando piloto-diagnostico permite revisar el borrador antes de presentarlo.

Use Git y Python 3.10–3.14 de la copia de confianza del kit. En los ejemplos, sustituya `copia`, `CH-EX`, los plazos y los nombres de archivo. Mantenga el plan y la decisión en dos JSON UTF-8 saneados fuera del proyecto. Trabaje con un solo escritor. Use una rama específica de una copia sin datos reales. La revisión inicial requiere permiso para inspeccionar y excluye importar la aplicación, instalar, ejecutar código o tocar el árbol.

1. Lea AGENTS.md y las reglas presentes. Identifique funcionalidad afectada, decisiones de diseño, riesgos, contratos, arquitectura, suite y brechas. Compruebe que la configuración y los objetos autorizados no incluyen secretos ni datos reales. Revise también lo que los casos y sus dependencias podrían ejecutar.
2. Prepare el plan de [verificación local](VERIFICACION_LOCAL.md) con alcance, requisitos, criterios, suite_base y las nueve categorías. Use el [ejemplo sintético completo](../ejemplos/plan-delegado-sintetico.json) solo como referencia de formato. Las exclusiones deben justificar el caso real. Incluya los campos adicionales siguientes.

```json
{
  "inventario": {
    "tipo": "existente",
    "codigo_existente": ["app.py"],
    "arquitectura": "Módulo puro sin almacenamiento",
    "funcionalidades": "Normaliza el texto de entrada",
    "diagnostico": "La función devuelve los espacios de borde"
  },
  "modificar": ["app.py"]
}
```

3. Declare en cada prueba aplicable el script y sus archivos de prueba en `harness`, los módulos y fixtures en `fuentes` y, si procede, las fuentes ausentes autorizadas en `recuperar`. Solo `modificar` habilita cambios funcionales, entre las fuentes declaradas. Para una revisión sin cambios use una lista vacía y estrategias sin RED. No confunda un test de regresión con un defecto. Si falta suite, inventaríe esa ausencia y prepare casos de origen nueva y harness aún ausente. Cada comando identifica un caso observado mediante script Python o pytest opcional. No se instalan dependencias.
4. Ejecute en lectura y muestre toda la salida al responsable. Sustituya la fecha ilustrativa por una futura adecuada con zona horaria.

```text
python tools/flujo.py piloto-proponer --proyecto copia --cambio CH-EX --plan plan.json --modo real --riesgo R2 --vence 2027-01-03T18:00:00+00:00 --limite-segundos 7200 --segundos-caso 60
```

La propuesta incluye el contenido y SHA-256 del plan, el inventario Git, rama, huella de la copia, revisión exacta, rutas por fase, entorno, extras detectados, acciones, prohibiciones y plazos. Compruebe todas las discrepancias. Los extras detectados no acreditan su funcionamiento. Hasta aquí el coordinador no crea expediente ni ejecuta casos.

## Una decisión y controles técnicos

Solicite la decisión específica sobre lo presentado. Solo tras recibirla guarde en `decision.json` un objeto con los cinco campos siguientes. No fabrique la respuesta ni confunda el permiso para inspeccionar con permiso para ejecutar.

| Campo | Valor exigido |
|---|---|
| propuesta | Objeto completo devuelto en la clave propuesta, sin editar |
| decision | autorizado |
| rol | Rol declarado de la persona que autorizó |
| fecha | Fecha real de la decisión, ISO 8601 con zona |
| aislamiento_declarado | true, tras verificar externamente la separación |

```text
python tools/flujo.py piloto-autorizar --proyecto copia --cambio CH-EX --plan plan.json --archivo decision.json --confirmar-humano
```

Este paso recalcula la propuesta y guarda la decisión original y el plan byte por byte. Si falta la carpeta .misav instala solo esa estructura local. G1 constata el alcance y G2 registra la habilitación técnica. Espere el retorno exitoso antes del lote. Ninguno de estos pasos modifica el código funcional. En ensayos exclusivamente sintéticos, use desde el inicio `--modo simulado`, decisión `simulacion` y `--simulacion` en lugar de confirmar una decisión humana. La CLI registra declaraciones y huellas locales, sin autenticar personas. Una copia de la decisión conservada aparte permite contrastar la huella.

## Ejecución y continuidad

Cada lote comprueba primero la preparación del caso en la revisión de esa fase. Una incidencia en preparación deja el caso sin iniciar. La única segunda raíz automática es la que figure en el plan. Consulte el último diagnóstico con piloto-estado y el detalle en acta.json. La salida de cada informe incluye la carpeta exacta y los archivos disponibles.

```text
python tools/flujo.py piloto-estado --proyecto copia --cambio CH-EX
python tools/flujo.py piloto-lote --proyecto copia --cambio CH-EX
```

El agente repite el ciclo. La CLI comprueba la copia, los permisos documentados, la integridad y toda la historia lineal entre revisiones, incluidas rutas cambiadas y revertidas. Ejecuta los casos pendientes del lote sin pedir una decisión por caso. El agente revisa el código y realiza los commits locales en las pausas de trabajo. Nunca ejecuta el lote en paralelo con cambios ni con la persistencia de G2.

| Estado | Acción del agente |
|---|---|
| baseline | Conservar intacta la base hasta terminar todos los casos existentes. Una regresión puede pasar. |
| espera_recuperacion | Revisar el incidente y versionar solo las rutas afectadas que devuelve piloto-estado en recuperar. Repetir piloto-lote. |
| espera_harness | Preparar y revisar el harness con datos sintéticos. Versionarlo por separado y ejecutar piloto-lote con `--harness-revisado SHA_COMPLETO`. Es una declaración de revisión técnica del agente. |
| espera_cambio | Implementar en las rutas permitidas, revisar y hacer commit local. Repetir piloto-lote. |
| final | Ante fallo corregible, ajustar solo el código aprobado, versionar y repetir piloto-lote. La reconciliación E6 documenta revisiones y rutas, conserva los fallos y repite **toda** la matriz. |
| cerrado | Revisar el acta y los pendientes. La firma y cualquier decisión externa permanecen fuera del piloto. |

Una aserción observada y fallida con harness y entorno comparables puede demostrar RED. Importación, ausencia de prueba, tiempo agotado o un código de salida aislado nunca lo demuestran. Si el caso de defecto ya pasa en la base, conserve el plan y solicite revisión del alcance. Esta modalidad usa solo ejecuciones del propio expediente. Para evaluar una evidencia histórica de otro expediente use el procedimiento tradicional con revisión humana expresa.

G3 comprueba cada caso aplicable en la revisión evaluada mediante resultados estructurados y exige los RED pertinentes. G4 limita la entrega a una copia local. G5 registra cierre técnico. Los cinco controles remiten a la misma decisión inicial. No se permiten exenciones de GREEN, declaración manual de éxito, liberación, firma ni aval autónomo.

La fecha de corte es la primera entre vence y la fecha de la decisión más el presupuesto total en segundos, incluidas pausas. El límite por caso acota el subproceso con el tiempo restante al solicitarlo. El coordinador revisa plazos y revocación entre casos y antes del cierre. No interrumpe de inmediato un proceso ya lanzado. Para revocar use `piloto-revocar --proyecto copia --cambio CH-EX`. El marcador es local y se conserva. Si cambian el riesgo o las condiciones externas, detenga el trabajo y revoque. La herramienta no detecta por sí misma un cambio semántico de riesgo.

Un retorno 1 requiere leer el motivo. Ante una corrección E6 dentro del permiso continúe en la misma copia y expediente. Si el entorno, los permisos, el alcance o la integridad impiden continuar, preserve el expediente y solicite la revisión que corresponda. Una autorización nueva requiere otra propuesta e ID. No edite el plan, los controles ni el historial. Tras una interrupción consulte CONTINUIDAD.md y piloto-estado. Reanude con piloto-lote sin recrear nada. Si queda una escritura incompleta o un bloqueo persistente, revise la integridad antes de continuar.

## Informes y límites

Cada autorización registrada y lote produce en `.misav/expedientes/CH-EX/actas/pendientes/` una revisión propia. Use `piloto-informe --proyecto copia --cambio CH-EX` para regenerar localmente. El JSON interno conserva propuesta, referencias y resultados. El HTML enlaza las EV del expediente y permite imprimir. El PDF requiere ReportLab ya disponible. El agregado local excluye nombres, rutas, texto libre, ID y huellas. Revíselo antes de cualquier uso. El tiempo acumulado suma duraciones de casos, incluidos reintentos. No mide trabajo humano. Una evidencia alterada impide presentar conformidad y deja una advertencia si la carpeta segura permite escribir.

La prohibición de red, producción, datos reales, bases reales, dependencias nuevas, envío y publicación forma parte de la autorización. Aplique las barreras en el entorno externo. El ejecutor materializa objetos Git mínimos y restringe los comandos, pero no confina procesos, red o sistema de archivos ante código hostil. Los sellos locales detectan discrepancias ordinarias, sin protección contra un escritor capaz de sustituir y volver a sellar todo. No existe envío, captura F0–F7, aval científico ni certificación.
