"""Bilingual light novel questionnaire. Stars mark current choices."""

CATALOG = {
    '1.1': ('Abordagem editorial', 'Editorial approach', 'C', [
        ('Próxima à estrutura do original', 'Stay close to the structure of the original'),
        ('Natural e fluida', 'Use natural, flowing prose'),
        ('Literária, preservando voz, ritmo e intenção', 'Use a literary style that preserves voice, rhythm and intent'),
        ('Personalizada', 'Custom'),
    ]),
    '1.2': ('Registro linguístico', 'Language register', 'A', [
        ('Acompanhar o registro de cada personagem e narrador', 'Follow each character’s and narrator’s register'),
        ('Predominantemente formal', 'Mostly formal'),
        ('Predominantemente informal', 'Mostly informal'),
        ('Neutro', 'Neutral'),
    ]),
    '1.3': ('Expressões idiomáticas', 'Idioms', 'B', [
        ('Preservar literalmente quando compreensíveis', 'Keep the literal wording when understandable'),
        ('Adaptar conforme o contexto', 'Adapt to context'),
        ('Utilizar equivalentes brasileiros sempre que possível', 'Use Brazilian equivalents whenever possible'),
    ]),
    '2.1': ('Honoríficos japoneses', 'Japanese honorifics', 'A', [
        ('Preservar todos', 'Keep all honorifics'),
        ('Adaptar para equivalentes em português', 'Adapt to Portuguese equivalents'),
        ('Avaliar individualmente', 'Decide case by case'),
    ]),
    '2.2': ('Ordem dos nomes japoneses', 'Japanese name order', 'A', [
        ('Preservar a ordem original', 'Keep the original order'),
        ('Utilizar a ordem ocidental', 'Use Western order'),
        ('Seguir a publicação oficial brasileira', 'Follow the official Brazilian edition'),
    ]),
    '2.3': ('Nomes próprios', 'Proper names', 'A', [
        ('Preservar as grafias estabelecidas', 'Keep established spellings'),
        ('Romanizar diretamente do japonês', 'Romanize directly from Japanese'),
        ('Seguir a tradução inglesa', 'Follow the English translation'),
        ('Seguir a publicação oficial brasileira', 'Follow the official Brazilian edition'),
    ]),
    '2.4': ('Técnicas, habilidades, títulos e organizações', 'Techniques, abilities, titles and organizations', 'A', [
        ('Traduzir quando houver significado relevante', 'Translate names with relevant meanings'),
        ('Preservar os nomes originais', 'Keep the original names'),
        ('Seguir a terminologia oficial brasileira', 'Follow official Brazilian terminology'),
        ('Avaliar individualmente', 'Decide case by case'),
    ]),
    '2.5': ('Referências culturais', 'Cultural references', 'A', [
        ('Preservar', 'Preserve them'),
        ('Adaptar quando necessário', 'Adapt when necessary'),
        ('Localizar para o público brasileiro', 'Localize for Brazilian readers'),
    ]),
    '2.6': ('Notas do tradutor', 'Translator’s notes', 'A', [
        ('Somente as existentes na fonte', 'Keep only notes already in the source'),
        ('Adicionar quando essenciais à compreensão', 'Add notes when essential for understanding'),
        ('Adicionar explicações culturais detalhadas', 'Add detailed cultural explanations'),
        ('Não incluir notas adicionais', 'Do not add any notes'),
    ]),
    '3.1': ('Representação dos diálogos', 'Dialogue formatting', 'C', [
        ('Travessões — padrão editorial brasileiro', 'Em dashes — Brazilian publishing convention'),
        ('Aspas duplas “ ”', 'Double quotation marks “ ”'),
        ('Colchetes japoneses 「 」', 'Japanese corner brackets 「 」'),
        ('Identificação do falante, como Subaru: [Fala]', 'Speaker labels, such as Subaru: [Dialogue]'),
        ('Personalizada', 'Custom'),
    ]),
    '3.2': ('Pensamentos internos', 'Internal thoughts', 'A', [
        ('Preservar a representação original', 'Keep the original formatting'),
        ('Itálico', 'Italics'),
        ('Aspas', 'Quotation marks'),
        ('Personalizada', 'Custom'),
    ]),
    '3.3': ('Onomatopeias textuais', 'Sound effects in prose', 'A', [
        ('Traduzir para equivalentes naturais em português', 'Translate into natural Portuguese equivalents'),
        ('Romanizar', 'Romanize'),
        ('Preservar em japonês', 'Keep in Japanese'),
        ('Avaliar individualmente', 'Decide case by case'),
    ]),
    '3.4': ('Interjeições e vícios de linguagem', 'Interjections and speech habits', 'A', [
        ('Preservar as características individuais', 'Preserve individual traits'),
        ('Adaptar para expressões naturais brasileiras', 'Adapt to natural Brazilian expressions'),
        ('Definir regras específicas por personagem', 'Set rules for individual characters'),
    ]),
    '4.1': ('Divisão de parágrafos', 'Paragraph breaks', 'A', [
        ('Preservar a divisão original', 'Keep the original breaks'),
        ('Ajustar quando necessário para a fluidez', 'Adjust when necessary for flow'),
        ('Seguir a divisão da tradução inglesa', 'Follow the English translation'),
    ]),
    '4.2': ('Títulos dos capítulos', 'Chapter titles', 'A', [
        ('Traduzir diretamente do japonês', 'Translate directly from Japanese'),
        ('Utilizar a tradução inglesa como referência principal', 'Use the English translation as the main reference'),
        ('Apresentar título traduzido e original', 'Show both the translated and original titles'),
    ]),
    '4.3': ('Cabeçalho dos arquivos', 'File headers', 'B', [
        ('Somente título do capítulo', 'Chapter title only'),
        ('Volume, número e título do capítulo', 'Volume, chapter number and title'),
        ('Cabeçalho completo com fontes e créditos', 'Full header with sources and credits'),
        ('Personalizado', 'Custom'),
    ]),
    '4.4': ('Nomenclatura dos arquivos', 'File naming', 'B', [
        ('01.md', '01.md'),
        ('01 - Título do capítulo.md', '01 - Chapter title.md'),
        ('V01-C01.md', 'V01-C01.md'),
        ('Personalizada', 'Custom'),
    ]),
    '5.1': ('Posicionamento das ilustrações', 'Illustration placement', 'A', [
        ('Preservar a posição original', 'Keep the original placement'),
        ('Agrupar no início do volume', 'Group at the start of the volume'),
        ('Agrupar no final do volume', 'Group at the end of the volume'),
        ('Manter em uma pasta separada', 'Keep in a separate folder'),
    ]),
    '5.2': ('Textos presentes nas ilustrações', 'Text in illustrations', 'B', [
        ('Preservar a imagem original', 'Keep the original image'),
        ('Traduzir diretamente na arte', 'Translate directly in the artwork'),
        ('Apresentar a tradução abaixo da imagem', 'Place the translation below the image'),
        ('Avaliar individualmente', 'Decide case by case'),
    ]),
    '5.3': ('Restauração visual', 'Visual restoration', 'B', [
        ('Conservadora', 'Conservative'),
        ('Estrutural, com reconstrução localizada', 'Structural, with localized reconstruction'),
        ('Solicitar aprovação para cada intervenção complexa', 'Ask for approval for each complex intervention'),
        ('Não realizar intervenções', 'Do not alter the artwork'),
    ]),
    '6.1': ('Divergências entre japonês e inglês', 'Differences between Japanese and English', 'A', [
        ('Priorizar o japonês e investigar divergências relevantes', 'Prioritize Japanese and investigate significant differences'),
        ('Solicitar minha decisão em divergências relevantes', 'Ask me to decide on significant differences'),
        ('Registrar todas as divergências em relatório separado', 'Record all differences in a separate report'),
    ]),
    '6.2': ('Terminologia previamente estabelecida', 'Established terminology', 'A', [
        ('Construir um glossário próprio', 'Build a dedicated glossary'),
        ('Importar um glossário existente', 'Import an existing glossary'),
        ('Consultar terminologia oficial como referência', 'Consult official terminology as a reference'),
        ('Combinar referências autorizadas', 'Combine authorized references'),
    ]),
    '6.3': ('Informações ambíguas', 'Ambiguous information', 'A', [
        ('Preservar ambiguidades intencionais', 'Preserve intentional ambiguities'),
        ('Consultar o usuário quando a interpretação afetar o sentido', 'Consult the user when interpretation affects meaning'),
        ('Registrar interpretações alternativas separadamente', 'Record alternative interpretations separately'),
    ]),
    '7.1': ('Participação de agentes', 'Agent involvement', 'D', [
        ('Um único agente', 'Use a single agent'),
        ('Agentes auxiliares especializados', 'Use specialized support agents'),
        ('Traduções independentes com comparação editorial', 'Compare independent translations in an editorial review'),
        ('Utilizar agentes conforme a complexidade', 'Use agents according to task complexity'),
    ]),
    '7.2': ('Aprovação do usuário', 'User approval', 'A', [
        ('Após cada capítulo', 'After each chapter'),
        ('Após cada volume', 'After each volume'),
        ('Somente em decisões importantes', 'Only for important decisions'),
        ('Avançar automaticamente após as verificações obrigatórias', 'Continue automatically after mandatory checks'),
    ]),
    '7.3': ('Relatórios de tradução', 'Translation reports', 'B', [
        ('Somente o texto traduzido', 'Translated text only'),
        ('Resumo breve das principais decisões', 'Brief summary of key decisions'),
        ('Relatório editorial detalhado', 'Detailed editorial report'),
        ('Comparativo entre original e tradução', 'Comparison of source and translation'),
    ]),
    '7.4': ('Dúvidas durante a tradução', 'Questions during translation', 'B', [
        ('Perguntar sempre', 'Always ask'),
        ('Perguntar somente quando afetarem significativamente o resultado', 'Ask only when the answer significantly affects the result'),
        ('Resolver autonomamente quando houver evidência suficiente e registrar a decisão', 'Decide independently when there is sufficient evidence and record the decision'),
    ]),
    '8.1': ('Glossário', 'Glossary', 'A', [
        ('Atualização automática', 'Update automatically'),
        ('Aprovação de novos termos pelo usuário', 'Ask the user to approve new terms'),
        ('Manutenção de um glossário fornecido', 'Maintain a supplied glossary'),
    ]),
    '8.2': ('Registro de decisões editoriais', 'Editorial decision log', 'A', [
        ('Registrar todas as decisões relevantes', 'Record all relevant decisions'),
        ('Registrar somente exceções', 'Record only exceptions'),
        ('Relatório completo por capítulo', 'Full report for each chapter'),
    ]),
    '8.3': ('Versionamento local', 'Local versioning', 'A', [
        ('Manter versões numeradas', 'Keep numbered versions'),
        ('Manter versões por data', 'Keep dated versions'),
        ('Manter somente a versão atual e histórico de alterações', 'Keep only the current version and a change log'),
    ]),
    '8.4': ('Memória de tradução', 'Translation memory', 'A', [
        ('Recuperar contexto anterior relevante automaticamente', 'Retrieve relevant earlier context automatically'),
        ('Utilizar apenas registros explicitamente selecionados', 'Use only explicitly selected records'),
        ('Solicitar autorização antes de consultar material anterior adicional', 'Ask for permission before consulting additional earlier material'),
    ]),
}

DETAILS = {"1.1": {"D"}, "3.1": {"E"}, "3.2": {"D"}, "4.3": {"D"}, "4.4": {"D"}}


def menu(choices=None, lang="pt"):
    """Return the complete Markdown questionnaire with one selected letter per item."""
    if lang not in ("pt", "en"):
        raise ValueError("lang")
    if choices is None:
        choices = {}
    if not isinstance(choices, dict) or not choices.keys() <= CATALOG.keys():
        raise ValueError("choices")
    index = int(lang == "en")
    lines = []
    for key, (pt, en, default, options) in CATALOG.items():
        letter = choices.get(key, default)
        if letter not in tuple(chr(65 + i) for i in range(len(options))):
            raise ValueError(key)
        lines.extend([f"### {key} {(pt, en)[index]}", ""])
        for i, option in enumerate(options):
            code = chr(65 + i)
            star = " ★" if code == letter else ""
            lines.append(f"- {code}) {option[index]}{star}")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    # Isolated Python ignores PYTHONUTF8 on redirected Windows streams.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", choices=("pt", "en"), default="pt")
    print(menu(lang=parser.parse_args().lang))
