# MISAV General — primera prueba de adopción
**Entrega técnica de preparación | primera adopción en un proyecto existente**

Objetivo: comprobar si un desarrollador puede incorporar MISAV a un proyecto que ya existe, aplicar el ciclo completo a un cambio acotado, generar evidencias y dejar el contexto suficiente para otro agente. No es todavía un estudio con participantes ni prueba de superioridad; no se recopilan F0–F7 ni respuestas de investigación hasta la autorización aplicable.

## Trabaja desde el repositorio
Clona MISAV General **en una carpeta independiente** del proyecto que vas a probar. Conserva una revisión identificable durante toda la intervención:
```sh
git clone --branch candidate/pilot-hardening-8b915cf --single-branch https://github.com/juanjo101/misav-general.git misav-general
git -C misav-general switch --detach HEAD
git -C misav-general rev-parse HEAD
```
Compara el identificador devuelto con el SHA completo mostrado en [la página MISAV, sección Prueba técnica](https://juanjosediaznerio.com/misav). Deben coincidir exactamente; si no, detente y solicita la revisión correcta. Registra la revisión en la ficha. No clones la rama main para esta prueba. La corrección técnica fue comprobada en `ed96502d7a5011ee53fe1a64141c564e81067656` y la candidata integrada inicial en `30e6a898e90c0d17caa6516421d0d53c25496b56`; la guía actual conserva ese núcleo. No hagas pull ni cambies la revisión mientras estás trabajando; no necesitas permisos de escritura en General.

- [README del kit](../README.md), [marco de referencia](../docs/MISAV_Marco_de_Referencia_v1_1.pdf), herramientas, plantillas y prompts.
- [Prompt de incorporación](PROMPT_AGENTE.md): copiar en el agente.
- [Lista de verificación y cierre](CHECKLIST_Y_CIERRE.md).
- [Ficha HTML de informe técnico](INFORME_TECNICO.html): abrir el archivo del repositorio clonado en el navegador local (no en la vista previa de código de GitHub), completar, revisar, descargar JSON y guardar PDF al imprimir.
- [Verificación técnica](VERIFICACION.md).

## Realización
1. Elegir un proyecto existente autorizado, clonado en un entorno local o copia de pruebas aislada. Seleccionar una corrección pequeña o mejora funcional R1/R2. No utilizar sistemas, credenciales ni datos reales de producción.
2. Clonar la rama candidata y fijar HEAD conforme a los comandos anteriores, en una carpeta independiente del proyecto. Leer el PDF del marco en `docs/` y el README de General.
3. Abrir la copia aislada del proyecto en Codex o Gemini. Entregar al agente el prompt de incorporación `piloto-tecnico/PROMPT_AGENTE.md` y la ruta local al kit. Revisar su diagnóstico de solo lectura y autorizar explícitamente el alcance antes de inicializar o modificar.
4. Completar las etapas E1–E8 sobre el cambio elegido; documentar las decisiones G1–G5. Liberación simulada o exclusivamente de prueba, nunca producción.
5. Revisar y generar informe local con el kit. No remitir evidencias internas completas. Completar la ficha de cierre saneada `piloto-tecnico/INFORME_TECNICO.html`, descargar JSON y PDF, comprobar que no contienen datos sensibles y enviarlos manualmente por correo a quien coordinó la prueba técnica, si se decide compartirlos.

El mecanismo de envío voluntario es manual. No se registran dominios internos, rutas, usuarios, credenciales, contenido de conversaciones ni código institucional en la entrega. Se conservarán los originales en el entorno autorizado del proyecto. Un resultado fallido o bloqueado es un resultado útil: no se debe maquillar.

**Tiempo sugerido (no obligatorio):** una sesión para configurar y una o dos para realizar un cambio pequeño y revisar el cierre. No hay fecha límite impuesta. No se pide a nadie entregar información para investigación ni se realiza evaluación laboral individual. Si en el futuro se desea usar resultados en el estudio, se requerirá el procedimiento ético/consentimiento y autorizaciones correspondientes.
