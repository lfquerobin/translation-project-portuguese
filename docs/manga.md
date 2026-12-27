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

### Prova visual de Liberta

Nos capítulos 1 e 2, o guia 1.5.0 produziu os mesmos oito PNGs que o guia 1.4.0. O resultado também coincidiu com as versões correspondentes da skill, 1.18.0 e 1.12.2. A comparação percorreu 20.584.960 posições de pixel em oito páginas de 1.360 × 1.892. Nenhum pixel diferiu entre versões. As 64 regiões incluíam 16 onomatopeias aplicadas à arte.

A ficha histórica não estava disponível. Usamos a mesma ficha reconstruída, com redação, máscaras e bases de restauração comuns. O teste mede a estabilidade da composição nessas condições. A edição diagramada à mão serviu como referência separada.

Ao conferir páginas semelhantes, amplie os balões menores e examine os contornos sobre a retícula. No capítulo 1, a fonte do grito da página 2 ficou densa nas duas versões. Na página 4, uma pergunta curta ficou com corpo de 15 px e pode exigir ampliação no celular. Compare também a ênfase de cada linha com a edição de referência.

### Conferência dos arquivos

Registre em `delivery` na raiz da ficha o modo e os formatos combinados antes de montar. Use `method` igual a `local`. Para páginas em PNG e capítulo em CBZ, use o seguinte campo no lugar da escolha anterior.

```json
{"delivery":{"mode":"localized","method":"local","formats":["png","cbz"]}}
```

- `original` exige apenas `html` para a arte intacta com tradução abaixo. Informe os textos em ordem. Dispense máscaras.
- `localized` exige um ou mais de `png`, `cbz`, `pdf`, `epub`, `psd`, `ora`, `svg`. Em `both`, inclua também `html`. Ative `pdf` ou `epub` na raiz da ficha exatamente quando esse formato estiver na lista.
- Para só texto, não monte páginas. Para outro formato fora da lista, confira a exportação separadamente conforme os [critérios visuais](imagens.md#conferir-a-entrega). Não declare que o comando verificou um formato que ele não cobre.

```powershell
node manga.mjs build livro.json prova-01
node delivery.mjs prepare livro.json prova-01 revisao-01.json
```

O comando `build` sem `delivery` permite gerar provas antigas, mas não gera o registro `delivery.json` exigido para aprovação. Preserve a pasta inteira. O comando `prepare` cria uma ficha de revisão pendente em arquivo novo e confere os hashes dos insumos e arquivos registrados.

### Revisão tipográfica após a diagramação

Abra a exportação ao lado do original, com os quadros vizinhos. Sem consultar a ficha, leia em tamanho normal. Que voz, emoção, volume ou movimento as letras sugerem? Compare com a intenção da cena. Um pensamento hesitante parece um grito? Um impacto seco parece uma fala comum? Um sussurro pode ser discreto sem ficar ilegível. Preserve contrastes intencionais, inclusive ironia e mudanças de tom da mesma personagem.

Confira a 100% a família e a variante visíveis, peso, tamanho relativo, inclinação, espaçamento, acentos e contorno. Compare com o estilo combinado para a obra e com ocorrências semelhantes. Procure fontes substituídas, glifos destoantes e quebras que mudem a ênfase. Confira também o [gesto das onomatopeias](#teste-de-leitura-das-onomatopeias), inclusive letras vetoriais. Em SVG, confira a fonte no leitor de destino. Se houver dúvida, compare duas composições no mesmo quadro e escolha pela leitura e pelo contexto.

Em entregas localizadas ou mistas, `delivery.mjs prepare` cria `styleReview` para cada região recomposta, mesmo sem alertas. A ficha mostra a fonte e a variante registradas pelo compositor ou as partes do efeito. Verifique o resultado visível. Preencha `context` com a intenção na cena e `assessment` com a característica visível que a sustenta. Use observações distintas de pelo menos 12 caracteres cada. Marque `approved: true` só após conferir. Exemplo para CRAC! — `context` “A mandíbula se abre de repente.” e `assessment` “Os cortes angulosos reforçam a ruptura e as letras altas contornam o rosto sem ocultar os olhos.”

Se o estilo falhar, mantenha a região pendente, corrija a fonte ou o desenho das letras, exporte novamente e prepare uma ficha nova. Reconfira a sequência e todos os formatos. Para provas anteriores sem `styleReview`, execute `prepare` em outro arquivo e preserve a revisão antiga. `verify` exige o registro vinculado à prova. O julgamento estético cabe ao revisor. Em fluxos manuais, faça a mesma comparação no registro da obra.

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

Em partes com fonte, o padrão `fit: "contain"` preserva a proporção e reserva o contorno em pixels dentro do quadro antes da rotação. Ajuste `weight` de 100 a 900 em passos de 100 e `italic` conforme a direção do gesto. Confira `lettering` na prova. Para efeitos alongados, ajuste `fit:"stretch"` por parte ou use `path`. Sempre aplique o [teste de leitura](#teste-de-leitura-das-onomatopeias). Para traços claros em preto, use `inverse: true` no grupo de tinta, com preenchimento preto por padrão, e defina `fill` branco e `edge` preto na nova inscrição.

Mantenha [effects.mjs](../tools/effects.mjs) ao lado de manga.mjs. Leia o quadro todo antes de separar os caracteres. Identifique o que produz o som ou se a escrita indica movimento, pausa ou reação. Traduza o efeito pelo ritmo e pela intensidade no contexto. Confira repetições uma a uma. Preserve a relação com a ação, o peso, a inclinação, o afilamento das pontas, o contorno e a progressão do tamanho. Mantenha a mesma leitura no roteiro e na camada localizada.

### Teste de leitura das onomatopeias

1. **Mapeie o gesto antes de limpar.** Leia o quadro inteiro. Se houver uma prova aprovada de efeito semelhante, consulte-a para manter o estilo da obra. Para cada ocorrência, identifique onde começa e termina em relação à ação, quantos grupos ocupa, o eixo, a inclinação, a altura relativa, o alongamento e o que precisa ficar visível. Separe a máscara de remoção da composição das letras.
2. **Adapte o som ao espaço original.** Mantenha cada grupo no lado e na altura correspondentes, inclusive quando o efeito atravessa o quadro ou contorna um rosto. Distribua letras e pontuação na ordem de leitura da tradução. Preserve o ritmo das repetições. Se o comprimento mudar, ajuste espaçamento, largura das letras e divisão entre grupos antes de deslocar o som. Se houver conflito com a leitura ou com a arte protegida, faça o menor ajuste necessário e registre o motivo.
3. **Estilize de acordo com o traço.** Reproduza o alongamento intencional, inclusive quando extremo. Para uma ruptura seca, experimente pontas, cortes e espessura variável. Para um sopro arredondado e leve, acompanhe a curva e a leveza. Preserve também efeitos discretos. Escolha uma fonte expressiva compatível ou desenhe só as letras em vetores. Ajuste cada letra para manter aberturas internas, separação e contorno. Não aplique a mesma deformação a toda a página.
4. **Confira em duas escalas.** Compare original e exportação lado a lado no tamanho de leitura. O efeito ocupa os mesmos lugares, tem a mesma força e conduz o olhar pela ação? Oculte o roteiro e leia de primeira, inclusive a pontuação. A 100%, compare original, fundo limpo e entrega. Procure resíduos, halos, retículas interrompidas, cortes acidentais, letras fundidas e detalhes encobertos. Registre em `evidence` página, efeito, posição, estilo, leitura e estado do fundo. Corrija e repita as duas verificações. Sem solução segura, preserve a última prova e registre a pendência.

**Exemplo de ruptura.** Se o original enquadra o rosto com traços longos à esquerda, mais curtos à direita e uma marca final abaixo, teste **CR** alto à esquerda, **AC** à direita e **!** junto à marca final. Use o mesmo desenho angular e contorno nos dois lados. Se a leitura sair “AC–CR”, ajuste a hierarquia e o alinhamento. Se o original tiver um único grupo, mantenha **CRAC!** unido. Use a composição aprovada como referência para efeitos semelhantes, medindo cada nova ocorrência.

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
4. Quando a fonte já tiver a proporção desejada, use `fit:"inside"` para incluir rotação e contorno no espaço disponível. Para alongamentos e formas especiais, aplique o [teste de leitura](#teste-de-leitura-das-onomatopeias). O exemplo abaixo mantém o traçado original. Troque as coordenadas por medidas reais da página.

```json
{"source":"ドン","text":"BUM!","role":"effect","effect":{
  "mode":"inline","reason":"O traço cruza o rosto. Há espaço livre junto ao impacto.",
  "area":[410,300,128,70],
  "parts":[{"text":"BUM!","frame":[410,300,128,70],"fit":"inside","angle":-12,"outline":3}]
}}
```

Revise a página sem roteiro. Confira sobras, máscaras, traços protegidos, glifos, ritmo e colisões. No relatório, separe substituição, inscrição dupla e pontuação mantida. Um alerta por tinta residual pode ser um contorno intencional. Compare o original, a base limpa e o resultado antes de justificar cada decisão.

## Restauração por região

Use [revision.mjs](../tools/revision.mjs) com a ficha exata da prova sem legendas e o diretório de saída do comando `build`. Trabalhe em pastas novas. Mantenha as imagens e as decisões fora do repositório. Nunca aprove por pontuação automática. A etapa atua só sobre as entradas `inline` e conserva as demais regiões. O arquivo de referência fixa ficha, originais, PNGs e relatório por SHA-256. Não o regenere para encobrir divergências.

```sh
node manga.mjs freeze book.json lock.json baseline
node manga.mjs proof plan.json preview
node manga.mjs proof plan.json preview-detail 1,3
node manga.mjs restore reviewed.json edition
```

```json
{
  "sheet":"book.json","base":"baseline","lock":"lock.json",
  "protect":{"1":[{"kind":"face","box":[30,42,91,104]}]},
  "regions":{"1.2":{
    "level":1,"boxes":[[144,112,92,60]],"note":"Tinta isolada no papel.",
    "ink":[{"seeds":[[151,124]],"threshold":147,"grow":1,"limit":750}],
    "proposedFrames":[[148,116,84,50,-8,2]],
    "candidates":[{"method":"ink"},{"method":"gradient"}]
  }},
  "approvals":{}
}
```

O exemplo supõe uma única inscrição dupla na segunda região da primeira página. Ajuste as medidas. Os caminhos do plano são relativos ao JSON. As imagens da ficha são relativas à ficha. A terceira linha mostra uma prova parcial opcional.

1. Registre cada ocorrência em `regions` com chave página.região a partir de 1. Classifique o fundo observado. Nível 1 corresponde a cor lisa, 2 a degradê, 3 a retícula, 4 a linhas, 5 a cabelo, roupa ou objeto e 6 a anatomia. Marque manualmente as zonas sensíveis em `protect` por página com `face`, `hands`, `objects`, `text`, `panel` ou `art`. A moldura tem proteção geométrica adicional. A ferramenta não reconhece faces automaticamente.
2. Use caixas em pixels para delimitar a área autorizada. Sem máscara segura, omita `ink` e registre o motivo. As sementes seguem as regras dos efeitos. Um `polygon` opcional por grupo limita a tinta por pontos absolutos. A lista `protect` de cada região contém retângulos que também bloqueiam a propagação. Confira os dois lados de cada corte.
3. Compare até seis alternativas. `ink` usa a tinta selecionada, amostras e `patches`. Também há `solid`, `gradient`, `tone` com `tile`, `lines`, `patch` e `plate` com imagem restaurada local nas mesmas dimensões. Em `curves` de cada alternativa, forneça quatro pontos de Bézier por traço em `points`, `width` e `color`. Só os pixels da máscara recebem o traço. Confira as extremidades e a fase da retícula. O custo mede a descontinuidade média de luminosidade na borda. O limite padrão de 48 pode ser ajustado com `maxSeam`. Para testar uma alternativa específica use `pick` a partir de zero e gere nova prova.
4. Para mover o português para o espaço restaurado, indique em `proposedFrames` uma lista por parte com x, y, largura, altura e, opcionalmente, ângulo, contorno, cor e cor da borda. O motor precisa reproduzir a impressão anterior com as mesmas fontes. Os pixels de outros textos ficam bloqueados.
5. Compare original, PNG anterior, `.mask.png` (área da intervenção), `.clean.png` (fonte limpa antes da nova inscrição) e PNG proposto. Procure vestígios, cortes, perda de volume e oclusão de olhos, mãos e objetos. Em `reviewed.json`, cópia do plano, registre em `approvals` na mesma chave o `ticket` de `review.json` e uma justificativa em `note` com pelo menos 12 caracteres. Os níveis 5 e 6 exigem também `artReviewed:true` após revisão do desenho. Deixe sem aprovação se a reconstrução alterar a expressão ou exigir invenção de anatomia.
6. Confira em `review.json` as regiões aceitas e preservadas. Uma aprovação ausente ou desatualizada mantém a inscrição anterior. Uma referência divergente interrompe o lote. Verifique os PNGs e descompacte `localized.cbz`. Compare as duas implementações página a página. A edição é uma revisão raster. Os SVGs, ORAs e recibos da versão anterior continuam vinculados à prova antiga. Não os entregue como atualizados.

### Revisão incremental da arte

Use [structure.mjs](../tools/structure.mjs) para analisar as linhas que cruzam uma inscrição. Siga estes doze passos quando uma prova já tiver regiões restauradas.

1. Congele a ficha original com o diretório da **última edição aprovada**. Guarde o arquivo de bloqueio e a edição separados da saída. Só inclua em `regions` itens ainda em `inline`. O comando verifica a assinatura dos PNGs revisados e preserva os itens `restored`.
2. Para tinta unida ao desenho, use uma máscara PNG binária opaca, do tamanho da página. Em `mask`, branco autoriza o reparo e preto bloqueia. Use nível 5 ou 6, sem `ink`. A função `structuralInk` separa tinta isolada e traços ligados ao exterior. Confira as junções.
3. Delimite rosto, mãos, objetos, textos e molduras com `protect`. Uma moldura automática só admite reparo com nível 6, `repairPanel:true`, máscara e `plate`. Limite a passagem de letras sobre a borda a faixas estreitas em `panelCrossings`. Proteções explícitas continuam bloqueadas.
4. Examine os pontos de entrada com `edgeTangents`. Ligue pares confirmados com `continuation` e passe o resultado em `curves`. Nunca complete anatomia ambígua por proximidade.
5. Para hachuras paralelas ou radiais, informe na alternativa `speed` com `starts`, `length`, `width` e `direction` ou `focus`. Confira a direção e a espessura nos dois lados.
6. Quando o motivo se repetir em outro quadro, indique o PNG em `reference` e uma alternativa de método `reference` com `anchors` contendo `box` de origem e dois pares correspondentes em `from` e `to`. Confira escala, rotação, perspectiva e retícula. Se o motivo não coincidir, descarte a amostra.
7. Inspecione a sobreposição `.risk.png`. Vermelho indica pouco apoio visual, contraste alto ou proteção próxima. É uma estimativa, sem garantia de recuperação do desenho oculto.
8. Com `adaptive:true` e `proposedFrames`, compare a posição inicial e quatro deslocamentos de três pixels. O cálculo favorece cobrir reconstruções incertas e penaliza cobrir tinta externa. Para distribuir o som, use `texts` com uma parte por caixa, preservando o texto concatenado.
9. Execute `proof`. Confira em `review.json` os custos de restauração, o diagnóstico `structure` e os testes de posição em `placement`. Para fixar uma posição, use `placementPick` de 0 a 4 e gere nova prova.
10. Só aprove o ticket após conferir a arte limpa, as máscaras e a leitura. Se uma alternativa falhar, retire a aprovação daquela região e execute `restore` em outra pasta.
11. Mantenha ficha, fontes, máscaras, placas, plano e aprovações idênticos nas duas implementações. Guarde os registros anteriores junto com o novo relatório incremental.
12. Abra o CBZ, conte as páginas e compare os PNGs com a prova aprovada. Exija igualdade nas páginas intocadas, nas regiões já corrigidas e fora das máscaras de intervenção. Compare as saídas do guia e da skill. Interrompa a entrega se houver divergência.

## Arquivos de quadrinhos

Use cópias locais confiáveis de até 128 MiB. Instale as dependências básicas indicadas acima. Para PSD inclua ag-psd@34.4.1 junto aos demais pacotes Node. CBR requer libarchive com suporte a RAR (archiveint.dll em sistemas Windows compatíveis). Use diretórios novos. Exemplo de request.json

```json
{"work":"Paper Harbor","edition":"A","profile":"manga","confirm":true,"answers":{"delivery":"localized","formats":["psd","ora","svg","cbz"],"source_language":"en","target_language":"pt-BR","layers":"editable"}}
```

```sh
python -m src.translation_project configurar --request request.json --parent .
python -m src.translation_project configurar --request request.json --parent . --apply
python -m src.translation_project quadrinhos original.cbr pages
```

Confira book.json, a sequência e cada página decodificada contra a matriz. Preencha regiões, máscaras, original e tradução revisada conforme o exemplo anterior. A importação não transcreve balões. Escolha formats no configurador geral ou use a pergunta 12.1 (H PSD, I ORA, J SVG). A opção de camadas achatadas conflita com essas saídas. Em ficha manual, defina layers como true.

```sh
python -m src.translation_project configurar --project paper-harbor-manga --sheet pages/book.json --output pages/ready.json --apply
node tools/manga.mjs build pages/ready.json proof
node tools/delivery.mjs prepare pages/ready.json proof review.json
```

- CBR é entrada. As páginas PNG e JPEG recebem numeração em ordem natural. Confira páginas duplas. O fluxo não cobre senhas, arquivos multipartes ou extratores externos. Para entregar o capítulo compactado, use CBZ.
- A entrada PSD usa a composição salva em RGB de 8 bits. ORA usa mergedimage.png. SVG estático requer dimensões inteiras, formas simples e texto. A única imagem incorporada aceita é o fundo PNG limpo gerado pelo fluxo. Scripts, recursos externos e CSS ficam de fora.
- O fluxo cria cópias a partir da página decodificada. Os objetos e as camadas originais ficam na matriz. Cada página solicitada gera 0001.layers.psd, 0001.layers.ora ou 0001.layers.svg. O PSD inclui original oculto, fundo limpo, texto editável por linha e efeitos rasterizados. SVG mantém o texto editável. ORA separa camadas de pixels. Mantenha arquivos com originais em privado, salvo entrega autorizada.
- Confira a composição e as camadas de texto em tamanho de leitura. Verifique fontes, posição e rotação no editor de destino antes de entregar. Siga a revisão acima e execute `node tools/delivery.mjs verify pages/ready.json proof review.json`. Após edições, gere e revise novamente. O recibo vincula a aprovação aos arquivos exatos.
