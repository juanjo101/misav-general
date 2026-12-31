# MISAV General 1.1 · plan técnico

Base y copia externa del coordinador ce76bef319efe3600800ff613885c5c82b9c5b22.
Rama candidate/multitecnologia-1-1. Sin expediente activo en la raíz. Trabajo de
ingeniería autorizado, sin emitir decisiones MISAV por el usuario.

El selector Python único impide planificar servicios con unittest y clientes JS.
Conservar esquema 2 y despachar por adaptador versionado opcional en el flujo
tradicional y el piloto delegado. Mantener ocho etapas, perfiles, continuidad, marca, gates humanos,
RED comparable y piloto delegado R1/R2 con su decisión única y alcance anterior.
Usar únicamente copias de objetos revisados en aislamiento externo declarado.

| Requisito | Verificación prevista |
|---|---|
| Compatibilidad e historial | suite original, legado y ausencia prevista |
| Función Python y JS | unittest y node:test con éxito, fallo, vacío y omisión |
| Calidad | scripts npm aprobados, fallo y herramienta ausente |
| Integridad | revisión, SHA, plan mixto y gates por CLI |
| Seguridad | rutas, secretos, inyección, timeout, salida falsa y red |
| Adopción independiente | repetir en copia con instrucciones existentes |

No instalar paquetes del proyecto. Separar diagnóstico, adopción y auditoría.
Validar en Linux y dejar pendientes las plataformas sin ejecutor. Revisar
resultados y exclusiones antes de proponer publicación. Sin release ni firma.
Para revertir, seleccionar la revisión anterior en otra copia, archivar intactos
los expedientes nuevos y reanudar solo con el coordinador compatible.

## Cómo preparar E2 y revisar en E4

Ejecute el kit desde un directorio de confianza fuera de la copia. Revise antes
el origen y la integridad de Python, Node, npm y su instalación completa. Para
Node establezca MISAV_NODE con la ruta absoluta de un binario de confianza
llamado node (node.exe en Windows), versión 24 o posterior. Por defecto se consulta /usr/bin/node.
El comando de identificación consulta la versión, sin ejecutar el proyecto.

```sh
python tools/adaptadores.py --proyecto "$COPIA" unittest@1
python tools/adaptadores.py --proyecto "$COPIA" node-test@1
python tools/adaptadores.py --proyecto "$COPIA" npm-lint@1
python tools/adaptadores.py --proyecto "$COPIA" npm-build@1
```

Incorpore el resultado de cada consulta como runtime_sha256 de su caso.
Además de los campos del plan tradicional, use adaptador y
revision_aislamiento_scripts_lock=true solo tras revisar el aislamiento,
el entorno, todos los scripts y los manifiestos aplicables. Conserve las nueve
categorías y el criterio por requisito. Declare cada archivo con ruta relativa
a la raíz, que también es el directorio de ejecución de la copia temporal.
Use identificadores sintéticos y revise manualmente la ausencia de secretos
e identidades en nombres, contenidos, comandos y metadatos.

| adaptador | comando en plan | harness y límites |
|---|---|---|
| unittest@1 | python -m unittest unit.A.test_x | unit.py primero. Biblioteca estándar con -I -B -S |
| unittest@1 | python -m unittest unit | unit.py. Declare cantidad_esperada exacta de 1 a 1000. Solo un caso para RED |
| node-test@1 | node --test suite.js | suite.js primero. Una prueba individual node:test de nivel superior |
| npm-lint@1 | npm run lint | package.json, package-lock.json y el script auditado |
| npm-build@1 | npm run build | mismos requisitos, ID distinto |
| externo@1 | python -m app.run_tests | referencia al lanzador revisado y campo informe_sha256 del informe saneado custodiado aparte |

Los comandos son selectores. El supervisor sustituye los argumentos de CLI
por la llamada estructurada correspondiente. Se vinculan los argv efectivos
por SHA-256 para evitar publicar rutas privadas. Consulte el código de resolve
y execute para reconstruirlos en la misma instalación. El entorno se crea
desde cero. Solo se copian blobs Git declarados. Se registran hashes de cada
entrada, política, adaptador y ejecutables, código, duración y conteo, sin
guardar mensajes del proceso. Los controles npm usan Node con npm-cli.js de
la instalación adyacente, por defecto lock v3 sin dependencias, sin hooks pre/post,
solo script de forma `node check.js` con ruta revisada explícita. npm usa su
shell interno para ese literal restringido. Estrategia control en regresion,
integracion o seguridad. Cuentan cero pruebas funcionales. No sustituyen una
prueba funcional ni sirven como RED. Revise que el script realmente realiza
el control. No se certifica el contenido de un build.

Tras G2 registrado y siguiente E5, ejecute la base para cada caso existente.
Para una prueba nueva siga las reglas de harness. Repita en E6 con fase final.

```sh
python tools/flujo.py ejecutar --proyecto "$COPIA" --cambio CH-LOCAL-001 --fase baseline --id-prueba T-01 --confirmar-aislado
python tools/flujo.py ejecutar --proyecto "$COPIA" --cambio CH-LOCAL-001 --fase final --id-prueba T-01 --confirmar-aislado
```

La declaración externa admite también `externo java`, `externo php`,
`externo dotnet`, `externo go` o `externo rust`. Use estrategia control y
un archivo de referencia admitido como harness. Permite planificar y
registrar la huella declarada. MISAV no ejecuta esos stacks ni comprueba el
informe. El caso queda declarado_no_verificado y bloquea el cierre técnico.
Para incorporar un lanzador futuro, añada una versión con validación cerrada,
resolución externa fijada, ejecución limitada en copia y lector independiente
del informe nativo con identidad de caso, recuentos, omisiones, errores de
preparación y aserciones. Pruebe adulteración y salida falsa. Renueve plan y
gates si cambia el contrato. No reutilice RED histórico entre adaptadores.

## Límites operativos

Exija aislamiento externo desechable sin red, sockets de servicios, datos
reales, credenciales, acceso al host ni escritura sobre kit o evidencias.
Use usuario sin privilegios, cuotas de procesos, memoria, disco y CPU.
La opción de confirmación declara estas condiciones. El supervisor limita
tiempo (60 s) y salida (64 KiB por canal agregado del proceso observado),
pero no constituye sandbox ni atestación frente a código hostil que manipule
el propio proceso. La detección de secretos es parcial. Revise manualmente
cada fuente antes de aprobarla. Fije las dependencias aparte mediante
manifiesto, origen y huellas verificadas. No copie node_modules ni instale
por defecto. La excepción autorizada se describe abajo. No se admite cwd
personalizado. El flujo Python anterior conserva sus condiciones.

## Fase 2 · piloto y plataformas

El piloto delegado de proyecto existente R1/R2 acepta los mismos selectores
ejecutables. Incluya los campos en el plan antes de piloto-proponer. La
propuesta comprueba la identidad contra runtime_sha256. Use piloto-autorizar
una vez y piloto-lote según la guía incremental. Cada caso v1 registra como
preparación la validación estática de contrato, entradas y runtime. Importación
y colección reales se observan en la ejecución. Solo la ejecución cuenta para
la matriz. Un fallo de preparación, entorno distinto o informe externo no
permite cerrar. Se conserva el contrato previo para crear archivos ausentes.
Si el lanzador expone load_tests(loader, tests, pattern), seleccione el módulo
con unittest@1 y declare el número de pruebas. El lanzador debe devolver
TestSuite sin invocar sys.exit, arrancar servicios ni leer datos reales.
Una línea impresa o un proceso de salida cero carecen de valor funcional.

Linux y macOS emplean grupos de procesos. En Windows use Python nativo y
MISAV_NODE absoluto en volumen local sin enlaces, con node_modules/npm
adjunto al directorio de node.exe. No se ejecutan npm.cmd ni shims de PATH.
El supervisor inicia un auxiliar Python aislado que espera su asignación a
un Job Object con cierre del árbol y lectores de salida acotados. Si falla
la asignación se detiene antes de liberar el auxiliar. Los literales de npm
usan internamente el procesador de comandos del sistema. Los scripts arbitrarios
siguen excluidos. Exija un runner externo con red denegada incluso cuando
el Job esté disponible. WSL es un entorno Linux separado que requiere
sus propios binarios, rutas, revisión y comprobación de aislamiento. No
intercambie ejecutables, cachés ni huellas con Windows.

## Reconstrucción frontend opcional en copia temporal

Para el fixture tests/frontend use los scripts exactos del package.json.
El build invoca node node_modules/vite/bin/vite.js build y lint usa
node node_modules/eslint/bin/eslint.js src. Ambos requieren estrategia control.
Revise package.json privado, scripts, todas las dependencias y lock v3 antes
de autorizar. Para el material de prueba, prepare en una copia desechable
sin secretos una caché exclusiva desde el registro oficial, fuera del proyecto.
Solo esta preparación requiere red y autorización independiente. No emplee
la caché personal. La prueba Cloud usó npm ci --ignore-scripts --no-audit
--no-fund con registro https://registry.npmjs.org y caché vacía dedicada.
Una vez preparada, retire la red y configure MISAV_NPM_CACHE con la ruta
absoluta de esa caché. En cada caso incluya package.json, package-lock.json
y eslint.config.js en harness, e index.html y src/main.jsx en fuentes.
Añada lock_sha256 con el SHA-256 exacto del blob Git de package-lock.json
y autorizar_ci_offline=true únicamente después de revisar la reconstrucción.

El ejecutor valida URLs y SHA-512, copia a la caché efímera solo los
tarballs identificados, omite opcionales no disponibles y ejecuta npm ci
--offline --ignore-scripts --no-bin-links --no-audit --no-fund. Si falta
una dependencia necesaria o cambia el lock, no hay aprobación. No se
presupone compatibilidad con otros layouts, plugins, scripts o workspaces.
La huella prueba integridad respecto del lock revisado, sin certificar al
autor de cada paquete. Las versiones del fixture solo sirven para reproducir
la prueba. En particular npm advirtió que ESLint 9.39.2 ya no recibe soporte.
