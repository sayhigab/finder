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

## Aquisição e verificação material

Arquivo integral recebido com 7.621.627.392 bytes; SHA-256 confirmou
exatamente o valor dos autores. O índice encontrou 39.766 JPEGs de
classificação, 22.357 `empty`, 17.409 `valid`, 20 habitats, sem
membros inseguros ou repetidos. Os três CSVs contêm 15.906 (treino),
3.976 (validação) e 19.884 (teste) IDs distintos; todas as linhas foram
associadas aos JPEGs e os rótulos binários coincidem com as pastas.
Uma checagem adicional do `classification.csv` principal confirmou
39.766 IDs únicos, igualdade da linha completa de cada ID nos três
splits, nenhuma lacuna, duplicata ou discrepância de classe/pasta.
Há 19 habitats pareados e um sem ambas as classes; a regra fixa
selecionou 38 fotos, sem substituições por conveniência.

Checagem de dependência temporal **por proxy**, não por evento confirmado:
para cada ID publicado, retirar o sufixo final `_f` seguido de dígitos
do nome do arquivo (expressão `(.+)_f[0-9]+`); agrupar esse prefixo
literal com o habitat e comparar os três CSVs. Todos os 39.766 IDs
seguem esse padrão, formando 96 grupos de prefixo. Todos os 96 estão
representados nos três splits; o maior contém 2.135 frames. Portanto
não usar a divisão dos autores como prova de separação temporal.
Prefixos não identificam indivíduos ou eventos biológicos; alguns nomes
contêm termos taxonômicos, que não são rótulos publicamente validados
por espécie e não entram no Finder. Os IDs e imagens permanecem locais.

## Executado: 38 inferências reais na CPU

[Saída agregada](ACANTHURUS_BR_DEEPFISH_PRESENCE_DEV_AGGREGATE.json).
PyTorch 2.6.0+cpu, Transformers 4.51.3, 4 threads; mediana 8,19 s
por frame, sem incluir aquisição e carga do modelo. Nenhuma duplicata
exata nos 38 frames selecionados.

| Classe publicada | Frames | Caixa não vazia | Escore mínimo | Mediana | Máximo |
|---|---:|---:|---:|---:|---:|
| Sem peixe (`empty`) | 19 | 19 | 0,0149 | 0,1621 | 0,4779 |
| Com peixe (`valid`) | 19 | 19 | 0,1378 | 0,4037 | 0,5502 |

Em 17/19 comparações dentro do habitat, o escore positivo superou
o negativo, sem empate. Na comparação descritiva de todos os pares
positivos/negativos, 316 de 361 foram ordenados a favor do positivo
(AUC 0,87535). Esses 361 pares não são 361 observações independentes,
nem essa AUC é acurácia de presença ou identificação de espécie.

O resultado mais importante é que **19/19 cenas rotuladas como vazias
também geraram caixas** e a faixa de escores se sobrepõe à das cenas
com peixe. Não há separação perfeita nesta amostragem, ao contrário
dos quatro fundos sintéticos simples do ensaio anterior; a mera caixa
não pode aprovar a presença. Nem mesmo o escore mais alto confirma
que a caixa contém o peixe, porque não há comparação com máscara ou
ponto nesta etapa. Rótulos do acervo não tiveram segunda revisão visual
independente.

### Próximo passo fundamentado

1. Manter imagem integral e caixas revisadas no fluxo de espécie:
   trocar automaticamente pela caixa não está justificado.
2. Usar as anotações de localização/máscara do próprio DeepFish como
   teste técnico de cobertura em cenas reais, com seleção predefinida
   por grupo de prefixo/habitat, tratando sobreposição com frames já
   utilizados como desenvolvimento, não teste independente.
3. Se houver suporte, comparar detector ou verificador de presença
   em partição agrupada antes de fixar qualquer limiar; não reutilizar
   estas 38 cenas para ajustar e proclamar desempenho. Comparação de
   localização é independente de obtenção de fotos de Acanthurus.
   Não usar os termos de nomes de arquivo como espécies anotadas.

A aprovação automática, treino e validação científica do classificador
continuam desabilitados. O piloto brasileiro ainda necessita de
dados devidamente identificados e um teste de espécie independente.
