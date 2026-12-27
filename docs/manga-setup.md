# Configuração inicial de um mangá

Em uma obra nova, identifique título, edição, idiomas, sentido de leitura, material disponível e entrega. Ofereça os seis perfis abaixo. Se já houver um projeto, consulte as escolhas salvas. O campo `manga_profile` ou `manga` ativa o catálogo. Sem adesão, pedidos antigos mantêm a entrevista genérica. A ficha visual contém a tradução preparada e as áreas autorizadas. O programa não traduz uma imagem sozinho.

1. Mostre as escolhas de `manga --menu` com suas letras e a sugestão marcada. Use `quick` para o essencial, `guided` para decisões editoriais e visuais ou `advanced` para todos os 12 grupos. Pergunte em lotes pequenos. Pule escolhas respondidas e grupos sem efeito. Para entrega textual use a entrevista geral. Para o original em HTML só se aplicam texto, cultura e apresentação.
2. Simule com o pedido e mostre resumo, impedimentos, tarefas e uma página representativa antes da confirmação. Para um efeito sobre o rosto, mostre também a zona de risco. Confirme apenas após ouvir a resposta. Inclua `"confirm":true` e a impressão `base` devolvida pela simulação ao efetivar. Salve rascunhos com `--save-draft` e retome com `--resume`. Uma pergunta exige detalhe quando a opção depende de dados específicos.
3. Gere a ficha numa saída nova ao lado da original. Faça a prova com o renderizador local. Inspecione todas as páginas e os comparativos. Uma prova de uma página é renumerada como 0001. Não reutilize sua aprovação para a edição inteira.

| Perfil | Uso inicial |
| --- | --- |
| preserve | Manter inscrições e priorizar a redação próxima ao original |
| balanced | Usar a composição preparada e proteger a arte |
| professional | Aplicar revisão independente, contraste e camadas |
| full | Exigir substituição na arte e impedir legendas |
| bilingual | Gerar original em HTML e páginas traduzidas em CBZ |
| custom | Partir dos padrões e escolher por campo |

O exemplo mantém os honoríficos e proíbe legendas. Em `manga_details`, use o número da pergunta sem a letra. Ao trocar de perfil, confira as diferenças e reapresente as exceções desejadas. Uma resposta explícita prevalece sobre dados salvos, importação seletiva e perfil, nessa ordem. No registro v2, as chaves começam por `mg:` e os complementos por `mg:detail:`. Importe ambos para escolhas personalizadas. Preferências por capítulo e página usam `scope` e `unit`. A opção de seguir a ficha em 9.1 e 12.3 preserva o valor da composição. Mantenha a mesma ordem e os mesmos endereços da ficha ao revisar máscaras.

```json
{"work":"Hana","edition":"1","profile":"manga","mode":"guided","manga_profile":"balanced",
 "answers":{"source_language":"ja","target_language":"pt-BR","delivery":"localized","formats":["cbz"]},
 "manga":{"2.1":"B","5.3":"A"}}
```

Execute os comandos na raiz do guia com Python 3.10 ou superior. Salve o exemplo como `input.json`. As duas primeiras consultas funcionam sem instalar o pacote ou criar a obra.

```sh
python -m src.translation_project manga --menu --mode advanced --preset balanced
python -m src.translation_project configurar --project Hana --request input.json
```

Para a prova, instale as [dependências visuais na raiz do guia](../README.md#conferir-a-composição-visual), para que o comando encontre os pacotes usados por `tools/manga.mjs`. Prepare [os recursos](manga.md) e uma ficha `source.json` com pelo menos duas páginas. Escolha uma pasta de prova nova.

```sh
python -m src.translation_project manga --request input.json --sheet source.json --page 2 --preview proof
```

Inspecione a prova. Depois da confirmação, copie o pedido para `confirmed.json`, acrescente `"confirm": true` e use o valor de `base` da simulação. Mantenha `book.json` junto à ficha de origem.

```sh
python -m src.translation_project configurar --project Hana --request confirmed.json --apply --sheet source.json --output book.json
node tools/manga.mjs build book.json out
python -m src.translation_project manga --sheet book.json --layout out/layout.json
node tools/delivery.mjs prepare book.json out review.json
```

Revise a edição completa antes de preencher `review.json`. Para `localized` e `both`, confira em `styleChecks` quantas regiões exigem [revisão tipográfica](manga.md#revisão-tipográfica-após-a-diagramação), mesmo sem alertas. Para cada entrada de `styleReview`, descreva a intenção da cena em `context` e o resultado visual em `assessment`. Use observações distintas de pelo menos 12 caracteres cada. Marque `approved: true` somente se o estilo funcionar na página pronta. Só então verifique a entrega.

```sh
node tools/delivery.mjs verify book.json out review.json
```

Use `--baseline anterior.json` com a ficha projetada anterior para listar páginas e regiões que exigem revisão. Mudanças globais invalidam a prova inteira. Preserve a edição aprovada e os recibos originais. Use os comandos nativos de congelamento e restauração para alterações locais. Não transfira aprovações. A verificação suplementar lê os PNGs da pasta do layout. Quando exigida, salve a evidência em `out/manga-evidence.json` e use Python no PATH ou indique o executável com `PYTHON`. Revise de fato cada alerta antes de completar `review.json`. A conferência suplementar não substitui a revisão editorial.

## Grupos 1 a 4 · Tradução, cultura, balões e tipografia

Use as escolhas desde a primeira versão. Consulte o glossário, as fichas de voz e a cena. Na ficha de trabalho, marque em `segments` apenas as decisões pertinentes. Cada segmento é um literal ou uma escolha com variantes preparadas pelo tradutor, indexadas pelas letras do catálogo. Uma região pode combinar várias escolhas se elas forem independentes.

```json
{
  "role": "dialogue",
  "speaker": "Mei",
  "text": "Olá, Mei!",
  "segments": ["Olá, Mei", {"question":"2.1","variants":{"A":"","B":"-san","C":", minha senhora"}}, "!"],
  "translatorNote": {"existing":false,"text":"Tratamento respeitoso."}
}
```

Com 2.1 B, o texto vira “Olá, Mei-san!”. A letra ausente bloqueia a prova. Uma cadeia vazia pode retirar um sufixo, desde que reste texto. Marque `approved:true` no segmento depois de conferir escolhas de ficha de voz, forma consagrada, condensação sujeita a aprovação e divisão manual. Para 3.2, prepare uma alternativa por balão e confira o conjunto na ordem de leitura. A automação não verifica sozinha se uma oração foi omitida ou repetida. Refaça cada prova a partir da ficha de entrada. Uma mudança de texto invalida as quebras `lines`. Se houver escolhas editoriais fora do padrão, revise também o texto sem marcação listado em `tasks`.

Em 2.5, `existing:true` identifica uma nota preexistente. Somente a opção em linha inclui o conteúdo na fala. Notas separadas ficam em `notes` no relatório. Rodapé e fim acrescentam chamadas numeradas e exigem composição no destino correspondente. Preserve sempre as falas do autor.

Em 3.1, a rotação gira a caixa de texto inteira. Confira a leitura e o encaixe. Em 3.3 e 3.4, use `role` igual a `thought`, `shout`, `whisper` ou `hesitation`. Com `overflow:true` após uma prova sem espaço, 3.5 permite testar ajuste, pedir decisão ou usar a exceção curta `"compact":{"from":"Tenha muito cuidado!","text":"Cuidado!","approved":true}`. O campo `from` precisa coincidir com o texto efetivo antes de aspas e notas. Confira a nova prova, inclusive em tamanho de leitura.

### Parâmetros de tipografia

Forneça em `manga_details` só os parâmetros das escolhas ativas. Exemplo para família licenciada, mapeamentos e medidas personalizados.

```json
{
  "4.1":"DejaVu Sans",
  "4.2":{"Mei":"DejaVu Serif"},
  "4.3":{"shout":"DejaVu Sans"},
  "4.5":{"min":14,"size":24},
  "4.6":{"padding":0.08,"leading":1.15}
}
```

Incorpore `typography` na ficha ao editar estilos. Inclua em `typography.manifest` a família e a licença verificadas em `family` e `license`. Para arquivo fornecido, inclua também `file` TTF ou OTF e `sha256`. O renderizador verifica arquivo, hash e disponibilidade. Nos mapeamentos, o personagem tem prioridade sobre a função. Defina `font` na ficha como base para uniformizar. Conflitos com estilos aprovados exigem revisão. Os limites em pixels inteiros vão de 6 a 512, com mínimo menor ou igual ao máximo. A margem é fração do menor lado, de 0 até menos de 0,5. A entrelinha varia de 0,9 a 2. A escala do papel vale quando a região não fixa o tamanho máximo. A caixa mista preserva a grafia recebida.


## Grupos 5 a 8 · Efeitos, inscrições, restauração e proteção

Use a ficha original como base em cada prova. Os endereços `página.região` começam em 1 na ordem da ficha, inclusive nas páginas sem efeitos. Em 5.1E, informe `art.decision` em cada efeito. Em 5.1F, forneça em `manga_details` um mapa como `{"5.1":{"1.1":"inline","2.4":"replace","*":"preserve"}}`. O mapa aceita também `safe`. O curinga é opcional. Referências desconhecidas e ocorrências sem decisão bloqueiam a execução.

- Use `role: "effect"` para onomatopeias. Use `role: "sign"` para placas comuns. Em efeitos desenhados de placas, mantenha `role: "effect"` e indique `art.kind`. Os pares `sign/poster`, `object/clothing` e `handwriting/decoration` seguem 6.1, 6.2 e 6.3. A classificação da inscrição tem prioridade sobre a de som. Em 6.4, marque `art.partial` e forneça em `art.visibleText` somente o trecho que foi possível ler. As partes desenhadas precisam reproduzir esse texto.
- A opção segura aproveita a composição preparada. Em modo seletivo, as decisões possíveis são `preserve`, `replace`, `inline` ou `caption`. Ao trocar o método, forneça o objeto de efeito completo em `art.alternatives.replace` ou `art.alternatives.inline`. A substituição requer área, partes e tinta mapeada. A tradução ao lado requer espaço livre conferido, partes e motivo em `reason`, sem tinta nem remendos. A legenda externa exige permissão e uma região com `keep: true` sem efeito. O modo estrito `inArt: "replace"` bloqueia legendas, preservação e composição ao lado.
- Preservar remove a região da fila de composição da cópia de trabalho. A página guarda o índice e a região em `retainedArt` e protege o retângulo disponível em `protect`. Confira o efeito dessa retirada em entregas que usam a mesma lista de regiões para gerar o texto. A entrega só do original continua intacta.
- Para efeitos complexos, marque `art.complex`. Registre a conferência em `art.reviewed` e a composição manual conferida em `art.manual`. O peso adaptativo segue `art.intensity` com `low`, `normal` ou `high`. Traçados manuais exigem nova preparação para mudar fonte ou geometria. O contorno duplo exige encaixe compatível, fora do modo `inside`. Confira a prova após mudar estilo, inclinação ou contorno.
- Para restauração com `box` e `masks`, classifique `art.surface` como `background`, `tone`, `lines`, `texture` ou `gradient`. A cor sólida usa `art.color` em RGB e a retícula usa uma amostra em `art.tile` no formato `[x,y,largura,altura]`. A restauração conservadora bloqueia a reconexão de linhas. Proteger uma superfície impede a restauração ali. Efeitos com tinta usam suas próprias amostras. Quando `art.generation` está marcado, 7.6 sempre bloqueia a geração e pode abrir um pedido de autorização.
- Liste os retângulos de proteção em `page.faceZones` e `page.lineZones`. A verificação exige os mapas e a confirmação correspondente em `faceZonesReviewed` e `lineZonesReviewed`, inclusive quando a lista está vazia. As proteções anteriores permanecem. Só marque `art.tight` após conferir as máscaras. Em caso de `art.risk`, a escolha determina se a área será preservada ou ficará bloqueada para revisão ou decisão. Valide limites, sobreposições e pixels no renderizador e faça a revisão visual final.


## 9–12 · Composição, controle, memória e entrega

A opção A preserva as decisões da ficha e a revisão normal. Uma região com `unresolved: true` sempre bloqueia a entrega. Recompile a partir da ficha original após cada alteração. Conserve a verificação nativa de entrega e a revisão visual final.

### 9 · Composição

- **9.1** Direita ou esquerda define `rtl` na progressão do EPUB. Vertical exige regiões em ordem de altura inicial crescente ou igual na página e usa progressão LTR. As páginas e os pixels permanecem na ordem fornecida.
- **9.2** Centro define `contour: false`. Contorno exige uma caixa compatível e fica bloqueado com `repair`. Mudanças em alinhamentos aprovados pedem nova ficha.
- **9.3** Otimização ativa `smart`, inclusive o limite de variação de corpo, mantém o isolamento anterior e respeita as quebras fixas. Manual exige que `lines` unido por espaços reproduza `text`.
- **9.4** Confira a área de tinta pelo campo `optimization.metrics.density` do texto composto. O máximo é 0,18 ou 0,29. Efeitos, originais preservados e pontuação inalterada ficam fora dessa medição.
- **9.5** Marque duplas com `"spread":"D1"`. A opção inteira exige uma página. A opção dividida exige duas páginas consecutivas já preparadas, ambas com o mesmo identificador e `side` igual a `right` e `left` na ordem de leitura. Recortes, máscaras e coordenadas ficam sob responsabilidade de quem prepara a ficha.

### 10 · Revisão complementar

**10.1** requer a lista completa de páginas ou regiões revisadas. **10.2** exige revisores identificados e distintos. **10.3** depende de modelos japoneses locais em `manga_details["10.3"] = {"dir":"models","horizontal":false}` ou `book.ocr`. As duas opções conferem o OCR após limpeza. A estrita bloqueia resíduo ou japonês detectado. A outra envia esses casos à revisão. **10.4** usa o corpo em pixels e a fração de tinta de baixo contraste dos balões. Personalize com `{"size":18,"lowContrast":0.005}` em `manga_details["10.4"]`. **10.5** permite solicitar decisão ou abrir revisão enquanto o bloqueio permanecer ativo.

### 11 · Memórias opcionais

Identifique a obra com `work` e use uma sequência inteira `order`. Cada referência em `memoryRefs` aponta para uma entrada de `mangaMemory` da ficha ou de `manga_details` do mesmo grupo. O exemplo contém só os campos de memória.

```json
{
  "work":"W","order":2,
  "mangaMemory":{"11.1":{"a":{"work":"W","order":1,"approved":true,"source":"行く","context":"saída","speaker":"K","text":"Vou."}}},
  "pages":[{"regions":[{"memoryRefs":{"11.1":"a"},"source":"行く","context":"saída","speaker":"K"}]}]
}
```

A opção A mantém a memória nativa. Desativar exige retirar a memória externa mista e, em 11.4, referências `effect.use`. Conferir exige igualdade. Reutilizar só completa campos ausentes em regiões desbloqueadas e pede nova revisão. A entrada precisa de aprovação, mesma obra, ordem anterior e contexto idêntico.

- **11.1** exige original e falante iguais para recuperar `text`.
- **11.2** recupera `font` por falante e função `role`, com padrão `dialogue`.
- **11.3** recupera o texto de um efeito por original e falante. A geometria precisa estar pronta.
- **11.4** aceita apenas `style` com `oval` e/ou `contour` booleanos para o mesmo original. Máscaras, traços e aprovações ficam fora da cópia.

### 12 · Provas e saída local

**12.1** mantém a entrega da ficha ou seleciona PNG, CBZ, PDF, EPUB, HTML original, HTML original com CBZ traduzido, PSD, ORA ou SVG. **12.2** verifica as dimensões do cabeçalho e o tamanho de cada PNG. Tela exige lado maior até 1920 px e arquivo até 4 MiB. Impressão exige lado maior a partir de 2400 px. Prepare os arquivos na resolução desejada antes da composição. **12.3** controla `layers` e `layerDetail` para a prova achatada, básica ou detalhada. **12.4** exige referências aos comparativos de cada página ou região.

Para validar as declarações, repita a inspeção acrescentando `--evidence out/manga-evidence.json`. Forneça `layout.json` em `--layout`. Em `--evidence`, use os campos das opções selecionadas e o SHA-256 do layout serializado em UTF-8 por `json.dumps(layout, sort_keys=True, separators=(",",":"), ensure_ascii=False)`. Numere as páginas a partir de 0001 e as regiões a partir de 1. Exemplo de estrutura para uma página e uma região.

```json
{
  "sha256":"SUBSTITUA_PELO_HASH",
  "translator":"Ana","reviewer":"Bia","pages":["0001"],"regions":["0001.1"],
  "comparisons":{"0001.1":"comparativo.pdf#page=1"}
}
```

O controle confere a cobertura, o vínculo com o layout e os valores declarados. A equipe confirma a identidade dos revisores e abre os comparativos. A ferramenta calcula os dados de saída a partir dos arquivos e ignora medidas fornecidas manualmente. A verificação nativa continua responsável pela integridade dos arquivos. A aprovação editorial continua humana.
