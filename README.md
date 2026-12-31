![MISAV — Marco de Ingeniería de Software Asistida y Verificable](marca/misav-logo.svg)

# MISAV General — Kit de aplicación 1.1
**Marco de Ingeniería de Software Asistida y Verificable**  
Autor: Juan José Díaz Nerio · Diciembre de 2026 · Versión de trabajo para aplicación y evaluación.

Recursos de referencia derivados del libro *Más allá del Prompt*. El marco no es una norma oficial, certificación ni demostración de eficacia. El autor definirá los términos de distribución antes de publicar o comercializar el repositorio.

## Añadir controles normativos a un cambio

Revise los [perfiles normativos](docs/PERFILES.md) antes de iniciar. El núcleo MISAV se conserva en todas las modalidades. Las reglas de jurisdicción, sector, uso de IA y datos se suman a los controles del marco. R1/R2/R3 es una clasificación técnica distinta del impacto jurídico. Sin clasificación suficiente, la liberación real queda pendiente. La herramienta nunca despliega ni autoriza producción.

```text
python tools/flujo.py perfil-prever --perfil ejemplos/contexto-normativo.json --riesgo R2
```

Use `--perfil archivo.json` al iniciar un expediente tradicional o crear uno manualmente. En el piloto delegado incluya el objeto en `contexto_normativo` del plan antes de solicitar la decisión. El ejemplo es sintético y la referencia europea solo orienta la revisión del alcance aplicable.

## Identidad de los documentos

El [logo aprobado de MISAV](marca/misav-logo.svg) se incorpora a los nuevos informes HTML y PDF. Conserve la carpeta `marca/` al distribuir el kit. La [guía de identidad](docs/IDENTIDAD.md) explica cómo añadir el nombre y PNG de una organización únicamente en documentos internos. El pie conserva la versión del marco. Los resúmenes saneados excluyen la identidad de la organización y las actas anteriores conservan su presentación original.

## Evaluación científica y acceso al piloto
MISAV General es la edición de referencia para el estudio. Este repositorio contiene una versión de trabajo; el lanzamiento oficial acompañará el artículo científico. General contiene el núcleo completo, no exige adquirir MISAV Pro y deberá congelarse en una revisión identificable antes del pilotaje. La documentación en [estudio/](estudio/README.md) reúne protocolo, instrumentos F0–F7 (versión candidata 0.2), información de participación y un borrador de consentimiento. El acceso al paquete de pilotaje estará sujeto a inscripción voluntaria y consentimiento informado; cada participante aportará los instrumentos que le correspondan, con derecho a omitir respuestas o retirarse sin penalización. El acceso al kit general no se condicionará a participar. **Inscripciones y recolección no activadas:** faltan las autorizaciones y condiciones indicadas en [el control de activación](estudio/ACTIVACION.md). No se recibirán datos de investigación en este repositorio.

## Reportar errores e incidentes
Utiliza [los formularios de GitHub Issues](https://github.com/juanjo101/misav-general/issues/new/choose) para errores reproducibles, incidentes operativos no sensibles y mejoras del kit. Para incidencias de tus proyectos, utiliza la [plantilla local y proceso de seguimiento](CONTRIBUTING.md). No publiques datos del estudio o de organizaciones ni vulnerabilidades; consulta la [política de seguridad](SECURITY.md).

## Prueba técnica inicial de adopción

**Candidata 29-12-2026:** la revisión técnica incluyó 31 pruebas automatizadas satisfactorias (18 originales y 13 adversas), y seis adopciones sintéticas (dos nuevas/cuatro existentes); vea [resultado y límites](piloto-tecnico/RESULTADO_PREVALIDACION.md). Prueba técnica, no validación empírica. [Demostrador F0–F7](estudio/Instrumentos_F0_F7_DEMO.html) funciona sin envíos automáticos y está marcado solo para datos sintéticos.

Si vas a implementar MISAV General en un proyecto existente, comienza por la [guía de prueba técnica](piloto-tecnico/README.md), el [prompt para configurar el agente](piloto-tecnico/PROMPT_AGENTE.md), la [lista de verificación](piloto-tecnico/CHECKLIST_Y_CIERRE.md) y la ficha de cierre local. Clona o descarga una revisión identificable del repositorio y trabaja exclusivamente en una copia autorizada y aislada. La ficha HTML permite revisar y obtener PDF/JSON para remisión voluntaria por correo desde el dispositivo del participante; no realiza telemetría ni envíos automáticos. Esta prueba técnica no es el estudio científico, que permanece sin activar.

## Elegir el flujo antes de empezar

El **flujo tradicional** sigue siendo el predeterminado. Para un proyecto desde cero, obtenga aprobación humana de requisitos, arquitectura y diseño antes de implementar. Un repositorio vacío o un commit inicial de preparación no habilitan delegación. Esta opción piloto no cambia las decisiones del flujo de creación.

Solo para adoptar, revisar o mejorar un **proyecto existente** R1/R2 con código versionado, copia aislada y rama de trabajo, puede elegir el [piloto técnico delegado](docs/PILOTO_DELEGADO.md). El agente inspecciona en lectura y presenta el diagnóstico, criterios, rutas, casos y plazos. Una decisión humana específica habilita el trabajo local acotado. G1–G5 son comprobaciones técnicas en este modo. Se mantiene la revisión humana para cualquier ampliación y para decisiones externas al piloto.

> Usa el piloto técnico delegado para [NECESIDAD] en la copia aislada existente [PROYECTO] con [KIT] e ID [CAMBIO]. Sigue prompts/11-flujo-unico.md y docs/INCREMENTAL.md. Si el ID sigue activo, consulta piloto-estado y reanuda. Para un nuevo alcance, usa piloto-diagnostico en lectura. Preserva mis cambios y el historial, enlaza el antecedente y presenta el plan, dependencias, perfil y pruebas de impacto para una sola autorización local. Tras registrarla, verifica importación o colección y la base antes de implementar. Conduce los lotes hasta el acta o un bloqueo justificado. Dame las rutas de los informes. Sin producción, red, datos reales, instalaciones, publicación, firma ni investigación.

Si el proyecto **ya usa MISAV**, revise la [guía incremental](docs/INCREMENTAL.md). Un cambio posterior puede necesitar una base y un expediente nuevos. Conserve AGENTS.md, las decisiones y las evidencias anteriores. La autorización de un cambio tiene el alcance y la vigencia registrados en ese cambio.

Para [crear un archivo de implementación](docs/CREACION_ARCHIVOS.md) en el piloto delegado, declare su ausencia durante el harness y su presencia obligatoria en la revisión final. La nueva prueba debe comprobar la ruta antes de cargar el módulo y verificar su comportamiento después. La consulta de workflows de CI es solo de lectura.

## Empezar o continuar con un único mensaje en el flujo tradicional

> Resuelve [NECESIDAD] en [PROYECTO LOCAL AISLADO] usando el kit [KIT] y el ID [CAMBIO]. Lee las reglas y prompts/11-flujo-unico.md. Si el expediente existe, usa siguiente sin reinicializar. Si es nuevo, diagnostica primero y crea solo el expediente autorizado. Prepara requisitos, matriz y preflight de lectura. Pídeme por separado G1 a G5 y espera cada decisión explícita. Tras registrar G2 con éxito, verifica primero la base aislada y registra cada resultado antes de modificar el código. Conserva incidentes, solicita revisión específica de cualquier vínculo o deriva y repite la matriz completa en la revisión final. Entrega el resumen local, bloqueos y siguiente acción. Sin datos reales, secretos, red, publicación ni despliegue.

El [procedimiento de verificación](docs/VERIFICACION_LOCAL.md) incluye los campos de plan, los comandos y los ejemplos de decisión. Para retomar basta con indicar la ruta y el ID. El historial está en el expediente. R3 queda fuera de la automatización.

Plataformas objetivo del kit y del coordinador CLI: Windows nativo, Linux (incluido WSL) y macOS con Git en PATH y CPython 3.10–3.14. Use el intérprete de su entorno en lugar de `python` si se llama de otro modo. Para WSL use Git, Python y una copia local dentro de la misma distribución. No comparta el directorio activo entre sistemas. La [matriz de CI](.github/workflows/validacion.yml) ejecuta pruebas con y sin extras en los tres sistemas hospedados. WSL necesita una comprobación separada. Definir la matriz no acredita sus resultados.

## Documentar y presentar buenas prácticas

Use `python tools/flujo.py practicas --proyecto proyecto --cambio CH-B` para generar una revisión local a partir del expediente, incluso si hay pendientes. G5 genera automáticamente el acta y devuelve su carpeta en `acta_practicas`. El HTML enlaza las copias EV. El JSON y Markdown conservan la fuente y el PDF opcional permite imprimir y firmar. Cada revisión conserva sus huellas y las excepciones con motivo y aprobación. Revise el contenido antes de presentar conformidad. La [guía del acta y del agregado para estudio](docs/ACTA_PRACTICAS.md) explica qué demuestra el informe y qué exige revisión humana.

## Comenzar
1. Leer [el documento independiente MISAV 1.1](docs/MISAV_Marco_de_Referencia_v1_1.pdf).
2. Descomprimir este kit en una ubicación autorizada. Python 3.10 o superior. HTML y registro funcionan con la biblioteca estándar; PDF requiere opcionalmente `pip install -r requirements-pdf.txt` en un entorno virtual autorizado.
3. Inicializar un proyecto con `python tools/misav.py init --proyecto /ruta/del/proyecto`.
4. El inicializador crea .misav/ y, si no existe, AGENTS.md; si AGENTS.md o .misav/ ya existen no se sobreescriben. En un proyecto existente, revisar y adaptar AGENTS.md manualmente, conservar reglas y enlazar .misav/marco.json, instrucciones-agente.md y politica-evidencias.json. El agente debe consultar las fuentes vigentes antes de actuar.
5. Ajustar la política de captura y las plantillas para el proyecto y riesgo. Establecer de forma técnica permisos, separación de entornos, protección de evidencias y publicación. .misav/ debe quedar fuera del contenido web público. Su .gitignore evita versionar expedientes y continuidad por defecto, pero no sustituye controles de acceso ni elimina registros que ya estén rastreados por Git.
6. Para el registro manual con `misav.py`, crear un expediente por cambio, editar los A1–A8 y control-cambio.json y enlazar IDs EV. En el flujo coordinado use exclusivamente los comandos de `flujo.py` para actualizar los registros. Las pruebas del proyecto se lanzan con `ejecutar` en el tradicional y `piloto-lote` en el delegado. Ninguna herramienta concede autoridad, autentica ni firma.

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
- La validez estructural no prueba que las acciones estuvieron autorizadas o que el marco es eficaz. use `python tools/check_expediente.py ruta/control-cambio.json` para revisar estructura, vinculación a manifiesto local, archivos y SHA-256, coherencia de metadata y decisiones declaradas. No es certificación. Para ejemplos aislados: `python tools/check_expediente.py ejemplos/simulado-listo.json --solo-estructura`; no valida referencias ni habilita cierre.

## Recursos
- plantillas/ y proyecto-base/.misav/: AGENTS.md, matrices, A1–A8, acta, continuidad, rúbrica, política y plan de pilotaje.
- prompts/: 10 instrucciones reutilizables para configurar, crear, implementar, corregir, migrar, auditar, liberar, continuar, captar evidencia y cerrar.
- ejemplos/: expedientes sintéticos y demostración documental.
- tools/: herramientas locales de inicialización, registro, verificación y generación de documentos.
- tests/: pruebas automatizadas, sin producción ni red.

```sh
python -m unittest discover -s tests -v
```

## Validación reforzada (candidata técnica)
- En cada A1–A8 registrar archivo saneado con la etapa E1–E8 correspondiente y vincular su ID EV exacto a control-cambio.json. Para controles cumplidos o decisiones aprobadas use IDs de evidencia registrados (varios separados por coma), con copia y estado informativo/cumple; para G1–G5 las etapas de decisión son E2/E4/E6/E7/E8. Un expediente incompleto o bloqueado da código 1; dato ilegible/malformado, código 2. La integridad no prueba el hecho ni autentica al ejecutor o aprobador.
- Metadatos de expediente e identificador de carpeta deben ser coherentes. Un manifiesto vacío no supera verificar. C09 no puede ser no_aplica con G4 aprobado; documentar decisión local/simulada con evidencia real de la simulación, no afirmar producción. Para C08 no_aplica en R3 consignar impacto.datos="no", impacto.servicio="no" y justificación específica junto con aprobación de la excepción. Si hay impacto o duda, no excluir respaldo/recuperación.
- En expedientes anteriores no reinicialice ni sobrescriba: haga copia de respaldo local autorizada, conserve registros y actas, revise referencias textuales y registre nuevas copias saneadas cuando disponga de evidencia real. Referencie solo IDs existentes, no cree evidencia retroactiva ficticia. Si falta evidencia o aprobación, deje pendiente y documente. La opción --solo-estructura es exclusivamente diagnóstica; no habilita cierre documental vinculado.

## Candidata de uso fluido
Para resolver un cambio funcional completo desde el agente, copie [un único prompt de lanzamiento](prompts/11-flujo-unico.md). El coordinador tools/flujo.py selecciona próxima etapa, registra evidencia incremental, reanuda y genera exportaciones locales. G1/G2 preceden a implementación/pruebas; no se sobrescriben reglas. Las decisiones siguen siendo externas y explícitas. No controla directamente la ejecución del agente, no despliega ni transmite datos. Alcance inicial local R1/R2; R3 y árboles sucios requieren intervención humana. No es estudio ni medición de productividad.

La candidata exige una matriz de verificación del cambio en E2 y E4: requisitos, suite base, nueve categorías, aplicabilidad, criterios y origen (existente/nueva). El agente diseña y, después de G2, crea pruebas faltantes en la rama aislada, con casos sintéticos y red-green cuando corresponda. Los resultados por prueba y revisión se registran mediante el subcomando prueba; E6/G3 bloquean casos aplicables faltantes/fallidos. El resumen distingue evidencia técnica y cobertura funcional; las pruebas del propio kit no sustituyen las pruebas del proyecto.

### Candidata de reconciliación E6
Tras un nuevo commit de corrección aislada, revisar-deriva informa SHA anterior/nuevo, lista de rutas de los commits y huella del diff. reconciliar-e6 solo acepta una decisión humana declarada que coincide exactamente con esos datos, rol, motivo y confirmación de alcance/riesgo sin cambio. Conserva gates y evidencia anterior, registra la desviación a E5 y reinicia la validación E6 en nueva revisión; no convalida acciones retroactivamente. Dirty, reglas modificadas, merge, cambios ajenos, omisión de autorización y casos fuera del alcance bloquean. El registro de mutación anticipada previa a G2 conserva evidencia y bloquea ese expediente; no se paralelizan gates y escrituras. La reconciliación no autentica aprobación, no revisa semánticamente el código ni ejecuta pruebas: sigue siendo responsabilidad humana. Consulte docs/RECONCILIACION_E6.md.

## Adoptar MISAV en proyecto existente sin participar en el estudio

Mensaje copiable para el agente

> Adoptar MISAV en proyecto existente sin participar en el estudio. Usa [KIT] externo fijado y [COPIA] Git aislada. Diagnostica en lectura, conserva AGENTS.md, reglas, expedientes y continuidad. Si es una incorporación nueva configura localmente MISAV sin ejecutar el proyecto. Comprueba privacidad y exclusiones. Entrega pendientes y detente antes de iniciar cambios, auditoría o pruebas. Sin instalaciones, red, publicación ni firma.

Desde el kit externo, indique como COPIA la raíz del repositorio autorizado.

```sh
python tools/flujo.py diagnostico --proyecto "$COPIA"
python tools/misav.py init --adoptar --proyecto "$COPIA"
```

Revise primero el diagnóstico. Ante cambios ajenos o dudas de acceso, deténgase.
La opción de adopción permite repetir la comprobación sin sobrescribir archivos.
Proteja .misav con permisos privados (ACL en Windows), exclúyala del servidor web,
imágenes y paquetes. Revise reglas Git, historial y copias de seguridad. Integre
las referencias en AGENTS.md con autorización. Prepare una base limpia con solo
la configuración pública revisada. La instalación no requiere ejecutar la suite
del kit ni acredita conformidad. La participación en el estudio es voluntaria.

Para un cambio posterior use este mensaje

> Con [KIT] y [COPIA], sigue prompts/11-flujo-unico.md y docs/INCREMENTAL.md para [NECESIDAD]. Revisa antecedentes y perfil. Reanuda el ID activo con siguiente o propón un ID nuevo y alcance autorizado antes de iniciar. Prepara E1 y la matriz E2. Espera G1 y G2 humanos en su momento. Ejecuta solo las pruebas aprobadas en aislamiento externo. Conserva fallos y presenta evidencia de la revisión para G3.

Consulte el [contrato de adaptadores](docs/PLAN_MEJORA_MULTITECNOLOGIA.md).

En un proyecto existente R1/R2 que solicite expresamente el piloto delegado,
los adaptadores ejecutables admiten la autorización local única. Consulte
[plataformas y frontend sin red](docs/PLAN_MEJORA_MULTITECNOLOGIA.md#fase-2--piloto-y-plataformas)
antes de preparar la propuesta. La instalación básica conserva su alcance
independiente del piloto, de la auditoría y del estudio.
