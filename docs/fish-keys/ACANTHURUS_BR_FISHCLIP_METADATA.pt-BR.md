# FishCLIP: identidades repetidas em espelhos

**30/12/2026 UTC, auditoria de metadados com duas consultas independentes.** [FishCLIP](https://huggingface.co/datasets/Otolith/FishCLIP/tree/b3affd9d3399a4bcef53080761b491846ad9fb34), revisão `b3affd9d3399a4bcef53080761b491846ad9fb34`, criação 23/11/2024, última modificação 26/11/2024 conforme API do repositório. O [card pinado](https://huggingface.co/datasets/Otolith/FishCLIP/blob/b3affd9d3399a4bcef53080761b491846ad9fb34/README.md) declara Apache-2.0 para o dataset e origem iNaturalist. O visor de metadados e o esquema do arquivo confirmam sete colunas escalares: identificador de foto, espécie, classe, ordem, família, gênero e URL da foto. Não há coluna de imagem. Parquet pinado: 2.830.953 bytes, SHA-256 `0dc9d35d77d2cb7eed44ae1d62de34b9afaf9ccb3b21231e6f9cdd2003fede5f`. Somente metadados foram lidos, sem solicitar as imagens.

## Cobertura nominal

| Espécie | Registros | IDs distintos | URLs distintas |
|---|---:|---:|---:|
| *A. bahianus* | 27 | 27 | 27 |
| *A. chirurgus* | 30 | 30 | 30 |
| *A. coeruleus* | 30 | 30 | 30 |
| *A. monroviae* | 30 | 30 | 30 |
| *A. tractus* | 30 | 30 | 30 |
| Total dos cinco | 147 | 147 | 147 |

O Parquet tem 145.068 linhas, 145.011 IDs de foto e 145.011 URLs distintos; 145.059 Actinopteri e nove Cladistii, coerentes com o card. Contagem medida de 69 ordens difere das 62 anunciadas no card: não usar o agregado editorial como inventário taxonômico validado. No gênero há 953 linhas/IDs únicos com 38 rótulos nominais. Nos cinco táxons fixados não há colisões de ID/URL com rótulo diferente no conjunto completo, nem nulos nos campos. No conjunto global, 43 IDs exibem mais de um rótulo literal de espécie (93 linhas); 13 linhas repetem exatamente outra linha; 50 IDs repetidos envolvem 107 linhas, 57 excedentes em relação aos IDs únicos. Não resolver esses conflitos pela maioria, nome popular ou localização presumida.

## Sobreposição entre compiladores

O cruzamento pelo identificador original de foto iNaturalist com o [DeepScan pinado](ACANTHURUS_BR_DEEPSCAN_METADATA.pt-BR.md) encontrou 40 IDs comuns no conjunto inteiro, dos quais dois rotulados *A. coeruleus*. Dos 40 rótulos literais, 39 coincidem e um diverge fora dos cinco táxons; não concluir qual está correto. Nenhum dos outros quatro táxons fixados compartilhou ID. Nos 40 casos não há coincidência literal da URL: todas as URLs FishCLIP apontam para a variante medium.jpg e DeepScan para original.jpg no mesmo host de mídia iNaturalist. A [documentação oficial do iNaturalist Open Data](https://github.com/inaturalist/inaturalist-open-data/blob/main/README.md) confirma que o identificador de foto é parte do caminho e as variantes são redimensionamentos. São identificadores declarados, não comparação de pixels. Este é um caso concreto em que comparar URLs exatamente não reconhece a derivação de uma mesma foto. Não contá-las como originais, fontes ou capturas independentes. Não inferir abrangência da duplicação fora dos dois snapshots. As duas leituras independentes concordaram nos totais, campos, colisões, sobreposição e divergência literal.

## Limites

As 145 mil linhas apontam todas para o bucket iNaturalist Open Data. O card Apache-2.0 não transfere automaticamente os direitos individuais das imagens, nem a URL open-data identifica o tipo de licença ou a atribuição. Não há IDs de observação, data, país, fotógrafo, campanha, condição do exemplar, visão lateral ou consenso taxonômico. O único split anunciado é train. IDs diferentes não comprovam capturas independentes; os 147 registros são candidatos históricos nominais, não 147 exemplares e nem fotos brasileiras verificadas. A origem é a mesma do levantamento iNaturalist, portanto não satisfaz independência. **Zero ativos ou grupos elegíveis adicionais**, nenhuma fotografia aberta, treino ou métrica. Preservar os alvos e controles aprovados, não usar a distribuição de rótulos como diagnóstico.
