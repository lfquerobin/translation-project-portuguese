# Guia 1.8.0 · Integração de legendas ASS em vídeo

A versão 1.8.0 acrescenta a composição C20 para placas e interfaces de vídeo. O perfil completo continua como padrão e o leve segue disponível. O fluxo de tradução literária, a revisão V11+, os tempos das falas e os formatos dos projetos existentes permanecem inalterados.

## O que mudou

- A máscara cobre os traços da escrita e preserva as aberturas, os números e os ornamentos da interface.
- O preenchimento acompanha os contornos. A opacidade varia nas bordas e a confiança das amostras controla a mistura de detalhes reconstruídos.
- Quando um detalhe móvel reaparece em outros quadros, a ferramenta usa referências alinhadas da mesma tomada. Em áreas estáveis, usa os pixels vizinhos do próprio quadro.
- Áreas iguais compartilham vetores. A ferramenta preserva lacunas na máscara e une eventos idênticos consecutivos.
- Se o rastreamento falhar ou a máscara atingir uma área protegida, a prova usa a alternativa legível preparada fora da arte.

## Como atualizar e usar

Guarde uma cópia dos projetos. Na raiz do guia atualizado, execute `python -m pip install --upgrade .` e confira `traducao audiovisual interface-c20 --help`. Para usar o guia diretamente do repositório, execute `python -m src.translation_project audiovisual interface-c20 --help`. Não há migração de projetos.

Prepare os dois ASS com o mesmo texto e os mesmos tempos, os recortes, as máscaras, as áreas protegidas e o plano da tomada. O alinhamento dos quadros doadores precisa ser informado. Consulte a seção C20 em [Audiovisual](audiovisual.md). NumPy e OpenCV locais são necessários apenas para gerar os vetores. O ASS resultante pode ser reproduzido com as fontes autorizadas em um player compatível.

## Validação e limites

Os ensaios cobriram um brasão giratório, uma ficha de atributos e uma TV em movimento. A reconstrução não recupera com certeza detalhes que nunca ficaram visíveis. Confira a cópia renderizada na resolução de entrega e reveja qualquer alteração junto a números, molduras ou reflexos. Docker e testes de estresse continuam reservados ao desenvolvimento ou a pedidos explícitos.
