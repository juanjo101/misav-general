# Prompt de incorporación a un proyecto existente
Copiar y pegar en Codex o Gemini, sustituyendo únicamente [RUTA_KIT] por la ubicación del repositorio MISAV General clonado. Utilizar proveedor y herramientas autorizados para el proyecto.

---

Aplica MISAV General 1.1 de trabajo (rama candidata fijada al iniciar; comprobar git rev-parse HEAD en el clon del kit contra el SHA completo publicado en la web; no usar main) en el proyecto existente abierto, exclusivamente como primera prueba técnica/formativa, no investigación de personas. Lee primero [RUTA_KIT]/README.md, plantillas/AGENTS.example.md, prompts/01-configuracion-asistida.md, prompts/04-correccion-fallo.md y piloto-tecnico/README.md. No accedas a datos sensibles, conversaciones, credenciales ni a sistemas productivos.

**Fase de diagnóstico (solo lectura):** comprueba git status --short, raíz del repositorio, revisión actual, rama, AGENTS.md, .misav, arquitectura y fuentes autorizadas, comandos de prueba y cambios ajenos. No leas .env, datos, logs o configuraciones privadas. Si no existe ambiente de pruebas aislado, detente. Propón un cambio funcional pequeño R1/R2, fuera de autenticación crítica, migraciones productivas o datos reales; establece criterios de aceptación, prueba positiva, negativa/límite, regresión y riesgo, plan de recuperación y permisos. Presenta diagnóstico y plan para aprobación humana antes de modificar nada.

**Aislamiento real:** usar clon, worktree o carpeta local separada y rama local autorizada (p. ej. misav/piloto-tecnico-001). No hagan push, merge, PR, despliegues, reset/clean destructivos, cambios remotos, Docker prune, down -v ni borrados de volúmenes. No tocar producción. Usar datos sintéticos y, si aplica, base de datos/volumen/red separados con credenciales solo de prueba. Si no puedes garantizar aislamiento y permisos, marca bloqueado. No copies ni envíes código institucional a servicios de IA no autorizados.

**Incorporar el marco:** desde raíz del kit, verifica Python ≥3.10, ejecuta las pruebas del kit en el entorno autorizado:
```sh
python -m unittest discover -s tests -v
python tools/misav.py init --proyecto /ruta/aislada
```
El segundo comando requiere autorización humana y solo se usa cuando no existe .misav. Si .misav existe, no reinicialices ni sobrescribas; revisa versión, política, plantillas y adapta cambios aprobados manualmente. Preserva AGENTS.md; agrega las referencias mínimas a .misav/marco.json, instrucciones-agente.md, politica-evidencias.json y expediente; presenta el diff. No confíes en un gitignore como única protección; verifica que expedientes y continuidad queden fuera de contenido público y excluidos de commits, sin tocar archivos rastreados ajenos.

Crea expediente con ID nuevo, ajusta riesgo a lo aprobado (real = intervención efectivamente ejecutada en ambiente local, simulado = ejercicio representado, no producción):
```sh
python tools/misav.py crear --proyecto /ruta/aislada --cambio CH-PILOTO-001 --titulo "Prueba tecnica de cambio limitado" --riesgo R1 --responsable "Rol tecnico autorizado" --modo real
```
No sobrescribas si el ID existe. Consulta cada etapa y sus prompts. E1 comprender A1; E2 especificar A2 y G1 humano (admisión); E3 contextualizar A3; E4 diseñar A4 y G2 permiso humano explícito previo a implementación; E5 modificar A5 solo alcance aprobado; E6 verificar A6 con pruebas reales, negativas, regresión y seguridad/G3 revisión humana; E7 autorización A7/G4 exclusivamente liberación local o simulada, jamás producción; E8 aprendizaje A8, continuidad y G5 cierre humano. Las etapas pueden quedar bloqueadas o pendientes; no simules una aprobación. Registra controles C01–C10 y sus evidencias y motivos según riesgo. Protege expedientes originales.

**Captura real**: el kit NO ejecuta pruebas, NO captura automáticamente actividad y NO certifica verdad. Tras una prueba, solo si hubo evidencia saneada y autorizada bajo el proyecto, usar la sintaxis:
```sh
python tools/misav.py registrar --proyecto /ruta/aislada --cambio CH-PILOTO-001 --etapa E6 --tipo resultado-prueba --estado ESTADO_REAL --revision REVISION_AUTORIZADA --entorno local-aislado --origen "prueba controlada" --ejecutor "rol implementador" --esperado "criterio comprobable" --observado "resultado observado" --archivo evidencias-saneadas/prueba.txt --confirmar-sanitizado --requisito RQ-001 --comando "comando sin secretos" --duracion-ms DURACION_REAL --codigo-salida SALIDA_REAL
```
Sustituye ESTADO_REAL por cumple/no_cumple/informativo/no_ejecutado/bloqueado/no_aplica según hechos. Para no ejecutado/no aplica omite duración, código de salida y archivo si no existe; no marques cumple sin evidencia. Acepta fallo y bloqueo reales. Si necesitas permisos o dependencias adicionales, solicita autorización explícita; no inventes comandos o resultados. Documenta BUG/INC con plantillas/registro-incidente.md si corresponde; detén ante riesgo crítico y sigue procedimiento autorizado de respuesta, no publiques detalles sensibles. No provoques incidentes para probar el marco.

**Cierre y continuidad**: actualiza .misav/continuidad/CONTINUIDAD.md y el expediente con revisión, estado, reglas estables, pruebas reales, pendientes y siguiente acción. Si es posible, permite un relevo de sesión/agente autorizado sin acceso al chat original y registra qué pudo recuperar. Verifica:
```sh
python tools/misav.py verificar --proyecto /ruta/aislada --cambio CH-PILOTO-001
python tools/check_expediente.py /ruta/aislada/.misav/expedientes/CH-PILOTO-001/control-cambio.json
python tools/misav.py informe --proyecto /ruta/aislada --cambio CH-PILOTO-001 --documento DOC-PILOTO-001 --formato pdf --tipo expediente
```
Si no está ReportLab, usa HTML con nuevo ID y guarda PDF al imprimir localmente; no instales sin aprobación. La salida del comprobador puede estar bloqueada porque no hay una liberación autorizada; informa la causa, no manipules archivos para que pase. El informe del kit es borrador para revisión, no firma ni certificación. No alteres el original para sanearlo: usa una copia revisada.

**Entregables para esta prueba formativa:** ayuda al responsable a llenar piloto-tecnico/INFORME_TECNICO.html manualmente con resultados técnicos reales y genéricos. Deja que revise la vista previa, descargue la versión JSON y guarde PDF mediante imprimir. No envíes nada automáticamente. No incluyas nombres, identificadores personales, repositorio privado, commit privado real, datos productivos, capturas con identificadores, rutas/IP, código, credenciales, tokens, logs ni conversaciones. No rellenes F0–F7 ni recolectes información de participantes; no se trata de un piloto científico ni prueba de eficacia. Si bloqueado o incompleto, indícalo y documenta el siguiente paso. Antes de comenzar, muestra diagnóstico y plan y espera decisión del humano.
