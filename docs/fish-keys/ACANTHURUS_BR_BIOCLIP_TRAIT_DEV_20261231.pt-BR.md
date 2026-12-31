# Experimento real: o BioCLIP consegue ler um caráter visual?

31/12/2026 UTC. Em vez de perguntar diretamente o nome do peixe,
comparamos dois pares de frases de aspecto visual: cor da margem posterior
da cauda e da margem dorsal. [Protocolo e quatro prompts](SOURCE_PHOTO_BIOCLIP_TRAIT_DEV.pt-BR.md)
fixados antes da execução, sem nomes de espécies, sem treinamento, limiares
ou alteração de texto após os resultados. A ordenação de frases nunca
confirma um caráter, biometria, espécie nem confiança.

Usamos os sete pares de regiões geometricamente aprovados anteriormente,
com seleção idêntica à comparação de descritores. Antes de qualquer nova
pontuação, dois leitores examinaram independentemente recortes anônimos,
sem rótulo taxonômico, nome de arquivo original ou resultado do modelo.
Foram instruídos a distinguir o **filete anatômico da margem** da cor geral
do peixe, água ou fundo. Podiam indicar outra cor ou desconhecido, sem
obrigação de escolher uma das duas alternativas. Em 14 regiões, concordaram
exatamente em 12 estados; cinco concordâncias nas categorias dos prompts,
cinco desconhecidas, duas de outras cores; duas divergências. Não são estados
biológicos verificados de exemplares, e não medimos a confiabilidade dos
leitores como especialistas.

| Atributo | Regiões | Estado aparente concordante em uma categoria dos prompts | Primeira frase coincide com esse estado | Fora das alternativas ou incerto |
|---|---:|---:|---:|---:|
| Cauda posterior | 7 | 2 (ambas amarelo/laranja) | 1 de 2 | 5 |
| Margem dorsal | 7 | 3 (1 quente, 2 azul-claro/branca) | 3 de 3 | 4 |

O modelo ordenou as duas alternativas em **todas as 14 regiões**, inclusive
as nove que os leitores não conseguiram enquadrar nas alternativas ou
não descreveram com concordância. Não há caso concordante de cauda
branca/azul-clara; portanto não foi testada a capacidade de separar os dois
estados caudais. Os três casos dorsais não constituem acurácia: a amostra é
pequena, preexposta, sem confirmação taxonômica ou independência. Não contar
outras cores ou incógnitas como ausência de caráter.

## Decisão de engenharia

Não usar frases ranqueadas como caracteres confirmados, nem assumir que a
região visível torna sua cor diagnóstica. Ambas as alternativas são sempre
apenas sugestões; o estado observado permanece `unknown`, e a identificação
final permanece `abstain`. A evidência favorece investigar observabilidade
e opções de incerteza antes de fundir sinais ao motor taxonômico; não há base
para adotar um limiar, um modelo único ou alterar o protocolo por esses cinco
casos. Comparar futuras leituras de uma região com dados ricos, declarados
antes do resultado e separados por origem/captura. Preservar as duas
modalidades e os critérios de validação independente.

[Agregado de comparações](ACANTHURUS_BR_BIOCLIP_TRAIT_DEV_AGGREGATE.json).
Nenhuma imagem, caixa individual, rótulo de leitura individual, score,
embedding ou identificação final foi publicado.
