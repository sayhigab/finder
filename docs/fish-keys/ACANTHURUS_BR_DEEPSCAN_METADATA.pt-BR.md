# DeepScan: auditoria de proveniência sem pixels

**30/12/2026 UTC, duas leituras independentes.** O [card e árvore do dataset DeepScan](https://huggingface.co/datasets/fish-gang/deepscan-dataset/tree/c7c9d76259a9eabf17cdb8cbd6a993bb829bd07b) descrevem 12 classes positivas e duas negativas, voltadas a um classificador móvel. Revisão pinada `c7c9d76259a9eabf17cdb8cbd6a993bb829bd07b`; [card](https://huggingface.co/datasets/fish-gang/deepscan-dataset/blob/c7c9d76259a9eabf17cdb8cbd6a993bb829bd07b/README.md), [metadados JSON](https://huggingface.co/datasets/fish-gang/deepscan-dataset/blob/c7c9d76259a9eabf17cdb8cbd6a993bb829bd07b/dataset.json), SHA-256 `3b24a96bc1d8c5a7894cff9ba4750a65f49ee296f3c42d8f09d047c1d5d522da`, 3.639.722 bytes. Somente JSON e documentação acessados, sem Parquet/imagens. Licença declarada do dataset CC BY 4.0; não substitui a auditoria individual.

## Identidade de ativos e eventos

| Classe de origem | Fotos | Observações iNat distintas | Direitos registrados |
|---|---:|---:|---|
| *A. coeruleus* (positiva) | 500 | 395 | 418 CC BY, 82 CC0 |
| *A. chirurgus* (unknown_fish) | 1 | 1 | 1 CC BY |
| *A. pyroferus* (unknown_fish; fora do conjunto fixado) | 2 | 2 | 2 CC BY |

Não há *A. bahianus*, *A. tractus* ou *A. monroviae* entre os metadados de rótulo. **Não usar** o rótulo negativo de *A. chirurgus* no Finder: é alvo aprovado, não desconhecido. A classificação de origem não é uma verificação taxonômica dupla.

O JSON registra 5.594 positivos e 2.200 negativos (1.000 iNat, 1.200 Open Images). Entre os 6.594 registros iNat, tanto IDs de foto como URLs originais são únicos; há 4.356 IDs de observação únicos, sem colisão de observação entre rótulos de origem. Nas 500 fotos de *A. coeruleus*, 343 observações têm uma foto, 52 têm múltiplas (157 fotos no total, máximo de nove por observação). Isso confirma que uma página de observação e um ativo de mídia são unidades diferentes: contar 500 fotos como 500 capturas elevaria artificialmente o suporte, e nem 395 observações provam 395 indivíduos independentes. Direitos e atribuição registrados em cada foto não foram conferidos na origem. Os negativos Open Images informam somente categoria original e caminho local, sem identificador, URL, licença ou atribuição individual; não entram no gate.

## Consequência para o piloto

Todas as fotos de peixes declaradas derivam do iNaturalist; são **espelho, não fonte independente**. Usar identificadores originais e grupos de evento para deduplicar com a auditoria iNat já existente. O card especifica uma faixa de profundidade pretendida, não profundidade medida por indivíduo. O JSON não registra país/data de captura, identidade do observador, espécie revisada por dois especialistas, condição do exemplar ou modalidade verificada. Não há prova de teste brasileiro posterior a 2023, controle de coortes, treinamento/teste disjuntos ou independência de modelo. O único split anunciado é train. Nenhum novo indivíduo independente ou ativo elegível foi estabelecido; sem importação ou treino.

As duas leituras concordaram nos totais, identificação por taxon de origem, direitos, unicidade dos IDs/URLs, observações repetidas e ausência de metadados suficientes. As contagens são agregadas; IDs e atribuições individuais não são reproduzidos. O [contrato de entrada v2](ACANTHURUS_BR_INTAKE_GATE.pt-BR.md) distingue página de evidência e URL específica de mídia; ainda exige revisão privada de aliases, fotos repetidas e identidade dos indivíduos.
