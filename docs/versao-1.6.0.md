# Guia de tradução literária 1.6.0

A versão 1.6.0 permite comparar a legenda ASS com o quadro original, examinar a arte isolada e verificar a legibilidade em telas menores. A escolha da diagramação é independente do perfil de revisão. O fluxo de tradução literária permanece igual. O guia e a skill têm numerações independentes.

## Interfaces em ASS

- O perfil completo é o padrão para interfaces integradas. Para testar o perfil leve em aparelhos com menos recursos, use `traducao audiovisual layout immersive DIAGRAMACAO.json --render light`. O perfil leve requer OpenCV e NumPy locais.
- Confira as licenças dos componentes, o sincronismo, os cortes de texto e a reprodução. Compare as duas saídas com o mesmo recorte, preservando os tempos dos quadros.
- Use FFmpeg com libass e as fontes indicadas para as provas. A matriz opcional no Docker limita CPU e memória. A simulação não garante o desempenho em um aparelho específico.

Consulte os [comandos e exemplos de diagramação](audiovisual.md) antes de preparar o plano da interface.

## Outras mudanças desde a 1.5.0

A revisão visual passa a registrar a cobertura das cenas e a conferência independente. Há melhorias na leitura de linhas longas por OCR. O [configurador](configuracao.md) remove o rascunho ao aplicar as mesmas respostas diretamente ou ao retomar a configuração salva.

## Como atualizar

Extraia o código-fonte da tag v1.6.0 em uma pasta nova, separada das obras. Com Python 3.10 ou superior e o ambiente virtual ativo, execute na raiz extraída

```sh
python -m pip install --upgrade .
traducao --help
traducao audiovisual interface-test --help
```

Confira a prévia antes de aplicar mudanças em um projeto existente. O guia mantém as licenças de uso não comercial descritas em LICENSE, LICENSE-CODE e LICENSE-DOCS.
