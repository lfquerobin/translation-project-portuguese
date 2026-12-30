# Fluxo visual de mangás

Antes da composição e ao reabrir a entrega, aplique a [auditoria de cobertura visual](audiovisual.md#auditoria-de-cobertura-visual) por página. Reaproveite os IDs das regiões da ficha de arte. Preserve o modo contratado.

Comece com uma página autorizada e uma tradução revisada. Combine modo, formatos e sentido de leitura conforme o [guia de mangás](manga.md). Guarde os originais, fichas, recursos, provas e decisões de revisão em espaço privado. A composição trabalha em cópias locais. Nenhuma etapa traduz a página automaticamente.

## 1. Preparar o projeto

Use Node.js 18 ou posterior. Copie juntos os módulos `.mjs` de `tools/` para uma pasta de trabalho separada. Execute os comandos nessa pasta. Instale dependências e obtenha recursos externos somente quando autorizado.

```sh
npm install --no-save --package-lock=false "@napi-rs/canvas@0.1.100" jszip@3.10.1
node manga.mjs detect 01.jpg candidates.json
node manga.mjs vision 01.jpg vision.json - rtl
```

`manga.mjs` continua sendo a entrada. `pipeline.mjs` coordena a ficha, `renderer.mjs` compõe cada página e `editions.mjs` prepara edições opcionais. Fichas antigas com `box` e `masks` continuam válidas. Regenere as provas antes de comparar, pois a diagramação pode mudar. Sem `delivery`, a montagem serve como prova interna e não produz recibo de entrega.

## 2. Identificar quadros e ler a página

`detect` conserva a lista simples de candidatos. `vision` usa `vision.mjs` e `segmentation.mjs` para separar quadros pelas sarjetas claras, propor áreas claras e escuras, sugerir ordem, tipo, orientação, corpo e cauda do balão. O último argumento é `rtl` por padrão ou `ltr`. Confira páginas duplas, quadros sem borda, títulos e efeitos sobre o desenho. O índice de confiança é heurístico. Uma página sem alertas ainda pode ter falas ausentes.

O hífen dispensa OCR. Para OCR japonês, instale também `tesseract.js` no mesmo comando do npm. Com rede e autorização, `pack` baixa fontes, licenças e modelos em diretório novo. Confira os arquivos antes do uso. Depois, trabalhe localmente.

```sh
node manga.mjs pack assets
node manga.mjs vision 01.jpg readings.json assets rtl
```

`ocr.mjs` distingue texto horizontal e vertical e tenta uma leitura separada do furigana sugerido. Confira no original `ocr-missing`, `ocr-uncertain`, `ruby-reading` e nomes próprios. Na montagem, use `"ocr":{"dir":"assets","horizontal":false}` na raiz para conferir a tinta antes e depois da limpeza. Essa etapa usa uma orientação por execução.

Para integrar modelos locais próprios, chame `analyze(data,W,H,{canvas,rtl:true,adapters})` de `vision.mjs`. Forneça funções confiáveis no código. `panels` e `detect` recebem `{data,width,height,rtl}` e retornam retângulos e candidatos com `box`, respectivamente. `ocr` recebe `{canvas,box,inverse,orientation}` e devolve `{text,confidence,japanese}`. Esses adaptadores opcionais não incluem pesos de redes neurais nem carregam código indicado pela ficha.

## 3. Conferir máscaras e proteger o desenho

Revise cada proposta. Corrija a ordem e passe apenas regiões conferidas à ficha UTF-8. Os caminhos são relativos à ficha. Retângulos usam `[x,y,largura,altura]` em pixels inteiros da página, a partir do canto superior esquerdo. Ajuste o exemplo às coordenadas reais.

```json
{
  "title":"01","work":"series-a","profile":"manga","lang":"pt-BR",
  "size":24,"min":15,"smart":true,"layers":true,
  "delivery":{"method":"local","mode":"both","formats":["html","png","cbz"]},
  "pages":[{"image":"01.jpg","protect":[[12,10,2,290]],"regions":[
    {"source":"待って！","text":"Espere!","speaker":"A","role":"shout",
     "box":[30,40,210,180],"masks":[[107,65,47,120]]},
    {"source":"ドン","text":"BUM","role":"effect","keep":true}
  ]}]
}
```

Use `body` como ponto de partida para `box`, a área de composição. Confira `inkMasks` antes de definir `masks` para a limpeza. Confira `boundary`, `protected`, `tail` e `no-isolated-ink` em ampliação. Inclua bordas, caudas e detalhes frágeis em `page.protect`. `smart` ativa o isolamento da tinta de `art.mjs`. `inverse:true` indica letras claras em fundo escuro. Se não conseguir separar os traços, use `keep:true` e registre a pendência. A tradução permanece na lista HTML.

## 4. Restaurar o fundo

Por região de texto, escolha uma opção de `restoration`. `repair:true` continua disponível para interpolação simples e desativa o isolamento. Evite combinar os dois controles. Confira cada restauração em `audit.restorations` no relatório.

| Objeto | Uso e verificação |
| --- | --- |
| `{"method":"solid","color":[245,245,245]}` | Papel uniforme. Compare a cor com as bordas. |
| `{"method":"gradient"}` | Degradê suave. Confira emendas e halos. |
| `{"method":"tone","tile":[20,20,12,12]}` | Retícula. Use amostra intacta sem sobreposição e confira a fase. |
| `{"method":"patch","radius":32}` | Textura próxima. Confira a amostra escolhida e a repetição. |
| `{"method":"lines"}` | Traços com extremidades opostas. Confira pontes e pontas sem par. |

`restoration.mjs` exige borda livre ao redor da máscara para degradês, amostras próximas e traços. As reconstruções são estimativas. Um rosto ou contorno encoberto exige revisão manual.

## 5. Definir a tipografia

Use `typography` na raiz como objeto ou caminho para um perfil JSON. `typography.mjs` grava `typography.json` na prova. Este exemplo usa uma família instalada. Substitua pelos dados reais de fonte e licença.

```json
{
  "version":1,"work":"series-a","size":24,"min":15,
  "manifest":[{"family":"Comic Neue","license":"OFL-1.1"}],
  "roles":{"dialogue":{"font":"Comic Neue","weight":600,"scale":1,
     "italic":false,"caps":true,"leading":1.1,"padding":0.07}},
  "speakers":{"A":{"approved":true,"roles":{"dialogue":{"weight":700}}}}
}
```

No manifesto opcional, cada família exige a declaração de licença. Para registrar um arquivo local, acrescente `file` com o caminho de um TTF ou OTF relativo ao perfil e `sha256` com o resumo hexadecimal real. Para perfil embutido, use o diretório da ficha. O perfil salvo registra a origem pelo resumo e não inclui o arquivo. Conserve o manifesto de entrada para registrar a fonte em outra máquina. Confira licença, cobertura de glifos e substituições à mão.

Os papéis incluem `dialogue`, `thought`, `shout`, `whisper`, `hesitation`, `narration`, `aside`, `caption`, `radio`, `sign`, `chant` e `effect`. Confira a função no quadro antes de escolher. A fonte explícita da região prevalece. `scale` multiplica o corpo nominal, `leading` orienta a entrelinha e `padding` reserva uma fração do lado menor. Em efeitos vetoriais use pesos de 100 a 900 em passos de 100.

## 6. Ajustar as falas

`layout.mjs` mede os glifos em cada faixa disponível, procura um eixo comum e favorece pontas mais curtas nos balões ovais. O perfil `manga` usa maiúsculas. Defina `caps:false` quando a caixa for significativa. Informe `lang` para o idioma de destino. A heurística de palavras funcionais assume português se omitido. As quebras automáticas pressupõem palavras separadas por espaços. Confira manualmente outras escritas e o sentido de leitura.

Antes de reduzir o corpo, experimente `lines`. As linhas unidas por um espaço devem reproduzir `text`. Use espaço inseparável para manter palavras juntas. Em `smart`, `variation` permite por padrão redução de 15% do máximo. Confira as falas vizinhas, a condição, a negação e o ritmo antes de justificar uma exceção. Uma colisão ou estouro exige nova prova.

## 7. Redesenhar sons na arte

Defina `role:"effect"`, `effect.area`, os pontos e limites de `effect.ink` e as partes em `effect.parts` conforme o [guia de efeitos](manga.md). A soma dos textos das partes deve reproduzir a inscrição. Para uma parte com fonte, experimente o exemplo a seguir dentro da área autorizada.

```json
{"text":"BUM","font":"Comic Neue","frame":[55,70,170,75],"fit":"contain",
 "vector":true,"curve":8,"perspective":0.2,"weights":[700,800,900],
 "outline":3,"outer":{"width":2,"color":"#000000"}}
```

`effects.mjs` ajusta as proporções em `contain`. Para reproduzir o alongamento original, use `fit:"stretch"` por parte e confira `lettering` na prova. A máscara delimita a remoção. Quando a fonte perder a forma, use `path` para ajustar a silhueta de cada letra. Mantenha as partes em ordem textual mesmo quando ocuparem áreas separadas. Aplique o [teste de leitura](manga.md#teste-de-leitura-das-onomatopeias) antes da aprovação. `curve` usa pixels, `perspective` vai de −0,8 a 0,8 e `weights` exige um peso por grafema. Para traços manuais, use `path` absoluto sem deformação automática. Proteja detalhes com `effect.protect`. Confira a seleção em `NNNN.effects.png`. Vermelho marca remoção, azul indica a inscrição e violeta mostra sobreposição.

## 8. Montar e conferir camadas

```sh
node manga.mjs build book.json proof-01
```

Use uma pasta nova. Abra `compare.html` com os PNGs ao lado. Com `layers:true`, `layers.mjs` salva por página o OpenRaster `.layers.ora`, o SVG agrupado `.layers.svg`, o manifesto `.layers.json` e as imagens `.clean.png`, `.cleanup.png`, `.dialogue.png` e `.effects-layer.png`. A base do OpenRaster pode usar o fundo limpo para preservar transparências. Confira também no editor de destino. O SVG pode depender de fontes locais. Refaça a montagem após mudar a ficha ou retocar camadas.

Ative também `layerDetail:true` para nove camadas no OpenRaster. De baixo para cima, são original, limpeza, restauração, máscaras, diálogo, narração, onomatopeias, correções e revisão. As guias ocultas são auxiliares. O SVG mantém o texto editável.

## 9. Interpretar a avaliação visual

`critic.mjs` rasteriza o texto em uma camada de teste e mede tinta, margem, desvio do centro, densidade e baixo contraste sobre o fundo limpo. `optimizer.mjs` compara até três tentativas da mesma fala. Em `layout.json`, confira `optimization.alternatives`, `selected` a partir de zero, `corrected`, `warnings` e `score` de 0 a 100. A pontuação orienta a escolha entre composições. Ela não mede a qualidade da tradução. Confira sentido, falante, tom, ordem e glifos conforme `manualReview`. Inspecione também o PNG final com todos os efeitos.

## 10. Dar continuidade à obra

Depois da revisão, indique na próxima ficha `"memory":"proof-01/memory.json"` e `"typography":"proof-01/typography.json"`. Mantenha o identificador `work`. `studio.mjs` acompanha falantes, termos, alertas, sequência e efeitos reutilizáveis. Só importe dados conferidos e permitidos naquele ponto da história. No perfil tipográfico, apenas estilos de falantes com `approved:true` persistem. Confira o contexto antes de usar `effect.use` com um identificador anterior e texto idêntico.

## 11. Medir custos e distribuir

Use PNG ou JPEG estático, com menos de 64 MiB e até 32 milhões de pixels por imagem. Compare `build-stats.json` sob as mesmas condições. Confira a versão do Node, duração total, pico de memória residente em KiB, tempos e bytes dos PNGs por página. A montagem é sequencial, mas a preparação das edições mantém dados em memória.

Em prova interna sem `delivery`, `compact:true` referencia os originais em arquivos locais `NNNN.source.jpg` ou `NNNN.source.png`. Mantenha esses arquivos com os HTMLs. Com `delivery`, os originais ficam incorporados mesmo em modo compacto. Para distribuir as ferramentas, mantenha juntos os módulos importados e confira a instalação em diretório novo. Não distribua originais, perfis privados, provas, dependências ou fontes sem autorização.

## 12. Comparar, revisar e verificar

Para comparar duas versões, preserve a prova anterior e use os mesmos textos, fontes, páginas e coordenadas. Cada pasta precisa de `layout.json` e PNGs correspondentes aos identificadores. Use uma pasta nova para o resultado.

```sh
node benchmark.mjs proof-00 proof-01 comparison book.json
node delivery.mjs prepare book.json proof-01 review-01.json
```

Abra `comparison/index.html` e confira contagens, resumos SHA-256 e alertas em `comparison/summary.json`. Magenta indica diferenças entre provas, laranja indica mudanças externas e vermelho marca alterações em áreas protegidas. A ficha opcional fornece `box`, `masks`, `effect.area` e `page.protect`. Confira a correspondência por ordem ou `page.id`. Sem ficha, a comparação não verifica áreas externas ou protegidas. Examine também cada prova contra o original, inclusive dentro das máscaras.

O comando `prepare` exige `delivery`. Em `original` peça somente `html`. Em `localized` escolha entre `png`, `cbz`, `pdf` e `epub`. Em `both` acrescente `html` aos formatos localizados. Para PDF ou EPUB, ative respectivamente `pdf:true` ou `epub:true` na raiz. O PDF requer também `pdf-lib`. Os arquivos de camadas são provas auxiliares e precisam de conferência própria.

Em `localized` e `both`, faça a [revisão tipográfica](manga.md#revisão-tipográfica-após-a-diagramação) de cada região recomposta. O total `styleChecks` é independente da contagem de alertas. Em `styleReview`, compare a fonte ou o traço vetorial com o original e os quadros vizinhos. Registre a voz, a intensidade ou a ação em `context` e explique em `assessment` como o estilo visível transmite essa intenção. Use observações distintas de pelo menos 12 caracteres cada. Se a escolha destoar, mantenha `approved: false`, corrija a composição e gere nova prova e ficha. A verificação exige `approved: true` em todas as entradas. O modo `original` preserva a arte e dispensa essa lista.

Reabra cada formato solicitado, em sequência, na escala de leitura e em tamanho nativo. A pessoa responsável deve comparar texto e imagem, registrar evidência específica em `evidence` e justificar cada `alerts[i].resolution` com pelo menos 12 caracteres por campo. Só depois de concluir as revisões marque `finalReview` e `visualReview` como verdadeiros. Corrija falhas na origem e gere nova prova e revisão antes de verificar.

```sh
node delivery.mjs verify book.json proof-01 review-01.json
```

A verificação confere o registro de revisão, a ficha e os arquivos vinculados. A aprovação editorial cabe à pessoa responsável. Entregue apenas os formatos combinados e indique as regiões mantidas na arte.

## Módulos para copiar

[art.mjs](../tools/art.mjs) · [benchmark.mjs](../tools/benchmark.mjs) · [critic.mjs](../tools/critic.mjs) · [delivery.mjs](../tools/delivery.mjs) · [editions.mjs](../tools/editions.mjs) · [effects.mjs](../tools/effects.mjs) · [layers.mjs](../tools/layers.mjs) · [layout.mjs](../tools/layout.mjs) · [manga.mjs](../tools/manga.mjs) · [ocr.mjs](../tools/ocr.mjs) · [optimizer.mjs](../tools/optimizer.mjs) · [pipeline.mjs](../tools/pipeline.mjs) · [renderer.mjs](../tools/renderer.mjs) · [restoration.mjs](../tools/restoration.mjs) · [segmentation.mjs](../tools/segmentation.mjs) · [studio.mjs](../tools/studio.mjs) · [typography.mjs](../tools/typography.mjs) · [vision.mjs](../tools/vision.mjs)
