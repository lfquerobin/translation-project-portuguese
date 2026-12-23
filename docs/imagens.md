# Tradução de imagens

[Combine a entrega](fluxo.md#combinar-a-entrega) antes de traduzir. Não escolha um modo pelo usuário. Na dúvida, pergunte “Você quer páginas com os textos substituídos, a arte original com a tradução abaixo, ambas ou só as falas em ordem?” e aguarde. Combine também quais efeitos, placas e créditos serão localizados ou preservados quando isso fizer diferença. Aplique as [passagens e a revisão final](fluxo.md) à unidade combinada, inclusive quando for uma única página. Respeite o recorte e a variedade de português da obra.

| Modo | Entrega |
| --- | --- |
| Texto | Apenas a tradução em ordem de leitura, no formato combinado. |
| Original | Arte intacta com a tradução imediatamente abaixo, em ordem de leitura. Identifique posições ambíguas. |
| Localizado | Cópia com o texto em português nas áreas correspondentes. Preserve o arquivo de origem. |
| Ambos | Duas versões separadas geradas da mesma tradução. Atualize as duas após qualquer emenda. |

“Gere novas imagens traduzidas”, “traduza dentro dos balões” e “substitua o japonês” pedem novos arquivos localizados por composição gráfica local. Duplique a fonte, limpe a inscrição nas regiões autorizadas e aplique texto revisado com um compositor ou editor local. Preserve dimensões e resolução. Não envie a página a gerador de imagens nem redesenhe a arte. Geração, preenchimento generativo ou redesenho exigem autorização explícita para esse método e escopo. Verifique se o ambiente o permite e se a integridade combinada continua viável. Não rotule uma recriação como cópia fiel ou composição local.

Se a ferramenta disponível exigir geração, se não puder editar ou se não puder verificar o resultado, pare e explique o limite. Proponha uma alternativa viável e aguarde a escolha. A falta de uma ferramenta não muda o pedido.

## Ler e traduzir

1. Confira edição, página e direção dos quadros, colunas e falas. Amplie o necessário. Registre as ocorrências em ordem por página, quadro, falante e região. Distinga balões, pensamento, narração, placas, efeitos sonoros, rubi, marcas e créditos. Separe legenda e descrição de acessibilidade do texto incorporado.
2. Confira a transcrição diretamente na arte, inclusive quando houver OCR. Localize o trecho ilegível e deixe a leitura pendente. Preserve nomes e marcas conforme as decisões da obra. Registre o que decidiu manter e por quê.
3. Traduza em contexto. Leia as falas em sequência para testar voz, hesitação, interrupções e frases que continuam em outro balão. Confira os termos do projeto. Planeje quebras por grupos de sentido sem cortar informação para caber.
4. Na cópia localizada, cubra apenas as letras. Preserve rabichos, traços, molduras, retículas, orientação da página e desenho. Combine peso, contraste e destaque com a arte. Nas [onomatopeias](manga.md#teste-de-leitura-das-onomatopeias), preserve a posição, o alongamento e o estilo do traço em cada grupo. Em fundos complexos, restaure e confira o fundo separadamente antes da composição. Se isso comprometer a arte ou a leitura, registre a localização pendente por região e peça uma decisão antes de mudar de modo.

Para ajustar o texto ao balão, comparar versões e exportar PNG ou CBZ, siga os [perfis de diagramação](manga.md). O método simples abaixo continua disponível para fichas existentes.

## Montagem local opcional

Com Node.js 18 ou superior, use [imagens.mjs](../tools/imagens.mjs) na raiz do guia. A ferramenta diagrama texto já traduzido. A leitura, a tradução e a revisão ficam a cargo de quem traduz. Use PNG ou JPEG estático, na orientação correta e de fonte confiável. Para páginas sem texto, mantenha o arquivo original.

Salve uma ficha JSON em UTF-8 por página. Exemplo para um balão branco.

```json
{"title":"01","regions":[
  {"source":"待って！","lines":["Espere!"],"box":[20,40,110,56],"size":20}
]}
```

```powershell
node tools/imagens.mjs both pagina.jpg pagina.json saida-01
```

Use uma pasta nova. Escolha `original` para gerar `original.html` com a imagem incorporada e a tradução numerada, `localized` para gerar `localized.svg` editável ou `both` para gerar ambos. Abra os arquivos no navegador. Sem Node.js, siga as mesmas etapas em um editor de sua escolha.

- Em `regions`, mantenha a ordem de leitura. Guarde a transcrição em `source` para cotejo e escreva uma ou mais linhas em `lines`. O HTML une as linhas com espaços. No modo original, dispense as coordenadas e o tamanho.
- Para SVG, use `box` com esquerda, topo, largura e altura em pixels a partir do canto superior esquerdo. Defina o tamanho da fonte em pixels em `size`. As cores opcionais `background` e `color` usam o formato `#RRGGBB`. A composição simples usa retângulos de cor uniforme e texto horizontal. Em balões curvos, use `masks` com uma lista de retângulos menores no mesmo formato de `box`. Eles substituem a máscara padrão e `box` continua a centralizar o texto. A imagem original continua incorporada sob as máscaras. Se for necessário remover o conteúdo subjacente, exporte uma cópia achatada e confira o resultado.

## Conferir a entrega

Compare a fonte decodificada e cada página localizada sem perdas, nas mesmas dimensões. As máscaras devem cobrir apenas a remoção e a inscrição aprovadas. Não alargue uma máscara para ocultar um dano. Exija zero pixels diferentes fora delas, inclusive nas molduras protegidas. Confira também seu interior visualmente. Se o formato contratado usar compressão com perdas, confira primeiro a composição sem perdas e inspecione a exportação separadamente. Não declare identidade de pixels no arquivo recomprimido. Se o acordo exigir essa identidade, ofereça PNG e aguarde confirmação.

Use a [verificação de diagramação](manga.md#verificar-a-entrega) nas fichas de mangá. Inclua a [revisão tipográfica no contexto da cena](manga.md#revisão-tipográfica-após-a-diagramação). Na edição manual ou em SVG, confira cada região no arquivo renderizado e registre a mesma análise. Se faltar uma prova, mantenha a entrega aberta. Um texto no chat, uma ficha ou uma prévia não substitui os arquivos pedidos.

Reabra os arquivos salvos em tamanho de leitura e em escala real. Coteje cada região com a ficha e a fonte. Confira ordem, falante, acentos, glifos, legibilidade, quebras, margens, sobreposições, resíduos e áreas fora das máscaras. A ferramenta verifica limites da caixa e altura de linhas. A largura do texto depende da fonte instalada. Corrija a ficha e gere em outra pasta se necessário.

Registre arquivo, modo, cobertura textual, inspeção visual e pendências separadamente. Uma tradução completa pode ter montagem pendente. No [fluxo EPUB](traduzir-epub.md), preserve o Markdown com arte original e tradução adjacente para validação. Confira a cópia localizada à parte.
