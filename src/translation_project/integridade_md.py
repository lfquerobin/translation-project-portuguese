"""Conferência de elementos protegidos em cópias Markdown."""
from .markdown import (
    CODIGO, MARCA_NOTA, REFERENCIA, TITULO, _codigo_blocos, _destino, _rotulo,
    analisar_links, ancoras, visivel,
)
from collections import defaultdict
from html.parser import HTMLParser
from urllib.parse import unquote
import re


class Tags(HTMLParser):
    def __init__(self, inventario):
        super().__init__(convert_charrefs=False)
        self.inventario = inventario
        self.literal = []

    def handle_starttag(self, tag, attrs):
        fixos = tuple((k, v) for k, v in attrs if k not in {"alt", "title", "lang"})
        self.inventario["HTML"].append((tag, fixos))
        if tag in {"code", "pre", "script", "style"}:
            self.literal.append(tag)

    def handle_endtag(self, tag):
        self.inventario["HTML"].append(("/" + tag, ()))
        if self.literal and tag == self.literal[-1]:
            self.literal.pop()

    def handle_data(self, data):
        if self.literal:
            self.inventario["código"].append(data)

    def handle_entityref(self, name):
        self.handle_data("&" + name + ";")

    def handle_charref(self, name):
        self.handle_data("&#" + name + ";")


def inventario(texto):
    registros = defaultdict(list)
    texto = texto.replace("\r\n", "\n").replace("\r", "\n").removeprefix("\ufeff")
    blocos = "".join(_codigo_blocos(texto))
    for linha, mascarada in zip(texto.splitlines(), blocos.splitlines()):
        if linha != mascarada:
            registros["código"].append(linha)
    registros["código"].extend(m[0] for m in CODIGO.finditer(blocos))
    visivel_md = visivel(texto)
    automatico = r"<(?:[A-Za-z][A-Za-z0-9+.-]*:[^<>\s]+|[^<>\s@]+@[^<>\s@]+)>"
    registros["link"].extend(re.findall(automatico, visivel_md))
    tags = Tags(registros)
    tags.feed(re.sub(automatico, "", visivel_md))
    tags.close()
    rotulos = set()
    for linha in visivel_md.splitlines():
        ref = REFERENCIA.match(linha)
        if ref and not ref[1].startswith("^"):
            caminho = _destino(ref[2], 0)
            if caminho and caminho[0] and re.fullmatch(TITULO, ref[2][caminho[1]:]):
                rotulo = _rotulo(ref[1])
                registros["referência"].append((rotulo, caminho[0]))
                rotulos.add(rotulo)
        for nota in MARCA_NOTA.finditer(linha):
            definicao = linha.startswith(":", nota.end()) and not linha[:nota.start()].strip()
            vazia = definicao and not linha[nota.end()+1:].strip()
            registros["nota"].append((nota[1].casefold(), definicao, vazia))
        for match in re.finditer(r"(?<!\\)\[(?!\^)([^\[\]]+)\]\[(?!\^)([^\[\]]*)\]", linha):
            registros["referência"].append(_rotulo(match[2] or match[1]))
    for link in analisar_links(texto, html=True):
        registros["imagem" if link.imagem else "link"].append(link.destino)
    return registros, visivel_md, rotulos


def comparar(original, traduzido):
    """Confere a estrutura sem abrir recursos vinculados."""
    antes, _, _ = inventario(original)
    depois, visivel_md, rotulos = inventario(traduzido)
    problemas = []
    for tipo in sorted(antes.keys() | depois.keys()):
        if antes[tipo] != depois[tipo]:
            indice = next((i for i, par in enumerate(zip(antes[tipo], depois[tipo]))
                          if par[0] != par[1]), min(len(antes[tipo]), len(depois[tipo])))
            problemas.append(f"Markdown com alteração em {tipo}, item {indice + 1}.")
    notas = {chave for chave, definicao, _ in depois["nota"] if not definicao}
    definicoes = [chave for chave, definicao, vazia in depois["nota"] if definicao and not vazia]
    if (notas != set(definicoes) or len(definicoes) != len(set(definicoes))
            or any(vazia for _, _, vazia in depois["nota"])):
        problemas.append("Definição de nota ausente, vazia, repetida ou sem chamada.")
    if any(isinstance(ref, str) and ref not in rotulos for ref in depois["referência"]):
        problemas.append("Referência Markdown sem definição.")
    local = [unquote(url[1:]) for url in depois["link"] if url.startswith("#") and len(url) > 1]
    if local:
        ancoras_locais = ancoras(visivel_md, html=True)
        if any(ancora not in ancoras_locais for ancora in local):
            problemas.append("Âncora Markdown ausente.")
    return problemas
