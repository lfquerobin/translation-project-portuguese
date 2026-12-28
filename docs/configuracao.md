# Configurar uma obra de tradução

Na versão 1.5.0 publicada, use `--resume --apply` para concluir uma configuração salva e remover o rascunho. A limpeza ao aplicar diretamente as mesmas respostas está disponível na versão de desenvolvimento.

Para [jogos e visual novels](jogos.md), confirme a rota autorizada e o limite por linha.

Para mangá, abra [as 60 escolhas de tradução e arte](manga-setup.md).

Para uma light novel, siga o [catálogo avançado de 31 perguntas](light-novel.md).

**Para um trecho avulso, pule o cadastro.** Para uma obra contínua, aproveite o que já foi decidido, pergunte só o que muda o trabalho e apresente um resumo antes de gravar. Os 16 passos abaixo servem para consulta. Uma conversa curta pode resolver vários de uma vez.

## Nome do projeto

Use sempre `nome-da-obra-tipo-da-obra` em kebab-case para o projeto e a pasta nova. Exemplos incluem `tokyo-revengers-anime`, `re-zero-light-novel` e `re-zero-web-novel`. Preserve a grafia do título em `work` e `obra`. O nome técnico usa minúsculas, remove acentos latinos, troca espaços e pontuação por hífens simples e conserva letras de outros alfabetos. Não acrescente edição, idioma, extensão ou número de episódio. Para duas edições da mesma modalidade, use pastas-base diferentes.

Use `--pasta-base` com `--request` na criação. A prévia mostra `project_name` e `directory`. O registro salva `nome_projeto` e `tipo_obra`. O tipo vem da modalidade ou do campo `work_type` no nível principal. Confirme o tipo da obra quando o perfil for genérico. Para legendas, informe por exemplo `"profile":"subtitles","work_type":"anime"`. Os atalhos de perfil `anime`, `series` e `film` usam as regras de legendas. Para inicializar modelos, use `traducao init --pasta-base traducoes --obra "Re:Zero" --tipo-obra light-novel --estruturado --aplicar`.

Se a pasta já existir, a criação automática para. Para retomar use `--projeto` com o caminho exato, inclusive para pastas antigas. O nome do projeto independe do padrão dos arquivos entregues. Não renomeie pastas existentes automaticamente.

## 1. Identificar o que já existe

Confirme obra, edição, fonte disponível e tarefa. Localize as instruções da obra, o registro oficial e eventuais adaptações locais. Separe o que vale para toda a edição das exceções do pedido atual. Um arquivo ZIP pode conter páginas de mangá, ilustrações soltas ou documentos. Confira o conteúdo autorizado antes de escolher o perfil.

Para uma retradução independente, use apenas convenções neutras e contexto anterior autorizado. Adie a leitura de traduções anteriores da unidade, respostas editoriais, históricos com revelações e painéis gerais até congelar a nova versão. Se os registros misturarem essas informações, peça um recorte seguro.

## 2. Escolher onde registrar as decisões

| Situação | Caminho |
| --- | --- |
| Pedido isolado na conversa | Guarde o combinado na sessão e entregue no formato pedido. |
| Projeto manual | Use a seção de configuração da obra ou [CONFIG.md](#14-salvar-importar-e-retomar). |
| Cadastro v2 | Preserve `projeto.json` como registro canônico e siga o [contrato de registro](registro-e-verificador.md). |
| Obra com adaptador próprio ou registro antigo | Consulte a convenção local. Confira qualquer migração em separado, preservando o histórico. |

O [configurador](../tools/configurar.py) usa Python 3.10 ou posterior. Execute os comandos na raiz do guia, com os arquivos da ferramenta juntos. Prefira uma pasta por obra e edição. Para criar também os documentos de projeto, siga o [roteiro de criação](criar-projeto.md) antes de configurar as preferências.

Uma pasta vazia ou nova permite criar o registro v2 mínimo. Deixe o pedido JSON fora dela. Em v2, a ferramenta também gera uma vista em `CONFIG.md` e atualiza `convencoes.entrega` quando o alcance é o projeto. Use `--manual` somente em uma obra sem esse registro.

## 3. Resolver a precedência

Para a entrega, aplique o pedido atual, a preferência confirmada da obra e o acordo anterior da conversa, nessa ordem. Antes de gravar uma mudança duradoura, confira se o pedido vale para o projeto todo. Uma exceção como “hoje só o texto” preserva a preferência pelas páginas localizadas nas demais entregas.

Em um pedido JSON, separe `answers` (escolhas explícitas) de `facts` (indícios extraídos do material). Confira a origem de cada decisão em `origins`. Uma sugestão do perfil ou uma inferência sobre a escrita da página não equivale à escolha do leitor. Uma mudança de idioma de destino em obra existente exige conferir se haverá outra versão.

Na ferramenta, uma resposta explícita prevalece sobre uma escolha anterior compatível com a edição. Preferências confirmadas têm prioridade sobre indícios e importações. Indícios atuais prevalecem sobre valores importados. Os padrões do perfil completam as lacunas. Verifique as etiquetas `confirmed`, `inferred` e `default` antes de confirmar o conjunto.

Após a confirmação geral, `origins` passa a exibir `confirmed`. Para distinguir a origem dos valores nesta execução, consulte `provenance`. Ela separa `explicit`, `saved`, `inferred`, `imported` e `default`.

## 4. Conferir a compatibilidade

Trabalhe numa cópia se o cadastro vier de outra pasta. Reabra a fonte pela nova raiz, confirme a edição e conserve os campos que a equipe usa. Preserve avaliações antigas com o alcance que tinham. Não use configuração para atualizar comprovações de revisão. Quando houver divergência entre o cadastro e uma vista gerada, confira a origem antes de sincronizar.

## 5. Decidir se é preciso perguntar

- “Traduza esta frase para português” já define uma entrega direta.
- “Localize este mangá em CBZ” define o modo e o arquivo. Confirme apenas dúvidas relevantes, como o tratamento dos efeitos sobre a arte.
- “Traduza este PDF” pode significar texto corrido ou cópia diagramada. Pergunte quais páginas e qual saída a pessoa quer se isso estiver em aberto.
- Uma fonte intermediária permite trabalhar a partir dela. Registre o cotejo com o original como pendente. Com apenas a tradução existente, limite a tarefa à revisão desse texto.

## 6. Conduzir a conversa

Pergunte primeiro o que bloqueia a entrega. Aproveite respostas que resolvam várias escolhas. Mostre consequências concretas antes de decisões difíceis.

> **Pessoa** — Quero ler este mangá no celular em português.
>
> **Assistente** — Você prefere as páginas com os balões em português, a arte original com a tradução abaixo, as duas versões ou só o texto?
>
> **Pessoa** — Balões e efeitos em português, sem legendas, num CBZ.
>
> **Assistente** — Vou manter a leitura da direita para a esquerda que aparece nesta edição e preparar um CBZ com texto na arte. Se algum efeito cruzar um rosto e a remoção danificar o desenho, deixo esse ponto pendente para revisão. Isso vale para a obra toda ou só para o capítulo atual?

Se uma resposta encerrar uma ramificação, pule as perguntas dependentes. Quem pede apenas texto dispensa escolhas de fonte, máscara e camadas. Se um formato for inviável, explique a limitação e aguarde a escolha de uma alternativa.

## 7. Escolher o nível de detalhe

Use `mode` para ajustar a conversa. Em `quick`, resolva os pontos essenciais. Em `guided`, percorra as escolhas pertinentes ao material. Em `advanced`, revise também as opções técnicas e editoriais. Uma descrição livre pode acompanhar qualquer modo. Leia o pedido e passe as escolhas claras em `answers`, sem depender de interpretação automática da prosa. Para reaproveitar preferências, importe apenas as chaves pertinentes.

O assistente conduz a entrevista. A ferramenta lê JSON e devolve perguntas estruturadas. Use `prompt` para formular a pergunta, `options` para apresentar alternativas e `required` para distinguir bloqueios de preferências opcionais. Para `formats`, aceite mais de uma opção compatível. Ao mudar uma resposta, gere outra prévia.

## 8. Escolher o perfil literário

Use o perfil mais próximo e ajuste as particularidades da obra. Os códigos abaixo distinguem doze situações frequentes. O perfil editorial e o perfil de composição da página têm funções diferentes.

| Perfil | Decisão que merece atenção |
| --- | --- |
| `novel` | Ritmo do narrador, capítulos e continuidade de longo alcance. |
| `light_novel` | Vozes, leituras de nomes e posição das ilustrações. |
| `web_novel` | Versão da publicação, episódios, extras e notas do autor. |
| `story` | Limites do conto, elipses e desfecho. |
| `poetry` | Versos, estrofes, imagens, som e prioridades quando a rima conflita com o sentido. |
| `play` | Falas, rubricas, entradas, pausas e leitura em voz alta. |
| `essay` | Argumento, precisão dos termos, citações e notas. |
| `illustrated` | Vínculo entre texto, legenda e ilustração. |
| `manga` | Sentido de leitura, balões, furigana e efeitos. |
| `comic` | Ordem dos quadros, caixa das letras e voz dos personagens. |
| `webtoon` | Rolagem, distância entre cenas e legibilidade no celular. |
| `document` | Estrutura, páginas, tabelas e formato de entrega. |

Para prosa em geral, imagens, diálogos ou legendas, considere também `prose`, `image`, `dialogue` e `subtitles`. Registre combinações próprias em `custom` quando necessário.

## 9. Definir língua, voz e cultura

Identifique original e intermediária separadamente. O guia usa português brasileiro como padrão e respeita outras variedades combinadas. Não deduza a origem pela língua da conversa. Confira o registro, os diálogos e as formas de tratamento em uma fala real da unidade. Decida quando manter honoríficos, adaptar nomes ou acrescentar notas. Evite explicar no início uma relação revelada depois. Registre exceções com o personagem, o interlocutor e a evidência da cena.

## 10. Preparar imagens e mangás

Para páginas ilustradas, combine `localized` (páginas localizadas), `original` (arte original com tradução adjacente), `both` (ambas) ou `text` (só texto). Verifique se cada formato comporta o modo escolhido. Um CBZ só de páginas localizadas não entrega a segunda apresentação de `both`.

Confirme o sentido de leitura, o tratamento dos efeitos, a restauração, o tamanho de leitura, as fontes e a necessidade de camadas. Preserve o original. Para entrega sem legendas, confira `inArt` na ficha e procure inscrições residuais, inclusive sobre cabelo, bordas, mãos e retículas. Não autorize geração ou redesenho por inferência.

A composição local exige Node.js 18 ou posterior, os módulos de diagramação juntos, `@napi-rs/canvas` e `jszip`. OCR e recursos de fontes têm dependências próprias. Siga o [fluxo visual](visual-pipeline.md) e a [revisão de mangá](manga.md) para instalação, máscaras, provas, fontes licenciadas e verificação da entrega.

Em `sfx` (efeitos) ou `scenario` (inscrições), escolha `replace` para substituir, `inline` para traduzir ao lado, `preserve` para manter ou `selective` para decidir por região. A substituição exige restauração do fundo e conflita com `restoration: none`. Para `fonts: supplied`, informe `font_family` e confira no arquivo da fonte se os caracteres de destino estão disponíveis.

## 11. Preparar livros e documentos

Para EPUB, preserve a ordem de leitura, as notas, os links, as imagens e a relação entre capítulos. Para DOCX ou PDF, confirme se a pessoa quer uma cópia no mesmo formato ou texto reformatado. Confira tabelas, cabeçalhos, cortes e páginas digitalizadas. Em legendas, diferencie transcrição de arquivo temporizado. Valide leitores, conversores e a capacidade de abrir o resultado antes de prometer um formato. A configuração sozinha não executa essas operações.

Exemplo para um documento com layout preservado. Combine a diagramação na cópia e trate uma eventual falta de recursos de exportação antes de confirmar.

```json
{"work":"Caderno","edition":"E1","mode":"quick","profile":"document","answers":{"source_language":"es","target_language":"pt-BR","delivery":"document","formats":["docx"],"layout":"source"}}
```

## 12. Definir o fluxo de trabalho

Combine limites das unidades, nomes de arquivos, versões, glossário, responsáveis, aprovações e relatórios. Use agentes apenas quando autorizados e limite cada um à unidade atual. Preserve a versão da décima passagem. Faça a revisão final separada, confira o texto salvo e registre o que foi efetivamente verificado antes de abrir a unidade seguinte. Esses controles continuam valendo no modo rápido.

## 13. Resumir e confirmar

Salve o exemplo em UTF-8 como `pedido.json`. Ele descreve uma obra fictícia. Troque a edição e os idiomas pelos dados reais. Para uma obra nova, informe `work` e `edition`. Use uma pasta separada dos arquivos do guia.

```json
{
  "work": "A ponte",
  "edition": "E1",
  "mode": "guided",
  "profile": "manga",
  "scope": "project",
  "description": "Leitura em celular, sem legendas externas.",
  "facts": {"source_language": "ja"},
  "answers": {
    "target_language": "pt-BR",
    "delivery": "localized",
    "formats": ["png", "cbz"],
    "reading_order": "rtl",
    "sfx": "replace",
    "restoration": "conservative"
  }
}
```

```sh
python tools/configurar.py --pasta-base .. --request pedido.json
```

Leia `summary`, confira `settings` e `origins` e trate `conflicts`, `warnings` e `pending`. Use os itens de `questions` para formular a próxima pergunta. Se a confirmação de um campo estiver em aberto, confira-o antes de incluí-lo em `confirm`. Uma lista como `["source_language"]` confirma somente os campos indicados.

Uma síntese útil seria “A ponte, E1. Do japonês ao português brasileiro. Páginas localizadas em PNG e CBZ, leitura da direita para a esquerda. Efeitos substituídos onde a arte permitir. Revisão individual das áreas de risco. Essas escolhas valem para o projeto inteiro?” Se a pessoa já confirmou todo o conjunto, aproveite a resposta. Após a confirmação, acrescente `"confirm": true` no nível principal de `pedido.json`. Confira novamente a prévia antes de gravar.

```sh
python tools/configurar.py --pasta-base .. --request pedido.json --apply
```

Para uma ficha de mangá existente, acrescente `--sheet ficha.json --output ficha-configurada.json` à execução pertinente. Use um destino novo. Confira a entrega projetada e os caminhos de origem antes de compor. Para `original`, inclua HTML. Para `both`, combine HTML com um formato localizado. Para `localized`, escolha entre PNG, CBZ, EPUB e PDF conforme o compositor disponível.

Depois de configurar o projeto, uma projeção independente pode usar as preferências já confirmadas. A ficha de saída deve ficar na mesma pasta da entrada para preservar caminhos relativos. PDF e EPUB exigem as opções correspondentes na ficha. Confira `delivery`, `lang`, `preferences`, `inArt` e `layers` quando aplicáveis.

```sh
python tools/configurar.py --project ../a-ponte-manga --sheet ficha.json --output prova-nova.json --apply
```

## 14. Salvar, importar e retomar

Para retomar uma conversa incompleta, grave um rascunho com um pedido ainda sem confirmação geral. Mantenha `.config-draft.json` privado. Ao voltar, confira a obra e a edição e complemente o pedido com as novas respostas.

```sh
python tools/configurar.py --project ../a-ponte-manga --request pedido.json --save-draft
python tools/configurar.py --project ../a-ponte-manga --resume
python tools/configurar.py --project ../a-ponte-manga --resume --request respostas.json
```

Um arquivo `respostas.json` pode reunir decisões de estilo e importar apenas a convenção de nomes de outra obra. Revise a compatibilidade da escolha com a edição atual.

```json
{
  "answers": {"register": "source", "honorifics": "contextual"},
  "import": {"settings": {"names": "established", "notes": "none"}, "keys": ["names"]}
}
```

Registre uma exceção temporária com o identificador correspondente em `unit` e o alcance em `scope`. Por exemplo, para uma prova do capítulo 3 em PNG, use o trecho abaixo como pedido em um projeto de mangá já configurado. Confira o efeito na prévia antes de confirmar. Preserve o CBZ como escolha geral.

```json
{"scope":"chapter","unit":"C03","answers":{"delivery":"localized","formats":["png"]}}
```

Os alcances `volume`, `chapter`, `page` e `task` exigem um projeto já configurado e o identificador `unit`. Consulte `overrides` para a exceção correspondente. Para reutilizá-la, forneça novamente o mesmo par de alcance e identificador. Não misture `--save-draft` com `--apply`. Ao confirmar com `--resume --apply`, o configurador remove o rascunho na mesma operação. A aplicação direta com `--request` também remove o rascunho atual quando a base, o modo e as respostas coincidem. A confirmação pode mudar. Simulações, falhas e pedidos diferentes preservam o arquivo. Se a base mudar, compare as escolhas com a configuração em uso e arquive o rascunho antes de iniciar outro.

**CONFIG.md manual.** Sem Python, mantenha uma ficha legível com os campos abaixo. Atualize somente a parte acordada e guarde o histórico das decisões.

```md
# Configuração da obra
- Obra e edição — A ponte, E1
- Alcance — projeto, salvo exceções registradas
- Fonte e destino — original japonês, português brasileiro
- Entrega — PNG e CBZ localizados, leitura da direita para a esquerda
- Texto — preservar a voz e avaliar honoríficos por contexto
- Arte — substituir efeitos, conferir máscaras, preservar áreas duvidosas
- Exceção — C03, prova em PNG
- Pendente — confirmar a fonte de letreiramento
- Histórico — registrar data, decisão, motivo e unidades afetadas
```

Para a ferramenta administrar `CONFIG.md`, use `--manual` nas chamadas de prévia e aplicação em uma pasta manual. Comece sem um `CONFIG.md` independente nesse destino. O arquivo gerenciado contém resumo e JSON entre `<!-- translation-setup -->` e `<!-- /translation-setup -->`. Guarde comentários próprios fora do bloco. Um arquivo preexistente sem esses marcadores precisa ser conciliado separadamente.

## 15. Avaliar impactos e reverter

No v2, consulte `convencoes.configuracao.history`. Escolha a revisão de destino e confira o impacto antes de aplicar. No exemplo, substitua `1` por uma revisão existente.

```sh
python tools/configurar.py --project ../a-ponte-manga --rollback 1
python tools/configurar.py --project ../a-ponte-manga --rollback 1 --apply
```

A reversão recupera escolhas de configuração. Recupere as versões dos arquivos de trabalho separadamente quando necessário. Se mudar um nome, localize ocorrências e confira vozes e glossário. Se mudar a fonte, reinspecione acentos e quebras. Se mudar o modo de entrega, refaça as saídas afetadas. Uma preferência por Git orienta a equipe. Os comandos de configuração não criam commits nem publicam arquivos.

A prévia agrupa mudanças em `impact` e lista em `affected` as unidades cadastradas que podem exigir nova verificação. Confira também referências cruzadas, sobretudo em exceções de página. Verifique as categorias de edição, texto, diagramação, exportação e gestão que aparecerem. Se usar `base` no pedido, copie o valor da prévia conferida. Um conflito indica que é preciso verificar de novo o registro. A reversão aplicada gera uma nova revisão no histórico.

## 16. Conferir a configuração e a entrega

Teste num projeto de ensaio antes de alterar uma obra em andamento.

| Ensaio | Resultado a conferir |
| --- | --- |
| Simular uma alteração | O cadastro oficial permanece intacto. |
| Pedir as duas versões em CBZ apenas | Resolva a falta de uma apresentação da arte original antes da aplicação. |
| Salvar e retomar um rascunho | As escolhas anteriores continuam identificáveis e as novas respostas constam do resumo. |
| Importar apenas `names` | O campo `notes` da outra obra fica de fora. |
| Aplicar exceção a C03 | O padrão dos demais capítulos permanece intacto. |
| Pré-visualizar a reversão | A revisão indicada existe e os arquivos da tradução permanecem iguais. |

Reabra o cadastro salvo. Confira as vistas aplicáveis e a revisão da unidade. Para imagens, compare original, fundo limpo e resultado no tamanho de leitura e com ampliação. Verifique ordem, resíduos, invasão de bordas, alterações fora da máscara, legibilidade e abertura do arquivo final. Para livros, confira a estrutura e o conteúdo da cópia exportada. Relate só os testes feitos e mantenha as pendências explícitas.

## Verificações na retomada

Para um cadastro legado de esquema 1 com `obra` e `versao`, use `--manual` apenas se a obra aceitar um registro auxiliar. O `CONFIG.md` guarda as preferências sem converter o cadastro. Continue usando o adaptador para a obra e suas aprovações. O campo `base` da prévia pode acompanhar o pedido confirmado para rejeitar uma gravação sobre uma revisão diferente. Não reutilize a mesma base após salvar.

O modo avançado aceita também `author`, `audience`, `script`, `relay`, `titles`, `thoughts`, `paragraphs`, `headers`, `illustrations`, `uncertain_art`, `repository` e `questions`. Não importe autoria, fontes ou destino de repositório. Escolher Git ou agentes não concede permissão para publicar nem para antecipar a próxima unidade.

A projeção da ficha em um arquivo novo na mesma pasta aplica idioma, entrega local, saída em camadas quando solicitada e composição na arte para efeitos integrados. Confira as demais instruções de `preferences` ao preparar cada região. A ferramenta não escolhe a fonte licenciada, não substitui as máscaras nem aprova a restauração. Quando a preferência for substituir, examine individualmente cada efeito que permaneceu ao lado do original.

Ao aplicar um perfil mais natural, confira o lugar da cena, a modalidade da fala e o momento de cada ação. Uma interjeição não autoriza acrescentar uma pergunta. Não especifique idade ou intenção ausente na fonte. Separe uma cobrança presente de uma ameaça sobre a próxima vez. Revise as retomadas de uma piada em conjunto.

## Revisão híbrida

Use `review_profile` na raiz do pedido, separado de `profile` (tipo da obra). Apresente as três opções de `review_menu` antes da confirmação. Use `labels` para os nomes e `suggestion` para a sugestão. Dispense a escolha de um número de versão.

| Escolha | Valor no pedido | Quando usar |
| --- | --- | --- |
| ⭐ Equilibrado | `balanced` | V11+ recomendada para naturalidade, continuidade e detalhes recorrentes |
| Fidelidade ao implícito | `implicit` | V11c para subtexto, ambiguidade intencional e vínculos com unidades anteriores |
| Personalizado | `custom` | Ajuste a revisão manualmente. Selecione híbrida para ver todos os métodos. |

Em uma obra já configurada, simule `{"review_profile":"implicit"}`. Confira `settings`, `review_plan`, pendências e unidades afetadas antes de confirmar. Para revisão final manual, use `{"review_profile":"custom","answers":{"review":"final"}}`.

O padrão Equilibrado vale para projetos novos sem escolha de revisão ou de agentes. Preserve o perfil editorial, escolhas explícitas, importações, rascunhos anteriores e projetos existentes. O modo avançado também mostra os métodos antigos ao configurar a revisão híbrida. Respostas manuais incompatíveis com o perfil escolhido são recusadas. Os dois atalhos gravam a revisão híbrida com agentes paralelos e `post_edit` igual a `v11plus` ou `v11c`. Confirme os identificadores sugeridos ou informe três distintos. Se não houver revisão independente disponível, pause ou combine outro fluxo. Nunca preencha evidências fictícias.

Exemplo manual de revisão híbrida com três identificadores para uma obra já configurada.


```json
{"answers":{"review":"hybrid","agents":"parallel","review_intensity":"standard",
"translator":"T","semantic_reviewer":"S","literary_reviewer":"L"},"confirm":true}
```

Recupere o escopo antes de redigir. Confira o plano em `review_plan` e as preferências em `settings`. Em romances, 7.1 C com V4 distribui as duas leituras da mesma cópia congelada. Sem V4, C preserva a comparação de traduções. Se faltar autorização ou agente disponível, interrompa e combine a alternativa. Os comandos organizam tarefas e verificam registros locais. Identidade e independência precisam de conferência humana.

Aplique a [V4](continuidade.md#v4-híbrida) inteira. Em `focused`, registre sentido e voz. Em `standard`, acrescente continuidade e ritmo. Em `strict`, registre também ambiguidades e leitura em voz alta. Nenhum nível dispensa revisão final ou aprovação aplicável.

1. Execute `hybrid.py --project OBRA --unit ID --source ORIGINAL --draft COPIA` antes dos pareceres. Use também `--manual` ou `--volume ID` quando couber. Guarde o objeto `evidence` e entregue a cada leitor apenas sua tarefa e os arquivos liberados.
2. Preencha cada item de `findings` com o parecer real e registre as decisões em `consolidation`. Após os testes próprios da mídia, registre os resultados em `technical`. Repita o comando com `--final ARQUIVO` e, para legendas, `--profile anime`, `filme` ou `serie`. Confira se os identificadores congelados continuam iguais. Transcreva o hash `final` apenas depois de reler a saída e marque `final_review` como verdadeiro.
3. Acrescente `--evidence PARECER.json` e exija `verified` verdadeiro para cada arquivo antes da entrega. Confira o conjunto completo de formatos e as aprovações. No registro estruturado, preserve a fonte original local e salve a cópia e o parecer ao lado do manuscrito, acrescentando `.draft` e `.hybrid.json` ao nome completo.
4. Em `novel.py`, use `--source ORIGINAL --draft COPIA` para obter `evidence` na prévia do Markdown. A prévia fica bloqueada até fornecer `--evidence PARECER.json`. Só então use `--out`. Não altere projetos antigos para ativar a V4 sem confirmação.

## Conferência V6 após a edição

Escolha `review: hybrid` e `post_edit: v6` em `answers`. A opção é independente da intensidade. Projetos sem essa escolha conservam o fluxo anterior. Confira o plano ao retomar. Aplique os controles à cópia consolidada antes de liberar outra unidade.

1. Releia a tradução inteira contra a fonte depois dos ajustes literários. Registre em `post_edit.checks.semantic_recheck` os blocos conferidos e qualquer mudança de agente, negação, número, intenção ou causa. Corrija as perdas e refaça as verificações.
2. Em `protected_terms`, cite as ocorrências e confira nomes, títulos, habilidades, abreviações e jogos de palavras. Registre em `post_edit.terms` o mínimo de ocorrências por expressão traduzida, por exemplo `{"Escudo de Ferro":2}`. Use `no_terms` com justificativa se não houver termos aplicáveis. A contagem literal auxilia a conferência e não identifica sinônimos ou contexto.
3. Em `ambiguity`, teste as leituras antes e depois da pista. Em `figurative_language`, explique o efeito de imagens, expressões culturais e repetições. Em `cross_unit`, confronte a unidade com as decisões anteriores liberadas sobre vozes, tratamento e termos. Indique quando não houver histórico. Não abra capítulos futuros.
4. Em legendas, compare cada turno, som e locutor em `speakers`. Corrija identificações perdidas. Para exceções inevitáveis, justifique cada evento sinalizado em `post_edit.speaker_exceptions`. Confira cartelas, nomes e estatísticas no vídeo original sem faixas traduzidas. Registre tempos, leituras e limites em `screen_names`. Sem imagem, registre a pendência e aguarde a conferência. O verificador de legendas também bloqueia excessos de largura, linhas e velocidade individual ou simultânea.
5. Preencha os campos gerados pelo comando com `--final`, mantendo o hash em `post_edit.final`. Uma edição exige novo cotejo. O verificador exige evidências e confere os termos em texto UTF-8, HTML, EPUB e DOCX. Para saídas sem texto extraível, confira os termos na prova legível e documente a conferência visual. A análise de sentido e a inspeção da imagem cabem aos revisores.

## Conferência V7

Use `review: hybrid` e `post_edit: v7` em `answers`. Mantenha todas as conferências V6. Projetos sem essa seleção conservam as regras anteriores.

Após o cotejo semântico, releia em sequência a fala anterior, a réplica e a reação na versão consolidada. Registre em `post_edit.checks.oral_delivery` o que ouviu ou simulou em leitura mental e onde a fala travou. Em `register_voice`, confronte o tratamento entre os interlocutores com a relação, o momento da cena e a personalidade de cada um. Confira se a provocação, a polidez, o humor ou uma mudança deliberada de registro sobreviveram. Em `term_flow`, leia a frase completa depois de cada ajuste terminológico. Preserve o nome e reorganize o restante se o encaixe for artificial. Se editar, repita o cotejo e a leitura na versão salva antes de liberar.

Para ASS, SRT e VTT, liste os nomes compostos na contagem de `terms`. Em `compound_names`, registre as expressões conferidas. Em `syntax_breaks`, valide as linhas reais no tempo de exibição. Prefira a fronteira entre orações. Mantenha o artigo junto ao nome, a preposição junto ao complemento, o auxiliar junto ao verbo e o número junto à unidade. Não misture turnos.

A prévia de `hybrid.py --final` informa `break_alerts` por evento e linha, ambos a partir de 1. As regras de palavras funcionais são específicas do português. As demais usam pistas gráficas e podem produzir falsos positivos. Corrija a quebra ou documente cada exceção em `post_edit.break_exceptions`, por exemplo `{"8.1":"Dois nomes em turnos diferentes."}`. Uma expressão cadastrada em `terms` partida entre linhas do mesmo evento impede a entrega mesmo com justificativa. O verificador não avalia sozinho a atuação, a intenção nem o contexto.

## Conferência V8

Escolha revisão híbrida e `post_edit: v8`. Mantenha os controles V7. Registre em `post_edit.checks` os exemplos por unidade e explique ausências. O verificador exige evidências e os revisores julgam o sentido.

- Em `humor_timing`, localize preparação e desfecho. Preserve o duplo sentido até a revelação.
- Em `address_equivalence`, confira distância social e compromisso. Evite duplicar um único honorífico.
- Em `title_meaning`, liste os fatos dos títulos e cartelas antes da condensação e confira cada um na entrega.
- Use `timed_reading` para simultaneidade e tempo de revelação, `visual_sequence` para quadros, leituras gráficas e viradas de página, `performance_rhythm` para respiração e pulsação, `discourse_flow` para ligações lógicas ou `narrative_rhythm` para andamento, repetições e ponto de vista.
- Termine com `nuance_recheck`. Após a leitura oral, coteje as falas reformuladas com a fonte. Recupere sujeitos implícitos, ambiguidades, negativas e intensidade perdidos. Repita após qualquer alteração.

## Conferência V9

Escolha revisão híbrida e `post_edit: v9`. Mantenha os controles V8. Congele a redação antes das leituras independentes. Preserve falas adequadas e recuse mudanças de mera preferência. Em `post_edit.edits`, registre cada alteração por localização com problema, antes, depois e reconferência nos campos `problem`, `before`, `after` e `recheck`. Se nada mudou, use um mapa vazio e justifique em `post_edit.unchanged`.

Documente a intervenção mínima em `minimal_edits`, compare o peso emocional na cena em `emotional_force` e confira sentido, voz, ritmo e implícitos em `regression_check`. Desfaça alterações com prejuízo maior que o ganho. Em legendas, confira `speaker_identity` entre todos os presentes. Evite siglas ambíguas. A CLI de legendas rejeita iniciais isoladas como [M.] ou [M]. Confira manualmente siglas maiores. O verificador confere a estrutura do registro. Compare sua cobertura com as alterações reais.

## Conferência V10

Escolha revisão híbrida e `post_edit: v10`. Parta da leitura oral V7 e mantenha a conferência V8 de modalidade, termos, títulos e nuances. Preserve identidade dos locutores, força emocional e verificação de regressões da V9. Em `sequence_reading`, leia em voz alta ou mentalmente a preparação, a passagem e a reação. Mesmo uma frase correta pode ganhar com uma pausa, uma resposta mais natural ou maior força emocional. Compare as duas leituras com o original. Aceite mudanças com ganho demonstrável que compense as perdas. Respeite estranhezas intencionais. Não estabeleça metas de quantidade.

Registre o balanço em `quality_gain`. Em cada localização de `post_edit.edits`, informe `criterion` (meaning, voice, rhythm, naturalness, emotion, terms, nuance ou technical), `gain`, `before`, `after` e `recheck`. Confira as falas vizinhas após consolidar e desfaça regressões. Sem ganho, deixe o mapa vazio e explique em `post_edit.unchanged`. Compare o registro com as diferenças reais. O verificador confere a estrutura e os leitores avaliam o ganho.

## Conferência V11

Selecione revisão híbrida e `post_edit: v11`. Conclua as etapas da V10. Depois dos cortes e ajustes de fluidez, releia a sequência final contra a fonte e registre quatro observações em `post_edit.checks`, inclusive quando a redação permanecer intacta.

- `action_agent` preserva quem age e quem recebe a ação, inclusive sujeitos ocultos ou incertos.
- `action_completion` distingue intenção, início, interrupção e conclusão.
- `term_specificity` protege a categoria e a precisão de termos, títulos e quantidades.
- `certainty` preserva possibilidade, hesitação e grau de compromisso da fala.

Em cada alteração acrescente `source_check` ao registro V10. Cite a pista do original e o que ela permite afirmar. Se alguém começa a dizer “Talvez eu consiga…” e é interrompido, “Eu consegui” antecipa a conclusão e elimina a dúvida. Corrija ou desfaça a mudança e releia as falas vizinhas. Sem alterações, mantenha `unchanged` justificado. A validação exige registros preenchidos. O cotejo de sentido cabe ao revisor.

## Conferência V12

Escolha revisão híbrida e `post_edit: v12`. Mantenha a V10 e faça a triagem da sequência inteira em `risk_screen`, inclusive passagens mantidas. Examine sujeitos implícitos, ações interrompidas, termos específicos e incertezas. Reserve o cotejo aprofundado da V11 aos pontos de risco.

Preencha `post_edit.risks` por localização, usando os mesmos IDs das edições. Inclua as mudanças classificadas como `meaning`, `terms` ou `nuance` e qualquer outro ponto com risco. Em cada registro, liste em `kinds` os tipos pertinentes entre `action_agent`, `action_completion`, `term_specificity` e `certainty`. Registre em `source_check` a pista da fonte e em `reread` o resultado de reler a solução com as falas vizinhas. Preserve o que o original deixa em aberto. Sem riscos, justifique o mapa vazio em `post_edit.no_risks`. A ausência de edições continua exigindo `unchanged` separadamente.

A configuração escolhe uma prioridade conforme a modalidade. Confira locutores e leitura simultânea nas legendas (`speaker_timing`), concisão dos balões e viradas em sequências visuais (`balloon_economy`), cadência na performance (`spoken_cadence`), precisão de argumentos em textos expositivos (`argument_precision`) e voz do narrador na prosa (`narrative_voice`). Por fim, registre em `context_reread` como soam voz, humor, emoção e ritmo depois das correções. Reformule se a correção prejudicar a leitura. O verificador confere registros e cobertura obrigatória. Cabe ao leitor identificar riscos e avaliar a solução.

## Conferência V11plus

Escolha revisão híbrida e `post_edit: v11plus`. Mantenha toda a V11, inclusive as quatro conferências na sequência inteira e `source_check` em cada emenda. Use também o diagnóstico da V12 (`risk_screen`, prioridade da modalidade, `risks` ou mapa vazio com `no_risks`, e `context_reread`). Examine inclusive trechos intactos. Um risco pede cotejo e releitura. Se a redação funcionar, mantenha-a. Sem emendas, registre `edits: {}` e justifique em `unchanged`.

Em `post_edit.checks.narrative_recurrence`, compare o título, as pistas e os ecos distantes de imagens, falas e motivos no original e na tradução. Use só a unidade atual e o contexto anterior autorizado. Leia a primeira ocorrência antes de reler a retomada. Confira se o leitor reconhece o vínculo no momento certo e se uma variação preserva a mudança de sentido sem adiantar a revelação.

Em `post_edit.recurrences`, identifique cada vínculo pela localização atual. Dê pelo menos duas referências distintas em `references`, incluindo a retomada. Justifique em `reason` a decisão de preservar (`preserve`) ou variar (`vary`) a formulação. O mapa pode conter uma entrada como esta.

```json
{"C4 §90": {"references": ["C4 título", "C4 §90"], "decision": "preserve", "reason": "A chave volta no fecho e só então revela o segundo sentido do título."}}
```

Sem recorrências, deixe o mapa vazio e explique em `post_edit.no_recurrences` o que conferiu e por que não há vínculos. O verificador confere a estrutura. Cabe ao leitor conferir as referências e o efeito literário.

Repita a localização usada como chave entre as referências, com a mesma grafia. Use `no_risks` e `no_recurrences` somente quando o mapa correspondente estiver vazio.

## Conferência V11c

Para usar a V11c, selecione revisão híbrida e `post_edit: v11c`. Preserve a redação independente, as duas leituras da cópia congelada e toda a cobertura da V11plus, inclusive nos trechos sem emendas. Em `post_edit.checks`, registre só cinco observações concretas. Cite as localizações dos mapas para evitar repetir a análise.

1. Em `semantic_recheck`, confira quem age, até onde a ação vai, a precisão dos termos e o grau de certeza. Confira também negação, figuras, títulos e tratamentos.
2. Em `implicit_limits`, procure detalhes que a tradução tornou explícitos. Para cada ponto em risco, acrescente `implicit` a `risks[local].kinds`, nomeie o implícito em `implicit_point` e escolha `decision`. Só use `explicit` se `source_check` identificar uma pista suficiente na fonte naquele momento. Sem essa pista, mantenha a questão aberta (`open`). Se só se ouvem passos, evite nomear quem chega.
3. Em `cross_unit`, confira voz, relações, termos, pistas e motivos. Consulte só a fonte atual e o contexto anterior autorizado, sem abrir outras traduções, versões prévias ou unidades futuras. Use `recurrences` como na V11plus. Para cada vínculo entre unidades, registre em `continuity` a localização atual e uma referência anterior autorizada. Preserve, varie com motivo ou mantenha em aberto. Sem vínculo, use `continuity: {}` e justifique em `no_continuity`, indicando se faltou contexto.
4. Na prioridade da modalidade indicada pela V12, confira também a leitura em sequência e os limites do suporte. Nas legendas, confira identidade, nomes compostos, quebras e tempo de leitura.
5. Em `context_reread`, releia a sequência inteira para detectar perdas de voz, oralidade, ritmo, humor, emoção ou nuance depois das emendas.

Exemplo de entrada em `continuity` para uma voz que volta sem identificação.

```json
{"C4 §8": {"prior_ref": "C3 §12", "decision": "open", "reason": "O mesmo vocativo reaparece, mas ainda não identifica a voz."}}
```

Mantenha `edits`, `risks`, `recurrences` e suas justificativas de ausência como na V11plus. Se a mesma emenda já cobre o risco, omita juntos `source_check` e `reread` do risco. Valem `source_check` e `recheck` da emenda com chave idêntica. Em outros casos, preencha ambos no risco. O leitor avalia a pista, a autorização e o efeito literário. Conclua a verificação técnica e releia integralmente a entrega salva antes de confirmar `final_review` e avançar.
