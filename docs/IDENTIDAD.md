# Identidad de los documentos MISAV

La marca aprobada incluye la M azul marino con la verificación verde y el nombre completo del marco. Las actas nuevas incorporan los originales del kit.

![Logo aprobado de MISAV](../marca/misav-logo.svg)

## Uso predeterminado

Los nuevos informes en HTML y PDF muestran la marca del kit. El pie indica **MISAV · Marco 1.1 de trabajo**, en consonancia con `proyecto-base/.misav/marco.json`. La revisión del flujo, la rama y el commit son referencias distintas. El PDF incluye el número en todas las páginas. En HTML el pie cierra el documento y la numeración de impresión depende de la compatibilidad del navegador con los márgenes de página CSS.

La generación funciona desde los comandos habituales. HTML no requiere paquetes adicionales. Para PDF se utiliza la dependencia opcional ya documentada en `requirements-pdf.txt`.

| Salida | Identidad |
|---|---|
| `misav.py informe` y actas internas de `flujo.py exportar` | MISAV y organización opcional |
| `flujo.py practicas` | MISAV y organización opcional en HTML/PDF. La fuente Markdown incluye la versión. |
| `piloto-autorizar`, `piloto-lote` y `piloto-informe` | MISAV y organización opcional en actas internas, incluso parciales |
| Informe de perfil normativo | MISAV y organización opcional |
| Resumen técnico saneado y ficha técnica imprimible | Solo MISAV |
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

## Origen e integridad

El [manifiesto de marca](../marca/activo.json) identifica el origen, las condiciones generales y las huellas SHA-256 de los originales suministrados. La distribución del kit debe incluir esta carpeta. El proyecto no necesita una carpeta de marca propia.

- El HTML incorpora el [SVG completo](../marca/misav-logo.svg) en una imagen de datos. La ficha técnica independiente también lleva una copia incrustada para uso sin conexión.
- ReportLab recibe el [PNG original](../marca/misav-logo.png) de 1725 × 516 píxeles, con transparencia. Lo imprime a 288 puntos de ancho y altura proporcional, en cada página. El PDF codifica la imagen para su formato interno.
- Los dos archivos están fijados por nombre y SHA-256 en el kit. El generador rechaza una copia incompleta o modificada antes de usarla. Restaure la carpeta de la misma revisión del kit. Una nueva marca requiere una revisión explícita de los originales, del manifiesto, de las huellas, de la ficha independiente y de las pruebas. El proyecto no puede cambiar estos activos ni la versión.
- El límite de tamaño del logo institucional y la eliminación de sus metadatos siguen aplicándose a los PNG locales. No se admiten SVG facilitados por un proyecto.

Cada acta conserva la presentación incrustada al emitirla. Para un documento manual use un nuevo ID de documento. En prácticas, otra identidad crea otra edición y conserva las anteriores. En el piloto, cada informe se escribe en otra carpeta. Los informes históricos, exportaciones con manifiesto y copias firmadas no se reescriben. No sustituya archivos dentro de un expediente para actualizar la imagen.
