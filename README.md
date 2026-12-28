# Tradução literária para o português

Português · [English](#literary-translation-into-portuguese)

**Novos formatos e configuração** · [IDML, LaTeX, FB2, RTF, AsciiDoc, ODS e ODP](docs/documentos.md#arquivos-editoriais) · [PSD, ORA, SVG e CBR](docs/manga.md#arquivos-de-quadrinhos) · [TTML, IMSC, SSA, FDX e Fountain](docs/audiovisual.md) · [Jogos e visual novels](docs/jogos.md) · [Nomes de projetos](docs/configuracao.md#nome-do-projeto) · [XLIFF, gettext, TMX e TBX](docs/documentos.md#intercâmbio-bilíngue) · [Localização de XLSX, CSV, TSV e JSON](docs/documentos.md#planilhas-e-localização)

**Guia 1.5.0** · [Novidades, compatibilidade e atualização](docs/versao-1.5.0.md)

Traduza literatura de qualquer idioma para o português. O padrão é o português brasileiro. Para um trecho avulso, basta indicar a tarefa e colar o texto. Para uma obra contínua, mantenha fontes, glossário e revisões em um repositório por obra ou edição.

Para traduzir e revisar entre outros idiomas com seu agente de IA, conheça a skill [Literary Translation no Agensi](https://agensi.io/skills/literary-translation), disponível por assinatura.

Em projetos novos, apresente `review_menu` separado do tipo de obra. Recomende **Equilibrado** (V11+). Ofereça **Fidelidade ao implícito** (V11c) para ambiguidades deliberadas e subtexto ou **Personalizado** para ajustes manuais. Na retomada, preserve o que foi salvo. Confirme o plano e atribua os três papéis a agentes independentes antes da revisão híbrida. Os nomes dos papéis por si só não comprovam a revisão.

## Configurar uma obra

Na [configuração inicial](docs/configuracao.md), reaproveite as decisões da edição e pergunte apenas o que falta. Confira a prévia antes de salvar. No fluxo manual, registre as escolhas em `CONFIG.md`.

| Tipo de obra | O que escolher | Menu na raiz do guia |
| --- | --- | --- |
| [Light novel](docs/light-novel.md) | Voz, tratamento, diálogos e apresentação em 31 perguntas | `python -m src.translation_project novel --menu` |
| [Mangá](docs/manga-setup.md) | Tradução, balões, inscrições e entrega em até 60 perguntas | `python -m src.translation_project manga --menu --mode advanced --preset balanced` |

Os menus só exibem opções. Em mangá, use `quick` para 6 perguntas, `guided` para 26 ou `advanced` para 60. Confira uma página pelo [fluxo visual](docs/visual-pipeline.md) antes de compor o capítulo.

## Comece com uma cena

> Traduza para PT-BR, só o diálogo. “You promised!” “I promised to try.”

- **Trecho** — cole o texto na conversa. Basta responder “Você prometeu!” e “Prometi tentar.” A promessa tem um limite. Não precisa instalar nada.
- **Documento** — indique páginas e formato de entrega. Se só puder colar o texto, identifique onde entram as imagens. Guarde o original e confira a cópia no formato de destino.
- **Obra em andamento** — abra a pasta existente ou siga o [projeto demonstrativo de duas cenas](docs/demonstracao.md). Para retomar, indique a edição, a última unidade conferida e a próxima tarefa.

## Mangás, ilustrações e páginas digitalizadas

Antes de traduzir, siga o formato indicado no pedido ou já combinado para a obra. Se a entrega estiver indefinida, pergunte e aguarde. Por exemplo, “Quer as páginas traduzidas nos balões, o original com tradução abaixo, ambos ou só o texto? Em qual formato?” Pergunte só o que faltar.

Na versão **1.3.0**, pedir novas imagens traduzidas significa diagramar uma cópia local da página. Preserve a arte e substitua apenas as letras nas áreas autorizadas. Não use geração de imagens sem pedido explícito desse método. Se faltar uma ferramenta, explique o limite e aguarde a decisão. Para validar arquivos, revisão final e inspeção visual, consulte os [controles da entrega](docs/manga.md).

Escolha [um ou ambos os modos de tradução](docs/imagens.md). No **modo original**, a página permanece intacta e a tradução aparece abaixo dela em HTML. No **modo localizado**, o texto entra nos balões e as [onomatopeias podem ser redesenhadas na arte](docs/manga.md#onomatopeias-na-arte). Compare as versões lado a lado antes da entrega.

1. **Prepare a página.** Confira a ordem dos quadros, quem fala e os balões sugeridos. O OCR japonês local é opcional. Confirme a leitura na imagem, sobretudo em letras estilizadas.
2. **Diagrame o capítulo.** Ajuste fontes, ênfase e quebras de linha. Reaproveite efeitos vetoriais e consulte as vozes, os termos e as leituras em furigana registrados na memória da obra.
3. **Revise a arte.** Confira molduras, rabichos, retículas e possíveis restos de texto nas áreas reparadas. Exporte a versão localizada em PNG, SVG editável ou CBZ. Também é possível gerar PDF e EPUB de layout fixo.

Consulte [perfis e dependências de diagramação](docs/manga.md) e [configuração por capítulo](docs/capitulo-manga.md). O compositor usa Node.js 18 ou superior e pacotes próprios. O download opcional de fontes e modelos requer rede. Depois, a montagem funciona localmente.

## Referências

- [Guia editorial](AGENTS.md)
- [Comparar uma cena e avaliar sugestões em painel local](docs/comparar-cena.md)
- [Roteiro para traduzir, revisar e retomar](docs/fluxo.md)
- [Revisão por forma literária e exemplos de ambiguidades](docs/melhorias-editoriais.md)
- [Consulta por cena, ciclo e ponto de vista](docs/contexto.md#consulta-por-cena)
- [Comparação cega para alterações que afetam a tradução literária](docs/regressao-rezero.md)
- [Como criar um projeto e preencher os arquivos](docs/criar-projeto.md)
- [Como ler documentos, páginas, apresentações, livros e legendas](docs/documentos.md)
- [Tradução audiovisual, validação de legendas e roteiros](docs/audiovisual.md)
- [Como traduzir um EPUB para Markdown](docs/traduzir-epub.md)
- [Inventário e verificação de EPUB](docs/registro-e-verificador.md#verificador-de-epub-e-markdown)
- [Modelos iniciais copiáveis](modelos/projeto/)
- [Registro estruturado e verificador](docs/registro-e-verificador.md)
- [Índice de projetos](projetos/README.md)
- [Histórico técnico](docs/implementacao.md)

O guia reúne práticas adotadas no trabalho com *Re:Zero*. As convenções de uma obra ficam no seu próprio repositório e podem variar conforme a edição, os idiomas e a forma de publicação.

## Escolha a tarefa

- **Traduzir** uma obra ou um trecho a partir de uma fonte que seja possível ler com segurança.
- **Revisar** uma tradução, localizando no original a evidência de cada correção.
- **Retraduzir** de modo independente, preservando a redação antes de compará-la à anterior.

Para um trecho avulso, informe o original e o resultado desejado. A tradução pode ser entregue diretamente na conversa, sem arquivos nem instalação. Para continuidade entre sessões, siga as etapas abaixo. Veja [casos de decisão editorial](docs/casos-editoriais.md).

## Início rápido

**Versão das ferramentas.** A versão 1.2.1 [bloqueia o avanço](docs/contexto.md) enquanto uma unidade anterior em trabalho estiver sem revisão final vigente. A versão 1.2.0 exige [evidência da revisão final](docs/registro-e-verificador.md#evidência-da-revisão-final) separada das dez passagens para encerrar uma unidade v2. O texto pode permanecer intacto. A versão 1.1.3 acrescentou a [auditoria de documentos](docs/documentos.md#auditar-a-fonte-e-a-cópia) e confere [notas em Markdown](docs/documentos.md#notas-em-markdown) na verificação do projeto e na entrega. Para reproduzir um resultado, registre também o commit usado com `git rev-parse --short HEAD` na raiz do guia.

1. Leia o [guia editorial](AGENTS.md) e defina a edição e as fontes no [roteiro de criação](docs/criar-projeto.md). Para trabalhar só em Markdown, copie os sete [modelos](modelos/projeto/) para uma raiz vazia e preencha as convenções. Esse caminho dispensa Python.
2. Para automatizar, use Python 3.10 ou superior. Na raiz de `translation-project-portuguese`, simule a criação de uma pasta por obra dentro de `../traducoes/`. O nome da obra e o caminho são livres. No PowerShell, execute o comando a seguir.

   ```powershell
   $nova = Join-Path (Split-Path -Parent $PWD.Path) "traducoes/Minha obra"
   $nova
   python -B -m src.translation_project init --projeto $nova --estruturado --dry-run
   ```

   Confira o destino e a lista. Troque `--dry-run` por `--aplicar` para criar o cadastro v2 e os documentos. Edite `projeto.json` e gere as vistas conforme o [contrato](docs/registro-e-verificador.md#vistas-e-migração). O comando preserva arquivos existentes, inclusive vistas manuais. Escolha o modo antes de copiar modelos.
3. Se a obra for pública e tiver divulgação autorizada, registre-a no [índice](projetos/README.md). Para retomar uma obra existente, abra seu README e escolha a atividade no [fluxo](docs/fluxo.md). Confira se ela usa um adaptador próprio antes de executar comandos de escrita.

## Contexto e revisão

Em obras com cadastro v2, comece com `traducao contexto preparar nova --projeto "../traducoes/Minha obra"`. Para uma unidade cadastrada, substitua `nova` pelo ID. O [roteiro de consulta](docs/contexto.md) mostra como pesquisar sem antecipar revelações e conferir a versão salva.

## Testes locais

Com Python 3.10 ou mais recente, execute o comando abaixo na raiz do guia.

```powershell
python -B -X utf8 -m unittest discover -s tests -v
```

A suíte usa arquivos sintéticos em pastas temporárias para testar o fluxo da obra e a leitura de EPUBs, documentos e legendas. Os testes de extração de PDF são pulados quando o [PyMuPDF](docs/pdf.md) está ausente.

Para validar os esquemas, os links e a instalação, use um ambiente virtual ativo com a pasta de executáveis no PATH. A instalação pode precisar de rede. No PowerShell, a partir da raiz do guia, use um diretório de ambiente novo.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install ".[validacao]"
python -B tools/validar_repositorio.py
python -B tools/validar_repositorio.py --instalacao
```

O teste de instalação procura `traducao` no PATH. A demonstração integrada usa uma obra sintética e roda com `python -B -X utf8 -m unittest discover -s tests -p test_fluxo.py -v`. O teste cobre inicialização, importação EPUB, migração, validação, vistas e consulta à memória.

### Conferir a composição visual

Na raiz do guia, use Node.js 18 ou superior. Para o teste básico sem pacotes extras, execute `node --test tests/imagens.test.mjs`. Para rodar todos os testes visuais, incluindo PDF, instale as dependências na raiz e rode a suíte em `tests`.

```sh
npm install --no-save --package-lock=false --ignore-scripts "@napi-rs/canvas@0.1.100" jszip@3.10.1 pdf-lib@1.17.1
cd tests
node --test
cd ..
```

A [validação do GitHub](.github/workflows/validacao.yml) combina Ubuntu e Windows com Python 3.10 e 3.14. Ela executa os arquivos `tests/*.test.mjs` e a suíte Python com `EXIGIR_CONTRATO=1`. Os casos sintéticos verificam, entre outros pontos, a saída UTF-8 redirecionada e o espaço para acentos e descendentes em linhas distintas. A [inspeção das páginas reais](docs/manga.md) continua necessária.

## Ferramentas locais

Use `python -m pip install .` para instalar o comando `traducao` em um ambiente Python 3.10 ou mais recente. Sem instalação, execute `python -B -m src.translation_project` na raiz deste repositório. Depois de instalar, execute `traducao` de qualquer diretório e indique a obra com `--projeto`.

```powershell
traducao init --help
traducao verificar --projeto "../traducoes/Minha obra" --estrito
traducao status --projeto "../traducoes/Minha obra" --json
traducao sincronizar --projeto "../traducoes/Minha obra" --conferir
```

Consulte os guias de [criação de projeto](docs/criar-projeto.md), [importação de EPUB](docs/traduzir-epub.md) e [registro, migração e verificação](docs/registro-e-verificador.md).

## Licenças

O projeto é público e permite uso não comercial. Cada licença cobre uma parte do repositório.

| Material | Licença |
| --- | --- |
| Código, testes, ferramentas, esquemas e configurações | [PolyForm Noncommercial 1.0.0](LICENSE-CODE) |
| Guia editorial, instruções para agentes, documentação e modelos de conteúdo | [CC BY-NC-SA 4.0](LICENSE-DOCS) · [Resumo em português](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.pt-br) |

Usar a ferramenta não altera, por si só, a licença da sua tradução. Se compartilhar um modelo adaptado, confira o [exemplo de atribuição e o escopo das licenças](LICENSE). Os direitos sobre as obras de origem permanecem com os respectivos titulares.

Para usos comerciais fora dessas permissões, [solicite autorização ao autor](https://github.com/lfquerobin/translation-project-portuguese/issues/new) sem expor informações confidenciais.

---

# Literary translation into Portuguese

[Português](#tradução-literária-para-o-português) · English

**New formats and setup** · [IDML, LaTeX, FB2, RTF, AsciiDoc, ODS and ODP](docs/documentos.md#arquivos-editoriais) · [PSD, ORA, SVG and CBR](docs/manga.md#arquivos-de-quadrinhos) · [TTML, IMSC, SSA, FDX and Fountain](docs/audiovisual.md) · [Games and visual novels](docs/jogos.md) · [XLIFF, gettext, TMX and TBX](docs/documentos.md#intercâmbio-bilíngue) · [XLSX, CSV, TSV and JSON localization](docs/documentos.md#planilhas-e-localização)

**Guide 1.5.0** · [Release notes and upgrade instructions in Portuguese](docs/versao-1.5.0.md)

This guide covers literary translation from any language into Portuguese. Brazilian Portuguese is the default. Follow the variety chosen for each work. Keep a separate repository for each work or edition, including source texts, translations, glossary and review history. The linked guides and command names are in Portuguese.

For translation and review across other language pairs with your AI agent, see [Literary Translation on Agensi](https://agensi.io/skills/literary-translation), available by subscription.

## Set up a project

For a standalone passage, skip setup. For an ongoing work, [reuse the edition’s decisions](docs/configuracao.md), ask only what is missing and preview the settings before saving. For manual projects, keep the choices in `CONFIG.md`.

| Work | Decisions | Read-only menu at the guide root |
| --- | --- | --- |
| [Light novel](docs/light-novel.md) | Voice, forms of address, dialogue and presentation in 31 questions | `python -m src.translation_project novel --menu` |
| [Manga](docs/manga-setup.md) | Wording, balloons, lettering and delivery in up to 60 questions | `python -m src.translation_project manga --menu --mode advanced --preset balanced` |

For manga, use `quick` for 6 questions, `guided` for 26 or `advanced` for 60. Check a representative page in the [visual workflow](docs/visual-pipeline.md) before rendering the chapter.

## Start with a scene

> Translate just the dialogue into Brazilian Portuguese. “You promised!” “I promised to try.”

- **Passage** — Paste the text into the conversation. “Você prometeu!” and “Prometi tentar.” capture the limit of the promise. No installation is required.
- **Document** — Specify the pages and output format. If you can only paste text, mark where the images belong. Keep the original and check the translated copy in its intended format.
- **Work in progress** — Open the existing folder or follow the [two-scene demo](docs/demonstracao.md). To resume, identify the edition, the last unit reviewed and the next task.

## Manga, illustrations and scanned pages

Before translating, use the requested format or the existing agreement for the work. If the result is unclear, ask and wait. For example, “Would you like lettered pages, the original with a translation below, both, or just the text? Which file format?” Only ask for missing details.

In version **1.3.0**, new translated images mean locally lettered copies. Preserve the artwork and replace only the lettering within authorized regions. Do not use generative imaging unless explicitly requested. If a tool is unavailable, explain the limitation and wait for a decision. See the [delivery checks](docs/manga.md) for file verification, final review and visual inspection.

Choose [one or both translation modes](docs/imagens.md). **Original mode** keeps the page intact and displays the translation below it in HTML. **Localized mode** puts translated text inside balloons and lets you [redraw sound effects in the artwork](docs/manga.md#onomatopeias-na-arte). Compare the versions side by side before delivery.

1. **Prepare the page.** Check panel order, speakers and suggested balloons. Local Japanese OCR is optional. Verify readings against the image, especially for stylized lettering.
2. **Letter the chapter.** Adjust fonts, emphasis and line breaks. Reuse vector effects and consult the project's records of character voices, terms and furigana readings.
3. **Review the artwork.** Inspect panel borders, balloon tails, screentones and any text left in repaired areas. Export localized pages as PNGs, editable SVGs or a CBZ. PDF and fixed-layout EPUB are also available.

See [lettering profiles and dependencies](docs/manga.md) and [chapter setup](docs/capitulo-manga.md). The lettering tool uses Node.js 18 or later and separate packages. The optional font and model download needs network access. You can then build locally.

## References

- [Editorial guide](AGENTS.md)
- [Compare a scene and assess suggestions in a local dashboard](docs/comparar-cena.md)
- [Translate, review and resume work](docs/fluxo.md)
- [Review by literary form and examples of ambiguity](docs/melhorias-editoriais.md)
- [Look up context by scene, cycle and point of view](docs/contexto.md#consulta-por-cena)
- [Blind comparison for changes affecting literary translation](docs/regressao-rezero.md)
- [Create a project and fill in the files](docs/criar-projeto.md)
- [Read documents, pages, presentations, books and subtitles](docs/documentos.md)
- [Film, series and anime subtitle checks](docs/audiovisual.md)
- [Translate an EPUB into Markdown](docs/traduzir-epub.md)
- [EPUB inventory and checks](docs/registro-e-verificador.md#verificador-de-epub-e-markdown)
- [Starter templates](modelos/projeto/)
- [Structured records and validation](docs/registro-e-verificador.md)
- [Project index](projetos/README.md)
- [Technical history](docs/implementacao.md)

The guide draws on work with *Re:Zero*. Each work keeps its own conventions in its repository. These may vary by edition, language and publication format.

## Choose a task

- **Translate** a work or excerpt from a reliable, legible source.
- **Review** a translation and find the evidence for each correction in the source.
- **Retranslate** independently and save the new draft before comparing it with the previous translation.

For a single passage, provide the original and describe the result you want. You can receive the translation directly in the conversation without files or installation. For projects that span sessions, follow the steps below. See [editorial decisions in context](docs/casos-editoriais.md).

## Quick start

**Tool versions.** Version 1.2.1 [blocks progress](docs/contexto.md) while an earlier unit in progress lacks a current final review. Since 1.2.0, closing a v2 unit requires [evidence of final review](docs/registro-e-verificador.md#evidência-da-revisão-final) separate from the ten passes, even if the text stays unchanged. Version 1.1.3 introduced [document audits](docs/documentos.md#auditar-a-fonte-e-a-cópia) and checks for [Markdown notes](docs/documentos.md#notas-em-markdown) during project validation and delivery. To reproduce a result, also record the commit with `git rev-parse --short HEAD` at the root of this repository.

1. Read the [editorial guide](AGENTS.md) and specify your edition and sources in the [setup guide](docs/criar-projeto.md). For a Markdown-only project, copy the seven [templates](modelos/projeto/) to an empty project root and fill in the conventions. This route requires no Python.
2. For automation, use Python 3.10 or later. From the root of `translation-project-portuguese`, preview the creation of a project folder under `../traducoes/`. Choose your own name and path. Run the following in PowerShell.

   ```powershell
   $nova = Join-Path (Split-Path -Parent $PWD.Path) "traducoes/Minha obra"
   $nova
   python -B -m src.translation_project init --projeto $nova --estruturado --dry-run
   ```

   Check the destination and file list. Replace `--dry-run` with `--aplicar` to create the v2 record and documents. Edit `projeto.json` and generate views according to the [specification](docs/registro-e-verificador.md#vistas-e-migração). The command preserves existing files, including manual views. Choose your mode before copying templates.
3. If the work is public and you have permission to share it, add it to the [index](projetos/README.md). To resume, open the work's README and select a task from the [workflow](docs/fluxo.md). Check for a project-specific adapter before running commands that write files.

## Context and review

For v2 projects, start with `traducao contexto preparar nova --projeto "../traducoes/Minha obra"`. For a registered unit, replace `nova` with its ID. The [context guide](docs/contexto.md) explains how to search without spoiling later reveals and check the saved version.

## Local tests

Run the following at the repository root with Python 3.10 or later.

```powershell
python -B -X utf8 -m unittest discover -s tests -v
```

The suite uses synthetic files in temporary folders to test the project workflow and read EPUBs, documents and subtitles. PDF extraction tests are skipped when [PyMuPDF](docs/pdf.md) is unavailable.

To validate schemas, links and installation, use an active virtual environment with its executables on PATH. Installation may require network access. Start in the repository root with a fresh environment directory in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install ".[validacao]"
python -B tools/validar_repositorio.py
python -B tools/validar_repositorio.py --instalacao
```

The installation test looks for `traducao` on PATH. Run the integrated demo with `python -B -X utf8 -m unittest discover -s tests -p test_fluxo.py -v`. It uses a synthetic work to test initialization, EPUB import, migration, validation, views and memory lookup.

### Check visual composition

Use Node.js 18 or later at the repository root. Run `node --test tests/imagens.test.mjs` for a basic check without extra packages. For the complete visual suite, including PDF, install the dependencies together and run the tests from the same directory.

```sh
npm install --no-save --package-lock=false --ignore-scripts "@napi-rs/canvas@0.1.100" jszip@3.10.1 pdf-lib@1.17.1
cd tests
node --test
cd ..
```

[GitHub Actions](.github/workflows/validacao.yml) runs on Ubuntu and Windows with Python 3.10 and 3.14. It discovers `tests/*.test.mjs` and runs the Python suite with `EXIGIR_CONTRATO=1`. Synthetic cases cover redirected UTF-8 output and line spacing when accents and descenders fall on different lines. [Inspect the actual pages](docs/manga.md) separately.

## Local tools

Install the `traducao` command with `python -m pip install .` in a Python 3.10 or later environment. Without installation, run `python -B -m src.translation_project` at the repository root. Once installed, run `traducao` from any directory and specify the work with `--projeto`.

```powershell
traducao init --help
traducao verificar --projeto "../traducoes/Minha obra" --estrito
traducao status --projeto "../traducoes/Minha obra" --json
traducao sincronizar --projeto "../traducoes/Minha obra" --conferir
```

See [project setup](docs/criar-projeto.md), [EPUB import](docs/traduzir-epub.md) and [records, migration and validation](docs/registro-e-verificador.md).

## Licenses

The project is public and permits noncommercial use. Each license covers a different part of the repository.

| Material | License |
| --- | --- |
| Code, tests, tools, schemas and configuration | [PolyForm Noncommercial 1.0.0](LICENSE-CODE) |
| Editorial guide, agent instructions, documentation and content templates | [CC BY-NC-SA 4.0](LICENSE-DOCS) · [Summary in Portuguese](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.pt-br) |

Using the tool does not by itself change the license of your translation. If you share an adapted template, check the [attribution example and license scope](LICENSE). Rights to source works remain with their respective holders.

For commercial uses beyond these permissions, [contact the author](https://github.com/lfquerobin/translation-project-portuguese/issues/new) without disclosing confidential information.
