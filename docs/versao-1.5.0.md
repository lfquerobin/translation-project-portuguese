# Guia de tradução literária 1.5.0

A versão 1.5.0 amplia os formatos aceitos desde a 1.4.0. A revisão literária e o contrato de projeto v2 foram mantidos. O guia e a skill têm numerações independentes.

## Escolha o fluxo pela obra

- **Projetos novos.** O configurador sugere o título seguido do tipo de obra em kebab-case, como `a-ultima-ponte-light-novel`. Projetos existentes conservam suas pastas e preferências.
- **Localização.** Traduza textos em XLSX, CSV, TSV e JSON. Confira variáveis e chaves na cópia. Trabalhe com XLIFF 1.2 e 2.0 e gettext PO e POT. Revise entradas TMX e TBX antes de reaproveitá-las.
- **Jogos e visual novels.** Extraia falas e escolhas de roteiros compatíveis com Ren’Py, RPG Maker MV/MZ, Ink, Yarn Spinner e Twee. Confira ramificações e variáveis antes de abrir a cópia no motor do jogo.
- **Legendas e roteiros.** Use SSA, TTML, DFXP e IMSC textual além de SRT, VTT e ASS. Confira cenas e falantes em FDX e Fountain.
- **Quadrinhos.** Importe CBR com libarchive e entregue o arquivo compactado em CBZ. PSD e SVG permitem editar o texto da cópia. ORA separa camadas de pixels. O PSD pode conter a arte original oculta. Confira as camadas antes de compartilhar.
- **Publicações e documentos.** Trabalhe com IDML, FB2, RTF, LaTeX, AsciiDoc, ODS e ODP. Confira referências, fórmulas e estrutura. Os leitores cobrem os subconjuntos documentados. Reabra a entrega no aplicativo de destino para revisar a apresentação.

## Como atualizar

Baixe o código-fonte da tag v1.5.0 e extraia em uma pasta nova. Mantenha suas obras em pastas separadas. Com Python 3.10 ou superior e o ambiente virtual ativo, execute na raiz extraída

```sh
python -m pip install --upgrade .
traducao --help
```

Abra um projeto existente e confira a prévia antes de confirmar alterações. Os 42 projetos da regressão mantiveram as configurações sem migração. Os testes locais em Windows incluíram as 47 opções de saída, com cobertura técnica específica por família. Não houve inspeção em todos os aplicativos externos.

O guia continua sob licenças não comerciais. Consulte LICENSE, LICENSE-CODE e LICENSE-DOCS.

## Instruções detalhadas

[Configuração](configuracao.md) · [Documentos](documentos.md) · [Jogos](jogos.md) · [Audiovisual](audiovisual.md) · [Quadrinhos](manga.md) · [Versão anterior](versao-1.4.0.md)
