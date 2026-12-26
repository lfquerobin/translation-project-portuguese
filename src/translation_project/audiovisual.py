"""Confere legendas sem alterar o arquivo. Tempos em milissegundos."""

import argparse
from collections import Counter
from dataclasses import dataclass
import html
import json
from pathlib import Path
import re
import unicodedata

PROFILES = {
    "filme": (42, 17, 1000, 7000),
    "serie": (42, 18, 900, 7000),
    "anime": (40, 17, 800, 6500),
}
OVERRIDE = re.compile(r"\{[^{}]*\}")
MARKUP = re.compile(r"</?(?:[bius]|font|ruby|rt|v|c|lang)(?=[. >])[^>]*>|<[\d:.]+>", re.I)


@dataclass
class Cue:
    start: int
    end: int
    text: str
    controls: tuple
    position: str


def millis(value, kind):
    pattern = {
        ".srt": r"(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})",
        ".vtt": r"(?:(\d{2,}):)?([0-5]\d):([0-5]\d)\.(\d{3})",
        ".ass": r"(\d+):([0-5]\d):([0-5]\d)\.(\d{2})",
    }[kind]
    match = re.fullmatch(pattern, value.strip())
    if not match:
        raise ValueError(f"Tempo inválido: {value}")
    h, m, s, f = match.groups("0")
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(f.ljust(3, "0"))


def ass_events(data):
    section = ""
    fields = []
    alignments = {}
    for n, line in enumerate(data.splitlines(), 1):
        if line.startswith("["):
            section = line.strip().lower()
            fields = []
            continue
        key, _, body = line.partition(":")
        if section not in ("[v4+ styles]", "[events]"):
            continue
        if key == "Format":
            fields = [f.strip().lower() for f in body.split(",")]
        elif key == "Style" and section == "[v4+ styles]":
            style = dict(zip(fields, body.strip().split(",")))
            alignments[style.get("name")] = style.get("alignment", "2")
        elif key == "Dialogue" and section == "[events]":
            parts = body.lstrip().split(",", max(0, len(fields) - 1))
            row = dict(zip(fields, parts))
            if (len(parts) != len(fields) or fields[-1:] != ["text"]
                    or not {"start", "end", "style"} <= row.keys()):
                raise ValueError(f"Evento ASS inválido na linha {n}")
            raw = row.pop("text")
            start = millis(row.pop("start"), ".ass")
            end = millis(row.pop("end"), ".ass")
            tags = OVERRIDE.findall(raw)
            if any(re.search(r"\\p[1-9]", t) for t in tags):
                raise ValueError(f"Confira separadamente o desenho ASS na linha {n}")
            alignment = re.findall(r"\\an([1-9])", "".join(tags))
            pos = alignment[-1] if alignment else alignments.get(row["style"], "2")
            text = re.sub(r"\\[Nn]", "\n", OVERRIDE.sub("", raw)).replace(r"\h", " ")
            yield Cue(start, end, text, (row, tags), pos)


def read(path):
    data = path.read_text(encoding="utf-8-sig")
    kind = path.suffix.lower()
    if kind == ".ass":
        cues = list(ass_events(data))
    elif kind in (".srt", ".vtt"):
        blocks = re.split(r"\n[ \t]*\n(?:[ \t]*\n)*", data.strip())
        if kind == ".vtt":
            header = blocks.pop(0)
            if not re.match(r"^WEBVTT(?:\s|$)", header) or "-->" in header:
                raise ValueError("Cabeçalho WebVTT inválido")
        cues = []
        for block in blocks:
            if kind == ".vtt" and re.match(r"^(NOTE|STYLE|REGION)(\s|$)", block):
                continue
            lines = block.splitlines()
            label = lines.pop(0) if lines and "-->" not in lines[0] else ""
            match = lines and re.fullmatch(r"(\S+)\s+-->\s+(\S+)(.*)", lines.pop(0))
            if not match or any("-->" in line for line in lines):
                raise ValueError(f"Bloco inválido {len(cues) + 1}")
            a, b, settings = match.groups()
            raw = "\n".join(lines)
            controls = (label, settings, MARKUP.findall(raw), OVERRIDE.findall(raw))
            text = html.unescape(MARKUP.sub("", OVERRIDE.sub("", raw)))
            yield_pos = re.search(r"\bline:(\S+)", settings)
            cues.append(Cue(millis(a, kind), millis(b, kind), text, controls,
                            yield_pos[1] if yield_pos else "2"))
    else:
        raise ValueError("Forneça .srt, .vtt ou .ass")
    if not cues:
        raise ValueError("Legenda sem eventos")
    return cues


def audit(cues, profile, source=None, **limits):
    width, speed, low, high = PROFILES[profile]
    policy = dict(width=width, cps=speed, min_ms=low, max_ms=high, lines=2)
    policy.update({k: v for k, v in limits.items() if v is not None})
    if min(policy.values()) <= 0 or policy["min_ms"] > policy["max_ms"]:
        raise ValueError("Limites inválidos")
    issues = []

    def add(i, code, value, error=False):
        issues.append(dict(cue=i, start_ms=cues[i-1].start if i else None,
                           code=code, value=value, error=error))

    if source is not None and len(source) != len(cues):
        add(0, "count", len(source), True)
    for i, cue in enumerate(cues, 1):
        duration = cue.end - cue.start
        lines = unicodedata.normalize("NFC", cue.text).split("\n")
        sizes = [sum(unicodedata.category(c) != "Cf" for c in line) for line in lines]
        if not cue.text.strip():
            add(i, "empty", 0, True)
        if duration <= 0:
            add(i, "interval", duration, True)
        else:
            if not policy["min_ms"] <= duration <= policy["max_ms"]:
                add(i, "duration_ms", duration)
            cps = sum(sizes) * 1000 / duration
            if cps > policy["cps"]:
                add(i, "cps", round(cps, 2))
        if len(lines) > policy["lines"]:
            add(i, "lines", len(lines))
        if max(sizes) > policy["width"]:
            add(i, "width", max(sizes))
        if i > 1 and cue.start < cues[i-2].start:
            add(i, "order", i-1)
        if source is not None and i <= len(source):
            ref = source[i-1]
            if (cue.start, cue.end) != (ref.start, ref.end):
                add(i, "timing", [ref.start, ref.end], True)
            if cue.controls != ref.controls or cue.position != ref.position:
                add(i, "controls", i, True)

    active = {}
    for i, cue in sorted(enumerate(cues, 1), key=lambda pair: pair[1].start):
        if cue.end <= cue.start:
            continue
        previous = active.get(cue.position)
        if previous and cue.start < previous[0]:
            add(i, "overlap", previous[1])
        if not previous or previous[0] < cue.end:
            active[cue.position] = (cue.end, i)
    return dict(profile=profile, limits=policy, events=len(cues),
                errors=sum(item["error"] for item in issues),
                counts=Counter(item["code"] for item in issues), issues=issues)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", metavar="arquivo", type=Path)
    parser.add_argument("--perfil", dest="profile", required=True, choices=PROFILES)
    parser.add_argument("--fonte", dest="source", type=Path)
    parser.add_argument("--estrito", dest="strict", action="store_true")
    for name in ("width", "lines", "cps", "min-ms", "max-ms"):
        option = {"width": "largura", "lines": "linhas"}.get(name, name)
        parser.add_argument("--" + option, dest=name.replace("-", "_"), type=int)
    args = vars(parser.parse_args(argv))
    try:
        cues = read(args.pop("file"))
        source = args.pop("source")
        strict = args.pop("strict")
        result = audit(cues, source=read(source) if source else None, **args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(bool(result["issues"] if strict else result["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
