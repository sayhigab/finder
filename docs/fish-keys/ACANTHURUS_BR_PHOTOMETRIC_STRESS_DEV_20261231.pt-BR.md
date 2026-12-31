# Sensibilidade fotométrica da recuperação nominal Acanthurus

31/12/2026 UTC. Ensaio técnico dos mesmos originais revisados, não
um teste de espécie independente. Uma caixa adequada não resolve
a confusão de identidade observada entre B/T. Um fator concreto a
isolar é a dependência de pigmento, iluminação e estado fisiológico.

## Fundamentação e alternativas

Boltachev & Karpova (2020), [DOI 10.4194/1303-2712-v20_8_05](https://doi.org/10.4194/1303-2712-v20_8_05),
[pdf editorial](https://www.trjfas.org/uploads/pdf_1475.pdf),
p.624 e Fig.2 p.626, descrevem um único *A. monroviae* capturado
vivo em 19/09/2018. Durante manutenção em aquário observaram
mudança aparente de marrom para azul mais claro e retorno a marrom
durante estresse, sem mudança de indivíduo. Figura 2 registra dois
estados do mesmo peixe. Trata-se de um relato amostral, não regra
para outras espécies, ambientes ou indivíduos. O artigo é acessível,
mas não encontramos licença individual permissiva na versão
editorial, Crossref ou OpenAlex; não usar suas imagens, não importar
a tabela e não redistribuir o PDF. A observação isolada orienta um
teste de sensibilidade técnica, não um rótulo.

Comparar três alternativas fixadas antes dos resultados:

1. DINOv2 RGB como no motor atual, que usa cor, textura e estrutura.
2. Mesmo encoder, luminância replicada nos três canais em consulta
   e referência. Pode reduzir atalhos cromáticos, mas também
   perder caracteres genuinamente diagnósticos.
3. Descritores simples existentes HOG (gradientes de luminância) e
   histograma RGB, respectivamente referências de forma aproximada
   e perfil de cor. Não são segmentação anatômica.

Não alterar o motor atual até evidência suficiente. Não usar
transformações de cor para sintetizar estados biológicos ou
aumentar contagens de amostras.

## Protocolo antes da pontuação

- Restaurar os 85 originais com manifests e SHA exatos, usar
  somente as 14 caixas já revisadas, excluir reservas de direitos
  e aliases digitais **antes** de ler pixels. Deixar fora o
  componente transitivo de procedência inteiro antes de cada
  comparação e preservar os mesmos índices de consulta suportada
  e suas galerias em todos os métodos.
- Vistas inteira e recorte revisado, separadas. Referências
  congeladas sem alteração (RGB ou luminância conforme o método).
  Consultas: original, ganho uniforme de 65%, atenuação de
  vermelho/verde/azul de 55/85/100%, luminância replicada RGB.
  Ganhos inteiros, arredondamento metade para cima, sem clipping
  novo além do limite de byte. Não ajustar condições à saída.
- DINOv2-S local fixado (revisão ed25f3a31f01632728cabb09d1542f84ab7b0056),
  comparação de vizinho mais próximo por produto interno dos
  vetores normalizados; mesmo desempate determinístico baseado em
  SHA de referência. HOG/histograma do comparador previamente
  congelado. Não misturar scores ou modificar pesos.
- Por método/vista/condição, contar coincidência com nome nominal
  da fonte, estabilidade do primeiro nome em relação à condição
  original do mesmo método, afinidade média/mínima com o descritor
  da mesma foto original. Comparações de autoafinidade não são
  desempenho de identificação. Nenhum limiar selecionado.

O ensaio usa variações digitais sintéticas dos mesmos pixels,
sem representar de forma fiel fenômenos físicos subaquáticos
ou variação fisiológica. O rótulo da fonte não equivale a confirmação
científica. Não usar pontuação para treinar, declarar confiança,
aprovar rank ou substituir módulos. Nenhuma foto, vetor ou score
individual publicado.

Resultados somente após execução real.
