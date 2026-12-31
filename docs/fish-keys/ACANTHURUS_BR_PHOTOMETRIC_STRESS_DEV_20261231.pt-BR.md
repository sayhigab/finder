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

## Executado: comparação com variações fotométricas fixas

[Agregado](ACANTHURUS_BR_PHOTOMETRIC_STRESS_DEV_AGGREGATE.json).
Restaurados 85 originais, reserva de direitos excluída, 14 focais,
12 consultas com suporte nominal e 156 pares admissíveis, como
na comparação anterior. DINOv2-S CPU, PyTorch 2.6.0+cpu,
Transformers 4.51.3, um thread; tempo total de extração 98,38 s
para todas as vistas/variações, não latência de uma consulta.

Cada célula indica coincidências nominais / estabilidade do primeiro
nome em relação ao método com imagem original, em 12 consultas:

| Vista / método | Original | Escurecimento | Atenuação R/G | Cinza |
|---|---:|---:|---:|---:|
| Inteira DINO RGB | 10/12 | 10/12 | 9/11 | 9/8 |
| Inteira DINO cinza | 8/12 | 8/12 | 8/12 | 8/12 |
| Inteira HOG | 4/12 | 3/11 | 4/12 | 4/10 |
| Inteira histograma RGB | 3/12 | 1/5 | 1/5 | 4/8 |
| Focal DINO RGB | 9/12 | 8/10 | 9/11 | 9/11 |
| Focal DINO cinza | 8/12 | 8/12 | 8/12 | 8/12 |
| Focal HOG | 6/12 | 6/12 | 6/12 | 6/12 |
| Focal histograma RGB | 4/12 | 1/3 | 3/3 | 2/4 |

Exemplo: 9/8 não significa nove acertos em oito; significa nove
coincidências nominais e oito nomes iguais ao resultado original,
cada contagem de um total de doze. A afinidade própria média DINO
RGB inteira ficou 0,9966 no escurecimento, 0,9783 na atenuação e
0,9167 na escala de cinza (mínima 0,8335 na última). A representação
DINO cinza manteve o primeiro nome nominal em 12/12 sob as três
transformações em ambas as vistas, mas teve apenas 8/12 coincidências
já na condição original. Suprimir cor é estabilidade, não ganho
de identificação. O histograma RGB isolado teve estabilidade
particularmente baixa; HOG é mais estável, mas poucos rótulos
nominais coincidiram.

**Decisão:** manter DINO RGB original como pista visual, não
substituir por histograma, HOG ou DINO cinza e não promover o segundo
a um critério de confirmação. A vista cinza poderá futuramente servir
como contraste de sensibilidade, desde que estudada prospectivamente
com dados identificados e grupos independentes; não criar regras ou
pesos de fusão a partir destas 12 consultas. Identidade parcial e
abstenção continuam separadas de afinidade visual. As alterações
sintéticas não servem como novas imagens nem teste independente.

## Retorno à aquisição: checagens materiais desta rodada

O registro original [Pinheiro et al. 2015](https://doi.org/10.1371/journal.pone.0118180)
tem suplemento integral [PLOS Figshare 1325880](https://plos.figshare.com/articles/dataset/_Fish_Biodiversity_of_the_Vit_243_ria_Trindade_Seamount_Chain_Southwestern_Atlantic_An_Updated_Database_/1325880)
explicitamente CC BY 4.0. O PDF S1, figshare file 1935608,
3.287.125 bytes, MD5 df413eb34a089e8525f61dcb319401a9 (comparado com
o registro Figshare), SHA-256
31ba6266731f6bfefa48f4aa7ccef1776903cb5a7c47d22817a3038a69729a51,
p.32, traz B e D fotografados em Trindade por H. T. Pinheiro;
não há foto de C nessa página. Os JPEGs Fig. S90 e S91 extraídos
**já são byte a byte os mesmos dois originais do banco de 85**.
Não os contar novamente. O trailer S2 (89,04 MB;
89.035.801 bytes, MD5 bac72080004c43ab61585f4253d4e3ee,
SHA 166531cf08356339bca9a6c41fc6f1255e068204d8e38471554be8da449b21aa,
62,20 s) foi lido visualmente por amostra fixa em intervalos
de quatro segundos, sem áudio. Nas 16 prévias não encontramos
legenda individual de espécie Acanthurus; não promover planos
gerais a rótulos de treinamento nem redistribuir o vídeo.

Outra via, [FathomNet](https://www.fathomnet.org/post/how-to-download-images-and-bounding-boxes),
endpoint público documentado `images/query/concept/<nome>?taxa=worms`,
HTTP 200 para B, C, D, T e M, todos com lista vazia. Consulta
do gênero retornou nove imagens com anotações de outros congêneres
(*leucopareius*, *triostegus*, *xanthopterus*). Todas têm licença de
imagem CC BY-NC-ND 4.0 e não foram adquiridas. A origem
[FathomNet](https://github.com/fathomnet/fathomnet-py) é útil para
localização genérica, mas não fornece aqui fotos elegíveis dos
cinco nomes nem controles permissivos. Zero mídia nova nesta rodada.

A prioridade continua o conjunto costeiro brasileiro de Acanthurus
com fontes diversas e características anotadas com qualidade,
sem alargar artificialmente a galeria ou contar inferências
digitais como observações.
