# MISAV General 1.1 · verificación de candidata multitecnología

Rama propuesta `candidate/multitecnologia-1-1` sobre
`ce76bef319efe3600800ff613885c5c82b9c5b22`.
Solo ingeniería con proyectos sintéticos de Git en Linux Cloud.
Python 3.12.14, Node 24.22.3, npm 11.19.1. Sin datos institucionales ni
autorización de producción. Ninguna decisión simulada equivale a aprobación real.

## Regresión antes de editar

`python -m unittest discover -s tests -v` terminó con código 0 en 162,247 s.
De 152 pruebas pasaron 150, fallaron 0 y se omitieron 2 por pytest opcional
(test_pytest_collection_and_empty_test y test_pytest_real).

## Evidencia de aceptación

La primera ronda focalizada pasó 8 de 8 en 14,844 s. Tras reforzar controles
y ampliar los casos pasó 10 de 10 en 16,595 s. Son rondas sobre las mismas
pruebas y no se suman al total de cierre.

| Grupo nuevo | Aprobadas | Fallidas | Omitidas |
|---|---:|---:|---:|
| Python unittest y selección de suite | 2 | 0 | 0 |
| Node y controles npm | 2 | 0 | 0 |
| Seguridad, red y entradas ausentes | 3 | 0 | 0 |
| CLI mixta e informe declarado | 2 | 0 | 0 |
| Adopción | 1 | 0 | 0 |

Los fallos inducidos se validaron como resultados esperados. El proyecto
Python verifica PASS, aserción, error, importación ausente, colección, cero,
omisión, tiempo y salida excesiva. El de JS verifica PASS, fallo de aserción,
error, archivo vacío con marcador impreso, omisión y scripts npm con códigos
0 y 1. El mixto arranca con una función que no recorta espacios. En la CLI
real, G1/G2 simulados preceden al RED, se corrige la función en otro commit
y se repite la matriz. El intento incompleto de E6 se rechaza. E6 y G3 avanzan
tras ambas pruebas finales. Se comprueban SHA del caso, RED comparable y
rechazo de plan alterado. Los expedientes efímeros se regeneran con
`tests/test_multi.py`. No se publican registros privados.

## Reproducción de la candidata

Use una copia aislada, sin servicios ni datos reales. En Linux con libseccomp.so.2
se aplicó adicionalmente este filtro externo a la suite de cierre. Guarde el
fragmento como offline.py fuera del kit. No use Python optimizado. Este filtro
comprueba denegación de conexiones, sin aislar por sí mismo el sistema de archivos.

```python
import ctypes as c, os, sys
s=c.CDLL("libseccomp.so.2")
s.seccomp_init.restype=c.c_void_p
ctx=c.c_void_p(s.seccomp_init(0x7fff0000))
for n in (b"connect",b"bind",b"sendto",b"sendmsg",b"sendmmsg",b"io_uring_setup"):
 assert s.seccomp_rule_add(ctx,0x50001,s.seccomp_syscall_resolve_name(n),0)==0
assert s.seccomp_load(ctx)==0
os.execvp(sys.argv[1],sys.argv[1:])
```

```sh
export MISAV_NODE="$(command -v node)" MISAV_TEST_OFFLINE=1
python /ruta/externa/offline.py python -m unittest discover -s tests -v
```

La prueba de red exige PermissionError en loopback. Sin MISAV_TEST_OFFLINE
se omite. Sin MISAV_NODE se omiten los casos que lo requieren. Los permisos
del workflow original se conservan. CI no configura estas dos variables.
No se verificaron localmente macOS, Windows ni WSL. No se ejecutaron React,
Vite, bases temporales, proyectos reales ni dependencias del usuario.
Recomendación para revisión humana previa a ampliar el alcance: validar
un entorno desechable endurecido, identidad completa del árbol de dependencias,
supervisión nativa Windows y reporter de cada lanzador. Mantener bloqueada
la cobertura de resultados solo declarados. Véase PLAN_MEJORA_MULTITECNOLOGIA.md.

## Cierre Linux Cloud

162 pruebas en 183,152 s, salida 0. Pasaron 160, fallaron 0 y se omitieron
las mismas 2 de pytest. Regresión previa 150/0/2 y nuevas 10/0/0, en orden
aprobadas/fallidas/omitidas. No se modificaron pruebas anteriores.

### Muestra independiente de la CLI mixta

Se repitió únicamente test_mixed_cli para cotejar el SHA-256 de cada JSON
con el manifiesto. Columnas de caso, fase, clase, salida, ms, commit del
fixture y SHA-256. Las huellas cambian al regenerar los expedientes.

```
T-01 baseline asercion_fallida 1 105 d1255354f19ceb4927fb88371addc932ebb1d56e ef88b83cba7a558ff2535b3f94b719382ad489d1261dfb38014b57bb6ef82d01
T-05 baseline aprobado 0 220 d1255354f19ceb4927fb88371addc932ebb1d56e 34881d92682ac9412bf88552ed8140e6f0611f47f998011f69c9e16a6f209b8c
T-01 final aprobado 0 181 97a15e6e47eda60de1db7f16c2ca3764e60832a2 84178a0beaf7468c6f2a30f9b4149b6553a5154d31523031eae6f66467a46049
T-05 final aprobado 0 271 97a15e6e47eda60de1db7f16c2ca3764e60832a2 2d8815760ed619466c7f64dd2fe97ba8c5aa1922702338d72cc1f1cf12a8bb59
```

### Identidad

Cabecera del README con enlace relativo a marca/misav-logo.svg. Título XML
y texto alternativo coinciden. SHA-256 verificado contra marca/activo.json
y tools/identidad.py, f4f37f84ebd4c38cf1c1590b59e6f38bb65df6390a809480d57ab9ca248c326c.
El SVG y la versión 1.1 de trabajo permanecen intactos.
