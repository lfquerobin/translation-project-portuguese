# Tradução audiovisual

Escolha a edição e o corte do vídeo, o idioma, o perfil e a modalidade (diálogo ou legenda acessível). Confirme o formato antes de começar. Trabalhe em cópia UTF-8. O comando abaixo analisa SRT, WebVTT e ASS. O fluxo de extração de documentos continua separado.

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
