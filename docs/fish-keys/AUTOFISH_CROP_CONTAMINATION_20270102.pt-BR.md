# Isolar o peixe focal: o que caixas conseguem preservar?

02/01/2027 UTC. [O ensaio anterior](FISH_PART_COMPETING_BODY_20270102.pt-BR.md) mostrou que vetos geométricos não certificam a identidade de cabeça e cauda. Agora encontramos uma fonte que associa máscaras de instância a identificadores persistentes de peixes, inclusive durante oclusão. É uma forma de medir a retenção do peixe focal sem confundir caixas com verdade de pertencimento.

**Comparação de fontes:** (1) [Fish and Fish Part Detection](https://doi.org/10.17632/pz9jpjtf7f.1), já adquirido, tem caixas de partes, não vínculos de identidade; (2) [FIB](https://haselab.fuis.u-fukui.ac.jp/research/fish/fib.html) tem nove pontos e máscaras, mas licença CC BY-SA 4.0 fora do protocolo; (3) [AutoFish](https://huggingface.co/datasets/vapaau/autofish), CC BY 4.0, segmentação de indivíduos com identificação repetida. Escolhemos AutoFish porque compara arranjos separados e sobrepostos com os mesmos indivíduos. [O acervo Nordic RAS](https://doi.org/10.5281/zenodo.15528512), CC BY 4.0, é outra alternativa com máscaras revisadas de instâncias, mas não estabelece identidade longitudinal na descrição desta versão.

Fonte: Bengtson, Lehotský, Ismiroglou, Madsen, Moeslund e Pedersen, 2025, [AutoFish: Dataset and Benchmark for Fine-grained Analysis of Fish](https://openaccess.thecvf.com/content/WACV2025W/MaCVi/papers/Bengtson_AutoFish_Dataset_and_Benchmark_for_Fine-grained_Analysis_of_Fish_WACVW_2025_paper.pdf), Aalborg University, [DOI do acervo](https://doi.org/10.57967/hf/3990), CC BY 4.0. O artigo (§3.3–3.4) descreve identificação manual dos peixes e correção das máscaras SAM, inclusive ligação de fragmentos visíveis pela mesma identidade. Os participantes são peixes mortos, de pesca dinamarquesa, não Acanthurus brasileiro.

## Integridade da fonte: descoberta antes de calcular

Adquirimos apenas [anotações COCO](https://huggingface.co/datasets/vapaau/autofish/blob/main/annotations.json) e [metadados CSV](https://huggingface.co/datasets/vapaau/autofish/blob/main/metadata.csv), revisão observada 5ab6e688f7cd73864ed5349fa97de5f52afa946e. O SHA das anotações coincide com o declarado pelo repositório. Não carregamos imagens, modelos ou código remoto. O arquivo efetivo contém 1.500 registros de imagem, 18.158 anotações (cartão anuncia 18.160), 454 identificadores nominais, sete classes (cartão enumera seis) e 1.295 anotações com múltiplos fragmentos. O CSV está consistente com as contagens efetivas de cada imagem.

A primeira execução parou antes de rasterizar: um identificador nominal ocorre 40 vezes no grupo 22 (teste dos autores) e uma vez no grupo 5 (fora desse teste). Não há conflito de classe ou comprimento declarado para esse identificador. Não sabemos se é erro de digitação ou repetição real; **não afirmamos vazamento físico comprovado**. Para evitar misturar conjuntos, o adendo ao [plano congelado](AUTOFISH_CROP_CONTAMINATION_PLAN.txt) excluiu integralmente os dois grupos, antes do primeiro resultado geométrico. São 120 imagens e 1.560 anotações excluídas. Nenhum rótulo foi corrigido automaticamente. Restam 1.380 cenas, 16.598 anotações e 415 identificadores em 23 grupos.

## Quatro estratégias, sem aprendizado

A: caixa retangular focal. B: recorte central de 60% da largura e altura da caixa. C: caixa focal menos todas as outras caixas anotadas. D: máscara focal de referência (*oracle*; não é um segmentador que o Finder já consegue aplicar). Rasterização nativa de polígonos em união por instância, OpenCV LINE_8, sem estimar regiões ocluídas. As medições são comparações de regiões anotadas, não desempenho de detector. Retenção é a fração da máscara visível focal mantida; contaminação é a fração de pixels de outros peixes **não compartilhados** dentro da união focal/concorrente retida (não inclui fundo). Qualificação ilustrativa: retenção ≥80%, contaminação ≤5%, sobreposição ambígua ≤5% do alvo retido, com alvo não vazio. Não é limiar de espécie. Médias por indivíduo, não 16.598 fotos independentes.

| Arranjo / método | Retenção média | Contaminação média exclusiva | Qualificação ilustrativa |
|---|---:|---:|---:|
| Separados A | 99,98% | 6,89% | 65,13% |
| Separados B | 59,20% | 0,98% | 0% |
| Separados C | 90,18% | <0,01% | 82,05% |
| Separados D | 100% | 0% | 99,93% |
| Sobrepostos A | 99,98% | 32,34% | 12,36% |
| Sobrepostos B | 58,34% | 16,18% | 0% |
| Sobrepostos C | 49,09% | 0,29% | 23,47% |
| Sobrepostos D | 100% | 0% | 99,45% |

920 cenas separadas/460 sobrepostas, 8.299 aparições em cada coorte. C deixa 379 recortes vazios e 506 sem qualquer pixel focal entre as 8.299 aparições sobrepostas; reduzir contaminação não equivale a recuperar anatomia. D retém toda a máscara visível por definição, não garante o corpo inteiro, e sobreposição entre máscaras da fonte explica a qualificação ligeiramente abaixo de 100%. A diferença relativa entre área rasterizada e área armazenada teve mediana 0,92%, 11 casos acima de 5% e máximo 49,33%; convenções de borda/polígonos pequenos podem afetar casos individuais. Não corrigimos o arquivo nem chamamos esta rasterização de verdade biológica.

Nos quatro grupos de teste dos autores restantes (77 IDs, 80 cenas sobrepostas), A retém 99,98% e traz 34,12% de pixels concorrentes; C retém 46,84% e traz 0,39%, com 123 aparições sem pixel focal; D é referência geométrica. A conclusão não depende apenas dos outros grupos. Sem ajuste, treino ou recuperação de anatomia.

**Decisão:** o recorte central B perde informação demais e não qualificou nenhum caso sob o critério ilustrativo. C tem utilidade como sinal de risco em cenas separadas, mas em cardumes destrói informação. Não promover B ou C para identificação automática, nem fingir que D está implementado. Prosseguir com segmentador de instância validado em imagens independentes, com associação anatômica explícita quando disponível; a escolha depende de retenção, contaminação, oclusão, custo e teste real. No Finder, admitir só o que esteja visível no peixe focal e abster quando a associação for incerta. Acanthurus brasileiro continua o piloto; nenhuma espécie ou foto desta fonte foi adicionada ao conjunto de identificação.

[Agregado reproduzível](AUTOFISH_CROP_CONTAMINATION_DEV_AGGREGATE.json). As anotações originais e metadados ficam privados, com atribuição; somente o código, plano e agregados são publicados.

Reprodução (anotações, não as fotografias):

```sh
PYTHONPATH=src:. python -m experiments.autofish_crop_contamination \
  /privado/annotations.json /privado/metadata.csv docs/fish-keys/AUTOFISH_CROP_CONTAMINATION_PLAN.txt
```

A versão pública do plano omite apenas o identificador nominal em conflito; o plano integral congelado é mantido no arquivo privado. O replay foi repetido após essa supressão, sem alterar os resultados geométricos.
