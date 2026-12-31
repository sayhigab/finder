# Checagem de presença em cenas submarinas reais: protocolo de desenvolvimento

31/12/2026 UTC. Continuação da comparação de controles descrita em
[ACANTHURUS_BR_DETECTOR_CONTROL_SOURCE_20261231.pt-BR.md](ACANTHURUS_BR_DETECTOR_CONTROL_SOURCE_20261231.pt-BR.md).
Este ensaio não identifica espécies, não valida Acanthurus no Brasil e
não ajusta um limiar de aceitação.

## Seleção pré-definida, antes da leitura dos pixels e dos escores

- Fonte: Saleh et al. (2020), [artigo](https://doi.org/10.1038/s41598-020-71639-x),
  [página dos autores](https://alzayats.github.io/DeepFish/), [dataset
  oficial fixado](https://huggingface.co/datasets/Alzayats/DeepFish/tree/6a1b1ade8b3afc5db828bcebb277fbd211972a5c),
  CC BY 4.0. O SHA-256 integral e 7.621.627.392 bytes devem coincidir.
- Índice sem extrair o arquivo todo: recusar nomes perigosos, duplicatas
  de membros e links; considerar os JPEGs de Classification, validar
  totais 22.357 sem peixe e 17.409 com peixe, 20 habitats. As pastas
  observadas no preflight de cabeçalhos são `empty` e `valid`.
  O [loader publicado, revisão 1ddd7a62](https://github.com/alzayats/DeepFish/blob/1ddd7a62e9a6157992e5ecf7198210933e9fc855/DeepFish/datasets/fish_clf.py)
  usa IDs e rótulos dos CSVs, considerando valores positivos como
  presença. Conferir associação exata entre CSVs, nomes e pastas.
- Em cada habitat com as duas classes, selecionar um frame por classe
  pelo menor SHA-256 da concatenação da semente fixa
  `finder-deepfish-habitat-paired-dev-v1\\0` (byte nulo final) e
  nome do membro codificado em UTF-8. Desempate pelo nome. Não
  selecionar pelas imagens, escores, tamanho do peixe ou split do artigo.
  Habitats sem ambas as classes ficam fora da comparação pareada, com
  contagem total declarada. Recusar duplicatas de SHA entre os frames
  selecionados. Não substituir imagem escolhida se sua leitura falhar.
- Usar o mesmo OWLv2 local, oito arquivos pinados, prompt `fish`,
  maior escore sem limiar, CPU 4 threads, mesma pós-transformação
  do comparador anterior. Imagens originais inteiras, sem flip, crop ou
  dados de localização. Nenhum acesso a rede durante a inferência.
- Registrar somente escores agregados por classe, caixas não vazias,
  quantas comparações pareadas por habitat favorecem a presença,
  empates e a ordenação descritiva entre todos os positivos e negativos
  (AUC como proporção de pares ordenados, empate vale meio ponto).
  Não selecionar limiar a partir desta amostra. Não publicar fotos,
  nomes de frames, caixas individualizadas ou pesos.

A unidade desta amostragem é habitat/classe, não vídeo, indivíduo ou
evento comprovadamente independente. A comparação pareada reduz a
confusão por habitat, mas não certifica independência; a classificação
original pode conter erros, a amostra não tem segunda revisão visual
independente e não é possível excluir sobreposição de pré-treino.
Mesmo forte separação dos escores não constituiria sensibilidade ou
especificidade de operação em condições reais brasileiras.

Com o arquivo e modelo local privados, após verificação integral:

```sh
PYTHONPATH=src:. python -m experiments.deepfish_presence_dev \\
  --archive /caminho/privado/DeepFish.tar \\
  --model-dir /caminho/modelo/owlv2 \\
  --usage development_only_not_independent --threads 4
```

O protocolo e seleção foram definidos antes de qualquer inferência.
Resultados somente após execução real.
