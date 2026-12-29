# MISAV — circuito de captura y custodia (candidata 0.2)

**Estado: no activado para investigación con personas.** La demostración sintética está disponible; no utilizar datos reales, no reclutar hasta completar ACTIVACION.md. El kit General es independiente de la participación.

## Secuencia y responsabilidades

1. Después de las autorizaciones aplicables, el custodio independiente confirma elegibilidad y consentimiento, conserva el comprobante aparte de todas las respuestas, emite códigos aleatorios para persona, equipo, par, ejecución, revisor y experto. No derivarlos de identificadores personales. No publicar registros de códigos o correspondencia.
2. F0 una vez por persona, antes de formación, asignación y ejecución; documentar exposición previa y desviaciones. El coordinador asigna tareas A/B comparables con tres pares AB y tres BA en cada contexto principal; registrar versión y variante.
3. F1 por ejecución (inicio/cierre), incluso incompleta. F2 por ejecución. F3 por revisor independiente: 8 criterios comunes y, solo B, C01-C10/G1-G5. No confundir cobertura previa de evidencia con calidad comprobada.
4. F4 una vez por persona después de ambos flujos en el par asignado; F5 entrevistas voluntarias; F6 juicio de cinco expertos antes del prepiloto y segunda ronda de elementos modificados. F7 consolidación y registro por hallazgo. Propuesta principal: 24 pares/48 ejecuciones, 384 comprobaciones; 3 pares/6 prepilotos separados; réplica externa opcional 4 pares/8 ejecuciones.
5. La persona revisa el informe local y confirma su contenido antes de descargar PDF/JSON; puede cancelar o quitar datos. No se utiliza vigilancia, lectura de otras carpetas ni telemetría. No se envía automáticamente. El correo manual será al custodio autorizado, no a GitHub. El remitente será visible al custodio; este separa encabezados y documentos identificables, sanea el contenido y remite al analista solamente datos seudonimizados.
6. Validación custodial: código y rol autorizados, versión del instrumento, coincidencia PDF/JSON, duplicados, modo, momento F0/F4, retiro, campos y rangos; preservar versiones/rectificaciones, no elegir la respuesta más favorable. Confirmación del correo no demuestra validación. Plazo de retención, acceso, restauración, eliminación y canal de retiro se aprueban antes de captar.
7. Publicación agregada, no códigos estables o citas identificables; examinar grupos pequeños y combinaciones singulares. No afirmar anonimato irreversible durante la vinculación entre instrumentos. Datos de profesores/supervisores no contienen identidades o decisiones de consentimiento.

## Demostrador local y emisión de códigos

En un directorio autorizado, abrir Instrumentos_F0_F7_DEMO.html en un navegador. Elegir F0–F7. El formulario admite únicamente códigos ficticios SIM-…, conserva respuestas en memoria de la página, prepara vista previa y requiere confirmación para generar JSON o invocar imprimir/guardar PDF. No hay envío ni acceso a archivos del dispositivo. Los controles de texto son auxiliares: nunca garantizan saneamiento. El JSON identifica explícitamente la versión y modo SINTETICO; no cargarlo al conjunto científico. Si se cambia instrumento se descarta el formulario no descargado.

Para probar emisión local sin personas reales, ejecutar desde la carpeta estudio:
```sh
python emitir_codigos_demo.py --registro /ruta/privada/registro-demo.sqlite --tipo P --cantidad 3
```
Tipos: P persona, EQ equipo, PAR par, EJ ejecución, REV revisor, EXP experto, ENV envío. Cada código contiene 128 bits aleatorios con clave única en SQLite; el registro solo contiene código, tipo y modo sintético. Guardarlo fuera de Git (en producción, además requerirá identidad/consentimiento separado, autenticación, almacenamiento cifrado, permisos y auditoría). No hay backend público ni inscripción; no se almacena identidad en la demo. Emitir códigos reales requiere un circuito aprobado por la institución y el custodio, no cambiar simplemente el prefijo de la demostración.

## Diccionario de intercambio
El esquema JSON enumera identificador de cada campo, pregunta, tipo, opciones, obligatoriedad de identificación y campos de condición B. Respuesta sustantiva omitida = null, NA = no aplicable, SR = sin respuesta; no imputar cero ni neutral. En F3 se exige estado de los ocho criterios P/F/B/NE y cobertura previa 0/1. La calidad = P/8 y la cobertura = evidencia 1/8; una prueba fallida puede tener evidencia válida. F3 no certifica controles: la evidencia y decisiones se revisan independientemente. F0 y F4 comparten P01–P11, con condiciones A/B en F4; el contraste F0–F4 es descriptivo. C01–C10/G1–G5 no constituyen la variable primaria comparativa.

Claves lógicas: F0 persona; F1/F2 ejecución; F3 ejecución+revisor, criterio dentro; F4 persona+par asignado; F5 entrevista; F6 experto+ronda+elemento/dimensión; F7 hallazgo. Guardar envío_id, revisión, formato, estado, recepción, rectificación y razón de exclusión; no deduplicar indiscriminadamente ni incluir a una persona varias veces como independiente. Comparar por par y contexto, no tratar 384 criterios como 384 participantes.

## Pruebas de aceptación del circuito
- Motor local simulado: 8/8 instrumentos generan vista previa, confirmación y JSON; impresión invocada en DOM de prueba; 4 casos negativos rechazados (código ajeno a demo, texto susceptible de identificar, tiempo negativo y C09 no aplicable al cierre).
- Emisión: 1,030 códigos sintéticos únicos, SQLite rechazó duplicado, permisos locales de archivo nuevos restringidos; cantidad inválida rechazada. No prueba de inscripción real ni de seguridad de una infraestructura.
- Pendiente: prueba de navegador real, guardar PDF y cotejo JSON, custodia/recepción privada autorizada, pruebas de acceso y retiro con fixtures, revisión de cuestionarios por expertos y prepiloto humano. No activar recolección.
