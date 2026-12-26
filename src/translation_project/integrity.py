"""Verifica segmentos alinhados da fonte e do destino."""
from collections import Counter
import json
import re
import unicodedata as ud

TOKEN = re.compile(r"\{\{\s*[\w.-]+\s*\}\}|\$\{[\w.-]+\}|\{[\w.-]+(?::[^{}\n]*)?\}|"
                   r"%\([^)]+\)[dsf]|%(?:\d+\$)?[dsf]|%\d+\b")
NUMBER = re.compile(r"[+\-−]?\d+(?:[.,]\d+)*")
DATE = re.compile(r"(?<!\d)\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}(?!\d)|\d{1,2}:\d{2}(?::\d{2})?")
UNIT = re.compile(r"(?<=\d)\s*(mg|kg|g|km|cm|mm|m|ml|mL|L|l|°[CF]|kWh|Hz|%)(?![a-zA-Z])")
LABEL = re.compile(r"^\s*(?:[-–—]\s*)?(?:\[([^\]\n]{1,60})\]|([\w .'-]{1,40}):(?=\s|$))")
CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
BIDI = re.compile(r"[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]")


def clean(text):
    return " ".join(ud.normalize("NFC", text).casefold().split())


def visible(text):
    return any(not ch.isspace() and ud.category(ch) not in ("Cf", "Cc") for ch in text)


def numbers(text):
    def value(match):
        token = match.replace("−", "-")
        if token.count(",") + token.count(".") == 1 and len(token.split(",")[-1]) != 3:
            token = token.replace(",", ".")
        return token
    text = "".join(" " if ud.category(c) == "Sc" else c for c in text)
    text = re.sub(r"([+−-])\s+(?=\d)", r"\1", text)
    return Counter(map(value, NUMBER.findall(DATE.sub(" ", text))))


def contains(text, term, mode="auto"):
    text, term = clean(text), clean(term)
    if mode == "literal" or (mode == "auto" and CJK.search(term)):
        return term in text
    return bool(re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)", text))


def load_policy(path):
    if not path:
        return {}
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or set(data) - {"terms", "speakers"}:
        raise ValueError("policy: terms, speakers")
    for key in ("terms", "speakers"):
        entries = data.get(key, {})
        if not isinstance(entries, dict):
            raise ValueError(key)
        for term, entry in entries.items():
            if not term.strip() or not isinstance(entry, dict) or set(entry) - {
                    "forms", "avoid", "match", "context", "voice"}:
                raise ValueError(key)
            if entry.get("match", "auto") not in ("auto", "literal", "word"):
                raise ValueError("match")
            for field in ("forms", "avoid"):
                choices = entry.get(field, [])
                if (not isinstance(choices, list) or (field == "forms" and not choices)
                        or not all(isinstance(s, str) and s.strip() for s in choices)):
                    raise ValueError(field)
            if not all(isinstance(entry.get(k, ""), str) for k in ("voice","context")):
                raise ValueError("context/voice")
    return data


def inspect_pairs(original, target, kind, policy=None):
    policy = policy or {}
    issues = []
    def add(code, error=False, **detail):
        issues.append(dict(segment=i, code=code, error=error, **detail))

    def speaker(text):
        if kind in (".srt", ".vtt"):
            text = re.sub(r"<[^>]*>|\{\\[^}]*\}", "", text)
            label = re.match(r"^\s*[（(]([^）)\n]+)[）)]", text)
            if label:
                return label[1].strip()
        match = LABEL.match(text)
        return (match[1] or match[2]).strip() if match else ""

    labels = {clean(speaker(line)) for line in original}
    prev = None
    for i, (a, b) in enumerate(zip(original, target), 1):
        display = re.sub(r"<[^>]*>|\{\\[^}]*\}", "", b) if kind in (".srt", ".vtt") else b
        if not visible(display):
            add("invisible", True)
        if (Counter(TOKEN.findall(a)) != Counter(TOKEN.findall(b))
                or re.findall(r"%[dsf]", a) != re.findall(r"%[dsf]", b)):
            add("placeholder", True)
        if BIDI.findall(a) != BIDI.findall(b):
            add("direction", True)
        x, y = TOKEN.sub("", a), TOKEN.sub("", b)
        if numbers(x) != numbers(y):
            add("number")
        if DATE.findall(x) != DATE.findall(y):
            add("date_time")
        if Counter(UNIT.findall(x)) != Counter(UNIT.findall(y)):
            add("unit")
        if Counter(c for c in x if ud.category(c) == "Sc") != Counter(c for c in y if ud.category(c) == "Sc"):
            add("currency")
        if kind in (".md", ".markdown"):
            if a.endswith(("  ", "\\")) != b.endswith(("  ", "\\")):
                add("hard_break")
            if any(a.count(k) != b.count(k) for k in ("**", "__", "~~", "*")):
                add("emphasis")
        who, said = speaker(a), speaker(b)
        if who and (kind in (".srt", ".vtt") or who in policy.get("speakers", {})
                    or who.isupper() or len(who) == 1 or a.lstrip().startswith("[")
                    or (said and clean(said) in labels and clean(who) != clean(said))):
            rule = policy.get("speakers", {}).get(who, {})
            if clean(said) not in {clean(s) for s in rule.get("forms", [who])}:
                add("speaker", voice=rule.get("voice",""))
            if any(contains(b, s) for s in rule.get("avoid", [])):
                add("register", voice=rule.get("voice",""))
        if prev and clean(a) != clean(prev[0]) and clean(b) == clean(prev[1]):
            add("duplicate")
        if a.rstrip().endswith(("…", "...", "—")) and not b.rstrip().endswith(("…", "...", "—")):
            add("pause")
        if len(a.split()) >= 10 and len(b.strip()) * 8 < len(a.strip()):
            add("possible_omission")
        for term, entry in policy.get("terms", {}).items():
            mode = entry.get("match","auto")
            if not contains(a, term, mode):
                continue
            info = dict(term=term, context=entry.get("context",""))
            if not any(contains(b, f, mode) for f in entry["forms"]):
                add("term", **info)
            if any(contains(b, f, mode) for f in entry.get("avoid", [])):
                add("sense", **info)
            if (prev and not contains(prev[0], term, mode)
                    and any(contains(prev[1], f, mode) for f in entry["forms"])):
                add("anticipation", previous=i-1, **info)
        prev = a, b
    return issues
