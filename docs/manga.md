# Diagramação de mangá e outros perfis

Siga os [dois modos de tradução](imagens.md). Defina unidade e sentido de leitura. Confira falantes, pausas, revelações entre quadros e continuidade. Só reúna unidades já revisadas. Uma prova de montagem ainda precisa de revisão visual.

| Perfil | Ponto de partida |
| --- | --- |
| manga | Balões arredondados, maiúsculas e texto horizontal |
| comic | Balões com caixa mista |
| novel | Prosa ilustrada e legendas retangulares |
| info | Rótulos compactos e mapas |
| facsimile | Margens estreitas e escolha manual de fonte para reproduzir a edição |

## Preparar a página

Use [manga.mjs](../tools/manga.mjs) com Node.js 18 ou superior. Em uma pasta separada com uma cópia do script, instale as dependências se autorizado. O compositor simples de imagens continua disponível sem esses pacotes.

```powershell
npm install --no-save --package-lock=false "@napi-rs/canvas@0.1.100" jszip@3.10.1
node manga.mjs detect 01.jpg candidatos.json
```

Use JPEG ou PNG estático, na orientação correta, e fichas locais confiáveis. A detecção procura áreas claras com tinta escura e sugere retângulos. Confira cada candidato na página. Remova falsos positivos, acrescente regiões perdidas, separe balões unidos e ordene pela leitura. A detecção não reconhece caracteres. Não aplique máscaras sem inspeção.

Salve a ficha em UTF-8 com caminhos relativos a ela. Liste as falas e efeitos na ordem de leitura. Exemplo com efeito mantido na arte e traduzido na legenda.

```json
{"title":"01","profile":"manga","size":24,"min":15,"pages":[
  {"image":"01.jpg","regions":[
    {"source":"待って！","text":"Espere!","role":"shout","box":[30,40,155,180],"masks":[[88,65,40,120]]},
    {"source":"ドン","text":"BUM","role":"effect","keep":true}
  ]}
]}
```

## Ajustar e conferir

- Use `box` para a composição e `masks` para a tinta de origem. Cada retângulo indica esquerda, topo, largura e altura em pixels. Divida as máscaras para contornar desenhos e rabichos. Use `inverse: true` para letras brancas sobre preto. Em degradês suaves, `repair: true` interpola a cor das bordas. Em retículas e traços complexos, restaure o fundo separadamente ou mantenha a região com `keep: true` e registre a localização pendente. Confira a inclinação e a energia das onomatopeias à mão.
- Escolha fontes instaladas, licenciadas e com acentos. Nenhuma fonte é distribuída. No livro, use `font` para a família geral ou `fonts` por função. Por exemplo, `"fonts":{"shout":"Impact","dialogue":"Comic Sans MS"}`. Defina `size` nominal e `min` mínimo em pixels. Por região, ajuste `font`, `size` máximo, `min`, `caps`, `padding` como fração do lado menor, `oval` e `contour`. Use `angle` de −90 a 90 graus para inclinar efeitos e gritos. Use espaço inseparável entre palavras que devem permanecer na mesma linha. Confira glifos especiais, como corações e notas musicais. Só desligue a detecção de contorno em área conferida.
- Use `role` para diálogo (`dialogue`), pensamento em itálico (`thought`), grito (`shout`), sussurro (`whisper`), hesitação com entrelinha maior (`hesitation`), narração (`narration`) ou efeito (`effect`). Preserve diferenças de caixa relevantes. O compositor mede os glifos, procura largura livre por linha e equilibra quebras em idiomas separados por espaços. Releia cada grupo de sentido. Nunca elimine informação para caber.

```powershell
node manga.mjs build livro.json pasta-nova
```

Se houver colisão ou estouro, corrija a ficha e repita em nova pasta. Considere provisórias as páginas de uma execução interrompida.

No modo original, entregue `original.html`. No localizado, use os PNGs numerados, os SVGs editáveis ou `localized.cbz`. Para ambos, entregue as duas versões. Abra `compare.html` junto dos PNGs e confira em `layout.json` as fontes efetivas, quebras e regiões preservadas. O compositor compara os pixels com a página decodificada e interrompe a montagem se detectar mudanças fora das caixas e máscaras. Danos dentro delas exigem inspeção visual. Mantenha as provas internas separadas da entrega.

Inspecione em tamanho de leitura e escala real. Confira acentos, palavras isoladas, pontuação, sobreposições, menores tamanhos, consistência entre páginas, contornos e desenho fora das máscaras. O SVG depende das fontes instaladas no leitor. O PNG fixa a aparência. Registre separadamente efeitos preservados e localização completa.
