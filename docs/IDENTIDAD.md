# Identidad de los documentos MISAV

La **propuesta gráfica es provisional** y queda pendiente de aprobación. El símbolo combina una M de trazos rectos con una pequeña cuña verde. El nombre MISAV, la versión y los controles de los expedientes se mantienen al cambiarlo.

![Símbolo provisional de MISAV](../marca/misav.svg)

## Uso predeterminado

Los nuevos informes en HTML y PDF muestran la marca del kit. El pie indica **MISAV · Marco 1.1 de trabajo**, en consonancia con `proyecto-base/.misav/marco.json`. La revisión del flujo, la rama y el commit son referencias distintas. El PDF incluye el número en todas las páginas. En HTML el pie cierra el documento y la numeración de impresión depende de la compatibilidad del navegador con los márgenes de página CSS.

La generación funciona desde los comandos habituales. HTML no requiere paquetes adicionales. Para PDF se utiliza la dependencia opcional ya documentada en `requirements-pdf.txt`.

| Salida | Identidad |
|---|---|
| `misav.py informe` y actas internas de `flujo.py exportar` | MISAV y organización opcional |
| `flujo.py practicas` | MISAV y organización opcional en HTML/PDF. La fuente Markdown incluye la versión. |
| `piloto-autorizar`, `piloto-lote` y `piloto-informe` | MISAV y organización opcional en actas internas, incluso parciales |
| Resumen técnico saneado | Solo MISAV |
| Agregado local y agregado para revisión de estudio | Solo metadato de versión del marco como añadido de identidad al JSON |

Las nuevas salidas JSON no incrustan nombres, rutas ni imágenes de la configuración gráfica. Un acta interna puede contener información del propio expediente. No la comparta como si fuese el agregado saneado. El proceso de revisión humana del agregado sigue vigente y no se transmite información.

## Organización opcional

En la copia del proyecto, coloque el PNG autorizado en `.misav/continuidad/organizacion.png`. En `.misav/identidad.local.json` guarde, en UTF-8, solo los campos que vaya a utilizar.

```json
{
  "nombre": "Nombre de la organización",
  "logo": "organizacion.png"
}
```

El nombre es texto simple de hasta 64 caracteres latinos compatibles con el PDF. Se admite solo el nombre, solo el PNG o ambos. Para volver a la presentación base, retire la configuración local antes de emitir una nueva revisión. La plantilla del kit ya excluye del control de versiones `*.local.json` y `continuidad/`. Verifique esta exclusión en adopciones antiguas. No incluya datos sensibles, rutas de equipos, firmas, sellos de aprobación ni identidades que no tenga permiso para usar.

- `logo` es un nombre de archivo relativo simple, con 1 a 64 letras ASCII, dígitos, guiones o guiones bajos y extensión `.png`. Se busca exclusivamente bajo `.misav/continuidad/`. No se aceptan rutas absolutas, subcarpetas, unidades, URL, enlaces, puntos de reanálisis ni archivos con más de un enlace físico.
- Use PNG estático de 8 bits RGB o RGBA sin entrelazado, hasta 512 KiB, 1600 píxeles por lado y un millón de píxeles en total. Exporte de nuevo un PNG de paleta o JPEG. El lector valida la estructura, CRC, dimensiones, descompresión y filtros, y reconstruye la imagen sin metadatos. El logo de una organización nunca puede ser SVG.
- Una configuración incompatible impide emitir un informe interno nuevo. Corrija el archivo local y reanude sin recrear el expediente ni editar sus evidencias.

## Sustituir el símbolo de MISAV en una futura revisión del kit

La persona responsable del kit puede colocar el activo autorizado en `marca/` y cambiar únicamente el nombre en [activo.json](../marca/activo.json), por ejemplo `{"logo":"simbolo.png"}`. La configuración del proyecto no puede cambiar el activo central ni la versión.

El [SVG editable provisional](../marca/misav.svg) usa un lienzo cuadrado de 64 unidades y polígonos planos. El perfil admite hasta 32 KiB en UTF-8, raíz SVG con `viewBox="0 0 64 64"`, entre 1 y 64 elementos `polygon` directos, color `fill="#RRGGBB"` y de 3 a 256 pares enteros `x,y` separados por espacios dentro del lienzo. No admite declaraciones XML, DTD, scripts, CSS, referencias, grupos ni trazados arbitrarios. El kit dibuja los polígonos comprobados en PDF y reconstruye el SVG en HTML. Si el diseño definitivo requiere otras formas, exporte su símbolo al perfil PNG anterior. El texto MISAV permanece junto al símbolo.

Cada acta conserva la presentación incrustada al emitirla. Para un documento manual use un nuevo ID de documento. En prácticas, otra identidad crea otra edición y conserva las anteriores. En el piloto, cada informe se escribe en otra carpeta. Los informes históricos, exportaciones con manifiesto y copias firmadas no se reescriben. No sustituya archivos dentro de un expediente para actualizar la imagen.
