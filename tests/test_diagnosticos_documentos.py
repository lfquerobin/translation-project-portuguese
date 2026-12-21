import io
from pathlib import Path
import runpy
import unittest
from zipfile import ZipFile


DOCUMENTOS = runpy.run_path(str(Path(__file__).resolve().parents[1] / "src/translation_project/documentos.py"))


def pacote(parts):
    stream = io.BytesIO()
    with ZipFile(stream, "w") as book:
        for path, text in parts.items():
            book.writestr(path, text)
    return stream.getvalue()


def ler(raw, kind):
    return DOCUMENTOS["scan"](raw, kind)


class Diagnosticos(unittest.TestCase):
    def test_codificacao(self):
        for byte in [b"\xff", b"\0"]:
            with self.assertRaisesRegex(ValueError, "utf-8.*byte 5, linha 3.*UTF-8"):
                ler(b"A\r\nB\n" + byte, ".txt")

    def test_bloco_e_linha(self):
        with self.assertRaisesRegex(ValueError, "separador.*bloco 2, linha 5"):
            ler(b"1\r\n00:01 --> 00:02\r\nA\r\n2\r\n00:02 --> 00:03\r\nB", ".srt")
        for bad in ["00:03 --> 00:01\nB", "00:01 --> 00:02\n", "B"]:
            with self.assertRaisesRegex(ValueError, "bloco 1, linha 3"):
                ler(("WEBVTT\n\n" + bad).encode(), ".vtt")

    def test_espacos_isolados(self):
        for kind, parts in [
            (".docx", {"word/document.xml": '<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                       '<w:t>A</w:t><w:t> </w:t><w:t>B</w:t><w:t>C</w:t></w:p>'}),
            (".pptx", {
                "ppt/presentation.xml": '<p xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                                        '<sldIdLst><sldId r:id="r2"/></sldIdLst></p>',
                "ppt/_rels/presentation.xml.rels": '<rels><rel Id="r2" Target="slides/slide2.xml"/></rels>',
                "ppt/slides/slide2.xml": '<a:p xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                                         '<a:t>A</a:t><a:t> </a:t><a:t>B</a:t><a:t>C</a:t></a:p>'}),
            (".odt", {"content.xml": '<t:p xmlns:t="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
                      'A<t:s/><t:span>B</t:span>C</t:p>'}),
        ]:
            data = pacote(parts)
            plan = ler(data, kind)
            self.assertEqual(plan["separators"], [{"before": 2, "text": " "}])
            self.assertEqual([row["source"] for row in plan["segments"]], ["A", "B", "C"])

    def test_contagem_odt(self):
        xml = ('<t:p xmlns:t="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
               'A<t:s t:c="3"/><t:tab/><t:line-break/>B</t:p>')
        plan = ler(pacote({"content.xml": xml}), ".odt")
        self.assertEqual(plan["separators"], [{"before": 2, "text": "   \t\n"}])
        with self.assertRaises(ValueError):
            ler(pacote({"content.xml": xml.replace('"3"', '"99999999"')}), ".odt")
