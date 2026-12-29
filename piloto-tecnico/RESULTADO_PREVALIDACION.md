# MISAV General — prueba técnica formativa en seis repositorios sintéticos

Candidata técnica: ed96502d7a5011ee53fe1a64141c564e81067656. Marco 1.1 de trabajo; Python 3.12.16, Git 2.56.1, ReportLab 4.4.10. Datos y repositorios artificiales. No estudio con personas, no despliegue, no red, no producción. No F0–F7 ni autorizaciones humanas simuladas como reales.

## Resumen

| Repositorio | Tipo | Cambio único | Prueba local antes/después | Init | Preservados | Evidencias íntegras tras informes | Checker | HTML/PDF |
|---|---|---|---|---|---:|---:|---|---|
| N1-CLI | nuevo | `utils.py` | 1 → 0 | inicialización correcta | 0 | 12 | 1: pendiente | 0/0 |
| N2-Web | nuevo | `page.py` | 1 → 0 | inicialización correcta | 0 | 12 | 1: pendiente | 0/0 |
| E1-API | existente | `api.py` | 1 → 0 | inicialización correcta | 3 | 12 | 1: pendiente | 0/0 |
| E2-Docker-static | existente | `compose.yaml` | 1 → 0 | inicialización correcta | 3 | 12 | 1: pendiente | 0/0 |
| E3-SQLite | existente | `query.py` | 1 → 0 | inicialización correcta | 4 | 12 | 1: pendiente | 0/0 |
| E4-existing-MISAV | existente | `format.py` | 1 → 0 | reinicialización bloqueada; se preservó expediente anterior | 5 | 12 | 1: pendiente | 0/0 |

Total: 194 invocaciones de procesos registradas, seis pruebas fallidas previas y seis exitosas posteriores; 60 registros de evidencia y 12 actas (72 registros íntegros). Seis PDF extraídos con pdftotext código 0 y texto BORRADOR. 15 archivos preexistentes intactos (hash SHA-256). Dos proyectos nuevos crean AGENTS; existentes preservan AGENTS; expediente previo y continuidad existentes conservados; init bloqueó reinicialización. El comprobador estricto no autoriza cierre sin controles y decisiones reales. No se fabricaron aprobaciones.

## Límites y recuperación

- Seis recuperaciones byte a byte de fuente base en copia separada. No rollback productivo. E3: SQLite backup local y restauración de dos filas (total=2, activas=1).
- Relevo técnico automatizado en proceso limpio: se reconstruyó el commit y siguiente paso sin historial en 6/6. No es un intercambio humano o entre modelos.
- Docker no disponible: E2 comprobó texto de archivo compose, no ejecutó Docker, no validó el motor ni Compose.
- No se hizo evaluación de seguridad integral, ni se validó firma ni aprobación. Las pruebas no acreditan superioridad del marco y no integran la muestra de investigación.

## Identificadores y hashes

| Repo | Baseline Git | Revisión final Git | SHA-256 HTML | SHA-256 PDF |
|---|---|---|---|---|
| N1-CLI | `865217598570a751426eb195805c7b7a631f4a53` | `70cbb3f58a014143e82937d04cfe2b673b4ed84a` | `d96a8e33963923c816126f37e1744070c936042ef08e09c109531c0405ea651c` | `fdaa29d18d4104c0067f385a73dc5dccf840b95d59aac5253143a29fffba8f68` |
| N2-Web | `07e27413fe0398e2115c9da32cdb2f08c8149ff1` | `d39e213569f95e4fcd1d9a063c688fa7e9067759` | `fa3efa4c208a197c6ea3ed72168beb9552b1984b7f64e5ef7c3c73f2383b21bd` | `678f2d7e230cc52e132682f0b44d8fb0d5ed93783f6669017088334056bd6ecd` |
| E1-API | `d6cae984515aae973a5ac8415a242d73466b85d9` | `06555b68e6d99707482c4dabeb8e0ddaa01a2600` | `b0c166283201a0de4405487113408a7f1925a08849f4299ee3d27531afa318f0` | `52b547951894ad610c2f2fabf279af77ef22c8ceb9c5a82b5d48839e3f85382e` |
| E2-Docker-static | `55b304143e33cc3aba098c89f56ae65fb4e30132` | `90511e3df4fd70292c9bb0ca7af1aeef912b16a0` | `97f388520a2212cff3c50daf8b39b9a7876134dc16d5c2fa3c1de94a2315902a` | `0467bbeb6c2c8c588caa950430b1509aefb30d3553d215c4aae372900d3d3efd` |
| E3-SQLite | `eb856a974a17110e274ea7e574df90a1e719236c` | `81d8f62ca98f5d827ac1f3c12a74c5a5e2311bd5` | `594965d23dc69e65d5d402ce5be352783afb5e93464176753009c3d5c3e52403` | `2ba51941826929245ddbfac43c368db3fb9e15b9b7df7322062b149e4dab1c33` |
| E4-existing-MISAV | `c2a74e4a415c7fd44e8ea090dbc31cd9472e3c5b` | `9a349c3bc9b828f353ac6e6418538d9696bdaa86` | `48985331d05bb3cec9ffcf4209c5dc6ee39a724a1ddb4d849a69090eff56c6af` | `7a102847facabf31a4c97d84c9e80a0c5241301fb6faa77740e46ef09074ad26` |


## Revisión de documentación e instrumentos
- Los dos PDF del marco 1.1 tienen 32 páginas, diferentes hashes y texto normalizado idéntico; capítulo del libro, artículo y marco comparten la estructura. No se cambió la versión conceptual.
- Candidata técnica: 31/31 pruebas automatizadas, 18 originales y 13 adversas. No certifica seguridad o veracidad; las decisiones humanas se mantuvieron pendientes en los seis ensayos.
- Instrumentos 0.2 integran F0 inicial, C01-C10 de F3 y revisión experta ampliada; se actualizó el artículo privado preliminar (resultados aún pendientes).
- Demostrador F0-F7: 8 vistas previas y descargas JSON simuladas; controles negativos y código sintético probados. Impresión invocada en DOM simulado; navegador real, impresión y canal privado siguen pendientes. El código no transmite datos del estudio.
- Emisión de 1,030 códigos sintéticos sin colisión observada; clave única comprobada con duplicado deliberado.
