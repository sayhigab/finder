# Acanthuridae — triagem morfométrica comparativa (01/01/2027)

**Achado de desenvolvimento, não validação fotográfica.** Uma base numérica publicada por terceiros permite medir se a forma anatômica, mesmo quando já anotada por pessoas, separa rótulos de gênero e de espécie. Isso ajuda a decidir se investimos em extrair medidas das nossas fotografias, sem fingir que o Finder já aprende sozinho os caracteres ou que os rótulos desta base são independentes.

## Fonte e domínio

- Quitzau, Frelat, Bonhomme, Möllmann, Nagelkerke & Bejarano (2022), [Ecology and Evolution 12:e8787](https://doi.org/10.1002/ece3.8787), [texto do artigo](https://pmc.ncbi.nlm.nih.gov/articles/PMC9021933/), §§2.1–2.3. O artigo analisou 111 imagens de 40 espécies, 11 gêneros, espécimes adultos em vista lateral, compiladas de FishBase e da coleção fotográfica de John Randall (Bishop Museum). Medidas de 17 comprimentos e 3 áreas geraram 13 razões; 12 marcos homólogos foram digitalizados; contornos foram analisados por descritores elípticos de Fourier. O inventário separado de 12 locais em Palau não é a procedência individual das fotos. O estudo não testou identificação da espécie.
- [DOI do depósito](https://doi.org/10.5281/zenodo.5909813): CC BY 4.0 registrado em [DataCite](https://api.datacite.org/dois/10.5281/zenodo.5909813); esta licença não transfere automaticamente direitos das fotografias originais. A tentativa direta de baixar `ResultsImageMorphometrics.csv` de Zenodo retornou HTTP 403; interrompemos a operação, sem contornar. Não usamos o conjunto de resultados do artigo.
- **Outra versão**: [tutorial dos autores, 23/04/2022](https://rfrelat.github.io/CoralFishes) e [repositório companion](https://github.com/rfrelat/CoralFish), este último apresenta GPL-3.0. Antes da tentativa de Zenodo, obtivemos pelo link público do próprio tutorial o `CoralFishes.zip` (SHA-256 `455901d92d68a94c87342764b8d044aaeaeb36d4897048b230cc10b288c8169b`). Apenas `CoralFishes.Rdata` foi extraído (246.368 bytes; SHA-256 `2f124aae9782d704862e16ac4edfc2bb6cab1f1d69340c133d32c21d4feeec00`). A análise é da versão **companion de 112 linhas e 41 espécies observadas**, não dos 111/40 do artigo. O Rdata tem traços, pontos e contornos, não os pixels originais. Não redistribuímos arquivos, coordenadas, imagens, nomes de linhas, código GPL ou dados brutos; somente publicamos estatísticas agregadas e implementação própria.
- As 112 chaves distintas da tabela coincidem exatamente em ordem com as chaves dos marcos e contornos; não há valores faltantes nos 13 traços. São 26 Acanthuridae, 76 Scaridae (rótulo da fonte, não atualização de classificação) e 10 Siganidae. Há 41 espécies observadas, não 42 níveis categóricos possíveis (um nível ausente). Dos Acanthuridae temos 13 *Acanthurus*, 7 *Zebrasoma*, 4 *Naso* e 2 *Ctenochaetus*. Nenhuma das três espécies brasileiras-alvo está presente. Nomes e linhas são rótulos da fonte, não identificação revalidada, voucher comprovado ou um indivíduo/local independente.
- A leitura documental C42C confirmou separadamente o desenho, as duas versões, as licenças e a ausência de garantia de independência ou de licença por fotografia. A leitura numérica independente C45A confirmou o mesmo ZIP/Rdata por SHA-256, decodificou diretamente o formato R XDR3 sem o leitor Python, reproduziu contagens/táxons, 112 marcos 12×2, contornos, ausência de duplicatas numéricas/exatas e de valores faltantes. Identificou uma linha de *N. vlamingii* ausente da Tabela 1 do artigo, explicação possível para a diferença de contagens, não prova de equivalência. O artigo não sustenta uma regra diagnóstica universal ou transferência para fotos subaquáticas.

### Falha de unidade detectada na segunda verificação

O segundo leitor encontrou quatro colunas completamente inteiras apesar de serem descritas como razões contínuas: CaudalAR 5–144, CaudalFL 1–130, CaudalPT 1–144 e PectoAR 2–148 (112 linhas). Confirmamos os mesmos valores pelo leitor independente. CaudalFL = raio caudal medial / raio mais longo; portanto não pode exceder 1: 111/112 linhas e 26/26 Acanthuridae infringem esse limite. As demais três escalas são suspeitas, sem inventar conversão (podem ser postos ou outro formato desconhecido). **A comparação das 13 colunas permanece como resultado numérico bruto, mas está bloqueada para interpretação anatômica.** A verificação não encontrou essas quatro colunas no subconjunto de 5; isso não valida as demais medidas. Adicionamos um gate que preserva a comparação inicial e sinaliza anomalias sem corrigir valores, alterar o método, ou escolher um novo subconjunto pós-resultado.

## Comparação fixada antes dos resultados

Em vez de ajustar um classificador aos poucos indivíduos já conhecidos, fixamos três comparações de distâncias descritivas no commit de código anterior à execução real. Não existe aprendizado de um head, seleção por desempenho ou divisão treino/teste.

1. **13 razões completas** da fonte: distância euclidiana RMS após padronizar colunas nos 26 Acanthuridae desta tabela (descritiva, não preparação de avaliação independente). Inclui áreas/forma de nadadeiras e maxila, difíceis de medir em muitas imagens naturais.
2. **5 razões de corpo/cabeça** sem medidas explicitamente de nadadeiras: BodyAR, EyeP, EyeS, HeadD, HeadL; mesma normalização e distância RMS, sem ajuste com base no resultado. Mesmo essas cinco podem exigir vista lateral e contorno íntegro; sua disponibilidade no dado publicado não comprova extração por foto comum.
3. **12 marcos anatômicos** da fonte: distância de forma par a par após centralizar, normalizar tamanho e alinhar por rotação própria via SVD, sem reflexão. Não copia o procedimento multivariado de PCA do estudo e não usa os contornos de Fourier.

A concordância empírica de ordem é a proporção (empates valem 1/2) de comparações em que uma distância entre duas linhas do mesmo rótulo é menor que uma distância de linhas de rótulos diferentes. É **separação de distâncias**, não taxa de acerto, nem probabilidade calibrada, nem AUC de classificação independente. Pares compartilham linhas; não calcular IC assintótico como se fossem novas amostras.

## Resultados reais

| Escopo de rótulo | Linhas | Pares iguais / diferentes | 13 campos brutos (bloqueado) | 5 razões | 12 marcos |
|---|---:|---:|---:|---:|---:|
| Gênero entre Acanthuridae | 26 | 106 / 219 | 0,826958 | 0,722409 | 0,816275 |
| Espécie dentro de *Acanthurus* | 13 | 13 / 65 | 0,466272 | 0,557396 | 0,623669 |
| Espécie dentro de *Naso* | 4 | 1 / 5 | 1,000000 | 0,600000 | 0,600000 |

O último 1,0 é **um único par de *N. unicornis*** contra cinco outros pares, sem confiabilidade de espécie. Na comparação de *Acanthurus*, são 6 espécies não brasileiras-alvo e só 4 têm mais de uma linha. As 13 colunas tiveram mediana maior para pares da mesma espécie (1,185489) que para pares de espécies diferentes (1,049363), mas **não podemos interpretá-las biologicamente** devido às escalas inconsistentes. Nos marcos, a ordenação dos pares do mesmo gênero é mais favorável (0,816275) que a de espécies congêneres (0,623669); mesmo com medição humana não há garantia de separação taxonômica. Resultados completos e denominadores: [JSON agregado](CORAL_MORPHOMETRY_PREFLIGHT_AGGREGATE.json).

**Decisão de engenharia:** não substituir os encoders/fatos de pigmentação por um motor de medidas de forma, nem usar 0,816 como '81,6% de identificação'. Não usar a coluna de 13 medidas para decidir o desempenho enquanto não houver esclarecimento da fonte. As medidas são uma possível evidência auxiliar anatômica para gênero e, se houver visibilidade, marcos podem complementar a comparação de espécie. A menor separação entre congêneres sugere que mesmo medidas humanas não eliminam a necessidade de caracteres distintivos de pigmentação, contexto e validação independente. Não escolher um limiar a partir destes dados, não acrescentar rótulos de treino e não trocar o piloto brasileiro. Nenhuma nova foto passou o gate; reforçar a coleta e a visibilidade dos caracteres continua necessário.

## Reexecução

O download público original do companion está vinculado pelo tutorial (não executar script R externo). Verifique o hash do ZIP e extraia **somente** o Rdata. Leitor opcional isolado `rdata==1.1.0`, `xarray==2026.12.0`; ambiente observado Python 3.12.16, NumPy 2.3.5, pandas 2.2.3. O leitor faz fallback documentado pelo seu aviso para as estruturas R de classes sem construtor; verificamos dimensões e alinhamento explicitamente, não executamos código R contido no arquivo.

```sh
PYTHONPATH=src python -m finder_audit.coral_morphometry_preflight \
  --rdata /caminho/CoralFishes.Rdata \
  --sha256 2f124aae9782d704862e16ac4edfc2bb6cab1f1d69340c133d32c21d4feeec00
PYTHONPATH=src:. python -m unittest discover -s tests -p test_coral_morphometry_preflight.py
```

Duas execuções iniciais reais produziram JSON byte a byte igual (SHA-256 `e4fdf372e05a459a75dac856ba3d0d2ec33045a15ead9dd0c9357620acadba49`). Após o alerta independente, duas reexecuções incluindo o novo gate produziram JSON idêntico `d6ad89a21e3bceccf3d79dcc1ab3d078f7a6f26d846db4bc6ee336d0208ec51b`; todos os resultados de distâncias iniciais permaneceram iguais. Os testes incluem invariância a translação/rotação/escala (não reflexão), empates, ausência de suporte, ordem das linhas, rejeição de duplicação e limite físico da razão CaudalFL, sem alteração dos dados. Não houve treino, nova avaliação visual, validação científica ou estimativa de acurácia para o Brasil.
