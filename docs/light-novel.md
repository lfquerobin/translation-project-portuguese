# Light novel · configuração e prova

Use a [configuração inicial](configuracao.md). Com `profile: "light_novel"`, o [catálogo bilíngue](../src/translation_project/novel_catalog.py) define 31 perguntas em oito grupos. O [adaptador](../src/translation_project/novel_setup.py) preserva o cadastro v2 e as exceções. Em uma obra antiga, confira a prévia avançada e confirme a adoção do catálogo. Para `web_novel` ou `novel`, indique explicitamente `"novel":{}` para ativar as mesmas regras.

## Simular e configurar

Use `traducao novel --menu` para obter as perguntas, letras e estrelas. Na cópia local, execute os exemplos abaixo da raiz do guia. A IA pode mostrar um grupo por vez e interpretar “2.1 A, 3.1 D”. Não ofereça alternativas ausentes. A estrela mostra a seleção atual ou a recomendação. Pergunte só pelas lacunas. Não crie projeto em uma simulação.

```json
{
  "work": "A ponte", "edition": "Volume 1", "profile": "light_novel",
  "mode": "advanced",
  "answers": {"source_language":"ja","target_language":"pt-BR","relay":"Edição inglesa","delivery":"text","formats":["md"],"repository":"local"},
  "novel": {"2.1":"A","3.1":"D","4.4":"B","7.1":"D"},
  "details": {}
}
```

```sh
python -m src.translation_project novel --menu
python tools/configurar.py --project Obra --request pedido.json
```

Após conferir, adicione `"confirm":true` ao pedido e use `--apply`. Cadastre as alternativas por ID e letra em `novel`. O registro usa chaves como `ln:3.1`. Na importação de regras personalizadas inclua também a chave de detalhe correspondente. Recupere o perfil do projeto antes de traduzir. Para uma exceção use `scope` e `unit` no pedido e o mesmo par de argumentos na prova.

```sh
python tools/configurar.py --project Obra --request pedido.json --apply
python -m src.translation_project novel --project Obra --menu
python -m src.translation_project novel --project Obra --chapter capitulo.json
```

Para 1.1D escreva a instrução de estilo em `details["1.1"]`. Para 3.1E e 3.2D, use uma vez `{text}` e, se houver identificação segura, `{speaker}`. Para 4.3D combine `{title}`, `{volume}`, `{number}`, `{sources}` e `{credits}`. Em 4.4D use os três primeiros campos em um nome local terminado em .md.

## Preparar a tradução

Antes de redigir, leia o resumo efetivo. Traduza apenas a unidade liberada. As recomendações japonesas e brasileiras só se aplicam quando compatíveis com a obra e a variedade alvo. Respeite as fontes disponíveis. Mantenha as dez passagens e a revisão final. O [compositor](../src/translation_project/novel.py) monta provas em Markdown a partir de redações preparadas pelo tradutor. Uma mudança de estilo exige nova leitura dos trechos sem variantes.

```json
{
  "unit":"V01-C01","volume":1,"number":1,"title":"Uma visita","title_original":"訪問",
  "blocks":[
    {"kind":"dialogue","speaker":"Yui","text":["Bom dia, ",{"question":"2.1","variants":{"A":"Sato-san","B":"sr. Sato","C":"Sr. Sato"}},"!"]},
    {"kind":"thought","text":"Já?","original_wrap":"『{text}』"},
    {"kind":"sfx","variants":{"A":"TUM!","B":"Don!","C":"ドン！","D":"Bum!"}}
  ]
}
```

- **Grupos 1 e 2.** Marque escolhas de estilo, registro, expressões, tratamentos, nomes, técnicas e cultura com `question` e `variants`. Produza alternativas fiéis ao contexto e registre a referência de grafias oficiais. A falta da variante selecionada bloqueia a saída. Não invente uma grafia oficial. Em notas, preserve `source` sempre. A admite também notas de referência existentes, B acrescenta as essenciais, C as detalhadas e D conserva apenas as originais da obra.
- **Grupos 3 e 4.** O [módulo textual](../src/translation_project/novel_text.py) aplica pontuação, pensamentos e onomatopeias. Em 3.4C vincule o marcador `id` a `characters[falante][id]`. Para reunir um bloco ao anterior, indique `join:["B"]` ou `join:["C"]` conforme a divisão aprovada. Em 4.2B forneça em `title_en` a redação alvo baseada no título inglês. Cabeçalhos completos requerem fontes e créditos.
- **Identidade oculta.** Se a obra exige o rótulo `???` e o narrador ainda oculta a identidade, registre no bloco de diálogo `"speaker":"???"`, `"speaker_status":"narrative_anonymity"` e `"speaker_evidence":"Voz atrás da porta, §3"`. Substitua o exemplo pela pista conferida. A justificativa fica fora do texto. Em caso de atribuição incerta, mantenha o bloqueio e investigue.
- **Grupo 5.** Use blocos `kind:image` com `source`, `alt`, `localized`, `caption` e, se individual, `mode`. Para texto na arte, prepare a cópia no [fluxo visual](visual-pipeline.md). Declare `complex` e `approved` após inspeção. Com intervenção proibida só reutilize uma cópia já aprovada e marcada `prelocalized`. Confira início e fim ao reunir as partes do volume.
- **Grupo 6.** Marque divergências com `ja`, `en`, `relevant` e eventual `decision` em `divergences`. Registre ambiguidades em `ambiguities`. Consulte `own_glossary`, `glossary` e `official` autorizados antes da redação. Resolva conflitos. O [fluxo](../src/translation_project/novel_flow.py) encaminha as ocorrências fornecidas.
- **Grupo 7.** Siga o plano de tarefas da unidade quando houver autorização para agentes. Com versões independentes, isole os contextos e congele as duas versões antes da comparação. Os scripts locais não iniciam agentes. Responda a `questions` significativas e registre evidências. A aprovação do usuário não substitui a revisão final.
- **Grupo 8.** Trate `terms` e `decisions` como registros da unidade. Passe apenas memória autorizada da mesma edição com ordem verificável. Para pedir acesso adicional, use só identificadores até receber autorização. Incorpore a atualização de glossário ao cadastro oficial depois de conferir as propostas.

## Gravar uma cópia

Use `--out Provas` somente após verificar fontes, texto, arte, escopo e aprovações. `reviewed` e `approved` representam verificações externas reais e não são prova automática. Sem aprovação suficiente a prévia retorna código 1. Dados inválidos ou tentativa de exportação bloqueada retornam 2. As imagens devem existir dentro da pasta da ficha. Cada saída separa Markdown, arquivos de apoio e controles editoriais. Entregue ao leitor apenas o combinado. Incremente `version` na numeração e nas repetições de data. Para versão corrente, o histórico preserva resumos e decisões, sem prometer recuperação do texto anterior. Alterações manuais bloqueiam a substituição. Não use a pasta das fontes como saída.
