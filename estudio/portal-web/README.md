# MISAV · Laboratorio electrónico F0–F7
Prototipo privado de pruebas. **No utilizar con participantes reales**.
Esquema sin cambios del kit MISAV General 1.1, revisión 7dd5cd4f35feba1813e875ad8a5a1c01a72658de, estudio/esquema-instrumentos-F0-F7.json (instrumentos 0.2 candidatos).
El servidor emite códigos ficticios, valida cada respuesta, requiere confirmación, guarda en D1 y exporta JSON/CSV por instrumento. Datos marcados SINTETICO. No integra ni accede a la web Hostinger ni otros proyectos. No guardar respuestas en GitHub; los archivos SQL solo contienen estructura.
```sh
bash scripts/build.sh
node scripts/validate-artifact.mjs
node scripts/test-worker.mjs
```
Las pruebas de servidor usan SQLite en memoria con adaptador de prueba D1, no el servicio desplegado. El acceso depende del Site privado y de la cabecera de identidad autenticada del proveedor. No hacer público. Antes de habilitar un estudio real: revisión experta y permisos, consentimiento separado, invitar por credencial opaca de un solo uso y roles por participante, validación de asignaciones y contexto, retiro/retención, evaluación de seguridad y protección de datos, revisión del flujo de F0/F4, importación de métricas reales, exportación PDF y revisión de paquetes, respaldo y recuperación. Mantener la base de prueba separada de la futura base de investigación.

## Recepción integral sintética
El módulo de recepción acepta un paquete estrictamente delimitado generado con un proyecto público de Inventario VMware y su revisión de demostración. El usuario revisa el contenido y confirma explícitamente. Se guardan el agregado, códigos y ocho instrumentos de prueba en una sola transacción. F1 conserva las mediciones de la suite; F3 es una precarga, no validación independiente; las opiniones, entrevistas, consentimiento y revisiones son simulaciones. F0/F4 marcan desviación; no es una comparación A/B. No se almacenan salidas, archivos o credenciales de VMware. Los paquetes duplicados se rechazan. El endpoint admite una credencial de servicio específica del laboratorio, almacenada únicamente como secreto de entorno; nunca se usa para los otros endpoints. El registro real sigue deshabilitado.

La configuración de ejemplo deliberadamente no incluye un identificador de alojamiento ni un secreto. Para desplegar, asignar uno propio en un entorno privado. No copiar ni transferir registros de investigación; las pruebas generan únicamente datos ficticios en memoria.
