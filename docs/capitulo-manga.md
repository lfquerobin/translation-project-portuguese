# Diagramação por capítulo

Faça a [revisão editorial](manga.md) separadamente da composição. Copie os seis módulos manga, effects, art, studio, editions e delivery com extensão .mjs para uma pasta privada. Use fichas locais conferidas.

## Preparação

Ao comando de instalação do perfil de mangá acrescente pdf-lib@1.17.1 para PDF e tesseract.js@7.0.0 para OCR japonês. Se autorizado a baixar recursos, execute uma vez `node manga.mjs pack recursos` na pasta da ficha. O comando obtém do Google Fonts Comic Neue regular, negrito e itálico e Bangers com as duas licenças OFL. Obtém também os modelos japoneses horizontal e vertical de tessdata_fast do Tesseract. Confere o SHA-256 antes de gravar cada arquivo. Se algo mudar na origem, investigue antes de atualizar o resumo. Mantenha as licenças junto das fontes. Nenhuma página é enviada. As montagens seguintes funcionam localmente. Confira símbolos e fontes substitutas.

Use `node manga.mjs detect pagina.jpg sugestoes.json recursos` para numerar candidatos da direita para a esquerda em faixas próximas e obter leitura e confiança do OCR. Acrescente ltr para japonês horizontal e ordem da esquerda para a direita. Use - no lugar de recursos para só detectar a geometria. Confira textos pequenos, balões escuros, desenhos e quadros sobrepostos. Transcreva em source só leituras confirmadas. Corrija box e masks.

Combine os campos opcionais abaixo com a ficha revisada antes de usar build.

```json
{"smart":true,"pack":"recursos","ocr":{"dir":"recursos"},"pdf":true,"epub":true,
 "lang":"pt-BR","rtl":true,"size":26,"variation":0.15,
 "speakers":{"A":{"voice":"direta","fonts":{"dialogue":"Comic Neue"}}}}
```

## Arte e composição

- smart protege retas escuras longas com borda contrastante, separa a tinta dos efeitos nessas linhas e isola componentes de texto. O preenchimento usa a mediana do fundo vizinho. Acrescente retângulos em page.protect para divisórias curtas, rabichos e detalhes delicados. Colisões interrompem a montagem. Examine toda a área limpa. Corrija sementes e estreite máscaras. Use isolate false só em região simples conferida. Em gradientes ou interseções complexas, use repair, plate ou reconstrução manual.
- Em cada remendo de efeito com tile aprovado, use align true e uma amostra limpa com repetições inteiras. A busca estima o vetor de repetição dominante até 16 pixels por eixo e escolhe a fase pela vizinhança preservada. Em tones de layout.json confira período, frequência em ciclos por pixel, ângulo, número de amostras e erro. Amostra uniforme, ausência de vizinhos, erro alto e perspectiva variável exigem intervenção visual.
- Identifique a voz com speaker. A prioridade é role da região, emotion e função do falante, nessa ordem. font da região prevalece sobre as fontes do falante e do pacote. Indique size para mudar a escala deliberadamente. variation limita a redução em relação ao tamanho da função. Para ultrapassá-la, registre em exception o motivo após revisão. Compare density, a área dos retângulos das linhas dividida pela área da caixa, tamanhos e margens entre páginas. A pontuação automática favorece pausas e grupos sintáticos. Para fixar linhas, use lines com trechos que, unidos por espaço, reproduzam text exatamente.
- Confira OCR de source e clean, pixels protegidos e residuais, alterações, sobreposições e máscara dos efeitos. Use ocr.horizontal para japonês horizontal, ocrBox na região para recortar ou ocr false na região para pular. Nos balões, o OCR considera as máscaras dentro de box. clean é a etapa anterior às novas letras. Inspecione alertas review. O desenho pode produzir falsos positivos. A ausência de leitura não comprova a limpeza. Confira a página final em resolução plena e no tamanho de leitura.

## Continuidade e entrega

memory.json reúne falas em ordem, contexto, perfis, candidatos com furigana e exemplos dos efeitos. Revise em privado. Registre nomes e termos aprovados em terms da região, por exemplo [{"source":"海","ruby":"うみ","text":"Umi"}]. Marque a identidade com speaker e descreva a voz em speakers. Confira leituras ambíguas. No capítulo seguinte, indique em memory o caminho do último memory.json aprovado. Confira em warnings divergências de termos, traduções ausentes, falantes e mudanças de efeitos. A comparação literal pode falhar com flexões. Use títulos distintos. Examine sequências recorrentes de kanji e katakana em candidates e os dois últimos turnos em previous. Falantes sem ficha recebem um perfil provisório. Acrescente ao perfil uma lista avoid de expressões a evitar para sinalizar possíveis mudanças de voz.

Defina uma chave única em effect.id, contexto em context da região, alternativas em alternatives do efeito e um objeto style com função, intensidade, velocidade, ângulo, peso e contorno. Para reutilizar, indique essa chave em effect.use no lugar de parts e mantenha a mesma tradução. O programa adapta proporcionalmente os caminhos e caixas à nova area. Selecione de novo tinta e proteções na origem. Confira a ação de cada ocorrência. Ajuste os vetores quando mudar o ritmo.

PDF e EPUB 3 de layout fixo usam os PNGs localizados em ordem, um por página. Confira dimensões, sequência, acentos, navegação do EPUB e comportamento em dupla no leitor. Ajuste lang e rtl à edição. Entregue original.html no modo original. Preserve em privado a memória, as leituras de OCR, as comparações e as páginas sem aprovação.
