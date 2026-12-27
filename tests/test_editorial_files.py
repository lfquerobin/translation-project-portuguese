"""Round-trip synthetic editorial sources through the project CLI and delivery gate."""
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile, ZIP_DEFLATED
import runpy

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT/"src/translation_project"
CLI = ["-m","src.translation_project","editorial"]

TEX = r"""\documentclass{article}
\title{Harbor}
\begin{document}
\section{Harbor}\label{port}
\textbf{Go!} \footnote{Wait.} % Keep
$E=mc^2$ \eqref{port} \cite{Keep}
\href{https://example.org}{Open}
\begin{equation} x = y \end{equation}
\end{document}
"""
ADOC = """= Harbor
Mira
:port: Keep

== Harbor

*Go!* {port} <<port>> https://example.org[Keep]

Wait.

[source,python]
----
print("Keep")
----
"""
RTF = r"{\rtf1\ansi\ansicpg1252\uc1{\fonttbl{\f0 Arial;}}{\info{\author Mira}}\f0\fs24 Harbor\par {\b Go!}\par Wait.\par Caf\'e9}"
FB2 = """<?xml version="1.0" encoding="UTF-8"?>
<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">
<description><title-info><genre>adventure</genre><author><nickname>Mira</nickname></author>
<book-title>Harbor</book-title><lang>en</lang></title-info>
<document-info><author><nickname>Mira</nickname></author><date>2026</date><id>paper</id><version>1</version></document-info></description>
<body><section id="port"><title><p>Harbor</p></title>
<p><strong>Go!</strong> <a l:href="#n1" type="note">1</a></p></section></body>
<body name="notes"><section id="n1"><p>Wait.</p></section></body>
<binary id="keep" content-type="application/octet-stream">S2VlcA==</binary></FictionBook>"""
IDNS = 'xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging"'
ODNS = 'urn:oasis:names:tc:opendocument:xmlns:'
MIME = dict(idml="application/vnd.adobe.indesign-idml-package",
            ods="application/vnd.oasis.opendocument.spreadsheet",
            odp="application/vnd.oasis.opendocument.presentation")


def package(fmt, change=False):
    out = BytesIO()
    with ZipFile(out, "w") as z:
        mime = MIME[fmt]
        z.writestr("mimetype", mime)
        if fmt == "idml":
            z.writestr("designmap.xml", f'<Document {IDNS}><idPkg:Story src="Stories/Story_2.xml"/>'
                       '<idPkg:Story src="Stories/Story_1.xml"/></Document>')
            for n, prose in [(1, "Go!"), (2, "Harbor")]:
                z.writestr(f"Stories/Story_{n}.xml", f'<idPkg:Story {IDNS}><Story Self="u{n}">'
                           '<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/Body">'
                           f'<CharacterStyleRange><Content>{prose}</Content><Br/></CharacterStyleRange>'
                           '</ParagraphStyleRange></Story></idPkg:Story>', ZIP_DEFLATED)
            z.writestr("Resources/Styles.xml", "<Styles/>" if not change else "<Other/>")
        else:
            ns = ' '.join(f'xmlns:{k}="{ODNS}{k}:1.0"' for k in ("office","table","draw","text","presentation"))
            if fmt == "ods":
                xml = """<office:spreadsheet><table:table table:name="Port"><table:table-row>
<table:table-cell office:value-type="string"><text:p>Harbor</text:p></table:table-cell>
<table:table-cell table:formula="of:=1+1" office:value-type="float" office:value="2"><text:p>2</text:p></table:table-cell>
<table:table-cell office:value-type="float" office:value="3"><text:p>3</text:p></table:table-cell>
</table:table-row></table:table></office:spreadsheet>"""
            else:
                xml = """<office:presentation><draw:page draw:name="Port"><draw:frame><draw:text-box>
<text:p><text:span>Go!</text:span></text:p></draw:text-box></draw:frame>
<presentation:notes><draw:frame><draw:text-box><text:p>Wait.</text:p></draw:text-box></draw:frame></presentation:notes>
</draw:page></office:presentation>"""
            xml = f'<office:document-content {ns} xmlns:of="{ODNS}of:1.2" office:version="1.3"><office:body>{xml}</office:body></office:document-content>'
            z.writestr("content.xml", xml.replace("Port","Other") if change else xml, ZIP_DEFLATED)
            z.writestr("META-INF/manifest.xml", f'<manifest:manifest xmlns:manifest="{ODNS}manifest:1.0">'
                       f'<manifest:file-entry manifest:full-path="/" manifest:media-type="{mime}"/>'
                       '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
                       '</manifest:manifest>')
    return out.getvalue()


SOURCES = {key:package(key) for key in MIME}
SOURCES.update({k:v.replace("\n","\r\n").encode() for k,v in dict(
    tex=TEX, latex=TEX, adoc=ADOC, asciidoc=ADOC, rtf=RTF, fb2=FB2).items()})
WORDS = {"Harbor":"Porto", "Go!":"Vá!", "Open":"Abrir", "Wait.":"Espere.", "Café":"Chá", "1":"1"}


class Editorial(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def call(self, *args, fail=False):
        p = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=ROOT,
                           capture_output=True, encoding="utf8")
        self.assertNotIn("Traceback", p.stderr)
        self.assertEqual(p.returncode == 0, not fail, p.stderr or p.stdout)
        if not fail:
            return json.loads(p.stdout)

    def project(self, formats):
        req = self.root/"request.json"
        req.write_text(json.dumps(dict(work="Paper Harbor", edition="A", profile="document", confirm=True,
                       answers=dict(delivery="document",formats=formats,source_language="en",target_language="pt-BR"))))
        cmd = [SCRIPTS/"configure.py", "--request", req, "--parent", self.root]
        folder = self.root/"paper-harbor-document"
        self.call(*cmd)
        self.assertFalse(folder.exists())
        result = self.call(*cmd,"--apply")
        self.assertEqual(Path(result["directory"]),folder.resolve())
        self.args = ["--project",folder,"--unit","port"]

    def pair(self, fmt, data):
        self.source = self.root/("original."+fmt)
        self.source.write_bytes(data)
        self.output = self.root/("pt."+fmt)
        self.plan = self.root/(fmt+".json")
        self.call(*CLI,self.source,self.plan,*self.args)
        plan = json.loads(self.plan.read_bytes())
        for row in plan["segments"]:
            row["target"] = WORDS[row["source"]]
        return plan

    def apply(self, plan, fail=False):
        self.plan.write_bytes(json.dumps(plan).encode())
        self.call(*CLI,self.source,self.output,*self.args,"--apply",self.plan,fail=fail)
        if fail:
            self.assertFalse(self.output.exists())

    def test_delivery(self):
        self.project(list(SOURCES))
        for fmt, raw in SOURCES.items():
            with self.subTest(fmt=fmt):
                plan = self.pair(fmt, raw)
                self.assertEqual(len(plan["segments"]),dict(ods=1,odp=2,idml=2,tex=5,latex=5,
                                 fb2=4,rtf=4,adoc=4,asciidoc=4)[fmt])
                self.apply(plan)
                self.assertEqual(raw,self.source.read_bytes())
                self.call(*CLI,self.source,self.output,*self.args,"--compare")
                hybrid = [SCRIPTS/"hybrid.py",*self.args,"--source",self.source,
                          "--draft",self.output,"--final",self.output]
                self.call(*hybrid)
                result = self.output.read_bytes()
                if fmt in MIME:
                    with ZipFile(BytesIO(result)) as z:
                        self.assertEqual(z.infolist()[0].compress_type,0)
                        if fmt == "idml":
                            self.assertIn(b">Porto<",z.read("Stories/Story_2.xml"))
                            self.assertEqual(plan["segments"][0]["source"],"Harbor")
                        if fmt == "ods":
                            self.assertIn(b'of:=1+1',z.read("content.xml"))
                        if fmt == "odp":
                            self.assertIn(b'Espere.',z.read("content.xml"))
                    bad = package(fmt,True)
                else:
                    if fmt == "fb2":
                        self.assertIn(b"<lang>pt-BR</lang>",result)
                        self.assertIn(b'l:href="#n1" type="note">1</a>',result)
                    if fmt == "rtf":
                        self.assertIn(br"\u225?",result)
                    bad = result.replace(b"Keep",b"Wrong").replace(b"Mira",b"Wrong")
                self.output.write_bytes(bad)
                self.call(*CLI,self.source,self.output,*self.args,"--compare",fail=True)
                self.call(*hybrid,fail=True)

    def test_stale_and_injection(self):
        self.project(["tex","fb2","adoc","rtf"])
        for fmt, change in [("tex",r"\input{bad}"),("adoc","[bad]"),("fb2","")]:
            plan = self.pair(fmt,SOURCES[fmt])
            plan["segments"][0]["target"] = change
            self.apply(plan,True)
        plan = self.pair("rtf",SOURCES["rtf"])
        plan["segments"][0]["target"] = "Cais {leste}"
        self.apply(plan,True)
        plan["segments"][0]["source"] = "wrong"
        plan["segments"][0]["target"] = "Porto"
        self.apply(plan,True)

    def test_bad_input(self):
        self.project(["ods","tex","rtf","fb2","adoc"])
        for fmt,raw in [("ods",b"PK"),("tex",b"$broken"),("rtf",br"{\rtf1\bin10 x}"),
                        ("fb2",b"<!DOCTYPE f>"+SOURCES["fb2"]),("adoc",b"----\ncode")]:
            src = self.root/("bad."+fmt)
            src.write_bytes(raw)
            self.call(*CLI,src,self.root/"never.json",*self.args,fail=True)

    def test_unicode_and_escaping(self):
        self.project(["rtf","fb2","tex"])
        for fmt,value in [("rtf","Cais {lado leste} \\ manhã 🌊"), ("fb2","Cais & mar <leste>"), ("tex","Maré alta")]:
            plan = self.pair(fmt,SOURCES[fmt])
            plan["segments"][0]["target"] = value
            self.apply(plan)
            other = self.root/("read-"+fmt+".json")
            self.call(*CLI,self.output,other,*self.args)
            self.assertEqual(json.loads(other.read_bytes())["segments"][0]["source"],value)
            self.call(*CLI,self.source,self.output,*self.args,"--apply",self.plan,fail=True)

    def test_scope_and_immutable_controls(self):
        self.project(["ods","tex"])
        plan = self.pair("tex",SOURCES["tex"])
        plan["unit"] = "other"
        self.apply(plan,True)
        plan["unit"] = "port"
        self.apply(plan)
        self.output.write_bytes(self.output.read_bytes().replace(b"mc^2",b"mc^3"))
        self.call(*CLI,self.source,self.output,*self.args,"--compare",fail=True)
        src=self.root/"not-configured.fb2"
        src.write_bytes(SOURCES["fb2"])
        self.call(*CLI,src,self.root/"other.json",*self.args,fail=True)

    def test_tokens(self):
        module = runpy.run_path(str(SCRIPTS/"editorial_text.py"))
        for fmt,text in [("tex",r"\begin{align}a&=b\end{align}\section{Go!}"),
                         ("adoc","include::local[]\n\nGo!"),("rtf",r"{\rtf1{\*\hidden Keep}Go!}")]:
            rows=[]
            module["extract"](text.encode(),fmt,lambda a,b,x,k:rows.append(x))
            self.assertEqual(rows,["Go!"])
