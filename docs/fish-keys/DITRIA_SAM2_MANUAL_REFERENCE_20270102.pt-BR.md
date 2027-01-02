# Segmentação em mar natural: resultado muda com máscaras independentes de SAM

02/01/2027 UTC. O [ensaio AutoFish](AUTOFISH_SAM2_SCREEN_20270102.pt-BR.md) mostrou 66/77 qualificações geométricas com SAM2 Tiny em peixes sobrepostos, mas as máscaras de referência foram parcialmente produzidas por SAM. Antes de integrar ao Finder, procuramos uma referência manual **anterior à publicação de SAM**, preferencialmente natural, com licença permissiva.

## Escolha da fonte e aquisição eficiente

Três caminhos: [SFISHTRACK](https://pmc.ncbi.nlm.nih.gov/articles/PMC13469126/) tem vídeo e identidade temporal no Mediterrâneo, mas ferramenta de anotação incorpora SAM2 e CUTIE, portanto não resolve independência da família de modelos; [FOD](https://pmc.ncbi.nlm.nih.gov/articles/PMC13057067/) tem anotação manual, mas combina imagens de aquicultura e composições sintéticas, exigindo isolamento dos originais e outros controles; [Ditria et al. 2021](https://doi.org/10.3389/fmars.2021.629485) tem registros subaquáticos naturais e anotação manual anterior a SAM, com duas classes e metadados de implantação das câmeras. Escolhemos a última, não por resultado.

Fonte: Ditria, Ellen M.; Connolly, Rod M.; Jinks, Eric L.; Lopez-Marcano, Sebastian (2021), [Annotated video footage for automated identification and counting of fish in unconstrained marine environments](https://doi.pangaea.de/10.1594/PANGAEA.926930), PANGAEA, CC BY 4.0. Câmeras submersas em macrófitas marinhas australianas em 2019; a descrição científica informa quadros de 5 fps, anotados manualmente em software de pesquisa da Griffith University. Não há vínculo de identidade longitudinal por indivíduo no COCO.

O [ZIP público original](https://download.pangaea.de/dataset/926930/files/Fish_automated_identification_and_counting.zip) tem 3.703.803.276 bytes. O servidor anuncia intervalos HTTP e ETag; obtivemos apenas intervalos com HTTP 206 e Content-Range/ETag exatos. Conferimos cabeçalhos e CRC dos membros ZIP, inclusive o ZIP interno armazenado sem compressão, e SHA256 dos dez JPEGs exatos. Não foi necessário baixar 3,7 GB. Os arquivos originais, a licença, o manifesto completo, os diretórios ZIP e o plano de seleção foram preservados privadamente. Nenhum identificador de implantação, coordenada, foto ou máscara original foi colocado no GitHub. Metadados e fotos têm licença CC BY 4.0; conferimos a licença individual de cada imagem selecionada.

## Achados de integridade antes de inferir

O COCO efetivo contém 4.280 imagens (o artigo reporta 4.281) e 9.429 anotações, todas ligadas a nomes de arquivo presentes no CSV de 4.280 linhas. Existem 18 implantações distintas; seis são exclusivas de treino, seis aparecem tanto em treino quanto em teste, três são exclusivas de teste e três exclusivas de teste novo. Portanto o split publicado não é disjunto por implantação. Isso não prova repetição de um indivíduo, mas torna inadequado tratar todos os quadros de teste como grupos de aquisição novos. Não alteramos os rótulos de origem.

O campo `area` é **exatamente a área da caixa**, largura vezes altura, para 9.429/9.429 anotações. Não é a área real da máscara de contorno. Entre as 25 anotações selecionadas, todas diferem mais de 5% entre o campo area e a rasterização dos polígonos; diferença relativa mediana 37,46%, máxima 66,02%. Calculamos retenção e IoU a partir da máscara rasterizada do polígono, nunca desse campo. Uma imagem no corpus tem campo de licença ausente (NaN), fora das dez selecionadas; não a utilizamos nem inferimos sua licença individual.

## Seleção congelada e procedimento

Seis implantações exclusivas de teste ou teste novo. Dentro de cada uma, estratificamos quadros com **interseção positiva entre ao menos duas caixas autorais** e quadros sem essa interseção. Para cada estrato existente, escolhemos o menor hash lexicográfico SHA256 do prefixo fixo `finder-ditria-sam2-v1:` seguido do nome exato do arquivo. Excluímos quadros sem anotação ou iscrowd; sem substituição. Dois grupos não tinham exemplos sobrepostos, logo 10 cenas (6 sem, 4 com interseção), 25 aparições. O plano privado foi congelado antes de descarregar ou ver imagens; SHA256 `561acd413dd5b4f24f05df1454668e82dffecc85db8bdea443ff2ffa30d254f5`. Recibo de arquivos `94576cc5fad553d68e35adffa1b1bd98acc77fa26453b4fb63d5b1787b1b85e7`. Não escolhemos pelo desempenho. Estrato geométrico de caixas não é necessariamente contato físico ou oclusão real.

Métodos: A caixa dada; C caixa menos caixas concorrentes; S SAM2.1 Hiera Tiny, mesmos pesos e protocolo de AutoFish, float32 CPU com uma thread, todas as caixas dadas em uma chamada, uma máscara por caixa, pós-processamento na resolução original sem recortar. Referências rasterizadas somente para pontuar, não como prompts. Sem ajuste de threshold, treino, detecção automática ou rótulos de espécie usados para inferência. Média por implantação (média interna das aparições, depois peso igual entre implantações); número de aparições qualificadas também informado, não tratado como amostra independente. O corpus existia antes de SAM, separando o método de anotação de sua família; **continua desconhecida a possível presença das imagens na pré-formação do modelo**. A amostra é pequena, natural mas australiana, não Acanthurus.

## Resultados

Qualificação ilustrativa do ensaio anterior: retenção da referência >=80%; concorrência exclusiva e compartilhamento <=5%; alvo não vazio. Não é uma medida de acerto de espécie ou confiança operacional. As médias na tabela são macro por implantação.

| Estrato/método | Retenção | Concorrentes exclusivos | Fundo | IoU | Qualificação macro | Aparições qualificadas |
|---|---:|---:|---:|---:|---:|---:|
| Sem interseção A | 99,87% | 0,00% | 37,30% | 62,64% | 100,00% | 10/10 |
| Sem interseção C | 99,87% | 0,00% | 37,30% | 62,64% | 100,00% | 10/10 |
| Sem interseção S | 87,11% | 0,00% | 4,47% | 83,45% | 79,17% | 8/10 |
| Com interseção A | 99,90% | 9,60% | 41,87% | 51,77% | 60,42% | 10/15 |
| Com interseção C | 82,95% | 0,00% | 38,43% | 47,24% | 81,25% | 12/15 |
| Com interseção S | 85,86% | 7,84% | 5,95% | 76,04% | 62,50% | 9/15 |

A máscara SAM2 melhorou IoU e removeu muito fundo; ainda assim perdeu pixels focais em relação a A e trouxe pixels rivais em cenas com caixas cruzadas. Em interseção, a fração compartilhada foi 0,55% em A, 0% em C e 0,52% em S; C deixou uma máscara vazia e sem alvo; S não deixou nenhum alvo completamente ausente, mas seis de quinze não qualificaram. A medida não penaliza explicitamente fundo no critério de qualificação, por isso a caixa/veto pode qualificar mais mesmo com IoU inferior. **Não é justificável promover a máscara SAM2 por seu IoU ou pelos números AutoFish.** C também não é identificação de anatomia: apaga 17% em média do alvo no estrato cruzado.

CPU cloud: 10 cenas, cada uma com 1 a 8 caixas dadas, tempo total de decodificar + processar + predizer + redimensionar primeira execução entre 4,50 e 6,01 s, mediana 4,88 s. Não atribuímos a medida ao PC de Gabriel ou a um detector completo.

## Decisão

Manter SAM2 como comparador de pesquisa e não como associação anatômica confiável. Três caminhos tecnicamente distintos para destravar: (1) máscara SAM2 integral, superior em IoU mas sem garantia de exclusão rival; (2) caixa com veto geométrico para impedir alguns vazamentos, mais segura no critério de concorrência observado aqui mas remove anatomia; (3) exigir concordância espacial e visibilidade local de regiões diagnósticas, com abstenção quando houver cruzamento/oclusão não resolvida, sem certificar identidade pela máscara inteira. O terceiro caminho merece uma avaliação prospectiva independente, não ajuste sobre estas 10 cenas nem promoção de um limiar. A tarefa continua separar o peixe focal e identificar seus caracteres, e o piloto de espécies brasileiras permanece Acanthurus. Nenhum treino/validação de espécies realizado.

[Agregado](DITRIA_SAM2_MANUAL_REFERENCE_AGGREGATE.json) | [Tempos](DITRIA_SAM2_CPU_TIMING.json). Originais e recibos verificáveis mantidos em arquivo privado, não no GitHub. Código: [experimento](../../experiments/ditria_sam2_independent_masks.py).

Replay integral independente do processo: agregado byte a byte igual, SHA256 `0fa8ad067f54d46f71e944d453756ea292c0552bd81d2f147a970152c894b259`; [segundos tempos](DITRIA_SAM2_CPU_TIMING_REPLAY.json) 4,48–6,00 s, mediana 4,97 s por cena. A repetibilidade operacional não demonstra generalização biológica.

Reprodução com os registros originais (plano/recibo privados) e o [recibo oficial do modelo](AUTOFISH_SAM2_MODEL_RECEIPT.json):

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=src:. \
  python -m experiments.ditria_sam2_independent_masks \
  /privado/luderick_seagrass_all.json /privado/dataset_images.csv \
  /privado/ditria_plan_private.json /privado/photo_receipt.json /privado/pixels \
  docs/fish-keys/AUTOFISH_SAM2_MODEL_RECEIPT.json /privado/sam2/model \
  /privado/timing.json > /privado/aggregate.json
```

Os pinos de arquivo, critérios de seleção e grupos exclusivos são verificados novamente antes da inferência. Cinco testes sintéticos verificam seleção sem cruzamento de implantação, ausência de estrato sem substituição, interseção efetiva (não só toque de borda), vazamento fora da caixa e média por implantação. Código público não contém dados geográficos nem nomes das cenas escolhidas.
