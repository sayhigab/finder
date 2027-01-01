# Mugil: teste reproduzível dos descritores publicados, não identificação

1/1/2027 UTC. Acanthurus continua o piloto costeiro aprovado; Mugil é
apenas contingência em pré-triagem. A [prospecção anterior](MUGIL_BR_FEASIBILITY_20261231.pt-BR.md)
mostrou escassez de grupos e um catálogo com numeração inconsistente.
A pergunta nova é se descritores geométricos publicados, semelhantes
aos que poderíamos usar no motor híbrido, são verificáveis e robustos.

## Três caminhos e decisão

1. Obter fotos de espécimes por acervo: o [lectótipo de M. curema](https://science.mnhn.fr/institution/mnhn/collection/ic/item/a-3638)
   da Bahia é um exemplo de ficha com identificação histórica, duas
   imagens declaradas e conservação em álcool; não é peixe vivo,
   dois indivíduos ou uma confirmação de permissão de cada imagem.
   O artigo de revisão de [Menezes et al. 2015](https://doi.org/10.11646/zootaxa.3918.1.1)
   possui registro de obra [restrito](https://zenodo.org/records/287820);
   consultas de metadados de figuras relativas ao artigo retornaram
   HTTP 403. Sem tentar contornar, sem obter figuras.
2. Aproveitar imagens naturais abertas: [Cantor 2021](https://zenodo.org/records/4751942)
   contém material de cardumes de M. liza de Laguna, SC, CC BY 4.0
   (versão 1: 126 vídeos e 500 quadros anotados para contagem).
   É sonar acústico de baixa resolução, anotação de pontos e
   partição aleatória de quadros, não fotos RGB diagnósticas nem
   uma avaliação de identificação entre congêneres. Não adquirir
   como substituto das modalidades aprovadas.
3. Testar de forma reproduzível a geometria publicada em
   [Silva et al. 2026](https://doi.org/10.18817/repesca.v17i1.4426).
   Escolhemos esta rota porque fornece medições concretas para verificar
   a implementação de matemática, sem novas imagens, custos ou mudança
   de gênero. Comparar valores em tabelas não valida o efeito biológico
   nem autoriza reproduzir o classificador conceitual dos autores.

## Duas leituras da fonte e rastreabilidade

Primeira leitura integral do [PDF publicado](https://www.ppg.revistas.uema.br/index.php/REPESCA/article/download/4426/3010/12618),
17(1):99–116, 10/01/2026, artigo CC BY 4.0. Segunda leitura independente
por outro leitor, diretamente das fontes, sem o relatório nem a
implementação. Confronto das leituras: concordam nos 12 valores de entrada,
oito índices calculáveis e quatro RE publicados, localização das tabelas,
atribuição das fotos, ausência de validação independente e conflito de
definições entre as tabelas. A leitura do original
[Santana et al. 2019](https://ppgecb.uema.br/wp-content/uploads/2019/07/Santana-et-al.-2019-An-Illustrated-Guide-To-Commercial-Teleost-Fishes-From-Upaon-A%C3%A7u-Island-S%C3%A3o-Lu%C3%ADs-Island2.pdf)
confirmou os créditos e a ressalva de direitos.

- Silva, p. 103, metodologia usa imagens de Santana (2019); p. 108,
  Tabela 2 credita expressamente a esse guia. Não há dataset
  de originais, vínculo a voucher/indivíduo, data de captura individual,
  identificador de evento, avaliação molecular ou N por classe
  explicitamente documentados. Há quatro linhas, **não quatro grupos
  independentes confirmados**. A função de classificação é conceitual;
  não há regra ajustada, limiares, pesos, conjunto de teste ou porcentagem
  de acerto. Não foram treinadas CNNs.
- Santana, folha de direitos (PDF p. 5), reserva direitos de reprodução.
  A licença do artigo de 2026 não certifica permissão de fotografia
  creditada ao livro. Não baixamos/extraímos as fotos.
- Santana, pp. 13–14, amostras mensais em 2015 e 2017 em feiras e portos
  de Upaon-Açu, transportadas em gelo, examinadas morfologicamente.
  Fotos laterais receberam fundo azul, ajuste de brilho/contraste quando
  necessário e escala pelo comprimento medido. Figuras 20–23, pp. 42–43,
  apresentam comprimentos totais de 26,5; 23; 23,5; 33,7 cm para
  curema, brevirostris, incilis e liza, respectivamente. O artigo
  não mapeia inequivocamente cada linha numérica a um exemplar/voucher.
  A edição de intensidade importa para uma métrica de textura.

## Experimento numérico

Recomputamos as tabelas 3–4 (pp. 108–109) com aritmética racional, a partir
dos valores publicados de quantidade de pixels de silhueta A, largura L
e altura H. Foram usados nomes separados para as definições, pois o
artigo troca símbolos entre Equações 4–5, Tabelas 1 e 8. As oito
recomputações coincidem com os valores publicados de duas casas decimais.

| Táxon nominal da fonte | Preenchimento A/(L·H) | Aspecto L/H | Área relativa A/L² |
|---|---:|---:|---:|
| *M. curema* | 0,682603 | 3,710145 | 0,183983 |
| *M. liza* | 0,658594 | 3,611111 | 0,182380 |
| *M. incilis* | 0,686716 | 4,462810 | 0,153875 |
| *M. brevirostris* | 0,607810 | 3,772727 | 0,161106 |

A ordem numérica do aspecto é incilis > brevirostris > curema > liza,
enquanto a interpretação qualitativa da Tabela 8 (p. 111) não é
compatível com essa ordem. A outra definição de área relativa dessa
tabela também não sustenta o contraste curema baixo/liza alto entre
as linhas. RE é descrito pela Eq. 6 como complemento da variação de
brilho, mas sem fixar estatística, escala, normalização ou região
de análise; além disso, a discussão alterna homogeneidade e padrões
longitudinais. Não reconstituímos RE nem tratamos essa ambiguidade
como ausência/presença de escamas. Nenhum dos valores é importado
como limite diagnóstico ou dado de treinamento.

A avaliação de sensibilidade usa dois contrafactuais pré-especificados
de razão de escalas horizontal/vertical independentes por linha,
±2% e ±5%. Em transformação ideal contínua, preenchimento mantém-se,
aspecto multiplica pela razão de escalas, e área relativa divide
pela razão. Para redimensionamento isotrópico todos permanecem iguais.
O teste indica intersecção dos intervalos de aspecto em 2/6 pares
a ±2% (brevirostris/curema, curema/liza) e 3/6 pares a ±5%
(inclui brevirostris/liza). Esses intervalos são **hipóteses
matemáticas**, não erros de fotografia medidos, IC ou inferência
sobre variabilidade biológica. Não aplicar a limiares de espécies.

## Reuso no Finder

O módulo pequeno `silhouette_measurement` valida quantidade inteira
positiva de pixels que não pode ultrapassar a caixa e distingue campos
de medida. A caixa focal, por si só, não fornece área de silhueta;
são necessários máscara confiável, imagem calibrada para a razão de
eixos e controle de pose/visibilidade. A [experiência de marcos
de Acanthurus](ACANTHURUS_BR_LANDMARK_DEV_20261231.pt-BR.md) já
demonstrou que duas caixas concordantes não garantem pontos anatômicos
observáveis. A próxima comparação técnica útil é verificar contornos
com máscaras reais ou revisadas duplamente, com controles de condição,
não ajustar uma regra a quatro linhas retrospectivas.

```bash
PYTHONPATH=src:. python -m experiments.mugil_published_geometry_replay
PYTHONPATH=src:. python -m unittest discover -s tests -p test_silhouette_measurement.py -v
```

Veja o [JSON agregado reproduzível](MUGIL_PUBLISHED_MORPHOMETRY_DEV_AGGREGATE.json).
Saída de desenvolvimento: `abstain`, identificação e confiança nulas.
Nenhum original adquirido, nenhum peso, classificador ou métrica
independente; não substitui o piloto Acanthurus.

**Aplicação posterior em Acanthurus:** a [comparação de silhueta em duas
fotos controladas e contenção em 14 fotos naturais](ACANTHURUS_CONTROLLED_SILHOUETTE_20270101.pt-BR.md)
verificou contornos com dois leitores e constatou falha de transferência
da segmentação simples para o campo. Sem classificação.
