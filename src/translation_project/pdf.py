"""Leitura opcional de linhas de texto em PDFs locais."""

from hashlib import sha256
from pathlib import Path
import unicodedata


def geometry(width, height, lines):
    """Sinaliza relações espaciais sem alterar a ordem dos segmentos."""
    bands, crossing, footer, bidi, rotated = [], [], [], [], []
    sides = [[], []]
    for index, (x0, y0, x1, y1), direction, text in lines:
        if any(unicodedata.bidirectional(c) in {
                "R", "AL", "AN", "RLE", "RLO", "LRE", "LRO", "PDF", "LRI", "RLI", "FSI", "PDI"
        } for c in text):
            bidi.append(index)
        if abs(direction[1]) > 0.01 or direction[0] < 0:
            rotated.append(index)
            continue
        if y0 >= height * .9:
            footer.append(index)
        if x0 < width / 2 < x1:
            crossing.append(index)
        elif y0 < height * .9:
            sides[int(x0 >= width / 2)].append((y0, y1, index))
        bands.append(((y0 + y1) / 2, x0, x1, index, y1 - y0))

    rows = []
    for cell in sorted(bands):
        if not rows or cell[0] - rows[-1][0][0] > min(cell[4], rows[-1][0][4]) * .4:
            rows.append([])
        rows[-1].append(cell)

    aligned, reversed_rows, grids = [], [], []
    previous = None
    for row in rows:
        row.sort(key=lambda c: c[1])
        if len(row) < 2 or any(a[2] > b[1] + 1 for a, b in zip(row, row[1:])):
            previous = None
            continue
        ids = [cell[3] for cell in row]
        aligned.append(ids)
        if ids != sorted(ids):
            reversed_rows.append(ids)
        # Linhas com inícios ou centros alinhados podem indicar tabela ou créditos.
        if (previous and len(row) == len(previous)
                and row[0][0] - previous[0][0] <= 2.5 * max(row[0][4], previous[0][4])
                and all(min(abs(a[1] - b[1]), abs(a[1] + a[2] - b[1] - b[2]) / 2)
                        <= width * .025 for a, b in zip(previous, row))):
            grids.append([[a[3], b[3]] for a, b in zip(previous, row)])
        previous = row

    columns = []
    if all(len(side) >= 2 for side in sides):
        top = max(min(y for y, _, _ in side) for side in sides)
        bottom = min(max(y for _, y, _ in side) for side in sides)
        if top < bottom:
            columns = [[i for y0, y1, i in sorted(side) if y0 < bottom and y1 > top]
                       for side in sides]
    hints = dict(aligned_rows=aligned, column_pairs=grids, order_checks=reversed_rows,
                 columns=columns, crossing=crossing if aligned or columns else [],
                 footer=footer, bidi=bidi, rotated=rotated)
    return {key: values for key, values in hints.items() if values}


def extrair(path):
    try:
        import pymupdf
    except ImportError as erro:
        raise ValueError("PDF requer PyMuPDF opcional. Consulte docs/pdf.md.") from erro
    caminho = Path(path)
    if caminho.suffix.lower() != ".pdf" or caminho.stat().st_size > 64 << 20:
        raise ValueError("Informe um PDF de até 64 MiB.")
    dados = caminho.read_bytes()
    if not dados.startswith(b"%PDF-"):
        raise ValueError("Cabeçalho de PDF inválido.")
    with pymupdf.open(stream=dados, filetype="pdf") as documento:
        if (not documento.is_pdf or documento.needs_pass or documento.is_encrypted
                or not 0 < len(documento) <= 1000):
            raise ValueError("Informe um PDF sem proteção com 1 a 1000 páginas.")
        linhas = []
        revisao = []
        geometria = []
        for pagina in documento:
            numero = pagina.number + 1
            inicio = len(linhas)
            esquerda, direita = [], []
            posicoes = []
            meio = pagina.cropbox.width / 2
            blocos = pagina.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT, sort=True)["blocks"]
            for bloco in blocos:
                for linha in bloco.get("lines", []):
                    texto = "".join(parte["text"] for parte in linha["spans"])
                    if texto.strip():
                        if "\ufffd" in texto:
                            raise ValueError(f"Texto ilegível na página {numero}.")
                        linhas.append(dict(id=len(linhas) + 1, page=numero, source=texto, target=None))
                        posicoes.append((len(linhas), linha["bbox"], linha["dir"], texto))
                        # Coordenadas da página sem rotação. Preserve a sequência do extrator.
                        if linha["bbox"][2] <= meio:
                            esquerda.append(len(linhas))
                        elif linha["bbox"][0] >= meio:
                            direita.append(len(linhas))
            if len(linhas) == inicio:
                raise ValueError(f"Página {numero} sem texto legível. Confira se há digitalizações.")
            if esquerda and direita:
                revisao.append(dict(page=numero, left=esquerda, right=direita))
            sinais = geometry(pagina.cropbox.width, pagina.cropbox.height, posicoes)
            if sinais:
                geometria.append(dict(page=numero, **sinais))
        plano = dict(format="pdf", sha256=sha256(dados).hexdigest(), pages=len(documento), segments=linhas)
        if revisao:
            plano["layout_review"] = revisao
        if geometria:
            plano["geometry_review"] = geometria
        return plano
