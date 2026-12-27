"""Bilingual field definitions for setup_preferences.resolve. No project I/O."""
KINDS = "manga comic webtoon image prose light_novel web_novel novel story poetry play essay illustrated document subtitles dialogue game visual_novel screenplay custom"
VISUAL = frozenset("manga comic webtoon image illustrated".split())
PROFILES = KINDS.split() + ["faithful", "natural", "editorial"]
FORMATS = "chat md txt docx pdf epub cbz png zip html srt vtt ass odt rtf pptx xlsx csv tsv json xlf xliff po tmx tbx rpy ink yarn twee tw fdx fountain ssa ttml dfxp imsc psd ora svg idml fb2 tex latex adoc asciidoc ods odp"
FIELDS = {}


def field(key, pt, en, values="", default=None, level="advanced"):
    FIELDS[key] = (pt, en, values.split(), default, level)


field("kind", "Que tipo de obra vamos traduzir?", "What kind of work are we translating?", KINDS, level="quick")
field("source_language", "Qual é o idioma da fonte de trabalho?", "What is the working source language?", level="quick")
field("target_language", "Para qual idioma e variante?", "Which target language and variety?", level="quick")
field("delivery", "Como você quer receber a tradução?", "How should the translation be presented?",
      "text document localized original both", level="quick")
field("formats", "Quais formatos deseja receber?", "Which output formats do you need?", FORMATS, level="quick")
field("style", "Qual abordagem prefere para o texto?", "Which approach should guide the prose?",
      "natural faithful literary concise editorial", "natural", "guided")
field("register", "Que registro deve predominar?", "Which register should predominate?",
      "source formal informal neutral period", "source", "guided")
field("dialogue", "Como marcar as falas?", "How should dialogue be marked?",
      "source dash quotes script balloons", "source", "guided")
field("names", "Como tratar os nomes próprios?", "How should proper names be handled?",
      "preserve transliterate established adapt", "preserve", "guided")
field("honorifics", "O que fazer com os honoríficos?", "How should honorifics be treated?",
      "preserve adapt contextual", "contextual", "guided")
field("cultural", "Como tratar referências culturais?", "How should cultural references be treated?",
      "preserve contextual adapt", "preserve")
field("notes", "Onde devem aparecer as notas explicativas?", "Where should explanatory notes appear?",
      "source none inline footnotes endnotes separate", "source", "guided")
field("units", "Como organizar as unidades de trabalho?", "How should the work be divided?",
      "chapter volume scene page section poem episode file excerpt", "chapter", "guided")
field("reading_order", "Qual é a ordem de leitura dos quadros?", "What is the panel reading order?",
      "rtl ltr vertical source", "source", "guided")
field("sfx", "Como tratar as onomatopeias na arte?", "How should sound effects in the artwork be treated?",
      "replace inline preserve selective", "selective", "guided")
field("scenario", "Como tratar placas e inscrições do cenário?", "How should signs and background lettering be treated?",
      "replace inline preserve selective", "selective", "guided")
field("restoration", "Quanta intervenção é permitida na arte?", "How much artwork restoration is allowed?",
      "none conservative structural manual", "conservative", "guided")
field("lettering", "Que estilo de letreiramento prefere?", "What lettering style do you prefer?",
      "source adaptive uniform", "adaptive", "guided")
field("fonts", "Que fontes usar no letreiramento?", "Which fonts should be used?",
      "system licensed supplied", "system")
field("layers", "Precisa das camadas editáveis?", "Do you need editable layers?",
      "flat editable both", "flat")
field("resolution", "Qual resolução preservar na entrega?", "Which output resolution is needed?",
      "original screen print", "original")
field("layout", "Como tratar a diagramação?", "How should layout be treated?",
      "source reflow fixed simple", "source", "guided")
field("verse", "O que priorizar na poesia?", "What should take precedence in verse?",
      "meaning meter rhyme free balanced", "balanced", "guided")
field("timing", "Como tratar os tempos das legendas?", "How should subtitle timing be handled?",
      "preserve adjust transcript", "preserve", "guided")
field("glossary", "Qual política usar para o glossário?", "How should glossary entries be managed?",
      "maintain existing propose", "maintain")
field("review", "Como complementar a revisão final obrigatória?", "What should supplement the mandatory final review?",
      "final comparative independent hybrid", "final", "guided")
field("review_intensity", "Qual a intensidade das duas leituras?", "How thorough should both readings be?",
      "focused standard strict", "standard", "quick")
field("post_edit", "Como conferir o texto consolidado?", "How should the consolidated text be checked?",
      "standard v6 v7 v8 v9 v10 v11 v12 v11plus v11c", level="guided")
field("translator", "Quem redige?", "Who drafts the translation?", level="quick")
field("semantic_reviewer", "Quem confere o sentido?", "Who checks meaning?", level="quick")
field("literary_reviewer", "Quem confere voz e ritmo?", "Who checks voice and rhythm?", level="quick")
field("approval", "Quando quer aprovar a entrega?", "When would you like to approve the work?",
      "unit volume milestones final", "unit")
field("agents", "Como distribuir o trabalho entre agentes?", "How should work be shared between agents?",
      "single assisted parallel", "single")
field("reports", "Qual relatório deve acompanhar a tradução?", "What report should accompany the translation?",
      "none brief detailed", "brief")
field("versioning", "Como separar as versões?", "How should versions be organized?",
      "numbered dated git", "numbered")
field("naming", "Como nomear os arquivos de saída?", "How should output files be named?",
      "source numbered title custom", "numbered")
field("game_limit", "Quantos caracteres por linha de jogo? Use 0 para não limitar.",
      "How many characters per game line? Use 0 for unlimited.", default="0", level="guided")
field("naming_pattern", "Qual modelo de nome deseja usar?", "Which file name pattern should be used?")
field("font_family", "Qual família de fontes está disponível?", "Which font family is available?")
field("source", "Qual é a fonte ou edição de referência?", "Which source or edition should be used?")

PRESETS = {
    "screenplay": dict(units="scene", dialogue="script", layout="source"),
    "game": dict(units="scene", dialogue="script", layout="source"),
    "visual_novel": dict(units="scene", dialogue="script", layout="source"),
    "manga": dict(reading_order="rtl", dialogue="balloons", sfx="replace", layout="fixed"),
    "comic": dict(reading_order="ltr", dialogue="balloons", layout="fixed"),
    "webtoon": dict(reading_order="vertical", dialogue="balloons", units="episode", layout="fixed"),
    "image": dict(units="page", layout="fixed"),
    "light_novel": dict(honorifics="preserve", style="literary"),
    "web_novel": dict(units="chapter"),
    "novel": dict(style="literary"),
    "story": dict(units="file", style="literary"),
    "poetry": dict(units="poem", style="literary"),
    "play": dict(units="scene", dialogue="script"),
    "essay": dict(units="section", register="source"),
    "illustrated": dict(units="page", layout="fixed"),
    "document": dict(units="file", layout="source"),
    "subtitles": dict(units="file", style="concise"),
    "dialogue": dict(units="scene", dialogue="script"),
    "faithful": dict(style="faithful"),
    "natural": dict(style="natural"),
    "editorial": dict(style="editorial", review="comparative", reports="detailed"),
}

# Stable machine values are independent of the language used in the interview.
LABELS = {
    "screenplay": ("Roteiro", "Screenplay"),
    "game": ("Jogo", "Game"), "visual_novel": ("Visual novel", "Visual novel"),
    "prose": ("Prosa", "Prose"), "light_novel": ("Light novel", "Light novel"),
    "web_novel": ("Web novel", "Web novel"), "novel": ("Romance", "Novel"),
    "story": ("Conto", "Short story"), "poetry": ("Poesia", "Poetry"),
    "play": ("Teatro", "Play"), "essay": ("Ensaio", "Essay"),
    "illustrated": ("Obra ilustrada", "Illustrated work"), "document": ("Documento", "Document"),
    "subtitles": ("Legendas", "Subtitles"), "custom": ("Personalizado", "Custom"),
    "dialogue": ("Diálogo", "Dialogue"), "image": ("Imagem", "Image"),
    "comic": ("Quadrinhos", "Comic"), "manga": ("Mangá", "Manga"),
    "text": ("Texto", "Text"), "localized": ("Páginas traduzidas", "Localized pages"),
    "original": ("Original", "Original"), "both": ("Ambos", "Both"),
    "source": ("Como na fonte", "Follow the source"), "faithful": ("Próximo da fonte", "Close to source"),
    "literary": ("Literário", "Literary"), "concise": ("Conciso", "Concise"),
    "neutral": ("Neutro", "Neutral"), "period": ("De época", "Period"),
    "dash": ("Travessão", "Dash"), "quotes": ("Aspas", "Quotation marks"),
    "script": ("Roteiro", "Script"), "balloons": ("Balões", "Balloons"),
    "preserve": ("Preservar", "Preserve"), "adapt": ("Adaptar", "Adapt"),
    "established": ("Forma consagrada", "Established form"), "transliterate": ("Transliterar", "Transliterate"),
    "none": ("Nenhum", "None"), "inline": ("Junto ao original", "Alongside the original"),
    "footnotes": ("Rodapé", "Footnotes"), "endnotes": ("Fim do texto", "Endnotes"),
    "separate": ("À parte", "Separate"), "chapter": ("Capítulo", "Chapter"),
    "volume": ("Volume", "Volume"), "page": ("Página", "Page"), "scene": ("Cena", "Scene"),
    "section": ("Seção", "Section"), "episode": ("Episódio", "Episode"),
    "poem": ("Poema", "Poem"), "file": ("Arquivo", "File"), "excerpt": ("Trecho", "Excerpt"),
    "rtl": ("Direita para esquerda", "Right to left"), "ltr": ("Esquerda para direita", "Left to right"),
    "replace": ("Substituir", "Replace"), "selective": ("Caso a caso", "Case by case"),
    "conservative": ("Conservadora", "Conservative"), "structural": ("Estrutural", "Structural"),
    "adaptive": ("Adaptativo", "Adaptive"), "uniform": ("Uniforme", "Uniform"),
    "system": ("Do sistema", "System"), "licensed": ("Licenciadas", "Licensed"),
    "supplied": ("Fornecidas", "Supplied"), "flat": ("Achatadas", "Flattened"),
    "editable": ("Editáveis", "Editable"), "screen": ("Tela", "Screen"), "print": ("Impressão", "Print"),
    "reflow": ("Texto fluido", "Reflow"), "fixed": ("Fixa", "Fixed"), "simple": ("Simples", "Simple"),
    "meaning": ("Sentido", "Meaning"), "meter": ("Métrica", "Meter"), "rhyme": ("Rima", "Rhyme"),
    "free": ("Verso livre", "Free verse"), "balanced": ("Equilíbrio", "Balanced"),
    "adjust": ("Ajustar", "Adjust"), "transcript": ("Transcrição", "Transcript"),
    "maintain": ("Manter atualizado", "Maintain"), "existing": ("Usar o existente", "Use existing"),
    "propose": ("Propor entradas", "Propose entries"), "comparative": ("Comparativa", "Comparative"),
    "v11c": ("V11c com implícitos e continuidade em cinco conferências", "V11c with implication and continuity in five checks"),
    "v11plus": ("V11plus com recorrências narrativas e riscos", "V11plus with narrative recurrences and risks"),
    "v12": ("V12 com revisão seletiva por risco", "V12 with risk-based review"),
    "v11": ("V11 com conferência semântica final", "V11 with final semantic checks"),
    "v10": ("V10 com revisão por ganho de qualidade", "V10 with quality-driven review"),
    "v9": ("V9 com intervenção conservadora", "V9 with conservative editing"),
    "v8": ("V8 com revisão por modalidade e nuance", "V8 with medium and nuance checks"),
    "v7": ("V7 com cotejo, oralidade e fluidez", "V7 with source, speech and flow checks"),
    "v6": ("V6 com cotejo final", "V6 with final source check"),
    "hybrid": ("V4 híbrida", "V4 hybrid"),
    "standard": ("Padrão", "Standard"),
    "focused": ("Focada", "Focused"), "strict": ("Rigorosa", "Strict"),
    "independent": ("Independente", "Independent"), "unit": ("Unidade", "Unit"),
    "milestones": ("Marcos", "Milestones"), "single": ("Um agente", "Single agent"),
    "assisted": ("Com assistência", "Assisted"), "parallel": ("Em paralelo", "Parallel"),
    "brief": ("Breve", "Brief"), "detailed": ("Detalhado", "Detailed"),
    "numbered": ("Numerada", "Numbered"), "dated": ("Por data", "Dated"), "title": ("Título", "Title"),
}
if __name__ == "__main__":
    import argparse
    argparse.ArgumentParser(description=__doc__).parse_args()

TITLES = {
    "game_limit": ("Caracteres por linha do jogo", "Game line limit"),
    "kind": ("Tipo de obra", "Work type"),
    "source_language": ("Idioma de partida", "Source language"),
    "target_language": ("Idioma de destino", "Target language"),
    "delivery": ("Apresentação", "Presentation"),
    "formats": ("Formatos", "Formats"),
    "style": ("Estilo", "Style"),
    "register": ("Registro", "Register"),
    "dialogue": ("Marcação de falas", "Dialogue punctuation"),
    "names": ("Nomes", "Names"),
    "honorifics": ("Honoríficos", "Honorifics"),
    "cultural": ("Referências culturais", "Cultural references"),
    "notes": ("Notas", "Notes"),
    "units": ("Unidade de trabalho", "Work unit"),
    "reading_order": ("Leitura", "Reading order"),
    "sfx": ("Onomatopeias", "Sound effects"),
    "scenario": ("Inscrições do cenário", "Background lettering"),
    "restoration": ("Restauração", "Restoration"),
    "lettering": ("Letreiramento", "Lettering"),
    "fonts": ("Fontes", "Fonts"),
    "layers": ("Camadas", "Layers"),
    "resolution": ("Resolução", "Resolution"),
    "layout": ("Diagramação", "Layout"),
    "verse": ("Prioridade nos versos", "Verse priority"),
    "timing": ("Tempos das legendas", "Subtitle timing"),
    "glossary": ("Glossário", "Glossary"),
    "review_intensity": ("Intensidade", "Intensity"),
    "post_edit": ("Conferência após a edição", "Post-edit checks"),
    "translator": ("Redação", "Translator"),
    "semantic_reviewer": ("Sentido", "Semantic reviewer"),
    "literary_reviewer": ("Leitura literária", "Literary reviewer"),
    "review": ("Revisão", "Review"),
    "approval": ("Aprovação", "Approval"),
    "agents": ("Agentes", "Agents"),
    "reports": ("Relatórios", "Reports"),
    "versioning": ("Versões", "Versions"),
    "naming": ("Nome dos arquivos", "File names"),
    "naming_pattern": ("Modelo de nome", "Name pattern"),
    "font_family": ("Família tipográfica", "Font family"),
    "source": ("Fonte consultada", "Working source")
}
LABELS.update({
    "project": ("Projeto", "Project"), "task": ("Tarefa", "Task"),
    "chat": ("Conversa", "Chat"), "md": ("Markdown", "Markdown"),
    "git": ("Git", "Git"), "contextual": ("Conforme o contexto", "Contextual"),
    "natural": ("Natural", "Natural"), "editorial": ("Editorial", "Editorial"),
    "webtoon": ("Webtoon", "Webtoon"), "formal": ("Formal", "Formal"),
    "informal": ("Informal", "Informal"), "manual": ("Manual", "Manual"),
    "vertical": ("Vertical", "Vertical"), "final": ("Final", "Final"),
})

# Optional decisions only appear in the detailed interview.
for key, pt, en, label_pt, label_en, choices in (
    ("author","Quem assina a obra?","Who wrote this work?","Autoria","Author",""),
    ("audience","Para quem é esta edição?","Who is this edition for?","Público","Audience",""),
    ("script","Qual sistema de escrita usar?","Which writing system should be used?","Escrita","Script",""),
    ("relay","Qual fonte intermediária foi autorizada?","Which relay source is authorized?","Apoio","Relay source",""),
    ("titles","Como tratar títulos e técnicas?","How should titles and techniques be rendered?","Títulos e técnicas","Titles and techniques","preserve established transliterate adapt"),
    ("thoughts","Como marcar pensamentos?","How should thoughts be marked?","Pensamentos","Thoughts","source quotes italics"),
    ("paragraphs","Como dividir os parágrafos?","How should paragraphs be divided?","Parágrafos","Paragraphs","source reflow"),
    ("headers","Que cabeçalho e créditos usar?","What header and credits should be used?","Cabeçalho e créditos","Header and credits",""),
    ("illustrations","Como posicionar as ilustrações?","Where should illustrations appear?","Ilustrações","Illustrations","source separate"),
    ("uncertain_art","Como tratar uma inscrição que cruza a arte?","What if an inscription overlaps artwork?","Arte incerta","Uncertain artwork","preserve ask review"),
    ("repository","Como acompanhar o projeto?","Where should work be tracked?","Repositório","Repository","local existing proposed"),
    ("questions","Quando discutir dúvidas editoriais?","When should editorial questions be discussed?","Dúvidas","Questions","unit milestones ask"),
):
    field(key,pt,en,choices)
    TITLES[key]=(label_pt,label_en)
LABELS.update({"italics":("Itálico","Italics"),"ask":("Perguntar","Ask"),
               "review":("Revisar a região","Review the region"),"local":("Local","Local"),
               "proposed":("Propor repositório","Propose a repository")})

def review_preset(request, project, values, selected, roles, tr):
    """Expand shortcuts into existing settings. Never infer a migration."""
    labels = {
        "balanced": tr("⭐ Equilibrado — recomendado", "⭐ Balanced — recommended"),
        "implicit": tr("Fidelidade ao implícito", "Preserve implicit meaning"),
        "custom": tr("Personalizado", "Custom"),
    }
    menu = dict(key="review_profile", options=list(labels), labels=labels, suggestion="custom")
    # The novel adapter may supply an empty configuration before the first save.
    fresh = set(project) <= {"convencoes"} and project.get("convencoes", {}) in ({}, {"configuracao": {}})
    manual = {"review", "post_edit", "agents"}
    auto = fresh and request.get("scope", "project") == "project" and not (
        manual.intersection(values) or "review" in selected)
    name = request.get("review_profile", "balanced" if auto else "custom")
    if not isinstance(name, str) or name not in labels:
        raise ValueError("review_profile")
    if name == "custom":
        if "review_profile" not in request and values.get("review") == "hybrid":
            menu["suggestion"] = {"v11plus": "balanced", "v11c": "implicit"}.get(
                values.get("post_edit"), "custom")
        return menu, {}
    menu["suggestion"] = name
    fixed = dict(review="hybrid", agents="parallel",
                 post_edit="v11plus" if name == "balanced" else "v11c")
    for key, value in fixed.items():
        if request.get("answers", {}).get(key, value) != value:
            raise ValueError("review_profile / " + key)
    selected.update(fixed)
    selected.update(zip(roles, ("translator", "meaning", "literary")))
    return menu, fixed


def filter_formats(options, kind, game, output):
    timed = "srt ass vtt ssa ttml imsc dfxp".split()
    if kind not in ("screenplay", "play", "document"):
        options = [v for v in options if v not in ("fdx", "fountain")]
    if kind and kind != "subtitles":
        options = [v for v in options if v not in timed]
    scripts = "rpy ink yarn twee tw".split()
    if not game or output != "document":
        options = [v for v in options if v not in scripts]
    elif game:
        options = scripts + "json csv tsv xlsx po xlf xliff tmx tbx".split()
    return options, timed
