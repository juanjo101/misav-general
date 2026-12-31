# MISAV General 1.1 · plan técnico

Base y copia externa del coordinador ce76bef319efe3600800ff613885c5c82b9c5b22.
Rama candidate/multitecnologia-1-1. Sin expediente activo en la raíz. Trabajo de
ingeniería autorizado, sin emitir decisiones MISAV por el usuario.

El selector Python único impide planificar servicios con unittest y clientes JS.
Conservar esquema 2 y despachar por adaptador versionado opcional en el flujo
tradicional. Mantener ocho etapas, perfiles, continuidad, marca, gates humanos,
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
llamado node, versión 24 o posterior. Por defecto se consulta /usr/bin/node.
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
la instalación POSIX adyacente, lock v3 sin dependencias, sin hooks pre/post,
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
desde MISAV. Dependencias de terceros y lanzadores con base temporal quedan
fuera del ejecutor v1. No hay soporte de cwd personalizado ni .cmd en esta
versión. Los adaptadores ejecutables nuevos requieren POSIX. WSL requiere
su propia validación. El flujo Python anterior conserva sus condiciones.
