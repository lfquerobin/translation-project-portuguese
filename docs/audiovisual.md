# Tradução audiovisual

Escolha a edição e o corte do vídeo, o idioma, o perfil e a modalidade (diálogo ou legenda acessível). Confirme o formato antes de começar. Trabalhe em cópia UTF-8. O comando abaixo analisa SRT, WebVTT, ASS, SSA, TTML e IMSC de texto. O fluxo de extração de documentos continua separado.

## Retomada do cotejo

1. Antes de processar um lote, confira a edição, a faixa e o registro privado da unidade. Use o registro existente ou crie um por unidade, como `privado/E01/progresso.md`. Mantenha rascunhos e pareceres já salvos.
2. Teste um trecho curto. Grave a mídia diretamente em arquivo. Para ouvir, use reprodução ou entrada de áudio nativa compatível. Nunca despeje bytes, Base64 ou URLs de dados na saída textual, nem em partes. Retorne apenas caminhos, tempos, resultados breves e dúvidas. Guarde saídas extensas em arquivo.
3. Atualize o registro após cada trecho, antes de mudar de etapa ou delegar e ao encontrar uma falha. Diferencie escuta, transcrição automática e leitura de legendas. Uma transcrição pode localizar dúvidas, mas não comprova escuta. Marque separadamente vozes de fundo e trechos inaudíveis.
4. Se aparecer mídia codificada no texto, interrompa a operação imediatamente. Não repita a conversão nem recarregue a saída. Se outra operação falhar, só tente novamente após identificar o que mudou. Se a falha se repetir sem avanço, suspenda o método. Registre o erro resumido e a alternativa testada. Prossiga com tarefas independentes e indique o que ficou sem conferência.
5. Após uma interrupção ou compactação, releia o registro antes de executar comandos de mídia. Verifique os arquivos e retome apenas os intervalos pendentes da etapa atual. Se a fonte ou a versão mudou, reavalie a cobertura afetada. Preserve a revisão final integral e separada.

Exemplo de registro parcial para uma faixa de áudio fictícia

| Unidade e versão | Faixa e etapa | Intervalo | Evidência | Pendência e próxima ação |
| --- | --- | --- | --- | --- |
| E01 v1 | 0:1 ja · cotejo inicial | 00:00–00:30 | Escuta direta concluída | Nenhuma neste intervalo |
| E01 v1 | 0:1 ja · cotejo inicial | 00:30–01:00 | Transcrição local em trecho.txt | Saída textual de mídia interrompida. Ouvir o arquivo local e conferir a voz de fundo. |

## Perfis iniciais

| Perfil | Caracteres por linha | Caracteres por segundo | Duração em ms |
| --- | ---: | ---: | ---: |
| filme | 42 | 17 | 1000–7000 |
| serie | 42 | 18 | 900–7000 |
| anime | 40 | 17 | 800–6500 |

São escolhas editoriais ajustáveis para duas linhas. A especificação da entrega tem precedência. Registre exceções. Para público infantil, combine um ritmo adequado e teste com leitores.

- **Filme** — Marque cortes, silêncios e revelações. Evite antecipar a resposta de um plano posterior. Preserve as pausas que sustentam a tensão. Confira a retomada de imagens e frases no desfecho.
- **Série** — Mantenha glossário por temporada, apelidos e tratamentos por relação. Coteje recapitulações apenas com episódios já liberados. Registre diferenças de montagem antes de reutilizar tempos. Preserve o gancho sem explicar a cena seguinte.
- **Anime** — Distinga fala, pensamento, anúncio de golpe e texto na imagem. Decida por relação se o honorífico marca hierarquia, ironia ou intimidade. Preserve mudanças de tratamento. Mantenha grafia de técnicas e nomes. Posicione placas longe do diálogo e confira-as no quadro. Separe título, abertura, encerramento e prévia. Combine a cobertura de letras e efeitos. Em karaokê, confira cada sílaba e seus tempos manualmente.

## Traduzir e conferir

### Continuidade e controle de qualidade

Mantenha um arquivo JSON UTF-8 por série e versão, com um termo da fonte por chave e uma lista de grafias aceitas na tradução. Por exemplo, `{"騎士":["cavaleiro","cavaleira"],"王女":["princesa"]}`. Salve as escolhas confirmadas para reutilizar no próximo episódio. Registre exceções em cópia específica e limite o glossário ao contexto já liberado. O verificador nunca grava sobre o arquivo.

```powershell
traducao audiovisual episodio.ass --perfil anime --fonte fonte.ass --glossario serie.json --ffmpeg C:\ffmpeg\bin\ffmpeg.exe
```

- Confira `combined_cps` quando houver textos simultâneos. O cálculo soma os caracteres de todos os eventos ligados por sobreposição e divide pelo tempo da união, sem contar intervalos adjacentes. Uma cena longa pode esconder um pico curto. Se o narrador já lê a ficha, preserve na placa os dados que só aparecem na imagem. Mantenha a distinção entre sons e falas.
- `collision` estima a interseção de caixas ASS posicionadas por `pos` e `move` em 21 instantes. Com o caminho de um executável FFmpeg confiável, confere todos os pares simultâneos em renderizações isoladas a 1280 × 720 e 25 quadros por segundo com libass. O teste usa pixels claros sobre preto e pode falhar em texto escuro ou transparente. A montagem pode reposicionar linhas automaticamente. Confira o vídeo, as fontes reais, as margens e o movimento. `overlap` sinaliza coincidência de alinhamento sem posição explícita.
- Na comparação por índice, revise `speaker` (perda de rótulos entre colchetes ou parênteses japoneses), `duplicate` (duas fontes diferentes com destino idêntico em sequência) e `pause` (reticências finais removidas). Preserve a hesitação e leia apenas até o corte antes de consultar a resposta. Pistas verbais podem entrar no glossário, inclusive formas flexionadas.
- `term` sinaliza ausência de uma forma prevista e `anticipation` avisa se ela já apareceu na legenda anterior sem o termo de origem. A busca usa trecho literal na fonte e palavras inteiras no destino, sem distinguir maiúsculas. Confira pronomes, flexões, ambiguidades e repetições legítimas manualmente. Com contagens divergentes, realinhe as faixas antes de avaliar esses avisos.
- O verificador recusa texto apenas com espaços ou controles invisíveis, alterações de direção, mudanças em estilos usados ou na resolução, referências a estilos ausentes de uma tabela declarada e alguns erros de marcação, camada e configurações WebVTT. Revise alterações intencionais e compare novamente com uma base alinhada.

### Revisão por cena

1. Registre faixa, idioma e origem. Prefira o original. Se só houver áudio, transcreva e marque dúvidas fora da legenda. Confira placas nos quadros sem legendas. Em tradução independente, isole as versões traduzidas, inclusive na reprodução. Se usar tempos sem texto de outra faixa, registre a origem e confira cada intervalo. Congele a redação e o hash antes da comparação externa.
2. Traduza por cena. Para condensar, corte redundâncias antes de mexer em negações, números, hesitações significativas ou piadas. Quebre por oração sem separar artigo e nome, verbo e complemento curto ou nome próprio. Ponha um falante por linha nas trocas. Em legenda acessível, identifique vozes fora de quadro e sons relevantes sem revelar identidades.
3. Preserve identificadores, marcações, estilos e tempos. Documente fusões ou novos intervalos em mapa separado. Confira a cópia e a fonte na mesma segmentação. Reproduza cenas rápidas, cortes, sobreposições, começo e fim. Verifique fontes, margens e leitura no tamanho de exibição. Releia a versão salva e separe o alcance da revisão textual do alcance da reprodução.

```powershell
traducao audiovisual entrega.ass --perfil anime --fonte original.ass
traducao audiovisual filme.srt --perfil filme --largura 40 --linhas 2 --cps 16 --min-ms 900 --max-ms 6000 --estrito
traducao audiovisual episodio.vtt --perfil serie
```

O JSON numera eventos a partir de 1 e informa o início em ms. O evento 0 indica divergência global. Saída 2 indica entrada ou parâmetros inválidos. Saída 1 indica erro ou qualquer alerta em modo estrito. Saída 0 permite alertas no modo normal.

- Erros incluem texto vazio (`empty`), tempo não positivo (`interval`) e diferenças em relação à fonte por índice (`count`, `timing`, `controls`). Uma alteração de divisão pode provocar divergências em cascata.
- Alertas incluem `width`, `lines`, `cps`, `duration_ms`, `order` e `overlap`. O último aponta um evento simultâneo na mesma posição estimada. Confira camadas e coordenadas na reprodução.
- A contagem usa pontos de código NFC, inclui espaços e ignora quebras, controles de formato e marcações reconhecidas. Não mede largura em pixels. O verificador compara campos dos eventos ASS e marcações reconhecidas, sem validar integralmente cabeçalhos, desenhos, estilos ou gramática das tags. Desenhos ASS exigem revisão separada. O resultado técnico não garante fidelidade, cobertura de falas sem evento ou sincronia com o áudio.

## Cópias temporizadas e roteiros

Use arquivos UTF-8 de até 16 MiB cada, inclusive o plano. Escolha entrega em documento no formato de origem. Exemplo de request.json para o configurador

```json
{"work":"Paper Harbor","edition":"A","profile":"anime","confirm":true,"answers":{"delivery":"document","source_language":"en","target_language":"pt-BR","formats":["ttml","dfxp","imsc","ssa"],"timing":"preserve"}}
```

```sh
python -m src.translation_project configurar --request request.json --parent .
python -m src.translation_project configurar --request request.json --parent . --apply
python -m src.translation_project roteiro en.ttml plan.json --project paper-harbor-anime --unit pier --profile anime
```

Leia a cena inteira. Agrupe os trechos por paragraph e confira speaker e times_ms. Preencha apenas target em cada segmento do plano. Preserve espaços nas extremidades, controles e quebras. Mantenha o plano privado e use caminhos novos para as saídas.

```sh
python -m src.translation_project roteiro en.ttml pt.ttml --apply plan.json --project paper-harbor-anime --unit pier --profile anime
python -m src.translation_project roteiro en.ttml pt.ttml --compare --project paper-harbor-anime --unit pier --profile anime
```

- Para as cópias temporizadas, use --profile filme, serie ou anime. Preserve os tempos. Informe --volume quando houver exceções por volume. A reabertura verifica estrutura, tempos, velocidade, número e largura das linhas. Revise avisos de duração e sobreposição assistindo à cena.
- [TTML](https://www.w3.org/TR/ttml2/) (.ttml, .dfxp) e [IMSC de texto](https://www.w3.org/TR/ttml-imsc1.2/) (.ttml, .imsc) exigem o namespace TTML e tempo de mídia paralelo nos elementos p com begin e end ou dur. Aceitam relógio, quadros, deslocamentos, span e br. O idioma xml:lang da raiz acompanha o destino. Ficam de fora imagens, tempos ou idiomas aninhados, DTD e CDATA. A verificação não certifica conformidade nem renderiza regiões.
- SSA V4 exige Format e Dialogue com Text por último. Preserve nomes, estilos, comandos e quebras explícitas. Desenhos ficam fora do fluxo.
- Para roteiros, use profile screenplay e formats ["fdx","fountain"]. Remova timing e --profile, use paper-harbor-screenplay e adapte os nomes dos arquivos nos três comandos. Traduza cabeçalhos de cena, ações, rubricas e falas conforme a voz de cada personagem. Preserve as identificações de personagem. FDX cobre parágrafos usuais de Content em Script e mantém capa e metadados. Em [Fountain](https://fountain.io/syntax/), use blocos separados por linhas vazias, notas isoladas e marcadores explícitos de ação (!) ou personagem (@) quando houver ambiguidade. Confira transições, ênfase, diálogos simultâneos e paginação no editor de destino.
