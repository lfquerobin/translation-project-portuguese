# Guia de tradução literária 1.6.1

A revisão de interfaces ASS agora usa um renderizador local na resolução de entrega. A aprovação de rotina dispensa Docker, testes de estresse e a matriz de renderizadores e resoluções. Os perfis de arte completo e leve e o fluxo de tradução literária permanecem iguais.

## O que muda na revisão

- O comando `traducao audiovisual interface-test` usa FFmpeg com libass em 1080p por padrão. Para uma entrega em 720p, acrescente `--height 720`.
- Continuam obrigatórias as verificações de licenças, sincronização, recortes, estabilidade e reprodução. Confira os quadros no vídeo e registre a evidência local em `scene.interface.local`. As provas completas anteriores continuam válidas.
- Reserve os testes pesados ao desenvolvimento e à regressão, salvo pedido explícito do usuário. Se um script media desempenho em cinco resoluções, acrescente `--development`. Para testar com Docker, use também `--image` com uma imagem local confiável. O uso isolado de `--image` agora gera erro.

Veja o [procedimento de revisão ASS](audiovisual.md) para preparar a prova e registrar os resultados.

## Como atualizar

Extraia o código-fonte da tag v1.6.1 em uma pasta nova, separada das obras. Com Python 3.10 ou superior e o ambiente virtual ativo, execute na raiz extraída

```sh
python -m pip install --upgrade .
traducao --help
traducao audiovisual interface-test --help
```

O guia mantém as licenças de uso não comercial descritas em LICENSE, LICENSE-CODE e LICENSE-DOCS.
