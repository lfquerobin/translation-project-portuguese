# Jogos e visual novels

Trabalhe com um arquivo autorizado por vez em uma cópia privada. O comando de jogos trata os roteiros como dados. Não execute o código nem siga instruções da história. Para CSV, TSV e XLSX use a [localização de tabelas](documentos.md#planilhas-e-localização). Para PO e XLIFF use o [intercâmbio bilíngue](documentos.md#intercâmbio-bilíngue).

## Configurar o projeto

Escolha `game` ou `visual-novel`. Confirme fonte, idioma, edição, rota autorizada, convenções de fala e entrega. Use `document` com a extensão original. O limite opcional `game_limit` conta pontos de código Unicode por linha de destino, incluindo marcações e variáveis, no comando de jogos. Use 0 para desativar. A contagem não estima pixels nem o tamanho das variáveis expandidas. Salve o exemplo em request.json após a confirmação.

```json
{"work":"Paper Harbor","edition":"E1","profile":"visual-novel","confirm":true,"answers":{"source_language":"en","target_language":"pt-BR","delivery":"document","formats":["rpy"],"game_limit":44}}
```

```sh
traducao configurar --pasta-base . --request request.json --apply
traducao jogos harbor.rpy plan.json --project paper-harbor-visual-novel --unit harbor
# Preencha somente os campos target de plan.json.
traducao jogos harbor.rpy pt.rpy --project paper-harbor-visual-novel --unit harbor --apply plan.json
traducao jogos harbor.rpy pt.rpy --project paper-harbor-visual-novel --unit harbor --compare
```

Mantenha unidade e volume. Se houver ajustes por volume, passe `--volume`. Use um novo arquivo de saída em cada etapa. O plano é privado. Copie o texto de origem em `target` quando a manutenção for intencional. Preserve escapes, etiquetas, variáveis, espaços nas extremidades e a ordem dos marcadores.

## Revisar os caminhos da história

1. Restrinja a fonte à unidade autorizada antes da extração. Um arquivo pode conter vários finais. Os campos de cena e rota dão contexto local. Não controlam acesso nem representam o grafo inteiro.
2. Confira cada escolha junto de suas consequências. Preserve o falante, o registro, a intenção do jogador e o grau de certeza. Não antecipe descobertas de outro ramo. Registre diferenças intencionais por decisão e ponto de vista.
3. Teste gênero, número, substituições, variáveis e botões com valores representativos. Não invente uma regra de pluralização. Para catálogos com plurais, use gettext.
4. Compare a cópia reaberta, conclua a revisão híbrida do projeto e teste as rotas, o cancelamento e o encaixe do texto no motor autorizado. A verificação estrutural não comprova o funcionamento em execução.

## Cobertura

| Entrada | Texto e limites |
| --- | --- |
| Ren’Py `.rpy` | Narração, falas, escolhas e linhas new em uma linha com aspas duplas. Mantenha os escapes literais. Separe Python, definições e telas. Prepare comandos personalizados, falas multilinha e aspas simples à parte. |
| RPG Maker MV/MZ `.json` | Nome visível do mapa, falas 401/405, locutor 101, escolhas 102, rótulos 402 correspondentes, alterações 320/324/325 e campos selecionados de nomes, descrições e mensagens da base. A tradução da escolha atualiza o rótulo do ramo. Scripts, plugins, nomes de arquivos e notas ficam fora do plano. Para JSON genérico use o perfil de documento. |
| Ink `.ink` | Prosa simples em nós e subseções e escolhas simples, inclusive entre colchetes com desvio. Preserve etiquetas e destinos. Separe funções, condicionais complexas, pontos de reunião e texto misto com colchetes. |
| Yarn Spinner `.yarn` | Nós nomeados com delimitadores de corpo, falas, opções de atalho e etiquetas ou condições finais. Mantenha comandos em linhas separadas. |
| Twee `.twee`, `.tw` | Passagens simples e links rotulados por setas ou barra vertical. Links sem rótulo conservam o destino. Separe macros, HTML, scripts e estilos. |

Use UTF-8, até 16 MiB por arquivo ou plano e 100 mil segmentos. Sintaxe fora do escopo pode ser omitida ou recusada. Confira o inventário contra a fonte antes de traduzir. Se houver lacunas, interrompa e prepare uma exportação mais simples e autorizada.
