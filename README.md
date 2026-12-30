# MISAV General — Kit de aplicación 1.1
**Marco de Ingeniería de Software Asistida y Verificable**  
Autor: Juan José Díaz Nerio · Diciembre de 2026 · Versión de trabajo para aplicación y evaluación.

Recursos de referencia derivados del libro *Más allá del Prompt*. El marco no es una norma oficial, certificación ni demostración de eficacia. El autor definirá los términos de distribución antes de publicar o comercializar el repositorio.

## Inicio rápido — prueba técnica con un agente de IA

> **Versión fijada para esta prueba técnica:** candidata MISAV General 1.1, revisión `89cd57fae3aea74d60a4a186fb310bc307693481`. Consulte [la página oficial de MISAV](https://juanjosediaznerio.com/misav). La rama principal es informativa: **no ejecute el kit de `main` para el piloto**. La inscripción científica permanece cerrada.

### 1. Abra su proyecto en el agente

Sirve tanto para proyectos existentes como nuevos. Use CodeBridge, Codex, Gemini u otro asistente con acceso permitido al código, desde un clon o entorno local aislado, con datos sintéticos. Seleccione un modelo autorizado, sin acceso a producción.

### 2. Copie y pegue este prompt de arranque completo

```text
Actúa como asistente de ingeniería de software bajo el marco MISAV General 1.1. Vamos a preparar una prueba técnica de adopción en el proyecto abierto, no un estudio con participantes.

A. Identifica la raíz del proyecto y confirma que es una copia autorizada y aislada; si no puedes verificarlo, detente. Descarga el kit en una carpeta hermana independiente, nunca dentro de producción. Si ya existe un clon del kit, verifica su revisión sin sobrescribirlo.

git clone --branch candidate/pilot-hardening-8b915cf --single-branch https://github.com/juanjo101/misav-general.git misav-general
git -C misav-general switch --detach HEAD
git -C misav-general rev-parse HEAD

La revisión debe ser exactamente 89cd57fae3aea74d60a4a186fb310bc307693481. Si difiere, detente y consulta al responsable. No uses main ni cambies la revisión durante la prueba.

B. Lee el README del kit, el marco de referencia en docs/, plantillas/AGENTS.example.md, prompts/01-configuracion-asistida.md y piloto-tecnico/README.md. Lee y aplica las instrucciones completas de piloto-tecnico/PROMPT_AGENTE.md en esa revisión; sustituye [RUTA_KIT] por la ubicación real del kit.

C. Realiza un diagnóstico de solo lectura del proyecto: raíz, rama, revisión y estado Git, AGENTS.md, documentación de arquitectura y avance, pruebas disponibles, reglas existentes y continuidad entre agentes. Si es nuevo, registra su estado inicial. Documenta la línea base, brechas y controles ya existentes sin acceder a archivos .env, credenciales, datos reales ni configuraciones privadas.

D. Propón una mejora pequeña R1/R2, criterios de aceptación, controles C01–C10, pruebas positivas, negativas y de regresión, evidencia verificable, permisos, recuperación y las etapas E1–E8 con decisiones G1–G5. Conserva los AGENTS.md existentes. Si .misav ya existe, no reinicialices ni sobrescribas.

E. Presenta diagnóstico, brechas, alcance y plan de adopción. ESPERA mi aprobación explícita antes de inicializar .misav, modificar código o ejecutar pruebas del proyecto. No realices push, merge, despliegues, migraciones productivas, borrados de bases de datos o volúmenes ni cambios remotos. Usa solo datos sintéticos, credenciales de prueba y servicios autorizados. No inventes evidencia, aprobación, firma ni resultados.

Tras la autorización, sigue el procedimiento completo del prompt fijado en el kit, captura evidencias reales, actualiza continuidad y genera el informe para revisión, descarga y envío manual. No hagas telemetría ni envíes datos automáticamente. No recolectes F0–F7 para investigación formal. Si falta una condición, registra el bloqueo.
```

### 3. Revise el diagnóstico antes de autorizar

El agente debe detenerse para obtener su aprobación antes de instalar el marco o modificar el proyecto. La prueba técnica puede aplicarse en varias sesiones; no se requiere enviar código ni evidencias internas.

- [Guía de adopción fijada](https://github.com/juanjo101/misav-general/blob/89cd57fae3aea74d60a4a186fb310bc307693481/piloto-tecnico/README.md).
- [Prompt operativo completo](https://github.com/juanjo101/misav-general/blob/89cd57fae3aea74d60a4a186fb310bc307693481/piloto-tecnico/PROMPT_AGENTE.md).
- [Lista de verificación y cierre](https://github.com/juanjo101/misav-general/blob/89cd57fae3aea74d60a4a186fb310bc307693481/piloto-tecnico/CHECKLIST_Y_CIERRE.md).
- [Resultados técnicos y límites](https://github.com/juanjo101/misav-general/blob/89cd57fae3aea74d60a4a186fb310bc307693481/piloto-tecnico/RESULTADO_PREVALIDACION.md).

La ficha local `piloto-tecnico/INFORME_TECNICO.html` permite revisar, descargar JSON y guardar PDF al imprimir. No es un formulario de investigación ni una certificación.

## Evaluación científica y acceso al piloto
MISAV General es la edición de referencia para el estudio. Este repositorio contiene una versión de trabajo; el lanzamiento oficial acompañará el artículo científico. General contiene el núcleo completo, no exige adquirir MISAV Pro y deberá congelarse en una revisión identificable antes del pilotaje. La documentación en [estudio/](estudio/README.md) reúne protocolo, instrumentos de investigación (F0–F7 en la [candidata 0.2](https://github.com/juanjo101/misav-general/blob/89cd57fae3aea74d60a4a186fb310bc307693481/estudio/README.md)), información de participación y un borrador de consentimiento. El acceso al paquete de pilotaje estará sujeto a inscripción voluntaria y consentimiento informado; cada participante aportará los instrumentos que le correspondan, con derecho a omitir respuestas o retirarse sin penalización. El acceso al kit general no se condicionará a participar. **Inscripciones y recolección no activadas:** faltan las autorizaciones y condiciones indicadas en [el control de activación](estudio/ACTIVACION.md). No se recibirán datos de investigación en este repositorio.

## Reportar errores e incidentes
Utiliza [los formularios de GitHub Issues](https://github.com/juanjo101/misav-general/issues/new/choose) para errores reproducibles, incidentes operativos no sensibles y mejoras del kit. Para incidencias de tus proyectos, utiliza la [plantilla local y proceso de seguimiento](CONTRIBUTING.md). No publiques datos del estudio o de organizaciones ni vulnerabilidades; consulta la [política de seguridad](SECURITY.md).

## Comenzar con el kit
**Para el piloto, las instrucciones siguientes se consultan y ejecutan desde el clon fijado de la candidata, no desde main.**
1. Leer [el documento independiente MISAV 1.1](docs/MISAV_Marco_de_Referencia_v1_1.pdf).
2. Descomprimir este kit en una ubicación autorizada. Python 3.10 o superior. HTML y registro funcionan con la biblioteca estándar; PDF requiere opcionalmente `pip install -r requirements-pdf.txt` en un entorno virtual autorizado.
3. Inicializar un proyecto con `python tools/misav.py init --proyecto /ruta/del/proyecto`.
4. El inicializador crea .misav/ y, si no existe, AGENTS.md; si AGENTS.md o .misav/ ya existen no se sobreescriben. En un proyecto existente, revisar y adaptar AGENTS.md manualmente, conservar reglas y enlazar .misav/marco.json, instrucciones-agente.md y politica-evidencias.json. El agente debe consultar las fuentes vigentes antes de actuar.
5. Ajustar la política de captura y las plantillas para el proyecto y riesgo. Establecer de forma técnica permisos, separación de entornos, protección de evidencias y publicación. .misav/ debe quedar fuera del contenido web público. Su .gitignore evita versionar expedientes y continuidad por defecto, pero no sustituye controles de acceso ni elimina registros que ya estén rastreados por Git.
6. Crear un expediente por cada cambio. Editar los A1–A8 y control-cambio.json a partir de resultados reales, registrar decisiones humanas y enlazar IDs EV. La herramienta no concede ni verifica autoridad, no contacta servicios, no ejecuta pruebas ni firma.

## Ejemplo local completamente sintético
Estos comandos no despliegan ni alteran bases de datos. Use una carpeta de demostración nueva. Ajuste rutas a su sistema. Los archivos de ejemplo son sintéticos; un expediente generado no es una certificación de ejecución.
```sh
python tools/misav.py init --proyecto demo-misav
python tools/misav.py crear --proyecto demo-misav --cambio CH-001 --titulo "Prueba de expediente" --riesgo R1 --responsable "Rol de demostración" --modo simulado
```
Cree manualmente `demo-misav/nota.txt` con un texto expresamente sintético, sin datos sensibles. A continuación:
```sh
python tools/misav.py registrar --proyecto demo-misav --cambio CH-001 --etapa E1 --tipo ficha-problema --estado informativo --revision simulada --entorno local --origen "ejemplo sintético" --ejecutor "rol ficticio" --esperado "registrar una fuente" --observado "solo nota sintética" --archivo nota.txt --confirmar-sanitizado
python tools/misav.py registrar --proyecto demo-misav --cambio CH-001 --etapa E6 --tipo resultado-prueba --estado no_ejecutado --revision simulada --entorno local --origen "plan de prueba" --ejecutor "rol ficticio" --esperado "ejecutar caso" --observado "pendiente: no ejecutado"
python tools/misav.py informe --proyecto demo-misav --cambio CH-001 --documento DOC-001 --formato html --tipo G1
python tools/misav.py informe --proyecto demo-misav --cambio CH-001 --documento DOC-002 --formato pdf --tipo G1
python tools/misav.py verificar --proyecto demo-misav --cambio CH-001
```
- La copia autorizada se registra con metadatos e integridad SHA-256. Para pruebas reales, use `--requisito`, `--comando`, `--duracion-ms` y `--codigo-salida` cuando se disponga de valores reales. No envíe secretos como argumentos. Los campos de estado se declaran a partir del resultado; la herramienta no valida la verdad de las pruebas.
- El HTML/PDF proporciona acta imprimible con referencias A1–A8, C01–C10, decisiones G1–G5 y evidencia por etapa. El PDF es un borrador sin firma; no use campos de firma como evidencia de aprobación.
- Después de una firma real fuera de la herramienta, archivar la copia PDF firmada físicamente/escaneada o digital mediante el comando siguiente, sustituyendo los valores y asegurando que el archivo pertenece al proyecto y está protegido:
```sh
python tools/misav.py archivar --proyecto demo-misav --cambio CH-001 --documento DOC-002 --archivo copia-firmada.pdf --modalidad fisica --responsable "Nombre autorizado" --verificacion "Referencia de revisión externa de firma" --confirmar-sanitizado
```
El archivo original debe ser la revisión PDF registrada, sin cambios. Se vinculan las huellas de revisión original y copia. La herramienta no autentica al firmante ni verifica criptográficamente firmas digitales; use el mecanismo institucional y registre el resultado autorizado. No archive un documento de ejemplo como si estuviera realmente firmado. El comando verifica existencia, integridad y trazabilidad de copias; nuevas revisiones reciben un ID distinto. No sobrescribe actas ni evidencia.

## Operación y límites
- Cada intervención revisa las reglas estables en AGENTS.md y actualiza el registro de continuidad; las modificaciones a reglas requieren revisión. El agente inicia contrastando el repo, no solo el relato anterior.
- Configure los disparadores en politica-evidencias.json y en las instrucciones/flujo del agente o CI. El kit ofrece las herramientas de captura **invocables** y los formatos; no instala un agente ni integra CI automáticamente. Son plantillas portables, no un servicio autónomo.
- Trabaje con un único escritor local por expediente; se utiliza un bloqueo local de archivo para las escrituras de registros. Un bloqueo persistente requiere revisión humana, no eliminación automática.
- No hay redacción automática completa. Revise y sanitice las copias antes de registrarlas. No copie datos reales restringidos, credenciales, secretos ni configuraciones privadas a un kit para distribución. Los bloqueos por nombres y extensiones son auxiliares, no sustituyen DLP.
- La validez estructural no prueba que las acciones estuvieron autorizadas o que el marco es eficaz. use `python tools/check_expediente.py ruta/control-cambio.json` para revisar la presencia de referencias de evidencia y decisiones declaradas.

## Recursos
- plantillas/ y proyecto-base/.misav/: AGENTS.md, matrices, A1–A8, acta, continuidad, rúbrica, política y plan de pilotaje.
- prompts/: 10 instrucciones reutilizables para configurar, crear, implementar, corregir, migrar, auditar, liberar, continuar, captar evidencia y cerrar.
- ejemplos/: expedientes sintéticos y demostración documental.
- tools/: herramientas locales de inicialización, registro, verificación y generación de documentos.
- tests/: pruebas automatizadas, sin producción ni red.

```sh
python -m unittest discover -s tests -v
```
