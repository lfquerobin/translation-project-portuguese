# Leitura de PDF

O comando `traducao documento livro.pdf` lê a camada de texto do PDF local e imprime JSON. Somente essa entrada requer PyMuPDF. A dependência não acompanha o guia. Confira as [condições de uso da Artifex](https://pymupdf.readthedocs.io/en/latest/about.html) (AGPL ou licença comercial). Se optar por usá-la, instale no mesmo ambiente do comando com `python -m pip install pymupdf`.

Confira o hash `sha256` da edição, o total de páginas em `pages` e a sequência `segments`. Cada item traz número de linha global (`id`), página a partir de 1 (`page`), texto (`source`) e espaço reservado para tradução (`target`). Reúna quebras tipográficas pelo contexto. Confira visualmente colunas, hifenização, texto em imagens, cabeçalhos e notas antes de definir as unidades.

Use PDFs locais confiáveis, sem senha, de até 64 MiB e 1.000 páginas. Uma página sem texto legível, mesmo em branco, interrompe a extração. O leitor não faz OCR. Para digitalizações, solicite uma cópia com texto reconhecido e confira a transcrição nas imagens. Uma camada de texto parcial, oculta ou já reconhecida por OCR pode passar sem aviso. A leitura não inclui anotações interativas nem garante cobertura integral.

## Conferência da ordem de leitura

O plano preserva a sequência extraída. Em `layout_review`, consulte os IDs de cada metade da página. O campo opcional `geometry_review` detalha os indícios por página, em coordenadas sem rotação.

- `columns` reúne duas faixas laterais com alcance vertical comum. Leia cada faixa de cima para baixo e confira a transição entre elas. Em `crossing`, localize linhas que cruzam o meio, inclusive possíveis títulos e trechos corridos.
- `aligned_rows` agrupa linhas lado a lado, da esquerda para a direita. `order_checks` destaca onde essa ordem difere da extração. Confira a direção da escrita antes de interpretar uma inversão.
- `column_pairs` liga IDs alinhados em duas fileiras próximas. Em tabelas, confira as células sob o mesmo cabeçalho. Nos créditos, confronte cada nome com a instituição logo abaixo e as chamadas de nota.
- `footer` sinaliza a faixa inferior de 10% da página. Confira a numeração e as notas. Em `rotated`, examine linhas inclinadas ou invertidas. Para `bidi`, confira escrita da direita para a esquerda, pontuação, números e controles direcionais na página e no texto copiado.

São pistas geométricas e de escrita. Podem ocorrer coincidências ou lacunas em colunas assimétricas, tabelas irregulares e páginas ilustradas. A ausência de um aviso não dispensa a leitura da página.
