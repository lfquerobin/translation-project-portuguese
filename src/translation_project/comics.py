"""Import a trusted local CBR, ORA, static SVG or RGB PSD as page copies."""
import argparse
import base64
import ctypes as ct
import ctypes.util
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

LIMIT = 128 << 20
PNG = b"\x89PNG\r\n\x1a\n"


def require(value, message):
    if not value:
        raise ValueError(message)


def size(w, h):
    require(0 < w <= 16000 and 0 < h <= 16000 and w*h <= 24000000, "page size")


def png(data):
    require(data.startswith(PNG) and data[12:16] == b"IHDR", "PNG")
    size(*struct.unpack(">II", data[16:24]))


def rar(path):
    """Read regular entries in memory. Never extract archive paths or launch helpers."""
    import os
    lib = ct.CDLL("archiveint.dll", winmode=0x800) if os.name == "nt" else ct.CDLL(
        ct.util.find_library("archive") or "libarchive.so")

    def api(name, result, *args):
        f = getattr(lib, "archive_"+name)
        f.restype, f.argtypes = result, args
        return f

    ptr, num, string = ct.c_void_p, ct.c_int, ct.c_char_p
    free = api("read_free", num, ptr)
    header = api("read_next_header", num, ptr, ct.POINTER(ptr))
    read = api("read_data", ct.c_ssize_t, ptr, ptr, ct.c_size_t)
    name = api("entry_pathname_utf8", string, ptr)
    mode = api("entry_filetype", ct.c_uint, ptr)
    length = api("entry_size", ct.c_int64, ptr)
    hard = api("entry_hardlink", string, ptr)
    ar = api("read_new", ptr)()
    require(ar, "libarchive")
    try:
        raw = path.read_bytes()
        require(raw.startswith(b"Rar!\x1a\x07"), "CBR / RAR")
        for fmt in ("rar", "rar5"):
            require(api("read_support_format_"+fmt, num, ptr)(ar) == 0, fmt)
        require(api("read_open_memory", num, ptr, string, ct.c_size_t)(ar, raw, len(raw)) == 0, "RAR")
        entry, seen, total = ptr(), set(), 0
        buf = ct.create_string_buffer(65536)
        while True:
            status = header(ar, ct.byref(entry))
            if status == 1:
                break
            require(status == 0 and len(seen) < 1000, "RAR header")
            label = (name(entry) or b"").decode().replace("\\", "/").rstrip("/")
            require(label.casefold() not in seen and ":" not in label and
                    all(p not in ("", ".", "..") for p in label.split("/")), "RAR path")
            seen.add(label.casefold())
            if mode(entry) == 0o040000:
                continue
            require(mode(entry) == 0o100000 and not hard(entry), "RAR link")
            n = length(entry)
            total += n
            require(0 < n <= 32 << 20 and total <= 256 << 20, "RAR size")
            data = bytearray()
            while True:
                count = read(ar, buf, len(buf))
                require(0 <= count <= len(buf) and len(data)+count <= n, "RAR data")
                if not count:
                    break
                data.extend(buf.raw[:count])
            require(len(data) == n, "RAR length")
            if label.lower().endswith((".png", ".jpg", ".jpeg")):
                if label.lower().endswith(".png"):
                    png(data)
                else:
                    require(data.startswith(b"\xff\xd8\xff"), "JPEG")
                yield label, data
            else:
                require(label.lower().endswith((".txt", ".xml", ".nfo")), "unsupported CBR entry")
    finally:
        free(ar)


def xml(raw):
    text = raw.decode("utf-8-sig")
    require("\0" not in text and not re.search(r"<!DOCTYPE|<!ENTITY", text, re.I), "static XML")
    return ET.fromstring(text)


def ora(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) <= 2000 and names[0] == "mimetype" and
                sum(i.file_size for i in z.infolist()) <= 512 << 20, "ORA entries")
        require(z.read("mimetype") == b"image/openraster", "ORA")
        root = xml(z.read("stack.xml"))
        layers = list(root.iter("layer"))
        require(root.tag == "image" and layers and all(
            layer.get("src") in names for layer in layers), "ORA stack")
        data = z.read("mergedimage.png")
        png(data)
        require(struct.unpack(">II", data[16:24]) == (int(root.get("w")), int(root.get("h"))), "ORA size")
        return data


def static_svg(raw):
    root = xml(raw)
    ns = "http://www.w3.org/2000/svg"
    require(root.tag == "{"+ns+"}svg", "SVG")
    size(*(int(root.get(k, "").removesuffix("px")) for k in ("width", "height")))
    allowed = "svg g path rect circle ellipse line polygon polyline text tspan image title desc".split()
    background = b""
    for node in root.iter():
        require(node.tag in {"{"+ns+"}"+n for n in allowed}, "static SVG elements")
        for key, value in node.attrib.items():
            key = key.split("}")[-1].lower()
            require(not key.startswith("on") and key not in ("style", "base", "src") and
                    not re.search(r"url\s*\(|@|\\", value, re.I), "static SVG attributes")
            if key == "href":
                require(node.tag.endswith("}image") and value.startswith("data:image/png;base64,"), "embedded PNG")
                require(not background and root[0].get("id") == "clean" and list(root[0]) == [node]
                        and set(node.attrib) == {"width", "height", "href"} and
                        not set(root[0].attrib).intersection(("transform", "opacity", "display")) and
                        all(node.get(k) == root.get(k) for k in ("width", "height")), "clean background")
                background = base64.b64decode(value.split(",", 1)[1], validate=True)
                png(background)
    if background:
        root.remove(root[0])
    ET.register_namespace("", ns)
    return struct.pack(">I", len(background))+background+ET.tostring(root, encoding="utf-8")


def convert(path, folder):
    fmt = path.suffix.lower()[1:]
    if fmt == "cbr":
        pages = sorted(rar(path), key=lambda x: [int(v) if v.isdigit() else v
                       for v in re.split(r"([0-9]+)", x[0].casefold())])
        require(pages, "empty CBR")
        for i, (label, data) in enumerate(pages, 1):
            dest = folder / (f"{i:04}" + (".png" if data.startswith(PNG) else ".jpg"))
            dest.write_bytes(data)
            yield label, dest
        return
    dest = folder/"0001.png"
    if fmt == "ora":
        dest.write_bytes(ora(path))
    else:
        require(fmt in ("svg", "psd"), "input format")
        js = Path(__file__).with_suffix(".mjs")
        if not js.exists():
            js = js.parents[2]/"tools/comics.mjs"
        data = static_svg(path.read_bytes()) if fmt == "svg" else None
        subprocess.run(["node", js, fmt, "-" if data else path, dest], input=data, check=True, timeout=90)
        png(dest.read_bytes())
    yield path.name, dest


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args(argv)
    path, out = args.source, args.output
    try:
        require(path.stat().st_size <= LIMIT and not out.exists() and not out.is_symlink(), "size / new folder")
        digest = sha256(path.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            folder = Path(tmp)/"pages"
            folder.mkdir()
            pages = [dict(image=p.name, original=label, sha256=sha256(p.read_bytes()).hexdigest(), regions=[])
                     for label, p in convert(path, folder)]
            require(digest == sha256(path.read_bytes()).hexdigest(), "source changed")
            book = dict(title=path.stem, sourceSha256=digest, pages=pages)
            (folder/"book.json").write_bytes(json.dumps(book, ensure_ascii=False, indent=2).encode())
            folder.rename(out)
        print(json.dumps(dict(pages=len(pages), sha256=digest)))
    except (ValueError, KeyError, AttributeError, TypeError, OSError, ET.ParseError, struct.error,
            zipfile.BadZipFile, RuntimeError, subprocess.SubprocessError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
