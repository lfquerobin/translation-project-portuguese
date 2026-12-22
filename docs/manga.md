# Diagramação de mangá e outros perfis

Copie todos os módulos .mjs juntos. Para segmentação, restauração, camadas e prova comparativa, siga o [fluxo visual](visual-pipeline.md).

[Combine a entrega](imagens.md) antes de traduzir. “Novas imagens traduzidas” pede cópias com diagramação local, sem recriar a página. Defina unidade e sentido de leitura. Confira falantes, pausas, revelações entre quadros e continuidade. Só reúna unidades já revisadas. Uma prova de montagem ainda precisa de revisão visual.

| Perfil | Ponto de partida |
| --- | --- |
| manga | Balões arredondados, maiúsculas e texto horizontal |
| comic | Balões com caixa mista |
| novel | Prosa ilustrada e legendas retangulares |
| info | Rótulos compactos e mapas |
| facsimile | Margens estreitas e escolha manual de fonte para reproduzir a edição |

## Revisão do capítulo

Leia em sequência somente as páginas autorizadas. Antes de diagramar, identifique falante, interlocutor, sujeito implícito, ação e revelação em cada quadro. Confira a passagem do último quadro aprovado para a entrada seguinte. Confronte o furigana com o desenho e as leituras anteriores. Distinga grafia de nome e leitura. Registre formalidade, contrações, pausas, pronomes e mudanças de emoção. Leia em voz alta sem olhar o original e depois confira negação, condição, autoria da ação, humor e tempo da resposta. Se faltar espaço, mude primeiro a quebra. Tente uma versão mais curta e confira o sentido de volta. Preserve a condição até em balão apertado. Uma divisão possível é “E SE EU FOR… / O QUE VOCÊ / VAI FAZER?”. Compare a densidade dos balões na dupla em tamanho de leitura.

Mantenha [studio.mjs](../tools/studio.mjs), [art.mjs](../tools/art.mjs), [editions.mjs](../tools/editions.mjs) e [delivery.mjs](../tools/delivery.mjs) junto dos demais módulos. Siga o [procedimento por capítulo](capitulo-manga.md) para configurar os campos e revisar.

## Preparar a página

Use [manga.mjs](../tools/manga.mjs) com Node.js 18 ou superior. Em uma pasta separada com cópias de todos os módulos .mjs de diagramação, instale as dependências se autorizado. O compositor simples de imagens continua disponível sem esses pacotes.

```powershell
npm install --no-save --package-lock=false "@napi-rs/canvas@0.1.100" jszip@3.10.1
node manga.mjs detect 01.jpg candidatos.json
```

Use JPEG ou PNG estático, na orientação correta, e fichas locais confiáveis. A detecção procura áreas claras com tinta escura e sugere retângulos. Confira cada candidato na página. Remova falsos positivos, acrescente regiões perdidas, separe balões unidos e ordene pela leitura. A detecção não reconhece caracteres. Não aplique máscaras sem inspeção.

Salve a ficha em UTF-8 com caminhos relativos a ela. Liste as falas e efeitos na ordem de leitura. Exemplo com efeito mantido na arte e traduzido na legenda.

```json
{"title":"01","profile":"manga","size":24,"min":15,
 "delivery":{"mode":"both","method":"local","formats":["html","png"]},"pages":[
  {"image":"01.jpg","regions":[
    {"source":"待って！","text":"Espere!","role":"shout","box":[30,40,155,180],"masks":[[88,65,40,120]]},
    {"source":"ドン","text":"BUM","role":"effect","keep":true}
  ]}
]}
```

## Ajustar e conferir

Confira a página inteira no tamanho de leitura e depois amplie os balões. Em falas horizontais de várias linhas, o compositor alinha as linhas de base a intervalos iguais quando os acentos e as descendentes cabem. Se faltar espaço, mantém a centralização vertical individual. Procura um eixo comum dentro do contorno. Quando isso é impossível, desloca só o necessário em cada faixa. Efeitos e texto girado conservam o ajuste próprio.

Compare a fala com as vizinhas. Se um balão alto formar uma coluna de palavras soltas, teste quebras por sentido em `lines` antes de reduzir a letra. Se uma cauda puxar o bloco para o lado, ajuste `box` ao corpo do balão sem incluir a cauda e confira as máscaras. Verifique acentos, reticências e distância da borda também em balões invertidos.

- Use `box` para a composição e `masks` para a tinta de origem. Cada retângulo indica esquerda, topo, largura e altura em pixels. Divida as máscaras para contornar desenhos e rabichos. Use `inverse: true` para letras brancas sobre preto. Em degradês suaves, `repair: true` interpola a cor das bordas. Em retículas e traços complexos, restaure o fundo separadamente ou mantenha a região com `keep: true` e registre a localização pendente. Confira a inclinação e a energia das onomatopeias à mão.
- Escolha fontes instaladas, licenciadas e com acentos. Nenhuma fonte é distribuída. No livro, use `font` para a família geral ou `fonts` por função. Por exemplo, `"fonts":{"shout":"Impact","dialogue":"Comic Sans MS"}`. Defina `size` nominal e `min` mínimo em pixels. Por região, ajuste `font`, `size` máximo, `min`, `caps`, `padding` como fração do lado menor, `oval` e `contour`. Use `angle` de −90 a 90 graus para inclinar efeitos e gritos. Use espaço inseparável entre palavras que devem permanecer na mesma linha. Confira glifos especiais, como corações e notas musicais. Só desligue a detecção de contorno em área conferida.
- Use `role` para diálogo (`dialogue`), pensamento em itálico (`thought`), grito (`shout`), sussurro (`whisper`), hesitação com entrelinha maior (`hesitation`), narração (`narration`) ou efeito (`effect`). Preserve diferenças de caixa relevantes. O compositor mede os glifos, procura largura livre por linha e equilibra quebras em idiomas separados por espaços. Releia cada grupo de sentido. Nunca elimine informação para caber.

```powershell
node manga.mjs build livro.json pasta-nova
```

Se houver colisão ou estouro, corrija a ficha e repita em nova pasta. Considere provisórias as páginas de uma execução interrompida.

A montagem produz provas. Abra `compare.html` junto dos PNGs e confira em `layout.json` as fontes efetivas, quebras e regiões preservadas. O compositor compara os pixels com a página decodificada e interrompe a montagem se detectar mudanças fora das caixas e máscaras. Danos dentro delas exigem inspeção visual. Mantenha as provas internas separadas da entrega.

## Verificar a entrega

Registre em `delivery` na raiz da ficha o modo e os formatos combinados antes de montar. Use `method` igual a `local`. Para páginas em PNG e capítulo em CBZ, use o seguinte campo no lugar da escolha anterior.

```json
{"delivery":{"mode":"localized","method":"local","formats":["png","cbz"]}}
```

- `original` exige apenas `html` para a arte intacta com tradução abaixo. Informe os textos em ordem. Dispense máscaras.
- `localized` exige um ou mais de `png`, `cbz`, `pdf`, `epub`. Em `both`, inclua também `html`. Ative `pdf` ou `epub` na raiz da ficha exatamente quando esse formato estiver na lista.
- Para só texto, não monte páginas. Para SVG editável ou outro formato fora da lista, confira a exportação separadamente conforme os [critérios visuais](imagens.md#conferir-a-entrega). Não declare que o comando verificou um formato que ele não cobre.

```powershell
node manga.mjs build livro.json prova-01
node delivery.mjs prepare livro.json prova-01 revisao-01.json
```

O comando `build` sem `delivery` permite gerar provas antigas, mas não gera o registro `delivery.json` exigido para aprovação. Preserve a pasta inteira. O comando `prepare` cria uma ficha de revisão pendente em arquivo novo e confere os hashes dos insumos e arquivos registrados.

Reabra cada entrega em escala real e de leitura. Confira todas as páginas em ordem, inclusive dentro dos volumes. Verifique traduções, efeitos, glifos, resíduos, sobreposições, molduras e áreas protegidas. Corrija danos e omissões. Para cada alerta resolvido, explique em `alerts[i].resolution` o que conferiu, inclusive quando preservou uma inscrição. Registre em `evidence` as páginas, o que comparou e o resultado. Cada justificativa e a evidência precisam de pelo menos 12 caracteres. Marque `finalReview` e `visualReview` como `true` somente após realizar a revisão final obrigatória e a inspeção visual. Mantenha também o registro editorial da obra.

```powershell
node delivery.mjs verify livro.json prova-01 revisao-01.json
```

Se falhar, mantenha a entrega pendente. O comando confere consistência e versões, sem atestar o julgamento humano. Após emenda, repita a revisão aplicável, monte em nova pasta, refaça as verificações e use uma nova ficha. Entregue todos os arquivos combinados.

Inspecione em tamanho de leitura e escala real. Confira acentos, palavras isoladas, pontuação, sobreposições, menores tamanhos, consistência entre páginas, contornos e desenho fora das máscaras. O SVG depende das fontes instaladas no leitor. O PNG fixa a aparência. Registre separadamente efeitos preservados e localização completa.

### Conferência da composição

Em balões ovais, as quebras automáticas favorecem linhas centrais mais largas. O PNG usa o corpo escolhido para o SVG. Abra ambos com a mesma família instalada. Confira a pontuação na borda e compare o peso da fala com o da página anterior. Indique `lang` conforme a edição. As preferências por grupos de palavras do português se aplicam a `pt`, suas variantes e ao padrão sem idioma explícito. Use `lines` quando a pausa ou a intenção exigir outra divisão.

Examine o fundo limpo antes de sobrepor a tradução. Compare cada coluna do original com as máscaras, inclusive os últimos sinais abaixo da fala. Um contador de resíduos igual a zero só informa o que ocorreu dentro delas. Em fundo uniforme, a seleção isolada consulta a borda para evitar sombras de compressão. Em degradês suaves, use `repair: true` com duas bordas opostas livres. Evite essa técnica em rostos, hachuras e retículas.

Para retículas, use uma amostra intacta em `effect.patches[].tile` com `align: true`. Compare a continuidade da borda ampliada e o padrão em tamanho de leitura. Consulte `tones` em `layout.json`, especialmente `tileSize`, `samples` e `phase.error`. Se a fase for incerta, a revisão da entrega localizada exige justificar `toneReview` mesmo sem OCR. Corrija a amostra antes de aprovar uma emenda visível.

## Onomatopeias na arte

Em partes com fonte, o padrão `fit: "contain"` preserva a proporção e reserva o contorno em pixels dentro do quadro antes da rotação. Ajuste `weight` de 100 a 900 em passos de 100 e `italic` conforme a direção do gesto. Confira `lettering` na prova. Se o efeito ficar pequeno, amplie o quadro ou divida o som em partes. Reserve `fit: "stretch"` para deformação intencional ou reprodução do ajuste anterior. Para traços claros em preto, use `inverse: true` no grupo de tinta, com preenchimento preto por padrão, e defina `fill` branco e `edge` preto na nova inscrição.

Mantenha [effects.mjs](../tools/effects.mjs) ao lado de manga.mjs. Leia o quadro todo antes de separar os caracteres. Identifique o que produz o som ou se a escrita indica movimento, pausa ou reação. Traduza o efeito pelo ritmo e pela intensidade no contexto. Confira repetições uma a uma. Preserve a posição, o peso, a inclinação, o afilamento das pontas, o contorno e a progressão do tamanho. Mantenha a mesma leitura no roteiro e na camada localizada.

Na ficha, substitua `keep` por `effect`. As coordenadas abaixo são ilustrativas. Escolha os pontos na página real em resolução integral.

```json
{"source":"ドン","text":"BUM","role":"effect","effect":{
  "area":[10,10,280,200],
  "ink":[{"seeds":[[50,90],[80,75]],"limit":6500,"grow":1}],
  "parts":[{"text":"BUM","font":"Impact","frame":[55,70,170,75],"angle":-12,"outline":3}]
}}
```

1. Defina `area` em pixels da página para limitar a edição. O retângulo não apaga o desenho. Em cada grupo de `ink`, escolha em `seeds` um ponto [x,y] por traço escuro desconectado. `limit` limita o total de pixels conectados antes da expansão. `threshold` usa brilho de 0 a 255, com padrão 147. `grow` expande a seleção de 0 a 12 pixels. Confira ampliado antes de aumentar esses valores. Rejeite qualquer vazamento para o desenho.
2. Use `fill` em cor uniforme, branca por padrão para tinta escura. Para textura repetida, use `sample` com [dx,dy] para copiar da página intacta. Para fundo restaurado à parte, indique em `plate` na página o caminho da imagem de mesmas dimensões e no grupo use `plate: true`. Só os pixels selecionados são copiados. Se o traço se fundir ao desenho e não houver separação segura, mantenha a tradução adjacente e registre a pendência.
   - Use uma única origem de cor por grupo de tinta. Para corrigir trechos específicos, use `patches` dentro de `effect`. Por exemplo, `"patches":[{"box":[40,70,36,40],"tile":[12,14,12,12]}]` repete uma amostra intacta de 12 × 12 pixels apenas na seleção que cruza a caixa. Use `fill` no lugar de `tile` para uma cor lisa. Confira a continuidade da retícula.
   - Em `effect.protect`, liste retângulos em pixels que esse efeito não pode tocar, como olhos e bordas de quadros. Uma interseção interrompe a montagem.
3. A concatenação dos textos em `parts` deve reproduzir `text`. Escolha `font` instalada e `frame` [esquerda,topo,largura,altura] antes da rotação `angle` em graus. Para letras desenhadas à mão, use `path` em pixels absolutos com comandos M, L, Q, C e Z. Use `stroke` em pixels para traços abertos ou omita para formas preenchidas. `fill`, `edge` e `outline` controlam a tinta, a cor e a largura do contorno. Confira o texto de cada desenho, inclusive a pontuação.
4. Compare o original, o fundo limpo incorporado ao SVG e o PNG. Confira retículas, linhas, sobreposições, resíduos de caracteres e legibilidade. Verifique em `layout.json` a contagem dos pixels selecionados e impressos por efeito. Cada página com efeitos ganha uma prova transparente `NNNN.effects.png`. Vermelho indica a remoção, azul a nova inscrição e violeta a sobreposição. Essa prova fica fora do CBZ. A contagem não certifica a reconstrução da arte oculta. Reabra o CBZ e confira a sequência. Mantenha notas de restauração fora da leitura.

## Sem legendas

Use `"inArt":true` na raiz da ficha para páginas localizadas sem rodapé. O compilador recusa `keep:true` nesse modo. Não transforme um efeito difícil em legenda silenciosamente. A página de comparação omite a lista. O HTML de originais continua sendo uma referência separada, com o roteiro. Entregue o PNG ou CBZ localizado para leitura sem texto externo.

1. Marque cada ocorrência, inclusive repetições. Distingua voz, impacto, movimento, silêncio e pausa. Preserve escala relativa, direção, intensidade e ritmo. Resolva os efeitos no quadro em que ocorrem. Só para pontuação já idêntica use `{"source":"……","text":"……","unchanged":true}`.
2. Prefira substituir a tinta. Em fundo simples, importe `proposeInk` de `effects.mjs` e chame `proposeInk(rgba,W,H,[x,y,w,h])` com RGBA de oito bits. A proposta exclui componentes que tocam a borda. Confira `edge` e cada traço antes de passar o `group` revisado em `effect.ink`. Se vier nulo, refaça a seleção. A caixa pode conter linhas do desenho. A proposta não distingue semântica. Em fundo complexo, use pontos e remendos ou uma base restaurada e verificada.
3. Se a inscrição dividir traços com a arte e a substituição for insegura, componha o som traduzido em área livre junto à ação. Registre a razão e confira a leitura na página inteira. Este modo mantém o original visível e abre um alerta individual. Se o pedido exigir remoção total, use `"inArt":"replace"` para bloquear também esse recurso e prepare uma máscara ou base corrigida. A trava verifica a ficha, não detecta escrita omitida.
4. Use `fit:"inside"` com texto de fonte simples para incluir rotação e contorno no espaço disponível. Preserve a proporção. Se ficar pequeno, ajuste a área ou divida em partes. O exemplo abaixo mantém o traçado original. Troque as coordenadas por medidas reais da página.

```json
{"source":"ドン","text":"BUM!","role":"effect","effect":{
  "mode":"inline","reason":"O traço cruza o rosto. Há espaço livre junto ao impacto.",
  "area":[410,300,128,70],
  "parts":[{"text":"BUM!","frame":[410,300,128,70],"fit":"inside","angle":-12,"outline":3}]
}}
```

Revise a página sem roteiro. Confira sobras, máscaras, traços protegidos, glifos, ritmo e colisões. No relatório, separe substituição, inscrição dupla e pontuação mantida. Um alerta por tinta residual pode ser um contorno intencional. Compare o original, a base limpa e o resultado antes de justificar cada decisão.
