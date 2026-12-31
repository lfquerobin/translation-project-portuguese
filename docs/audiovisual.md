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

## Auditoria de cobertura visual

Ative este procedimento quando houver vídeo ou uma imagem a traduzir ou revisar. Ele complementa as dez passagens, os perfis e a revisão final. Não o aplique a prosa, roteiros ou legendas sem mídia, nem a arquivos usados apenas como suporte de texto. Em obras híbridas, trate só os recursos visuais no escopo acordado. Em jogos, respeite a rota liberada. Preserve os modos de mangá, as máscaras, a arte protegida e as escolhas da obra. Para imagens, use página e região no lugar de tempo, sem escuta, cortes ou movimento. Nunca recuse uma entrega textual por falta de vídeo.

### Antes da tradução

1. Veja a unidade inteira sem legendas externas, antes de usar a lista de falas como referência. Percorra inclusive silêncios, abertura, encerramento, créditos, prévia e cenas pós-créditos. Em revisões retroativas, preserve a entrega anterior e faça a busca inicial sem consultar suas marcações.
2. Localize cortes e quadros intermediários. Examine transições, flashes, telas pequenas, reflexos, letreiros móveis, manuscritos, texto vertical, estilizado e inclinado. Amplie regiões e avance quadro a quadro onde houver dúvida. Em páginas, percorra cada quadro na ordem de leitura, incluindo margens e fundo.
3. Use OCR local com os idiomas da cena quando disponível. Confira no original cada resultado, inclusive regiões sem reconhecimento. Registre idiomas, ferramenta, falhas e inspeção manual. Amostragem e OCR não comprovam cobertura integral.
4. Para cada ocorrência, anote ID estável, intervalo, posição, original, classe, evidência e decisão. Distinga narrativa, emoção, humor, informação e decoração. Registre repetições em momentos diferentes. Marque como pendente o que não conseguir ler. Mesmo uma cena vazia requer registro de inspeção.
5. Traduza conteúdo relevante, inclusive piadas, pensamentos e informação ausente do diálogo. Para cartas, mensagens e documentos, registre o texto inteiro, remetente, destinatário e ordem. Divida a tradução em blocos sincronizados com a leitura, preserve revelações e confronte o sentido com as falas simultâneas. Justifique toda preservação ou dispensa. Só dispense decoração sem função narrativa.

### Montagem, auditoria e aprovação

6. Posicione o texto perto da origem sem cobrir rostos, ações, balões ou falas. Ajuste família, corpo, cor, contraste, contorno, perspectiva e movimento ao quadro e ao formato. Verifique entrada, trajetória e saída. Teste a velocidade de leitura conjunta e os picos curtos, além da colisão. Para SRT sem posicionamento, resolva por segmentação e registre limitações.
7. Além dos três papéis do V11+, designe um quarto agente independente só para omissões, sem acesso inicial ao inventário ou à tradução. Ele examina a fonte integral e salva sua própria lista antes da comparação. Registre nomes distintos, parecer, divergências e soluções. Em falta de agente, deixe a auditoria pendente. Não atribua revisão fictícia.
8. Faça a segunda passagem completa com a legenda renderizada no vídeo ou a imagem final reaberta. Confira também partes sem eventos. Compare inventário, texto aprovado e cópia exibida. Reavalie alterações e sobreposições. Mantenha separadas a escuta direta e a transcrição.
9. Após cada intervalo, salve o progresso em arquivo privado, sem substituir provas anteriores. Retome pelas lacunas. Mudanças de fonte ou entrega exigem revalidação das evidências afetadas antes de atualizar os hashes. Nunca reutilize a aprovação da versão anterior.
10. Antes da aprovação, execute a conferência abaixo e a revisão final separada. Registre no cadastro uma pendência bloqueante se faltar cobertura, evidência ou tratamento. Guarde os resultados por dimensão visual, textual, auditiva e técnica. Só aprove com todas as dimensões aplicáveis concluídas, relatório da versão atual sem bloqueios e confirmação editorial. Um teste técnico isolado não libera a unidade seguinte.

### Independência e evidências · 1.19.1

Antes de abrir registros anteriores, o coordenador cria uma sessão privada por corte ou página. Só o coordenador lê o histórico editorial. Em retomadas, cada revisor independente consulta apenas seu próprio registro técnico. Separe intervalos e estado em `technical/progress.json` das observações em `editorial/`. Use contextos novos sem histórico herdado, pastas individuais e instruções neutras. Pastas não restringem acesso por si. Se alguém viu respostas ou pistas, preserve o registro como exposto, identifique os trechos e refaça-os com outro revisor sem acesso a essas pistas. Reabra a sessão se já houver selo comprometido.

~~~text
traducao audiovisual prepare episodio.mkv sessao --profile anime --ffmpeg ffmpeg
traducao audiovisual freeze sessao omissions
~~~

Para imagem use `prepare pagina.png pagina --profile image`. Antes de comparar as decisões, sele cada `<função>/report.json` com `freeze` na sessão correspondente. Use `draft`, `meaning`, `literary`, `omissions`, nessa ordem em `reviewers` (IDs reais distintos). Cada parecer traz `agent`, `source_sha256` de `session.json`, `finding` específico e `exposed: false` somente se independente. Em `omissions`, antes de ver a legenda, meça na fonte e inclua `"measurements":{"A":{"original":"駅","first":"f25","last":"f49","range":[1000,2000]}}`. Use início inclusivo e fim exclusivo. Para imagem indique a região em `first` e omita `last` e `range`. Concilie todos os IDs. No inventário da sessão, grave em `seals` o SHA-256 retornado por função. Confira a autenticidade dos pareceres.

Teste a reprodução e registre em `listening_test` o que ouviu na faixa selecionada (`audio_track` como `0:1 ja`). Decodificar dois segundos não prova escuta. Em transições e texto breve use `scan --focus` com início e fim delimitados para obter todos os quadros. OCR falho ou com menos de quatro caracteres aciona nova tentativa com contraste, ampliação e rotação. Com `--focus` e OCR, a nova tentativa ocorre mesmo com texto longo. Confira as duas leituras manualmente.

Revise `timings` nas duas direções. Abaixo de 70% em qualquer uma, explique em `timing_reason`. Sem interseção, corrija. Só compartilhe eventos se o grupo tiver referências idênticas e o mesmo `group_reason` fundamentado. Para documentos (`document: true`) e legendas de placa com 80 caracteres ou mais, compare versões distintas em `live_text` e `pause_text` e justifique em `choice_reason`. Priorize enredo e emoção, depois humor, informação e decoração. Compare duração, intensidade e excesso de caracteres de cada pico. Registre em `decisions` uma justificativa por chave de `technical.required_decisions`, inclusive picos. Descreva verificações e revisão final, vincule `reviewed_sha256` à entrega revisada. Cada execução válida de `visual`, inclusive com bloqueios, preserva cópia, inventário e resultado em `versions/`. Confira o resultado antes de promover uma versão.

### Diagramação ASS · 1.23.0

Na configuração de ASS com vídeo, ofereça a diagramação separadamente da tradução, da revisão e da entrega. Leia a escolha persistida em DIAGRAMACAO.json junto de CONFIG.md antes de perguntar. Registre a referência estética opcional, os recursos e a validação. Sem escolha, mantenha o fluxo anterior. Não altere a diagramação editorial nem o escopo de músicas, textos secundários ou tempos sem acordo.

| Perfil | Uso inicial |
| --- | --- |
| Básico `basic` | Falas e placas em posições convencionais com contraste seguro. |
| Intermediário `intermediate` | Posicionamento contextual, fontes e paleta da obra. |
| Avançado `advanced` | Acrescente máscaras, perspectiva, recortes e movimento. |
| Imersivo `immersive` | Integre interfaces, transparências, luz, reflexos e textos secundários. |
| Híbrido `hybrid` | Marque cada tomada com `complexity` igual a `simple` ou `complex`. Use intermediário ou imersivo, respectivamente, mantendo escopo e validação. |
| Personalizado `custom` | Parta do intermediário e escolha os recursos individualmente. |

Crie uma vez e edite a cópia. O comando nunca substitui um arquivo existente.

```sh
traducao audiovisual layout immersive DIAGRAMACAO.json --reference "Referência local"
traducao audiovisual scene entrega.ass sessao/prova --layout DIAGRAMACAO.json --plan plano.json --video episodio.mkv --ffmpeg ffmpeg
```

Use `fidelity` entre `readable`, `balanced`, `high` e `maximum`. Os indicadores de `features` e `validation` são booleanos. Karaokê começa desligado. Reavalie a classificação híbrida se a tomada simples pedir reconstrução. As opções orientam a composição manual e a auditoria. Não geram arte. Mantenha os materiais privados fora do pacote.

1. Compare a referência com quadros representativos e prepare uma prévia antes de propagar o estilo. Registre a escolha e a aprovação efetiva. Preserve os originais. No personalizado, confirme os recursos desejados. Ofereça comparação, validação em movimento e aprovação por amostra independentemente.
2. Mapeie todos os elementos simultâneos nos dois lados do quadro. Ajuste alinhamento, margens, hierarquia, quebras, tamanho e espaçamento. Integre o texto na superfície quando legível. Evite painéis flutuantes que cubram seleção ou imagem. Se necessário, use a margem com justificativa. Diferencie inclinação real de recorte pela janela. Preserve eixos, entradas parciais, ordem, apelidos, ícones e estado selecionado.
3. Isole apenas os glifos substituídos. Compare reflexos, textura, cor, transparência, luz e bordas com a fonte. Verifique vazamento de texto, máscaras opacas e halos. Rastreie por quadro a rolagem, seleção, ocultação e mudança de plano. Revise a transição em reprodução normal e em tela reduzida. Contagem de quadros ou ausência de colisão não comprova integração estética.
4. Passe o mesmo `--layout DIAGRAMACAO.json` a `visual` e inclua o objeto completo em `scene.layout` no inventário. A prova fixa a configuração e o perfil por tomada. Registre em `scene` os campos habilitados `compare`, `motion`, `preview` (somente `approved` após aprovação), `reference` se usada e `tracks` por nome de movimento. Para cada tomada integrada, registre em `surfaces` por índice de tomada a partir de "1" as verificações habilitadas de `typography`, `masks`, `perspective`, `clipping`, `transparency`, `interfaces` e `lighting`. Descreva evidências ou justifique a inaplicabilidade. Mudanças exigem nova prova. Não confunda aprovação da amostra com revisão final.

#### C10 · Interfaces integradas em ASS com vídeo

Use `render: "full"` por padrão, inclusive ao reabrir DIAGRAMACAO.json sem essa chave. A alternativa explícita `light` conserva os textos e tempos e simplifica as máscaras. O perfil de diagramação e a complexidade da tomada continuam independentes. Não mude a redação, a revisão literária, o áudio, os diálogos ou o projeto original. Fora de uma interface integrada, mantenha o fluxo existente. A configuração sozinha não reprocessa entregas.

1. Parta de uma cópia ASS já diagramada, com estilos exclusivos para os desenhos e para as placas da interface. Isole o trecho e preserve o vídeo original. O perfil completo conserva a geometria aprovada e o desfoque. Para interfaces móveis, separe regiões distantes da mesma cor sem quebrar os contornos internos. Compare as máscaras isoladas e os quadros finais antes de aceitar uma otimização.
2. Confira a licença de cada dependência, fonte, modelo, codificador de imagem e conjunto de pesos separadamente. Registre a versão, a origem e os termos no plano. Não presuma que a licença do código cobre os pesos. Sem permissão comercial confirmada, suspenda esse componente. Para distribuir arquivos, confira também os avisos, a atribuição e o direito de redistribuição. Use Liberation Sans Regular e Bold sem modificações com a [licença SIL OFL e os créditos](https://github.com/liberationfonts/liberation-fonts/blob/main/LICENSE). Disponibilize os TTF ao player ou anexe-os ao contêiner. O ASS externo não instala fontes. Não publique referências, mídias, fontes ou modelos privados.
3. Use o plano de interface separado do plano de tomadas. Informe os PTS reais em milissegundos, a taxa racional e o índice absoluto do primeiro quadro, começando em zero. Inclua o limite final exclusivo. O programa calcula uma fronteira em centésimos que atenda aos dois relógios. Não aplique um deslocamento global. Para vídeo com taxa variável, transformação, fonte ou geometria incompatível, faça a prova manual e mantenha a aprovação pendente até validar o mapa real.
4. Em `layers`, liste apenas estilos da interface que podem trocar de máscara no intervalo. Reserve `mask_style` para vetores opacos sem borda ou sombra, alinhamento 7 e escala 100%. O gerador trabalha com rótulos horizontais de uma linha, negrito, `\an4`, posição inteira, fonte e escala horizontal explícitas e recorte poligonal. `left` delimita a área dos rótulos. `right_min` identifica os vértices da borda direita. Ajuste `scales` por texto exato, sem reescrever o item. A régua usa um ASS 1920 × 1080 e mede o espaço até a borda direita com margem de contorno. Confira ainda o topo, a base, a seleção, os nomes simultâneos e os recortes intencionais.
5. Para `light`, forneça OpenCV e NumPy locais e um par de PNGs por quadro com máscara. Numere desde `001.png` no início do intervalo. Use uma máscara branca sobre preto em `masks` e o fundo reconstruído sem letras em `clean`, nas mesmas dimensões. Caminhos relativos ao plano. `origin` marca o canto superior esquerdo no ASS. O programa reduz a paleta, simplifica contornos e divide desenhos afastados. Verifique emendas, reflexos e tremulação. Se houver perda visível, prefira o completo e registre o limite de desempenho.

Exemplo de estrutura. Preencha as licenças reais antes de executar. A lista vazia bloqueia a geração.

```json
{
  "pts_ms": [0, 42, 83], "fps": [24000, 1001], "first_frame": 0, "end_ms": 125,
  "layers": ["HUD"], "mask_style": "V", "left": 100, "right_min": 600,
  "origin": [80, 60], "clean": "clean", "masks": "masks",
  "scales": {"Item": 88}, "licenses": []
}
```

Na tradução e revisão, confirme a compatibilidade básica com uma prova local na resolução de entrega, em um renderizador. Confira legibilidade, estabilidade temporal e transições. Reserve Docker, benchmarks, matrizes de resoluções e renderizadores e testes de estresse ao desenvolvimento e à regressão, salvo pedido explícito do usuário para o teste específico. Não inicie Docker nem exija esses testes para aprovar uma entrega de rotina. O perfil completo define a arte e não autoriza testes extras.

Crie a configuração uma vez. Para escolher o leve, acrescente `--render light` ao primeiro comando e use nomes de saída distintos. Use um recorte sem áudio com os PTS originais. A prova local usa FFmpeg com libass em 1080p por padrão. Para uma entrega em 720p, use `--height 720`. Para geometria incompatível, faça a prova manual.

```sh
traducao audiovisual layout immersive DIAGRAMACAO.json
traducao audiovisual interface base.ass c10.ass --plan interface.json --layout DIAGRAMACAO.json
traducao audiovisual interface-test c10.ass clip.mkv local.json --plan interface.json --fonts fonts --ffmpeg ffmpeg
```

Em `licenses`, registre `name`, `kind` (inclua `font` e `code`, separe `model` e `weights` quando usados), `source`, `license`, `terms`, `commercial: true` confirmado e `delivery` igual a `external` ou `licensed` com `notice` neste último caso. Anexe o mesmo registro à prova. O verificador confere declarações, não concede direitos.

Marque a tomada integrada com `interface: true`. Para a aprovação de rotina, preencha `scene.interface` com `render`, `ass_sha256`, `licenses`, `frames`, `sync`, `cuts` e um objeto `local`. Nele registre o `renderer` utilizado e a altura de entrega `height` em pixels inteiros positivos. Inclua `frames` igual ao total do intervalo, `clock: true`, `fit: true`, descrição verificável em `evidence` e `playback` igual a `pass` ou `limited` com alternativa testada em `fallback`. O relatório local fornece apenas medições. Compare cada quadro integrado e cada transição com a fonte. Mantenha a conferência independente, a aprovação humana e as outras provas da cena. Mudou o ASS, a fonte ou o vídeo, refaça as verificações afetadas.

##### Desenvolvimento e pedidos explícitos

Execute apenas os testes solicitados. Para medir o desempenho do libass nas cinco alturas, acrescente `--development` ao último comando e use outra saída. Para Docker, adicione também `--image imagem-local:versao` com imagem Linux local confiável contendo FFmpeg, libass e fontconfig. Os limites sem rede são 0,5 CPU/512 MiB, 1 CPU/768 MiB e 2 CPUs/1 GiB. Os tempos do filtro não certificam aparelhos.

Para a regressão completa, substitua `local` por `matrix`. As matrizes anteriores continuam válidas. Cada ambiente `libass`, `xy`, `mod` e `docker` exige as chaves "540", "720", "1080", "1440" e "2160" com os mesmos controles de quadros, relógio, encaixe, evidência e reprodução. Registre xy-VSFilter e VSFilterMod separadamente. Não presuma resultados sem executar os testes.

### Composição de legendas ASS

Aplique a ASS com vídeo. Preserve o método linguístico, o formato contratado e o escopo de canções. Não exija este procedimento para texto literário, roteiros, legendas sem mídia ou leitura de páginas. Em imagens, só use as verificações espaciais pertinentes dentro do fluxo visual já escolhido. Esta etapa técnica vem depois da busca independente e não substitui a reprodução integral.

#### C20 · Integração de placas e interfaces em vídeo ASS

Mantenha o perfil completo e a opção leve da C10. Avalie a C20 por tomada, sem alterar a tradução, os tempos de leitura ou a configuração de obras antigas. Em texto comum ou sem pixels a recompor, dispense esta etapa. Preserve o vídeo, o ASS de origem e uma alternativa já legível fora da arte. O comando abaixo gera uma **cópia de prova** com fundos vetoriais. Não inicie Docker nem uma matriz de testes nessa etapa.

1. Isole os traços persistentes na resolução de roteiro. Deixe aberturas e detalhes visíveis fora da máscara. Separe o brilho das letras do fundo.
2. Siga escala, orientação, contornos e luz da entrada até a saída. Ancore a continuação de uma linha nas pontas visíveis. Divida a tomada em cortes, mudanças de perspectiva ou inversões de perfil sem correspondência segura.
3. Use opacidade máxima sobre a tinta e gradue só a periferia. Reduza a contribuição de amostras discordantes. Não deixe a escrita reaparecer.
4. Suavize na direção do contorno, sem espalhar cor sobre números, cantos ou traços finos.
5. Em fundo estável, use a vizinhança espacial. Quando um detalhe móvel ficar oculto e reaparecer, mantenha a reconstrução temporal com quadros alinhados da mesma tomada, anteriores e posteriores quando disponíveis. Compare o movimento em velocidade normal e confira pontos críticos quadro a quadro.
6. Proteja números, colchetes, ornamentos e áreas sem intervenção. Confira também o ASS renderizado, pois brilho e letras podem ultrapassar a máscara.
7. Simplifique cores e una segmentos iguais sem cobrir lacunas. Compare tamanho, eventos simultâneos e leitura com a base. Reverta otimizações que causem tremulação, degraus ou perda de detalhes.
8. Se a integração não for convincente, use a alternativa fora da arte. Uma TV em movimento pode manter o original com a tradução na faixa livre. Confira contraste, duração, colisões, licenças e o hash da cópia final mesmo quando o programa escolher a alternativa.

```text
traducao audiovisual interface-c20 rotulos.ass prova.ass --plan c20.json --layout DIAGRAMACAO.json --fallback faixa.ass
```

Forneça dois ASS completos com a mesma tradução e os mesmos tempos. Em `rotulos.ass`, deixe apenas os rótulos traduzidos acima da camada zero na área tratada, sem a máscara antiga. Reserve um estilo neutro de desenho como na C10. Em `faixa.ass`, prepare a alternativa segura da tomada inteira. A saída deve ser nova. Use NumPy e OpenCV locais somente para gerar os vetores. O player recebe apenas o ASS e as fontes autorizadas.

No plano da tomada mantenha `pts_ms`, `fps`, `first_frame`, `end_ms`, `origin`, `mask_style` e `licenses` da C10. Use um intervalo CFR com fim no quadro seguinte. Adicione `moving` booleano para o detalhe oculto. Ao lado do plano, forneça recortes PNG iguais em `frames`, `masks` e `protect`, de `001.png` em diante. Use branco para o núcleo, cinzas para a borda e preto fora da máscara. Em `protect`, marque em branco o que deve permanecer original. Inclua margem de contexto. Prepare a mídia com o controlador compartilhado.

Em movimento, `references` tem uma lista por quadro, com até seis amostras distintas. Cada item como `{"index":2,"map":[[1,0,3],[0,1,0]]}` leva coordenadas locais do quadro atual ao quadro doador de índice 2 (terceiro), três pixels à direita. Meça o alinhamento na imagem, sem atravessar cortes. A ferramenta descarta tinta, proteções, bordas inválidas e amostras incompatíveis. Exige duas referências válidas e confiança suficiente em metade da área. Em conflito de proteção, falta de rastreio ou evidência fraca, `C20:fallback` seleciona a alternativa inteira. Dados inválidos exigem correção. Os limites são heurísticas de triagem. Revise a prova local na resolução de entrega antes de aceitar qualquer resultado.

#### Direção visual da obra

1. **Função.** Descreva a hierarquia e o canal de cada estilo em um mapa privado reutilizável. Diferencie fala, pensamento, rádio, sistema, conversa digital, documento, placa, título, onomatopeia, créditos e efeitos. Preserve o desenho da obra. Não imponha um estilo de outra série.
2. **Fontes.** Confira família, variante, peso, itálico, acentos, símbolos e trocas em linha. Compare as fontes pedidas e as selecionadas pelo libass, inclusive no aparelho de destino sem fontes de edição. Se precisar substituir, registre a alternativa e refaça quebras e provas. Antes de distribuir, confira a licença de cada fonte.
3. **Recorrência.** Mantenha um modelo por elemento, inclusive chats e telas de jogo. Compare margens, peso, alinhamento, paleta e ordem de leitura entre episódios. Registre exceções da cena. Use `expect` para congelar campos ASS, com nomes em minúsculas e valores exatos.
4. **Área útil.** Delimite a imagem ativa, barras e recorte de segurança. Preserve barras quando facilitam a leitura. Confira também o corte que remove as barras. Compare altura aparente dos glifos, margens e quebras na resolução de entrega. Tamanho nominal de fonte não mede altura visível.
5. **Canais.** Para rádio, interface ou pensamento, indique em `signal` um sinal que sobreviva em cinza, como posição, itálico ou rótulo. Não dependa só de cor. Evite identificar vozes que a obra ainda oculta.
6. **Máscaras.** Escolha entre integrar ao objeto, aproximar ou usar a margem. Só cubra escrita substituída com máscara ASS reversível e quando a arte puder ser preservada. Limite o recorte à superfície. Confira textura, ornamentos, números úteis, transparência, primeiro plano e rastros. Se houver dano, prefira texto adjacente.
7. **Perspectiva.** Meça cantos, origem e linha de base. Ajuste rotação, cisalhamento e escala às bordas, conferindo a extremidade mais comprimida. Em documento inclinado, preserve espaços e proporção das letras. Não force o preenchimento da caixa.
8. **Movimento.** Prefira posição fixa em suporte parado. Em movimento, teste entrada, meio e saída, além de mudanças de velocidade, oclusões e cortes. Use `track` comum e `surface` por amostra. Cada trajetória precisa de pelo menos três tempos distintos. Para elementos muito breves ou descontinuidades, confira todos os quadros disponíveis e registre a exceção. Verifique deriva e permanência no plano seguinte.
9. **Contraste.** Teste a área sob as letras nos extremos de luz e nos flashes. Ajuste contorno, cor, sombra ou fundo local. Evite duplicar uma caixa escura sobre uma barra já preta. Compare a prova em cinza.
10. **Efeitos.** Só anime se isso comunicar ação, tom ou humor. Compare com a versão estática. Mantenha a mensagem central legível, inclusive durante fades e duplicações. Retire enfeites que disputem a atenção com a fala.
11. **Vetores.** O leitor distingue texto de desenho ASS mesmo quando os modos se alternam. Confira as formas na imagem. O modo de diagnóstico conserva índices e lista linhas rejeitadas sem aprovar sintaxe ambígua. Corrija uma cópia autorizada ou registre a limitação da referência. O leitor estrito continua recusando erros.
12. **Mensagem única.** Agrupe manualmente cópias gráficas de um mesmo texto, sombras e máscaras pelo índice original de evento, a partir de 1. Só o principal entra no cálculo de leitura e no vínculo de tradução. Uma réplica textual deve ser idêntica e caber no tempo do principal. Mantenha falas iguais de pessoas distintas separadas. Não agrupe mensagens sucessivas para baixar a velocidade.
13. **Montagem.** Confira fonte, elemento isolado, demais camadas e montagem final. Marque rostos, ação e texto indispensável em `protect`. Camadas diferentes ainda podem colidir. Escolha o conjunto de foco sem incluir nele a fala concorrente. Em sobreposição intencional, justifique o resultado visto.
14. **Leitura.** Defina a prioridade narrativa. Em grupos densos de textos curtos, registre o conjunto como documento e compare leitura normal e pausada, assim como nas placas extensas. Teste se a pessoa identifica primeiro a informação decisiva, sem antecipar revelações. Para cardápios, separe prato e comentário. Para bilhetes, preserve remetente, ordem e resposta.
15. **Reprodução.** Confira a entrega na resolução de entrega, com busca até o meio de efeitos. Verifique atraso e queda de quadros no reprodutor de destino. Se necessário, teste uma versão simples. Não confunda custo de extração com desempenho de reprodução. Guarde a prova anterior ao simplificar.

#### Como gerar e conferir a prova

Após `prepare`, use uma pasta nova dentro da sessão. A primeira linha faz triagem sem renderizar. A segunda exige plano e vídeo. Use só fontes locais confiáveis. Omita `--fonts` se não houver pasta. Mantenha o mesmo plano, vídeo, cópia, fontes e versão do FFmpeg ao comparar verificadores.

~~~text
traducao audiovisual scene entrega.ass sessao/triagem
traducao audiovisual scene entrega.ass sessao/prova --plan plano.json --video episodio.mkv --ffmpeg ffmpeg --fonts fontes
~~~

Exemplo de plano em PlayRes 1920 × 1080. Troque estilos, eventos e tempos pelos reais. Retire `graphics` sem cópias. Reutilize `styles` e renove as amostras por episódio.

~~~json
{
  "styles": {
    "Default": {"role":"dialogue","expect":{"fontsize":"57","outline":"3"}},
    "Panel": {"role":"interface","signal":"Caixa superior com ícone de rádio"},
    "Mask": {"role":"mask"}
  },
  "graphics": [{"id":"panel-1","main":12,"events":[12,13],"reason":"A máscara cobre a escrita do painel."}],
  "shots": [{
    "ms":5200,"events":[12],"faces":["Arial"],"priority":"plot","mode":"integrated",
    "safe":[40,24,1880,1056],"surface":[1100,120,1760,420],
    "protect":[[480,300,880,760]],"choice":"O painel fica fora do rosto e da fala."
  }]
}
~~~

Funções válidas em `role`: `dialogue`, `thought`, `remote`, `interface`, `document`, `title`, `sign`, `effect`, `mask`, `credit`, `song`, `background`. Prioridade em `priority` conforme o inventário e `mode` entre `integrated`, `adjacent` e `margin`. Em `faces`, use trechos dos nomes das faces esperadas no diagnóstico do renderizador. As caixas usam [esquerda, topo, direita, base] na resolução ASS. `safe` é a área permitida e `surface` o suporte delimitado. A caixa é um limite aproximado, não mede perspectiva. O plano precisa de amostras relevantes de cada composição de risco.

`scene.json` registra os dados do plano, arquivos, tempo e resultados. Código 0 indica leitura sem linhas rejeitadas e pode conter alertas. 1 registra linhas inválidas e 2 indica erro de execução. Linhas inválidas com tempos legíveis podem aparecer no contexto renderizado. Uma amostra isolada não reproduz todo o empilhamento temporal. Confira a reprodução. Os PNGs `source`, `full`, `solo`, `rest` e `phone` mostram original, composição, foco, restante e prova reduzida em cinza.

Os alertas estimam diferenças RGB em 480 × 270 a partir de 18 níveis em um canal. `contrast` indica mediana da diferença absoluta de luma abaixo de 32 em 255. Há falsos positivos em máscaras e falsos negativos em traços finos. `hidden` e `overlap` pedem inspeção, inclusive de empilhamento automático. Acima de 65 textos simultâneos, a lista do pico é parcial e a aprovação fica bloqueada.

Para ASS posicionado, com vetores, grupos ou alta carga, vincule o resultado ao inventário da sessão antes de executar `visual`. Repita o mesmo `graphics` no inventário. Acrescente `"scene":{"folder":"prova","sha256":"…","review":"…","decisions":{}}` com o hash de `scene.json` impresso por `scene`, parecer e decisão específica para cada chave de `warnings`. Use pasta simples sem caminho. Corrija e refaça se houve alteração. As decisões de leitura continuam em `decisions` na raiz. Uma prova sem quadros, alterada, de outra versão ou com linhas inválidas não libera a entrega.

### Ferramentas e inventário

Para inspecionar lotes menores, acrescente `--start-ms 20000 --end-ms 40000` a `scan` e use uma pasta nova por lote. Os tempos do índice seguem a linha do tempo do vídeo. Confira as fronteiras antes de unir os registros. O campo `technical.peaks` soma as velocidades dos eventos ativos em cada intervalo de sobreposição. Confira a leitura real de cada pico. Só use `no_audio_reason` para vídeo comprovadamente sem faixa de áudio. Nunca para uma escuta que ficou pendente.

Em projetos estruturados, mantenha `imagens` e a revisão final parciais enquanto faltarem provas visuais. Para lacunas de escuta, mantenha o cotejo original parcial. Vincule o relatório à versão e guarde o parecer independente. Em projetos manuais, faça o mesmo no acompanhamento.

Na CLI do guia, use os comandos abaixo. A pasta de quadros deve ser nova. Troque os caminhos pelos da unidade. Sem Tesseract, omita as duas últimas opções da primeira linha e faça inspeção manual. Para filme e série use `filme` e `serie`.

~~~text
traducao audiovisual scan episodio.mkv quadros --ffmpeg ffmpeg --ocr tesseract --languages jpn+eng
traducao audiovisual visual episodio.mkv entrega.ass --profile anime --inventory sessao/visual.json --ffmpeg ffmpeg
traducao audiovisual visual pagina.png pagina-final.png --profile image --inventory pagina/pagina.json
~~~

O primeiro comando salva quadros de cortes e intervalos de até meio segundo conforme a cadência disponível, índice JSONL com tempos e OCR opcional. Não marca intervalos concluídos. O segundo compara a cópia e o inventário. Use FFmpeg para conferir duração e, em ASS, colisões. Sem ele, o vídeo permanece parcial. Saída 1 indica bloqueios, 2 indica falha de leitura ou execução. O campo `ready_for_review` indica apenas que as verificações automáticas passaram.

Exemplo parcial deliberadamente bloqueado. Use SHA-256 dos arquivos em bytes. Os intervalos são [início, fim) em milissegundos com nota de evidência. Preencha `raw` para a fonte, `omissions` para a busca independente, `rendered` para a montagem, `text` para o cotejo e `listened` só para escuta direta. Em imagens cada lista usa [0,1] por página, sem `listened`, com `region` na entrega em vez de `events`. Para textos abaixo da arte, referencie o bloco correspondente. Preserve a arte na modalidade contratada.

~~~json
{
  "unit": "E01", "source_sha256": "", "output_sha256": "",
  "duration_ms": 4000, "duration_evidence": "", "audio_track": "0:1 ja",
  "reviewers": [], "independent_report": "", "final_review": "",
  "technical_check": "", "layout_check": "", "simultaneous_check": "",
  "raw": [[0,2000,"A01 · frame 12"]], "omissions": [], "rendered": [],
  "text": [], "listened": [], "pending": ["A01"], "sign_styles": ["Placa"],
  "items": [
    {"id":"A01","range":[500,1900],"position":"x=300 y=200","kind":"emotion",
     "original":"ありがとう","translation":"Obrigada","state":"translated",
     "proof":"frame 12","events":[1]}
  ]
}
~~~

Use `plot/emotion/humor/info/decor` e `translated/pending/skip/keep`. Eventos são numerados a partir de 1 na ordem do arquivo, com o texto visível concatenado. Liste todos os estilos de placa em `sign_styles`. Em `skip`, inclua `reason`. Em `keep`, registre `reason`, `equivalent` e `basis` entre `proper_name`, `already_readable` e `nonverbal`. Justifique inventário vazio em `empty_reason` e documente cada alerta avaliado em `decisions`. Evidências precisam ser verificadas na fonte. Os campos preenchidos não provam o trabalho.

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
- A contagem usa pontos de código NFC, inclui espaços e ignora quebras, controles de formato e marcações reconhecidas. Não mede largura em pixels. O verificador compara campos dos eventos ASS e marcações reconhecidas, sem validar integralmente cabeçalhos, desenhos, estilos ou gramática das tags. Confira os desenhos ASS na prova de composição. O resultado técnico não garante fidelidade, cobertura de falas sem evento ou sincronia com o áudio.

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

## Recursos e leitura

Apenas audiovisual. A revisão editorial e a arte são independentes do consumo. Use AV_PROFILE=balanced por padrão. Os valores abaixo indicam processos simultâneos, threads por codec ou filtro, meta de CPU e memória em MiB.

| Perfil | Processos | Threads | CPU | MiB |
|---|---:|---:|---:|---:|
| eco | 1 | 2 | 20% | 1024 |
| balanced | 2 | 2 | 35% | 2048 |
| performance | 4 | 4 | 65% | 4096 |

Todos os revisores devem usar a mesma pasta local absoluta AV_POOL (padrão temporário do usuário) e AV_WORK privado por episódio. Separe os pareceres até congelá-los. O controlador reduz a prioridade quando possível e restringe novas entradas a um processo com uma thread sob pressão. CPU e RAM são metas amostradas, sem garantia de teto. Processos externos ficam fora da fila.

Exemplos após audiovisual.py, com FFmpeg no PATH. Escolha saídas novas.

    media status
    media frame --source video.mkv --start-ms 1200 --crop 400:300:60:50 --output recorte.png
    media audio --source video.mkv --track 0:a:0 --start-ms 0 --duration-ms 5000 --output fala.wav
    media run --stage prova -- -i entrada.mkv -frames:v 1 prova.png
    media meter --stage revisao --elapsed-ms 8100 --tokens 500 --cached 200

Use uma saída por chamada de media run. Em AV_WORK, neutral guarda mídia por hash de fonte, ferramenta e parâmetros. metrics.jsonl registra tempos, fila e amostras disponíveis. Omita tokens desconhecidos. Sem AV_WORK não há cache persistente nem relatório de consumo.

No inventário visual novo, inclua `"reading": {"height":1080,"styles":{"Tela":"interface","Placa":"sign","Carta":"pause"},"tracks":{"12":"chat0","13":"chat0"},"pause":[42]}` e adapte os índices (base 1). O restante é dialogue. Use pause só para leitura em pausa. Em auditoria avulsa passe o objeto interno por --reading arquivo.json. Apenas fragmentos contíguos de mesmo texto, trilha, estilo e categoria visual contam juntos. Revise lacunas e mudanças de conteúdo. Os eventos e seus tempos continuam intactos.

Use --ffmpeg com fontes locais em fonts junto ao ASS (em visual, na raiz da prova), ou --fonts DIRETORIO e --height ALTURA na auditoria avulsa. A base é PlayRes. Inspecione recortes e fontes substituídas. O teste isolado usa alfa a partir de 16/255 e amostra animações a cada 40 ms. Confira transições rápidas, empilhamento e eventos hidden no quadro composto. Examine o progresso a cada 250 pares, sem corte por total. Em visual ou em auditoria avulsa use --previous relatorio.json de origem confiável, no mesmo ambiente de fontes. Só reaproveite geometria com pasta de fontes, prova íntegra e pares idênticos em tempo e composição isolada. Confira checked e reused. Alterações no cabeçalho, FFmpeg, fontes ou resolução renovam a prova.

Em visual, revise as justificativas e guarde em decision_keys as chaves de technical.decision_keys das decisões aceitas. Remova obsolete, reavalie stale e renove a prova final completa. Inventários legados sem reading nem chaves não atestam equivalência. Não copie pareceres entre versões.
