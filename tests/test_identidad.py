"""Ejercicios con datos de prueba. El PNG es un píxel de control sin entidad asociada."""
from base64 import b64encode
import hashlib
import importlib.util
import shutil
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

import test_delegado
import test_flujo
from tools import identidad as brand, misav, practicas


def official_image():
    return "data:image/svg+xml;base64," + b64encode((brand.KIT/"marca/misav-logo.svg").read_bytes()).decode()


def pixel(row=b"\x00\x15\x92\x81", width=1):
    return (brand.PNG + brand.chunk(b"IHDR", struct.pack(">IIBBBBB", width, 1, 8, 2, 0, 0, 0)) +
            brand.chunk(b"tEXt", b"Author\x00RUTA-PRIVADA") +
            brand.chunk(b"IDAT", zlib.compress(row)) + brand.chunk(b"IEND", b""))


def configure(project):
    root = project / ".misav"
    (root / "continuidad" / "prueba.png").write_bytes(pixel())
    misav.write(root / "identidad.local.json", {"nombre": "Entidad sintética & ensayo", "logo": "prueba.png"})


class Identidad(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name).resolve()
        self.root = misav.init(self.p)
        self.d = misav.create(self.p, "A", "Prueba local", "R1", "simulado", "simulado")
        self.config = self.root / "identidad.local.json"

    def report(self, doc="D", fmt="html", code=0, no_extras=False):
        result = subprocess.run([sys.executable, *(["-S"] if no_extras else []),
                                 str(brand.KIT / "tools/misav.py"), "informe", "--proyecto", str(self.p),
                                 "--cambio", "A", "--formato", fmt, "--documento", doc],
                                capture_output=True, encoding="utf8")
        self.assertEqual(result.returncode, code, result.stderr)
        return self.d / "actas/pendientes" / (doc + "." + fmt)

    def test_canonical_version_and_immutable_documents(self):
        version = misav.read(brand.KIT/"proyecto-base/.misav/marco.json")["version_marco"]
        self.assertEqual(misav.VERSION, version)
        first = self.report(no_extras=True)
        html = first.read_text(encoding="utf8")
        self.assertIn(official_image(), html)
        self.assertNotIn("<polygon", html)
        self.assertFalse((self.p/"marca").exists())
        self.assertIn(f"<footer>MISAV · Marco {version}</footer>", html)
        original = misav.digest(first)
        configure(self.p)
        self.report(code=1)
        second = self.report("D2", no_extras=True).read_text(encoding="utf8")
        self.assertIn("Entidad sintética &amp; ensayo", second)
        self.assertIn(b64encode(brand.png(pixel())).decode(), second)
        self.assertNotIn("prueba.png", second)
        self.assertNotIn(b"RUTA-PRIVADA", brand.png(pixel()))
        self.assertEqual(misav.digest(first), original)
        self.assertNotIn("Entidad", (self.d/"documentos.json").read_text(encoding="utf8"))
        self.assertEqual(misav.read(self.d/"documentos.json")[-1]["version_marco"], version)

    def test_reject_false_version(self):
        misav.write(self.config, {"nombre": "Ensayo", "version_marco": "9.9"})
        self.assertFalse(self.report(code=1).exists())
        misav.write(self.config, {"nombre": "Ensayo"})
        m = self.d / "metadata.json"
        misav.write(m, dict(misav.read(m), version_marco="9.9"))
        self.assertFalse(self.report(code=1).exists())

    def test_missing_pdf(self):
        self.assertFalse(self.report(fmt="pdf", code=1, no_extras=True).exists())

    @unittest.skipUnless(importlib.util.find_spec("reportlab"), "PDF opcional")
    def test_internal_pdf(self):
        configure(self.p)
        self.assertTrue(self.report(fmt="pdf").read_bytes().startswith(b"%PDF"))

    def test_private_config_rejected(self):
        for name in ("../logo.png", "/logo.png", r"C:\logo.png", r"\\equipo\logo.png",
                     "https://red.example/imagen.png", "archivo.svg", "marca.jpeg",
                     "NUL.png", ".env", "a.png:otro", "x/../../logo.png"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                misav.write(self.config, {"logo": name})
                brand.internal(self.d)
        for name in ("</header>", "MISAV 99", "Versión 99", "a\nb", "x"*65):
            with self.assertRaises(ValueError):
                misav.write(self.config, {"nombre": name})
                brand.internal(self.d)
        self.config.write_text('{"nombre":"uno","nombre":"dos"}', encoding="utf8")
        with self.assertRaises(ValueError):
            brand.internal(self.d)

    def test_link_or_reparse(self):
        target = self.p/"fuera"
        target.mkdir()
        (target/"prueba.png").write_bytes(pixel())
        misav.write(self.config, {"logo": "prueba.png"})
        link = self.root/"continuidad"
        link.rename(self.root/"copia")
        if os.name == "nt":
            import _winapi
            try:
                _winapi.CreateJunction(str(target), str(link))
            except PermissionError:
                self.skipTest("Windows sin permiso para junction")
        else:
            link.symlink_to(target, target_is_directory=True)
        with self.assertRaises(ValueError):
            brand.internal(self.d)

    def test_png_validation(self):
        configure(self.p)
        for raw in (b"<svg/>", pixel()[:-2], pixel()+b"extra", pixel(width=1650),
                    pixel(row=b"\xff\x11\x11\x11"), pixel(row=bytes(2**20)),
                    b"X"*524289, pixel()[:22]+b"X"+pixel()[23:]):
            with self.subTest(length=len(raw)), self.assertRaises(ValueError):
                (self.root/"continuidad/prueba.png").write_bytes(raw)
                brand.internal(self.d)

    def test_reparse_flag_on_parent(self):
        from types import SimpleNamespace
        import stat
        configure(self.p)
        original = Path.lstat
        def simulated(path):
            if path == self.root/"continuidad":
                return SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0x400)
            return original(path)
        with patch.object(Path, "lstat", simulated), self.assertRaises(ValueError):
            brand.internal(self.d)

    def test_multiple_links_to_logo(self):
        configure(self.p)
        source = self.root/"continuidad/prueba.png"
        try:
            os.link(source, self.p/"otra-copia.png")
        except PermissionError:
            self.skipTest("Sin permiso para crear enlaces físicos")
        with self.assertRaises(ValueError):
            brand.internal(self.d)

    def test_multiple_links_flag(self):
        from types import SimpleNamespace
        import stat
        configure(self.p)
        original = Path.lstat
        def simulated(path):
            if path == self.root/"continuidad/prueba.png":
                return SimpleNamespace(st_mode=stat.S_IFREG, st_nlink=2, st_size=100)
            return original(path)
        with patch.object(Path, "lstat", simulated), self.assertRaises(ValueError):
            brand.internal(self.d)

    def test_logo_missing_never_falls_back_to_external(self):
        misav.write(self.config, {"logo":"ausente.png"})
        self.assertFalse(self.report(code=1).exists())
        self.assertEqual(misav.read(self.d/"documentos.json"), [])

    def test_official_files_and_standalone_report(self):
        for ext, length, digest in (
                ("svg",25223,"f4f37f84ebd4c38cf1c1590b59e6f38bb65df6390a809480d57ab9ca248c326c"),
                ("png",76130,"f53acf036a7b6d44a30c2ad69469a3d5391e35279161f51b74775647cadb58a2")):
            original = (brand.KIT / f"marca/misav-logo.{ext}").read_bytes()
            self.assertEqual(len(original),length)
            self.assertEqual(hashlib.sha256(original).hexdigest(),digest)
            self.assertEqual(original, brand.public().vector if ext=="svg" else brand.public().raster)
        report = (brand.KIT / "piloto-tecnico/INFORME_TECNICO.html").read_text(encoding="utf8")
        self.assertIn(official_image(),report)
        self.assertIn(brand.PIE,report)
        self.assertIn("counter(page)",report)

    def test_missing_kit_assets_fail_without_fallback(self):
        assets = self.p/"marca"
        with patch.object(brand,"KIT",self.p), self.assertRaisesRegex(ValueError,"Falta la marca"):
            brand.public()
        shutil.copytree(brand.KIT/"marca",assets)
        for name in brand.APPROVED:
            target=assets/name
            original=target.read_bytes()
            target.unlink()
            with patch.object(brand,"KIT",self.p), self.assertRaises(ValueError):
                brand.public()
            target.write_bytes(original+b" ")
            with patch.object(brand,"KIT",self.p), self.assertRaises(ValueError):
                brand.public()
            target.write_bytes(original)

    def test_manifest_cannot_redirect_or_substitute(self):
        assets = self.p/"marca"
        shutil.copytree(brand.KIT/"marca",assets)
        for name in ("../otro.png", "otro.png", "https://host/logo.svg"):
            misav.write(assets/"activo.json",{"logo":name})
            with patch.object(brand,"KIT",self.p), self.assertRaises(ValueError):
                brand.public()

    def test_hostile_svg(self):
        assets = self.p/"marca"
        shutil.copytree(brand.KIT/"marca",assets)
        for body in ('<script/>', '<image href="file:///x"/>', '<use href="https://host/x"/>',
                     '<polygon fill="url(x)" points="1,1 1,2 2,2"/>',
                     '<polygon fill="#000000" points="1,2 3,4 5,6" onload="x"/>',
                     '<!DOCTYPE svg [<!ENTITY a SYSTEM "file:///x">]>'):
            (assets/"misav-logo.svg").write_bytes(f'<svg>{body}</svg>'.encode())
            with self.subTest(body=body), patch.object(brand,"KIT",self.p), self.assertRaises(ValueError):
                brand.public()

    @unittest.skipUnless(importlib.util.find_spec("reportlab"), "PDF opcional")
    def test_pdf_size_and_privacy(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock
        configure(self.p)
        doc=SimpleNamespace(pagesize=(595,842),leftMargin=72,rightMargin=72,page=3)
        canvas=MagicMock()
        brand.furniture(brand.public(),"Resumen")(canvas,doc)
        canvas.drawImage.assert_called_once()
        image,x,y,w,h=canvas.drawImage.call_args.args
        self.assertEqual(image.getSize(),(1725,516))
        self.assertAlmostEqual(w/h,1725/516)
        self.assertGreaterEqual(w,260)
        self.assertGreater(y,842-brand.PDF_TOP)
        self.assertLess(y+h,842)
        self.assertLess(x+w,595-72)
        self.assertTrue(canvas.drawImage.call_args.kwargs["preserveAspectRatio"])
        self.assertIn(brand.PIE,canvas.drawString.call_args.args[-1])
        self.assertEqual(canvas.drawRightString.call_args.args[-1],"Página 3")
        self.assertNotIn("Entidad",str(canvas.mock_calls))

    def test_study_ignores_local_settings(self):
        configure(self.p)
        sample = dict(cambio="A", revision="1", practicas=[dict(estado="pendiente")], trazabilidad=[])
        summary = practicas.study(self.d, sample)["resumen"]
        self.assertEqual(summary, {"tipo": "borrador_agregado_sin_envio", "version_marco": misav.VERSION,
                                   "practicas": {"pendiente": 1}, "casos": {}})
        self.config.write_bytes(b"invalid")
        self.assertEqual(practicas.study(self.d, sample)["resumen"], summary)
        page=brand.page("MISAV", "", brand.public())
        self.assertIn(official_image(),page)
        self.assertNotIn("Entidad",page)
        self.assertNotIn("data:image/png",page)


class Recorridos(unittest.TestCase):
    def test_delegated_cli(self):
        fixture = test_delegado.Delegado("test_complete_and_reconcile")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.addCleanup(fixture.tearDown)
        fixture.grant()
        configure(fixture.p)
        result = fixture.command("piloto-informe")
        folder = fixture.folder / result["acta"]
        self.assertIn("Entidad sintética", (folder/"acta.html").read_text(encoding="utf8"))
        self.assertIn(official_image(),(folder/"acta.html").read_text(encoding="utf8"))
        for filename in ("acta.json", "agregado-local.json"):
            data = misav.read(folder/filename)
            self.assertEqual(data["version_marco"], misav.VERSION)
            self.assertNotIn("Entidad", json.dumps(data))
            self.assertNotIn("prueba.png", json.dumps(data))

    def test_traditional_cli(self):
        fixture = test_flujo.TestFlujo("test_full_functional")
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        fixture.begin()
        args = ("practicas", "--proyecto", fixture.p, "--cambio", "CH-T")
        original = Path(fixture.cli(*args)["carpeta"])/"acta.html"
        digest = misav.digest(original)
        configure(fixture.p)
        branded = Path(fixture.cli(*args)["carpeta"])/"acta.html"
        self.assertNotEqual(original, branded)
        self.assertIn("Entidad sintética", branded.read_text(encoding="utf8"))
        self.assertIn(official_image(),branded.read_text(encoding="utf8"))
        self.assertEqual(misav.digest(original), digest)
        self.assertNotIn("Entidad", branded.with_suffix(".json").read_text(encoding="utf8"))
