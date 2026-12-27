"""Conservative text-run readers. Never compile or resolve source directives."""
import re


def need(ok, what):
    if not ok:
        raise ValueError(what)


def group(text, start):
    """End of a balanced group including optional macro arguments."""
    pairs = {"{": "}", "[": "]"}
    stack = [pairs[text[start]]]
    i = start+1
    while i < len(text):
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == "{" or c == "[" and stack[-1] == "]":
            stack.append(pairs[c])
        elif c == stack[-1]:
            stack.pop()
            if not stack:
                return i+1
        i += 1
    raise ValueError("unfinished group")


PROSE = set(("title subtitle chapter part section subsection subsubsection paragraph subparagraph "
             "textbf textit textsl emph textrm textsf texttt textsc textnormal underline caption "
             "footnote footnotetext thanks marginpar mbox enquote quote textsuperscript textsubscript").split())
MATH = set(("equation align aligned alignat multline gather displaymath math eqnarray split "
            "verbatim Verbatim lstlisting minted tikzpicture picture filecontents").split())
COMMAND = re.compile(r"\\([a-zA-Z@]+\*?|.)")
FORBIDDEN = re.compile(r"\\(?:write|openout|read|catcode|directlua|immediate|csname|def|edef|gdef|"
                       r"newcommand|renewcommand|providecommand|newenvironment|verb|lstinline)\b")


def latex(text, emit):
    need(not FORBIDDEN.search(text), "unsupported TeX definition or command")
    stack = []
    i = start = depth = 0
    while i < len(text):
        c = text[i]
        if c not in "\\%$&~{}#^_\r\n":
            i += 1
            continue
        emit(start, i, "prose")
        if c == "%":
            while i < len(text) and text[i] not in "\r\n":
                i += 1
        elif c == "$" or text.startswith((r"\(", r"\["), i):
            marker = ("$$" if text.startswith("$$", i) else "$") if c == "$" else text[i:i+2]
            closing = {r"\(": r"\)", r"\[": r"\]"}.get(marker, marker)
            i += len(marker)
            while i < len(text) and not text.startswith(closing, i):
                i += 2 if text[i] == "\\" else 1
            need(i < len(text), "unclosed math")
            i += len(closing)
        elif c == "\\":
            cmd = COMMAND.match(text, i)
            need(cmd, "TeX command")
            name = cmd[1].rstrip("*")
            i = cmd.end()
            if name in ("begin", "end"):
                env = re.compile(r"\{([A-Za-z0-9*@-]+)\}").match(text, i)
                need(env, "environment")
                i, label = env.end(), env[1]
                if name == "end":
                    need(stack and stack.pop() == label, "environment end")
                elif label.rstrip("*") in MATH:
                    token = r"\end{" + label + "}"
                    end = text.find(token, i)
                    need(end >= 0, "environment "+label)
                    i = end+len(token)
                else:
                    stack.append(label)
                    while i < len(text) and text[i] == "[":
                        i = group(text, i)
                    if label in ("tabular", "tabular*", "tabularx", "array", "longtable", "minipage",
                                 "thebibliography", "list", "multicols"):
                        for _ in range(2 if label in ("tabular*", "tabularx", "list") else 1):
                            need(text[i:i+1] == "{", "environment arguments")
                            i = group(text, i)
            else:
                while text[i:i+1] == "[":
                    i = group(text, i)
                if name in ("href", "textcolor", "foreignlanguage", "multicolumn"):
                    for _ in range(2 if name == "multicolumn" else 1):
                        need(text[i:i+1] == "{", "TeX argument")
                        i = group(text, i)
                elif name not in PROSE:
                    # Unknown macro arguments, labels, citations, paths and URLs stay opaque.
                    while True:
                        a = i
                        while a < len(text) and text[a] in " \t":
                            a += 1
                        if text[a:a+1] not in ("{", "["):
                            break
                        i = group(text, a)
                    if name in ("input", "include") and "{" not in text[cmd.end():i]:
                        raise ValueError("use braced includes")
        else:
            depth += int(c == "{") - int(c == "}")
            need(depth >= 0 and c not in "#^_", "unsupported TeX syntax")
            i += 1
        start = i
    emit(start, i, "prose")
    need(not stack and not depth, "unclosed TeX structure")


ASCIICODE = re.compile(
    r"\\.|<<[^>\n]*>>|\[\[[^\n]*?\]\]|\{[^{}\n]*\}|"
    r"(?:https?://|mailto:|link:|image:|xref:|footnote:|pass:|stem:|kbd:|icon:)[^\s\[]*(?:\[[^\]]*\])?|"
    r"(?:https?://)\S+|"+r"\+\+\+.*?\+\+\+|\+[^+]+\+|`[^`]*"+chr(96)+
    r"|[{}\\\[\]*_#|~^+<>`]|&(?:#?\w+);")
DIRECTIVE = re.compile(r"^(?:[a-zA-Z][\w-]*::|:[^:]*:|//|\[|<<<|[.]{1}\s|"
                       r"(?:NOTE|TIP|WARNING|CAUTION|IMPORTANT):\s*$)")
PREFIX = re.compile(r"^(?:=+\s+|[*.-]+\s+|\d+[.)]\s+|[.](?=\S)|"
                    r"(?:NOTE|TIP|WARNING|CAUTION|IMPORTANT):\s+)")


def asciidoc(text, emit):
    pos = 0
    fence = None
    header = 0
    for line in text.splitlines(keepends=True):
        offset = pos
        pos += len(line)
        s = line.rstrip("\r\n")
        if fence:
            if s == fence:
                fence = None
            continue
        if re.fullmatch(r"(?:-{4,}|\.{4,}|\+{4,}|/{4,}|`{3,})", s):
            fence = s
            continue
        if not s:
            header = 0
            continue
        if header and not s.startswith(":"):
            header -= 1
            continue
        if s.startswith("= "):
            header = 2
        if s[0].isspace() or DIRECTIVE.match(s) or re.fullmatch(r"[=|_*'-]+", s):
            continue
        prefix = PREFIX.match(s)
        start = prefix.end() if prefix else 0
        kind = "heading" if s.startswith("=") else "prose"
        for m in ASCIICODE.finditer(s, start):
            emit(offset+start, offset+m.start(), kind)
            start = m.end()
        emit(offset+start, offset+len(s), kind)
    need(not fence, "unclosed AsciiDoc block")


DEST = set(("fonttbl colortbl stylesheet info generator pict object xmlnstbl listtable listoverridetable "
            "fldinst filetbl datastore themedata colorschememapping latentstyles revtbl rsidtbl "
            "nonshppict shppict datafield author annotation atnauthor bkmkstart bkmkend").split())
CONTROL = re.compile(r"\\(?:([a-zA-Z]+)(-?\d+)? ?|'([0-9a-fA-F]{2})|(.))", re.S)


def rtf(raw, add):
    """Decode ANSI and Unicode runs without modifying control words or destinations."""
    text = raw.decode("latin1")
    need(text.startswith(r"{\rtf1") and text.rstrip().endswith("}"), "RTF 1")
    parents = []
    hidden, fallback = False, 1
    i = start = 0
    parts = []

    def flush():
        nonlocal start
        if parts:
            value = "".join(parts).encode("utf-16-le", "surrogatepass").decode("utf-16-le")
            if value.strip() and not hidden:
                add(start, i, value, "prose")
            parts.clear()
        start = i

    while i < len(text):
        char = text[i]
        if char == "\\":
            m = CONTROL.match(text, i)
            need(m, "RTF control")
            word, arg, byte, symbol = m.groups()
            if word == "u":
                need(arg and -32768 <= int(arg) <= 65535, "RTF Unicode")
                parts.append(chr(int(arg) & 65535))
                i = m.end()
                if fallback:
                    skip = re.compile(r"\\'[0-9A-Fa-f]{2}|[^\\{}\r\n]").match(text, i)
                    need(skip, "RTF fallback")
                    i = skip.end()
                continue
            if byte or symbol in ("\\", "{", "}"):
                parts.append(bytes.fromhex(byte).decode("cp1252") if byte else symbol)
                i = m.end()
                continue
            flush()
            need(word not in ("bin", "mac", "pc", "pca", "upr") and
                 (word != "ansicpg" or arg == "1252"), "unsupported RTF encoding or binary")
            if word == "uc":
                need(arg == "1", "RTF requires one fallback character")
                fallback = int(arg)
            if word in DEST or symbol == "*":
                hidden = True
            i = m.end()
        elif char in "{}\r\n":
            flush()
            if char == "{":
                need(i == 0 or parents, "RTF root")
                parents.append((hidden, fallback))
            elif char == "}":
                need(parents, "RTF group")
                hidden, fallback = parents.pop()
            i += 1
        else:
            need(parents, "RTF body")
            end = re.compile(r"[^\\{}\r\n]+").match(text, i).end()
            if not hidden:
                parts.append(raw[i:end].decode("cp1252"))
            i = end
            continue
        start = i
    flush()
    need(not parents, "unclosed RTF group")


def encode_rtf(value):
    units = value.encode("utf-16-le")
    result = []
    for i in range(0, len(units), 2):
        n = int.from_bytes(units[i:i+2], "little", signed=True)
        if n in (92, 123, 125):
            result.append("\\"+chr(n))
        elif 32 <= n <= 126 and (i or not (48 <= n <= 57 or n == 45)):
            result.append(chr(n))
        else:
            result.append("\\u"+str(n)+"?")
    return "".join(result).encode("ascii")


def extract(raw, fmt, add):
    if fmt == "rtf":
        return rtf(raw, add)
    text = raw.decode("utf-8-sig")
    pos = 0
    offset = 3 if raw.startswith(b"\xef\xbb\xbf") else 0

    def emit(a, b, role):
        nonlocal pos, offset
        value = text[a:b]
        if value.strip():
            offset += len(text[pos:a].encode())
            end = offset+len(value.encode())
            add(offset, end, value, role)
            pos, offset = b, end

    (latex if fmt in ("tex", "latex") else asciidoc)(text, emit)
