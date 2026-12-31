# Acanthurus BR: comparação prospectiva de caixas e marcos anatômicos

Uso exclusivo de desenvolvimento, sem validação independente. O objetivo é
distinguir localizar uma região de conseguir ler sua anatomia, não identificar
espécie. A comparação foi planejada antes das marcações no recorte.

## Aquisição e revisão

Busca técnica nas classes auxiliares C/D retornou 24/32 observações estritas;
quatro novos grupos de dia-observador pertenciam a apenas dois colaboradores
já presentes no banco. Não representam novas fontes independentes. Duas
leituras cegas de 11 prévias liberaram apenas uma para download do original
(uma outra foi aceita por um leitor, mas o segundo indicou peixe concorrente).
O planejamento anterior à transferência atribuiu a única imagem a
desenvolvimento e nenhuma a galeria ou desafio. Duas leituras posteriores
aceitaram o original; não se identificou nem travou a classe pelo teste.
Nenhuma correspondência exata ou perceptual (pHash/dHash ≤6) com os 85
originais prévios; isso não certifica independência. A imagem técnica não foi
adicionada ao banco nem usada para treinamento.

## Resultado

Duas leituras declaradas, cegas quanto a espécie e fonte, marcaram primeiro
caixas e depois os pontos homólogos predefinidos. Recorte focal 1183 × 572 px.
A distância normalizada pela diagonal e a disponibilidade dos pontos foram
medidas sem imputação.

| Região | IoU caixa (pixels) | Área união | Pontos disponíveis concordantes | Gate de três pontos |
|---|---:|---:|---:|---|
| Caudal posterior | 95,12% | 3,56% | 3/3 | passa |
| Margem dorsal | 93,10% | 36,47% | 1/3 | não passa |

A margem dorsal era aparentemente visível, mas ambos os leitores deixaram
o ponto anterior e, por consequência, seu ponto médio indeterminados. O gate
real confirmou as duas caixas e somente a cauda com os três marcos.
Concordância das caixas não equivale a leitura anatômica nem prova que
marcos sejam melhores para identificação. Este é um único exemplo técnico:
a comparação não estima acurácia, cobertura populacional ou superioridade.

Próxima decisão: preservar ambas as métricas e utilizar a ausência de
marcos para encaminhar a revisão/abstenção. Não transformar as coordenadas
em caracteres taxonômicos sem evidência documental e controle de postura.
Nenhum peso, rótulo ou confiança de espécie foi produzido.
