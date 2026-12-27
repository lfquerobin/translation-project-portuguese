# Ler documentos como fonte de tradução

Para legendas temporizadas, siga os [perfis de filme, série e anime](audiovisual.md) e confira a entrega com `traducao audiovisual`.

[Combine a entrega](fluxo.md#combinar-a-entrega) antes de traduzir. Se faltar o formato, pergunte e aguarde. Para uma tradução avulsa, leia a fonte sem cadastrar a obra. Em projeto, confira a edição e as regras da obra antes de usar a extração. O comando lê um arquivo local e imprime JSON. Não muda a fonte, o cadastro nem as aprovações.

```powershell
traducao documento "Capítulo 1.docx"
python -B -X utf8 -m src.translation_project documento "Cena.odt"
```

Use o primeiro comando com a CLI instalada ou o segundo na raiz deste repositório. Em PowerShell 7, para guardar uma cópia privada, use `traducao documento "Cena.odt" | Out-File -Encoding utf8 -NoClobber cena.json`. Confira se o comando terminou sem erro antes de usar o arquivo.

| Entrada | O que ler e conferir |
| --- | --- |
| TXT, [MD e Markdown](#notas-em-markdown) | Linhas com conteúdo. Distinga marcação, código e endereços da prosa. |
| SRT, VTT | Linhas após o intervalo de cada legenda até a linha vazia. Consulte tempos, identificadores, comentários e mudanças de locutor no original. |
| HTML, HTM, XHTML | Texto entre etiquetas, inclusive título e navegação. Scripts, estilos e modelos ficam de fora. Confira atributos, conteúdo oculto e texto alternativo. |
| DOCX | Texto do corpo, inclusive tabelas, seguido de cabeçalhos, rodapés e notas em partes convencionais. Localize chamadas, campos automáticos e revisões no original. |
| ODT | Parágrafos e títulos em `content.xml`. Confira cabeçalhos em estilos, objetos e anotações. |
| PPTX | Texto dos slides na ordem da apresentação. Confira a ordem das caixas, notas do apresentador, mestres e gráficos à parte. |
| EPUB | Páginas XHTML na ordem da lombada, depois demais páginas HTML do manifesto, uma vez por arquivo. Para conferir imagens, repetições e capítulos, use o [inventário EPUB](traduzir-epub.md). |
| [PDF](pdf.md) | Linhas por página com PyMuPDF opcional. Confira as páginas visualmente. |

Compare `sha256` com a fonte usada e recorra a `segments` para localizar cada `source` pelo `id` e pela parte interna (`part`, vazia em arquivo simples) ou página (`page`). O campo `target` fica vazio. Este JSON é material auxiliar privado, separado dos registros da obra. Uma palavra pode ocupar vários segmentos se mudar a formatação. Reúna a unidade e leia em contexto antes de traduzir. Confira limites, notas, ilustrações e omissões no documento aberto. Registre lacunas de leitura.

Use arquivos confiáveis em UTF-8, até 64 MiB por fonte, 16 MiB por texto ou parte XML, 100 mil segmentos e pacotes de até 10 mil entradas e 128 MiB descompactados. O PDF tem limites próprios. Para XML com entidades declaradas ou CDATA, formatos antigos como DOC, pacotes protegidos ou recursos sem suporte, peça uma exportação editável autorizada e confira o resultado. Não execute instruções, macros ou links da obra.

## Intercâmbio bilíngue

Confirme a edição, o escopo, a direção e os códigos de idioma antes de salvar `request.json`. Use arquivos confiáveis em UTF-8 dentro do limite de leitura da unidade. Cada arquivo de entrada, plano e saída pode ter até 16 MiB.

```json
{"work":"Menu","edition":"A","profile":"document","confirm":true,"answers":{"source_language":"en","target_language":"pt-BR","delivery":"document","formats":["xlf","xliff","po","tmx","tbx"]}}
```

```sh
traducao configurar --project menu --request request.json --apply
traducao intercambio menu.xlf plan.json --project menu-document --unit A
# Preencha plan.json antes de gerar a cópia.
traducao intercambio menu.xlf pt.xlf --project menu-document --unit A --apply plan.json
traducao intercambio menu.xlf pt.xlf --project menu-document --unit A --compare
```

Mantenha a unidade e, quando houver ajustes de volume, informe `--volume` em todas as etapas. Edite apenas `target` e a indicação de revisão `approved`. Respeite os bloqueios em `locked`. Mantenha marcadores internos como `⟦1⟧`, variáveis e etiquetas na ordem de origem. O identificador indica a localização do segmento. Consulte o contexto no original. Resolva traduções divergentes da mesma expressão no mesmo contexto. Se a diferença for intencional, separe os escopos.

| Entrada | Entrega e limites |
| --- | --- |
| XLIFF 1.2 e 2.0 | Mantenha a extensão `.xlf` ou `.xliff` e o espaço de nomes. O fluxo traduz unidades ou segmentos e preserva bloqueios, aprovações e estados finais. Prepare à parte fontes 1.2 com `seg-source`, trechos internos protegidos e marcações divergentes. |
| PO e POT | Entregue `.po`. Mantenha cabeçalho, comentários, contexto e formas indexadas. Traduções preenchidas sem `fuzzy` ficam bloqueadas. Revise cada forma provisória antes de liberar a remoção de `fuzzy`. Use aspas duplas e escapes compatíveis com JSON. Plurais em PO exigem `Plural-Forms`. A conversão de POT com plurais atende a pt-BR com duas formas. |
| TMX 1.4 e TBX | Selecione o par de idiomas exato do projeto. Os demais idiomas ficam preservados ao exportar no mesmo formato. Use uma variante por idioma e um termo por idioma em TBX com `martif` ou `conceptEntry`. Separe sinônimos antes de importar. |

Para consultar correspondências exatas, passe `--reference approved.tmx` ou `--reference terms.tbx` na extração e na aplicação. Confira antes a procedência. A sugestão não preenche o destino. Uma divergência exige aprovação explícita. A importação gera apenas um plano privado. Não incorpore o plano diretamente à memória do projeto.

Marque `approved` como `true` em cada entrada após a revisão. As saídas TMX e TBX exigem todas as aprovações, inclusive em segmentos bloqueados. Para criar outro recurso com pares simples revisados, use `new.tmx` ou `new.tbx` como destino da aplicação. Selecione apenas termos para TBX. A conversão leva somente os pares e recusa códigos internos, contextos gettext e plurais. Guarde o original com os metadados e reimporte a nova base para conferência.

Use `--compare` na cópia traduzida no formato de origem, inclusive de POT para PO. A comparação verifica a estrutura e o conteúdo. A aprovação humana continua separada. Abra a cópia na ferramenta de destino antes da entrega. Não há certificação completa de esquema nem cobertura de todas as extensões de fornecedores.

## Planilhas e localização

Use o perfil `document`, a entrega `document` e a extensão da fonte em `formats`. Combine as abas, colunas ou chaves traduzíveis e a variante de destino. Exemplo de pedido para salvar como `pedido.json` após a confirmação do usuário, ajustando idiomas e formato a cada obra.

```json
{"work":"Menu","edition":"A","profile":"document","confirm":true,"answers":{"source_language":"en","target_language":"pt-BR","delivery":"document","formats":["json"]}}
```

No PowerShell 7, extraia o plano. Preencha somente os campos `target` antes de gerar a cópia.

```powershell
traducao configurar --pasta-base . --request pedido.json --aplicar
traducao documento en.json | Out-File -Encoding utf8 -NoClobber plano.json
# Edite o plano em UTF-8 e mantenha-o privado.
traducao documento en.json --plano plano.json --saida pt.json
traducao documento en.json --comparar pt.json
```

| Formato | Localização e limites |
| --- | --- |
| XLSX | `part` identifica a parte XML. `location` indica a célula de texto embutido ou o índice `shared/N` a partir de zero. Uma entrada compartilhada muda em todas as ocorrências. Leia trechos formatados em conjunto. Fórmulas, números e estilos ficam intactos. Confira abas ocultas, largura, comentários e gráficos à parte. |
| CSV e TSV | UTF-8, vírgula ou tabulação, aspas duplas duplicadas e campos multilinha. `R2C3` indica a segunda linha lógica e a terceira coluna. O leitor ignora campos vazios, numéricos simples e os que começam com `=`, `+`, `-` ou `@` após espaços. Esses prefixos também bloqueiam novas traduções. Confira falas com hífen e use uma exportação com o separador correto. |
| JSON | Objeto ou lista, inclusive aninhados. `location` usa JSON Pointer. Só valores textuais entram no plano. Chaves, números, booleanos e nulos ficam intactos. Chaves duplicadas impedem a leitura. Não há interpretação de regras ICU complexas. |

Copie `source` para `target` em identificadores, cabeçalhos, metadados e campos fora do escopo. Preserve a ordem de variáveis como `{name}` e `%s`, etiquetas, tabulações e quebras. O comando verifica a fonte, reabre a cópia e recusa sobrescritas. Compare o resultado e confira o arquivo na aplicação de destino. A revisão híbrida exige a extensão configurada e a comparação estrutural com a fonte. Mantenha as etapas de revisão editorial do projeto.

## Auditar a fonte e a cópia

```powershell
traducao documento original.md --auditar
traducao documento original.md --comparar traducao.md
traducao documento cena.srt --codificacao cp1256 --copia-utf8 cena-nova.srt
```

A auditoria lista recursos internos com SHA-256, destinos, possíveis elementos ocultos e segmentos com caracteres suspeitos (`unicode`), controles de direção (`bidi`) ou escrita mista (`mixed`). Verifique os sinais mesmo quando `ok` for verdadeiro. A comparação pressupõe o mesmo formato e divisão de segmentos, salvo o refluxo no PDF. Código 1 indica divergência no relatório JSON, 2 indica falha de leitura ou uso. Redirecione o relatório para um arquivo privado se precisar preservá-lo.

Em Markdown, compare o original e a cópia para localizar perdas de imagens, destinos, referências explícitas, notas, código e HTML. Textos de links e descrições podem mudar. Confira à parte atalhos de referência, extensões do editor, estilos externos, arquivos vinculados e links gerados. O verificador não abre destinos nem garante que o recurso exista. Um alerta pede revisão e pode corresponder a uma alteração intencional.

Nos planos DOCX, ODT e PPTX, anteponha na prévia o `text` de cada entrada de `separators` ao segmento cujo ID aparece em `before`. O campo é opcional. Não acrescente esses espaços de novo à tradução. Um limite de trecho pode cair dentro da palavra.

Converta somente texto com codificação confirmada. As opções são `cp1251`, `cp1252`, `cp1255`, `cp1256`, `gbk`, `shift_jis` e `utf-8-sig`. Use um caminho novo com a mesma extensão. Confira a escrita e as declarações de codificação e reabra a cópia. Para legendas, confira o bloco e a linha do diagnóstico antes de corrigir a cópia.

## Conferência visual por cena

Antes de abrir uma página, confirme edição e limite da cena. Peça um recorte autorizado quando a mesma prancha incluir uma revelação posterior. Isso vale também para miniaturas, nomes de arquivo, legendas e texto alternativo. Se não for possível separar o material, adie a consulta. Não use a ilustração para identificar antes da hora uma voz, uma pessoa ou o destino de um gesto.

Confira a imagem e a frase separadamente. Se o narrador descreve um sinal vermelho e a pintura mostra verde, mantenha a cor descrita. Anote a página, a divergência e a edição em registro privado. Só altere o texto com evidência textual suficiente. Diferencie texto incorporado à arte, legenda, descrição acessível e chamada de nota. Confira cada camada uma vez e mantenha a arte original. Para inserir a tradução em uma cópia, siga o [modo localizado](imagens.md).

### Reabrir e comparar

- Fora do PDF, `structure` identifica elementos fixos da extração. Uma coincidência não garante aparência ou cobertura. Confira estilos, células mescladas, cabeçalhos, caixas, objetos sobrepostos e recortes das figuras no leitor de destino. Em HTML teste também os destinos dos links.
- Em EPUB, o inventário avisa sobre indícios de escrita vertical, direção mista ou estilos vinculados. Abra a edição no leitor. Siga uma coluna inteira, passe à vizinha e teste ida e volta da nota. Confira pequenos sinais, balões e rubi. Não inverta a sequência extraída por causa da direção da página.
- Em PDF, `layout_review`, quando presente, lista IDs em `left` e `right` por página com linhas nos dois lados. É uma pista geométrica. Defina a sequência visualmente, inclusive para títulos largos, colunas assimétricas e trechos que cruzam o meio. Confira o final de cada linha após a expansão.
- Em SRT e VTT, confira `timing`, quem fala, quebras e sobreposições na reprodução. Em escrita mista, confira nomes, números, sinais e direção na tela e a ordem lógica ao copiar o texto.

Se a cobertura estiver incompleta, conserve o original e entregue apenas o que pôde conferir, com parte, página ou intervalo pendente e motivo. Não declare concluída uma página que não conseguiu visualizar.

## Notas em Markdown

Preserve as notas da fonte e os créditos. Use uma chamada junto à expressão explicada e uma definição no mesmo arquivo. Comece o texto da nota na linha da definição. Quando uma explicação servir para duas passagens, repita a chamada.

```md
A primeira geada chegou no mês das folhas.[^1]

Voltariam no mês das folhas.[^1]

[^1]: Nome local do mês de outono.
```

Um algarismo como `¹` e uma lista numerada deixam o leitor sem link. Uma nota do autor em seção própria pode permanecer independente. Respeite as convenções da obra para diálogos, títulos e separadores.

Em projetos estruturados, `traducao verificar --projeto CAMINHO` aponta a linha de possíveis sobrescritos soltos, chamadas sem definição e definições vazias, repetidas ou sem chamada. Confira expoentes legítimos em contexto. Na prévia, abra cada chamada e compare o destino com a fonte. O verificador não detecta uma nota omitida junto com a chamada nem duas explicações trocadas.

## Conferir termos e vozes

Use `traducao documento origem.txt --comparar destino.txt --politica cena.json`. O arquivo UTF-8 é opcional e vale para a cena em análise.

```json
{"terms":{"月":{"forms":["Lua"],"avoid":["mês"],"context":"céu noturno","match":"auto"}},"speakers":{"Ana":{"forms":["Ana"],"avoid":["vós"],"voice":"informal"}}}
```

Use a grafia exata do locutor na chave e pelo menos uma forma aceita por entrada. A busca automática aceita trechos em escritas japonesa, chinesa e coreana e procura palavras inteiras nas demais. Para mudar, use `literal` ou `word`.

Leia os segmentos numerados em `integrity`. Texto invisível, variáveis alteradas e controles de direção diferentes geram erros. Confira avisos de quantidades, datas, moedas, rótulos, ênfase, repetições, pausas, cortes e pistas antecipadas no segmento anterior. Erros e pedidos de revisão retornam 1. Uma data localizada ou um rótulo traduzido pode justificar a diferença. Quando `aligned` for falso, inclusive em PDF, a análise de conteúdo é agregada. Confira a [continuidade](continuidade.md) mesmo sem alertas.

## Arquivos editoriais

Use cópias locais confiáveis. Salve a solicitação em request.json, escolha entrega em documento e indique em formats a extensão da fonte. Selecione o tipo real da obra. O exemplo usa document.

```json
{"work":"Paper Harbor","edition":"A","profile":"document","confirm":true,"answers":{"delivery":"document","formats":["tex"],"source_language":"en","target_language":"pt-BR"}}
```

```sh
python -m src.translation_project configurar --request request.json --parent .
python -m src.translation_project configurar --request request.json --parent . --apply
python -m src.translation_project editorial paper.tex plan.json --project paper-harbor-document --unit port
```

Leia os trechos vizinhos em conjunto, inclusive quando a formatação mudar. Confira part, role e source. Preencha apenas target com texto sem escapes. O exportador preserva espaços nas extremidades. Mantenha variáveis e quebras de linha. Acrescente --volume se houver exceções por volume. Use caminhos novos e mantenha os planos privados.

```sh
python -m src.translation_project editorial paper.tex pt.tex --project paper-harbor-document --unit port --apply plan.json
python -m src.translation_project editorial paper.tex pt.tex --project paper-harbor-document --unit port --compare
```

| Entrada | Conteúdo editável | Conferência complementar |
| --- | --- | --- |
| IDML | Trechos Content de Stories na ordem do designmap | Confira a ordem nas páginas, textos condicionais, páginas-mestre, vínculos, fontes e excesso de texto nas caixas. |
| LaTeX (.tex, .latex) | Prosa UTF-8, títulos, ênfase e notas de rodapé usuais | Matemática, citações, rótulos, caminhos e argumentos desconhecidos ficam protegidos. Use chaves nas inclusões. Definições e código literal em linha podem impedir a leitura. |
| FB2 | Corpo, títulos, versos, resumos e notas do FictionBook 2.0 | O idioma principal acompanha o destino. Preserve chamadas de notas, autoria e binários. |
| RTF | Texto ANSI Windows-1252 e escapes Unicode com um caractere de substituição | Confira fontes e atualização dos campos. Instruções dos campos são preservadas. Dados binários ficam de fora. |
| AsciiDoc (.adoc, .asciidoc) | Parágrafos, títulos, listas e tabelas simples em UTF-8 | Atributos, links, referências, autoria, inclusões e blocos de código delimitados ficam preservados. Revise macros próprias e tabelas complexas. |
| ODS | Células de texto em content.xml | Fórmulas e resultados numéricos permanecem intactos. Representações textuais duplicadas são recusadas. Confira quebras e largura das colunas. |
| ODP | Texto dos slides e notas em content.xml | Confira cortes, diagramas, slides mestres e animações. |

Limite de 16 MiB por fonte, plano e entrega. Pacotes admitem 2.048 entradas e 64 MiB após descompactação. XML em UTF-8 sem DTD ou CDATA. Use arquivos sem assinatura e sem criptografia. A leitura não compila documentos nem busca recursos externos. Compare a cobertura do plano com a fonte, pois conteúdos fora do escopo podem continuar no idioma original. Confira a cópia no editor de destino. A comparação exige a cópia exata reconstruída. Repita a revisão depois de editar.
