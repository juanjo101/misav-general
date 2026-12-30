"""Identidad de documentos locales. El proyecto solo controla la segunda marca interna."""
import base64
from dataclasses import dataclass
from html import escape
from io import BytesIO
import json
from pathlib import Path
import re
import stat
import struct
import hashlib
import zlib

if __package__:
    from . import verificacion as v
else:
    import verificacion as v

KIT = Path(__file__).resolve().parents[1]
VERSION_MARCO = "1.1 de trabajo"
PIE = "MISAV · Marco " + VERSION_MARCO
PNG = b"\x89PNG\r\n\x1a\n"
PDF_TOP = 120
LOGO_WIDTH = 288
# La identidad procede del kit revisado. Ningún proyecto elige el SVG ni su huella.
APPROVED = {
    "misav-logo.svg": "f4f37f84ebd4c38cf1c1590b59e6f38bb65df6390a809480d57ab9ca248c326c",
    "misav-logo.png": "f53acf036a7b6d44a30c2ad69469a3d5391e35279161f51b74775647cadb58a2",
}


def local(root, name, limit):
    if v.is_link(root):
        raise ValueError("Carpeta de identidad enlazada")
    path = v.ordinary(root, name)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= limit:
        raise ValueError("Activo no ordinario o tamaño no permitido")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) != info.st_size:
        raise ValueError("El activo cambió durante la lectura")
    return data


def config(root, name):
    def unique(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError("Campo de identidad repetido")
        return dict(pairs)

    result = json.loads(local(root, name, 2048).decode("utf8"), object_pairs_hook=unique)
    if type(result) is not dict:
        raise ValueError("Configuración de identidad inválida")
    return result


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


def png(raw):
    """PNG estático RGB/RGBA de 8 bits. Reconstruir solo cabecera, píxeles y cierre."""
    if not raw.startswith(PNG):
        raise ValueError("Se requiere PNG")
    pos = len(PNG)
    compressed = bytearray()
    header = None
    while pos + 12 <= len(raw):
        size, tag = struct.unpack_from(">I4s", raw, pos)
        end = pos + 8 + size
        data = raw[pos+8:end]
        if end + 4 > len(raw) or zlib.crc32(tag + data) != struct.unpack_from(">I", raw, end)[0]:
            raise ValueError("PNG truncado o con CRC incorrecto")
        pos = end + 4
        if header is None:
            if tag != b"IHDR" or size != 13:
                raise ValueError("Cabecera PNG inválida")
            width, height, depth, color, method, filt, interlace = struct.unpack(">IIBBBBB", data)
            if (not 0 < width <= 1600 or not 0 < height <= 1600 or width * height > 1_000_000
                    or depth != 8 or color not in (2, 6) or method or filt or interlace):
                raise ValueError("Use PNG RGB/RGBA de 8 bits sin entrelazar, hasta 1 Mpx y 1600 px por lado")
            header = data
        elif tag == b"IDAT":
            compressed.extend(data)
        elif tag == b"IEND" and not size and pos == len(raw) and compressed:
            stride = 1 + width * (3 if color == 2 else 4)
            expected = stride * height
            decoder = zlib.decompressobj()
            try:
                raster = decoder.decompress(compressed, expected + 1)
            except zlib.error as exc:
                raise ValueError("Compresión PNG inválida") from exc
            if (len(raster) != expected or not decoder.eof or decoder.unused_data
                    or any(x > 4 for x in raster[::stride])):
                raise ValueError("Píxeles PNG inválidos")
            return PNG + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raster)) + chunk(b"IEND", b"")
        elif tag not in (b"pHYs", b"sRGB", b"gAMA", b"cHRM", b"tEXt", b"iTXt", b"iCCP", b"eXIf"):
            raise ValueError("Bloque PNG no admitido")
    raise ValueError("PNG incompleto")


def filename(name):
    if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}\.png", name)
            or re.fullmatch(r"(?i:con|prn|aux|nul|com[0-9]|lpt[0-9])", name.split(".")[0])):
        raise ValueError("Nombre de logo local inválido")
    return name


@dataclass(frozen=True)
class Theme:
    vector: bytes
    raster: bytes
    name: str = ""
    logo: bytes | None = None


def public():
    # Solo los dos originales completos. El PNG del kit no pasa por la
    # conversión de PNG institucionales, que eliminaría sus metadatos.
    try:
        info = config(KIT, "marca/activo.json")
        if set(info) != {"origen", "licencia", "sha256"} or info["sha256"] != APPROVED:
            raise ValueError("Manifiesto de identidad MISAV incompatible")
        assets = {}
        for name, digest in APPROVED.items():
            data = local(KIT, "marca/" + name, 128 * 1024)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Logo MISAV alterado. Verifique la copia del kit")
            assets[name] = data
    except OSError as exc:
        raise ValueError("Falta la marca aprobada. Restaure marca/ desde la misma revisión del kit") from exc
    return Theme(assets["misav-logo.svg"], assets["misav-logo.png"])


def internal(dossier):
    base = public()
    root = v.ordinary(dossier.parents[2], ".misav")
    if root != dossier.parents[1]:
        raise ValueError("Ubicación de identidad no válida")
    path = v.ordinary(root, "identidad.local.json")
    if not path.exists():
        return base
    options = config(root, path.name)
    name = options.get("nombre", "")
    if (not options or set(options) - {"nombre", "logo"} or not isinstance(name, str)
            or ("nombre" in options and not name.strip()) or len(name) > 64
            or not re.fullmatch(r"[\w .,'’&()/-]*", name) or re.search(r"(?i)misav|versi[oó]n", name)
            or any(ord(char) > 255 and char != "’" for char in name)):
        raise ValueError("Identidad local inválida. Use únicamente nombre y logo institucional")
    image = None
    if "logo" in options:
        image = png(local(root, "continuidad/" + filename(options["logo"]), 524288))
    return Theme(base.vector, base.raster, name.strip(), image)


def image_tag(data):
    return '<img alt="" src="data:image/png;base64,' + base64.b64encode(data).decode("ascii") + '">'


def page(title, body, theme):
    vector = base64.b64encode(theme.vector).decode("ascii")
    icon = ('<img class="misav" alt="MISAV · Marco de Ingeniería de Software Asistida y Verificable" '
            'width="575" height="172" src="data:image/svg+xml;base64,' + vector + '">')
    partner = image_tag(theme.logo) if theme.logo else ""
    return (f'<!doctype html><html lang="es"><meta charset="utf-8"><title>{escape(title)}</title>'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<style>body{color:#12314b;max-width:900px;margin:2rem auto;padding:0 1rem;'
            'font:11pt/1.5 system-ui,sans-serif;overflow-wrap:anywhere}'
            'header,header span{display:flex;align-items:center;gap:12px;flex-wrap:wrap}'
            'header{justify-content:space-between;border-bottom:2px solid #008d80;padding-bottom:14px}'
            'header .misav{width:408px;max-width:100%;height:auto;display:block}'
            'header span{max-width:40%;justify-content:flex-end;text-align:right;font-size:10pt}'
            'header span:empty{display:none}header span img{width:96px;height:58px;object-fit:contain}'
            '@media(max-width:760px){header span{max-width:100%;text-align:left}}'
            'h1{font-size:19pt}h2{font-size:14pt}h1,h2,h3{break-after:avoid}h2,a{color:#086763}'
            'table{border-collapse:collapse;width:100%;table-layout:fixed}dl{margin:0;display:grid;'
            'grid-template-columns:30% minmax(0,1fr)}dt,dd,th,td{padding:6px;border-top:1px solid #ccd9df;'
            'margin:0;text-align:left;vertical-align:top}dt,th{font-weight:bold;background:#eef5f6}'
            'p,section,tr{break-inside:avoid}.firma{height:80px;border-bottom:1px solid}'
            'footer{border-top:1px solid #91a9b2;color:#31546a;padding-top:8px;margin-top:2rem;font-size:9pt}'
            '@media print{body{font-size:9pt;margin:0;padding:0;max-width:none}'
            'header .misav{width:288pt}header span{max-width:35%}header{break-inside:avoid}}'
            '@page{margin:18mm;@bottom-left{content:"' + PIE + '";font:9pt sans-serif}'
            '@bottom-right{content:"Página " counter(page);font:9pt sans-serif}}'
            '</style><body><header>' + icon + '<span>' + escape(theme.name) + partner +
            '</span></header><main>' + body + '</main><footer>' + PIE + '</footer></body></html>')


def furniture(theme, note):
    """Cabecera y folio comunes a todas las páginas de los informes PDF."""
    from reportlab.lib.utils import ImageReader, simpleSplit

    original = ImageReader(BytesIO(theme.raster))
    partner = ImageReader(BytesIO(theme.logo)) if theme.logo else None
    w, h = original.getSize()
    logo_height = LOGO_WIDTH * h / w

    def draw(canvas, doc):
        width, height = doc.pagesize
        left, right = doc.leftMargin, width - doc.rightMargin
        canvas.saveState()
        # La imagen completa conserva la relación original y su espacio transparente.
        canvas.drawImage(original, left - 2, height - 12 - logo_height, LOGO_WIDTH, logo_height,
                         mask="auto", preserveAspectRatio=True)
        canvas.setFillColor("#142D3E")
        available = right - left - LOGO_WIDTH - 8
        if partner:
            tall = 36 if theme.name else 60
            canvas.drawImage(partner, right - 110, height - 26 - tall, 110, tall,
                             mask="auto", preserveAspectRatio=True, anchor="e")
        if theme.name:
            font = "Helvetica-Bold"
            size = 9
            rows = simpleSplit(theme.name, font, size, available)
            # Los nombres sin espacios también deben caber en el margen derecho.
            lines = []
            for row in rows:
                line = ""
                for char in row:
                    if canvas.stringWidth(line + char, font, size) > available:
                        lines.append(line)
                        line = ""
                    line += char
                lines.append(line)
            canvas.setFont(font, size)
            y = height - 74 if partner else height - 59 + 5 * (len(lines) - 1)
            for line in lines:
                canvas.drawRightString(right, y, line)
                y -= 10
        canvas.setStrokeColor("#008D80")
        canvas.line(left, height - PDF_TOP + 11, right, height - PDF_TOP + 11)
        canvas.setLineWidth(0.5)
        canvas.setStrokeColor("#91A9B2")
        canvas.line(left, 42, right, 42)
        canvas.setFillColor("#31546A")
        canvas.setFont("Helvetica", 8)
        canvas.drawString(left, 26, PIE + "   |   " + note)
        canvas.drawRightString(right, 26, f"Página {doc.page}")
        canvas.restoreState()

    return draw
