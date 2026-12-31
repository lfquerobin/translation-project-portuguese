# Orientações da obra

Para ASS com vídeo, use DIAGRAMACAO.json. Na integração de interfaces, prefira C10 completa (full), com light opcional. Verifique licenças, sincronização, cortes e compatibilidade. Preserve o original, o mapa de estilos e as provas renderizadas. Na tradução e revisão, confirme a compatibilidade básica com uma prova local na resolução de entrega, em um renderizador. Confira legibilidade, estabilidade temporal e transições. Reserve Docker, benchmarks, matrizes de resoluções e renderizadores e testes de estresse ao desenvolvimento e à regressão, salvo pedido explícito do usuário para o teste específico. Não inicie Docker nem exija esses testes para aprovar uma entrega de rotina. O perfil completo define a arte e não autoriza testes extras. Em vídeo ASS, aplique a C20 por tomada conforme audiovisual.md. Proteja a arte e use reconstrução temporal só se detalhes móveis ocultos reaparecerem em quadros alinhados. Sem evidência suficiente, posicione a tradução fora da arte.

Somente no audiovisual, use o perfil Equilibrado por padrão. Todos os revisores devem compartilhar AV_POOL e usar o controlador media, com AV_WORK privado por episódio. Compartilhe apenas mídia neutra. Confira os grupos de leitura e renove as decisões afetadas conforme a seção de recursos em audiovisual.md.

Só para vídeo e imagens, antes de abrir registros, separe os espaços com `prepare`. Revisores independentes leem apenas a fonte, instruções neutras e progresso técnico próprio. Sele os pareceres com `freeze` antes de compartilhar. Se houver exposição, refaça o trecho com outro revisor em contexto limpo.

Com vídeo ou imagens no escopo, exija a [auditoria de cobertura visual](https://github.com/lfquerobin/translation-project-portuguese/blob/main/docs/audiovisual.md#auditoria-de-cobertura-visual) antes da aprovação. Guarde inventário e evidências em pasta privada. Exclua o texto literário.

Em trabalhos audiovisuais, mantenha a mídia em arquivo. Nunca imprima binários, Base64 ou URLs de dados no terminal, em logs ou no chat. Registre por intervalo o que foi ouvido, transcrito e o que falta. Se sair mídia como texto ou uma falha se repetir sem avanço, pare esse método e registre a causa. Ao retomar, inclusive após compactação, leia primeiro o progresso salvo e continue pelas pendências da etapa atual. Siga o [procedimento de retomada](https://github.com/lfquerobin/translation-project-portuguese/blob/main/docs/audiovisual.md#retomada-do-cotejo) e repasse a regra aos agentes.

Consulte a [configuração inicial](https://github.com/lfquerobin/translation-project-portuguese/blob/melhoria/manga-alinhamento-visual/docs/configuracao.md) para preparar, importar ou retomar preferências editoriais. Use o comando `traducao configurar --help` ou o configurador local. Em projetos manuais, registre as escolhas em `CONFIG.md`.

Abra e leia o [guia editorial do Projeto de Tradução](https://github.com/lfquerobin/translation-project-portuguese/blob/main/AGENTS.md) antes de iniciar uma tradução ou revisão. Consulte também as fontes e os registros deste repositório.

Depois da décima passagem, preserve a redação e faça uma revisão final separada, mesmo sem emendas. Releia a tradução, reabra e coteje cada fonte integralmente na ordem original e apoio, releia o resultado e confira o formato. Registre a versão e as evidências antes de encerrar.

Não abra, consulte, prepare o contexto nem delegue qualquer unidade posterior até confirmar a revisão final da versão atual. Preservar a décima passagem ainda não libera o avanço. Confira também ao retomar, em lotes e em trechos avulsos. Envie aos agentes apenas a unidade liberada. Se houver exposição antecipada, pare e reserve a revisão da cópia intacta a uma sessão sem esse contexto.

Antes de traduzir, confirme a entrega pelo pedido atual, pela preferência desta obra ou pelo combinado na conversa. Se faltar uma escolha, pergunte e aguarde. Recupere o acordo nas próximas unidades e ao delegar. Novas imagens traduzidas exigem diagramação local sobre cópias, sem geração de imagens ou redesenho salvo pedido explícito desse método. Se não puder produzir ou conferir o formato, informe e aguarde. Confira todos os arquivos e a integridade visual antes de aprovar.

## Convenções locais

| Item | Decisão da obra |
| --- | --- |
| Escopo e edição | A definir em conjunto com as fontes. |
| Entrega | A definir. Registre modo, formatos, método e alcance por edição, lote ou unidade. |
| Organização e numeração | A definir conforme a versão e suas unidades. |
| Cabeçalhos e nomes de arquivo | A definir com base nos dados da fonte. |
| Falas, pensamentos e citações | A definir conforme as marcações da fonte e o formato de entrega. |
| Separadores e notas | Preserve a organização da fonte. Para Markdown, siga o [padrão de notas](https://github.com/lfquerobin/translation-project-portuguese/blob/main/docs/documentos.md#notas-em-markdown) e confira os links na prévia. |
| Acompanhamento e status | Indique o cadastro. No modo manual, edite acompanhamento e pendências. No modo estruturado, edite `projeto.json` e regenere as vistas. |
| Conferência e entrega | Cobertura, cotejo por fonte, falantes, notas e imagens aplicáveis, releitura em português, versão salva e bloqueios. |

Confirme as convenções relevantes antes de salvar a primeira unidade. Registre as escolhas neste arquivo e consulte [LINKS.md](LINKS.md) para as fontes da obra.

## Trabalho por unidade

Siga o [roteiro por atividade](https://github.com/lfquerobin/translation-project-portuguese/blob/main/docs/fluxo.md). Defina aqui quais fontes e pendências impedem a aprovação. Registre a retomada no [acompanhamento](ACOMPANHAMENTO.md) ou, se houver vistas geradas, no cadastro que as alimenta. Identifique neste guia o cadastro e os comandos locais ao adotar automação.

## Versionamento

Ao concluir alterações, faça commit neste repositório e envie os commits ao GitHub pelo remoto `origin`, seguindo o fluxo de branches da obra. Faça o mesmo em cada repositório afetado, sem pedir nova confirmação. Confira o envio. Se falhar, preserve os commits locais e informe a causa.

## Consulta com cadastro central v2

Com a versão 0.2.0 ou posterior instalada, execute `traducao contexto preparar ID --projeto .` e `traducao contexto buscar ID "termo" --projeto .`. Use `nova` apenas após o acervo. Durante uma retradução independente consulte somente referências anteriores. Preserve a redação antes de abrir o alvo salvo. Em revisão, execute `traducao contexto retomar ID --projeto .` e, antes da entrega, `traducao contexto conferir ID --projeto .`. Examine as evidências e os requisitos próprios da obra. Consulte o [roteiro da central](https://github.com/lfquerobin/translation-project-portuguese/blob/main/docs/contexto.md).
