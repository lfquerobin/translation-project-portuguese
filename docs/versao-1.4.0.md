# Versão 1.4.0 do guia de tradução literária

Esta versão reúne no guia público a configuração por obra, a revisão híbrida e a validação de legendas. A numeração do guia é independente da versão da skill do Agensi.

## Principais mudanças desde a tag v1.0.0

- **Configuração da obra.** Salve um rascunho, retome decisões e confira o impacto de uma alteração antes de aplicá-la. O [configurador](configuracao.md) oferece Equilibrado (V11+), Fidelidade ao implícito (V11c) e Personalizado.
- **Revisão e entrega.** Na [revisão híbrida](configuracao.md#revisão-híbrida), dois revisores leem o mesmo rascunho de forma independente. A entrega exige evidências das leituras e da revisão final. Os nomes de agentes sugeridos pelo configurador não executam essas etapas.
- **Filmes, séries e animes.** A [validação audiovisual](audiovisual.md) verifica arquivos SRT, VTT e ASS. Confira tempos, velocidade de leitura, quebras de linha e sobreposições antes de assistir às cenas sinalizadas.
- **Light novels e mangás.** Os menus de [light novels](light-novel.md) e [mangás](manga-setup.md) oferecem 31 e 60 escolhas, respectivamente. A prova visual permite conferir regiões, tipografia e efeitos antes da entrega.
- **Documentos e continuidade.** A [auditoria de documentos](documentos.md) ajuda a localizar perdas estruturais. O [registro da obra](registro-e-verificador.md) separa a revisão final das dez passagens editoriais.

## Atualizar uma instalação

Baixe o código-fonte da tag v1.4.0 e extraia o arquivo em uma pasta nova. Use Python 3.10 ou superior. Ative o ambiente virtual e execute os dois comandos na raiz extraída.

```sh
python -m pip install .
traducao --help
```

Para usar o guia sem instalação, rode `python -B -m src.translation_project --help` na raiz extraída. Os fluxos visuais têm [dependências adicionais](../README.md#conferir-a-composição-visual).

## Projetos existentes

Abra a configuração em prévia antes de mudar uma obra. O padrão Equilibrado vale para novos projetos sem outra escolha de revisão ou agentes. Para usar uma revisão manual, selecione Personalizado. Preserve as decisões salvas ao retomar uma obra.

O registro continua na versão 2. O esquema JSON agora aceita `hybrid` no campo de revisão e conserva os três valores anteriores. Se você valida registros com uma cópia antiga do esquema, atualize [projeto-v2.schema.json](../schemas/projeto-v2.schema.json). Projetos que já usam esse modo não precisam editar o registro para corrigir a rejeição.

Consulte as [licenças de uso não comercial](../LICENSE) do guia público antes de reutilizar o material.
