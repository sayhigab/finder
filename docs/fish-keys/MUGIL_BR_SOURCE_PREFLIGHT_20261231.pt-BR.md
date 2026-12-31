# Mugil brasileiro: pré-triagem de uma fonte ilustrada

31/12/2026 UTC. Investigação de viabilidade de um gênero futuro, sem substituir
o piloto de Acanthurus, sem novo corpus, pesos ou classes de treino. Uma busca
por nome em publicação científica pode ser eficiente, mas o número da figura
não deve ser tratado como rótulo sem conferência da própria imagem.

## Fonte e comparação de painéis

[Nascimento et al. 2022](https://doi.org/10.1590/1982-0224-2022-0061),
Neotropical Ichthyology 20(4):e220061. O estudo entrevistou 28 pescadores,
usando o catálogo S2 em ordem fixa. Os guias S3 (inglês) e S4 (português)
associam nomes científicos a fotografias e registram confirmação da
nomenclatura por especialistas; não apresentam tombo nem cadeia independente
de identificação de cada peixe. A matrícula dos entrevistados não representa
um número de exemplares. Os relatos populares e os caracteres de
[Menezes et al. 2015](https://doi.org/10.11646/zootaxa.3918.1.1) são fontes
distintas, não mesclar.

Suplementos oficiais, recuperados HTTP 200 e fixados por SHA-256:

- [S2](https://minio.scielo.br/documentstore/1982-0224/sw48LRpJs99pBHQdQ5YDYHg/9e1b6920fd1582bb2900ec1886ae3285187a6ed7.pdf): 3 páginas, 2.708.521 bytes, `fb6c317a99d3ecb3ef33dafb208b34a3197eea793b56ed728d893e70d7c7cecf`.
- [S3](https://minio.scielo.br/documentstore/1982-0224/sw48LRpJs99pBHQdQ5YDYHg/61c792f5c66a9d196ee7c1e6cacc8fbbab7f4c22.pdf): 5 páginas, `b42663e7866652dcb0b77e0a510eda46a222886df0fa07bd4ff38f310220f9b3`.
- [S4](https://minio.scielo.br/documentstore/1982-0224/sw48LRpJs99pBHQdQ5YDYHg/b9c2d2f5402971c8bebc7a763806e838901427db.pdf): 5 páginas, `b0261eabdca7c02bb01c0dbbdd067b77712b0ea541027e703af2395afc21c716`.

O catálogo S2 contém oito painéis laterais numerados, todos com escala e
marcadores; três têm crédito explícito à revisão de 2015. A leitura visual
de S3 e S4, seguida de comparação numérica da aparência dos painéis, encontrou
a seguinte correspondência **entre imagens, não reidentificação de táxon**:

| S2 | S3 e S4 | Nome no guia S3/S4 | Crédito de 2015 aparente |
|---:|---:|---|---|
| 1 | 1 | *M. brevirostris* | não |
| 2 | 2 | *M. curema* | não |
| 3 | 7 | *M. curvidens* | sim |
| 4 | 3 | *M. incilis* | não |
| 5 | 5 | *M. liza* | não |
| 6 | 6 | *M. margaritae* | sim |
| 7 | 4 | *M. rubrioculus* | não |
| 8 | 8 | *M. trichodon* | sim |

Assim, unir S2 aos guias apenas pelo número produziria três associações
documentais conflitantes em oito. As duas versões linguísticas concordam
na correspondência, mas vêm da mesma publicação e não são confirmações
independentes. A comparação técnica de páginas renderizadas, em memória
(caixas delimitadas manualmente, cinza 96×48, zonas de número/escala/crédito
excluídas, RMSE de 0 a 1), retornou precisamente a mesma correspondência
primeira em todas as 16 consultas às duas versões. O segundo vizinho
teve erro maior em cada caso. Os números não são uma métrica de identificação
taxonômica. Não extraímos imagens individuais nem publicamos pixels.

O S2 e os guias declaram CC BY 4.0. Não supor que essa licença resolve a cadeia
de direitos das três imagens atribuídas a terceiros na revisão de 2015.
As cinco sem crédito visível ainda requerem verificação da atribuição e
proveniência individual; uma escala impressa não é voucher. O painel 6
é explicitamente um controle venezuelano na fonte, não ocorrência brasileira.
Nenhuma imagem passa para treino/galeria/teste nesta pré-triagem. O uso
futuro exige auditoria separada do original, verificação das identidades e
dupla leitura independente antes de qualquer codificação taxonômica.
