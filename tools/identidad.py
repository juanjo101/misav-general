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
import xml.etree.ElementTree as ET
import zlib

if __package__:
    from . import verificacion as v
else:
    import verificacion as v

KIT = Path(__file__).resolve().parents[1]
VERSION_MARCO = "1.1 de trabajo"
PIE = "MISAV · Marco " + VERSION_MARCO
PNG = b"\x89PNG\r\n\x1a\n"
NS = "http://www.w3.org/2000/svg"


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


def polygons(raw):
    # Nunca insertar XML original. Admitir únicamente geometría simple reconstruida.
    xml = raw.decode("utf8")
    if any(x in xml for x in ("<!", "<?", "&", "\x00")):
        raise ValueError("SVG no estático")
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise ValueError("SVG inválido") from exc
    if (root.tag != f"{{{NS}}}svg" or root.attrib != {"viewBox": "0 0 64 64"}
            or not 1 <= len(root) <= 64 or (root.text or "").strip()):
        raise ValueError("SVG de marca fuera del perfil")
    shapes = []
    for element in root:
        if (element.tag != f"{{{NS}}}polygon" or set(element.attrib) != {"fill", "points"}
                or len(element) or (element.text or "").strip() or (element.tail or "").strip()
                or not re.fullmatch(r"#[0-9a-fA-F]{6}", element.get("fill"))):
            raise ValueError("Solo se permiten polígonos de color sólido")
        coords = element.get("points").split()
        if not 3 <= len(coords) <= 256 or any(not re.fullmatch(r"[0-9]{1,2},[0-9]{1,2}", p) for p in coords):
            raise ValueError("Coordenadas SVG inválidas")
        points = [tuple(map(int, pair.split(","))) for pair in coords]
        if any(max(pair) > 64 for pair in points):
            raise ValueError("Polígono fuera del área")
        shapes.append((element.get("fill"), points))
    return shapes


def filename(name, svg=False):
    if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}\.(png|svg)", name)
            or (not svg and not name.endswith(".png"))
            or re.fullmatch(r"(?i:con|prn|aux|nul|com[0-9]|lpt[0-9])", name.split(".")[0])):
        raise ValueError("Nombre de logo local inválido")
    return name


@dataclass(frozen=True)
class Theme:
    symbol: bytes | list
    name: str = ""
    logo: bytes | None = None


def public():
    asset = config(KIT, "marca/activo.json")
    if set(asset) != {"logo"}:
        raise ValueError("El activo MISAV solo define el símbolo")
    name = filename(asset["logo"], svg=True)
    if name.endswith(".svg"):
        return Theme(polygons(local(KIT, "marca/" + name, 32768)))
    return Theme(png(local(KIT, "marca/" + name, 524288)))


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
    return Theme(base.symbol, name.strip(), image)


def image_tag(data):
    return '<img alt="" src="data:image/png;base64,' + base64.b64encode(data).decode("ascii") + '">'


def page(title, body, theme):
    symbol = theme.symbol
    if isinstance(symbol, bytes):
        icon = image_tag(symbol)
    else:
        items = []
        for color, coords in symbol:
            points = " ".join(f"{x},{y}" for x, y in coords)
            items.append(f'<polygon fill="{color}" points="{points}"/>')
        icon = f'<svg xmlns="{NS}" viewBox="0 0 64 64" aria-hidden="true">' + "".join(items) + "</svg>"
    partner = image_tag(theme.logo) if theme.logo else ""
    return (f'<!doctype html><html lang="es"><meta charset="utf-8"><title>{escape(title)}</title>'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<style>body{color:#12314b;max-width:900px;margin:2rem auto;padding:0 1rem;'
            'font:11pt/1.5 system-ui,sans-serif;overflow-wrap:anywhere}'
            'header,header b,header span{display:flex;align-items:center;gap:12px}'
            'header{justify-content:space-between;border-bottom:2px solid #00877f;padding-bottom:14px}'
            'header b{letter-spacing:.09em;font-size:19pt}header span{max-width:50%;text-align:right;font-size:10pt}'
            'header svg,header img{width:46px;height:46px;object-fit:contain}header span img{width:84px}'
            'h1{font-size:19pt}h2{font-size:14pt}h1,h2,h3{break-after:avoid}h2,a{color:#086763}'
            'table{border-collapse:collapse;width:100%;table-layout:fixed}dl{margin:0;display:grid;'
            'grid-template-columns:30% minmax(0,1fr)}dt,dd,th,td{padding:6px;border-top:1px solid #ccd9df;'
            'margin:0;text-align:left;vertical-align:top}dt,th{font-weight:bold;background:#eef5f6}'
            'p,section,tr{break-inside:avoid}.firma{height:80px;border-bottom:1px solid}'
            'footer{border-top:1px solid #91a9b2;color:#31546a;padding-top:8px;margin-top:2rem;font-size:9pt}'
            '@media print{body{font-size:9pt;margin:0;padding:0;max-width:none}}'
            '@page{margin:18mm;@bottom-right{content:"Página " counter(page);font:9pt sans-serif}}'
            '</style><body><header><b>' + icon + 'MISAV</b><span>' + escape(theme.name) + partner +
            '</span></header><main>' + body + '</main><footer>' + PIE + '</footer></body></html>')


def furniture(theme, note):
    """Dibujar la marca vectorial y la foliación al crear cada página PDF."""
    from reportlab.lib.utils import ImageReader

    def draw(canvas, doc):
        width, height = doc.pagesize
        left, right, top = doc.leftMargin, width - doc.rightMargin, height - 22
        canvas.saveState()

        def bitmap(data, x, w):
            canvas.drawImage(ImageReader(BytesIO(data)), x, top-32, w, 32,
                             mask="auto", preserveAspectRatio=True, anchor="c")

        if isinstance(theme.symbol, bytes):
            bitmap(theme.symbol, left, 32)
        else:
            for color, points in theme.symbol:
                canvas.setFillColor(color)
                path = canvas.beginPath()
                for i, (x, y) in enumerate(points):
                    (path.lineTo if i else path.moveTo)(left+x/2, top-y/2)
                path.close()
                canvas.drawPath(path, fill=1, stroke=0)
        canvas.setFillColor("#12314B")
        canvas.setFont("Helvetica-Bold", 17)
        canvas.drawString(left+40, top-22, "MISAV")
        if theme.logo:
            bitmap(theme.logo, right-70, 70)
        if theme.name:
            edge = right-79 if theme.logo else right
            size = min(10, (edge-left-120)/canvas.stringWidth(theme.name, "Helvetica-Bold", 1))
            canvas.setFont("Helvetica-Bold", size)
            canvas.drawRightString(edge, top-19, theme.name)
        canvas.setStrokeColor("#00877F")
        canvas.line(left, top-39, right, top-39)
        canvas.setLineWidth(0.5)
        canvas.setStrokeColor("#91A9B2")
        canvas.line(left, 42, right, 42)
        canvas.setFillColor("#31546A")
        canvas.setFont("Helvetica", 8)
        canvas.drawString(left, 26, PIE + "   |   " + note)
        canvas.drawRightString(right, 26, f"Página {doc.page}")
        canvas.restoreState()

    return draw
