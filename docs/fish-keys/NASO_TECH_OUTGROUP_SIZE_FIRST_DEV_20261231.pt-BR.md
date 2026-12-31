# Naso técnico: controle de outro gênero, nova onda por tamanho do original

31/12/2026 UTC. Complemento separado da [primeira onda de negativos](NASO_TECH_NEGATIVE_CONTROLS_DEV_20261231.pt-BR.md).
Naquela onda, 0/6 prévias de *Acanthurus triostegus* e
*Zebrasoma flavescens* passaram; não substituímos esses seis resultados.
Para uma onda distinta, com as mesmas espécies fixadas antes dos pixels,
comparamos priorizar recência (rota anterior), priorizar tamanho do
original declarado, ou voltar à busca em catálogos de imagens (mais
restrição de licença e identidade). Escolhemos tamanho primeiro, sem
selecionar por desempenho ou alterar qualquer gate. A escolha foi
pré-fixada por menor lado do original em ordem decrescente, área e
data/ID como desempate. O filtro de licenças, consenso comunitário,
espécie e período é o mesmo; todos os créditos das duas ondas
anteriores (incluindo rejeitados) e do banco brasileiro foram excluídos
pelo nome normalizado, e os observadores da primeira onda negativa
também foram excluídos. Sem confirmação de identidade independente.

| Espécie de controle | Linhas fotográficas após filtros | Selecionadas |
|---|---:|---:|
| *A. triostegus* | 42 | 3 |
| *Z. flavescens* | 10 | 3 |

Duas leituras cegas concordaram em 1/6 prévias aceitáveis e 5/6 contextuais.
Uma foto apresentava foco único mas caixa abaixo de 5% em ambas as leituras
(aproximadamente 4,8–4,9%); não ampliamos artificialmente a caixa nem
alteramos o piso. A única aceita tinha rótulo comunitário *A. triostegus*,
foi baixada, e passou duas novas leituras cegas do original RGB 2048×1738.
IoU original 0,9786 e área da união 27,13%. Contra 144 imagens anteriores
(incluindo o banco brasileiro e a onda Naso anterior), 142 comparações
perceptuais RGB, zero igualdade exata e zero dHash/pHash ≤6. Não certifica
independência ou identidade. Não repor as cinco contextuais. Evitamos cinco
downloads originais nesta onda. A diferença 0/6 e 1/6 entre critérios de
seleção não comprova causalidade: as ondas têm fontes e imagens diferentes.

## Prova técnica de conjunto fechado

Mesma galeria congelada de cinco Naso (dois *N. lituratus*, três
*N. unicornis*), mesmas duas representações congeladas e os mesmos
métodos da primeira onda. Plano comportamental e seleção fixados antes
de qualquer score desta nova consulta. Execução CPU real offline:
não houve treino, nova galeria ou calibração.

| Método | Inteiro: acordo hipoteticamente aceito | Focal: acordo hipoteticamente aceito |
|---|---:|---:|
| Dois encoders, 1-NN | 1/1 | 1/1 |
| Dois encoders, centroide | 1/1 | 0/1 |
| Saída real com abstenção | 0/1 identificados | 0/1 identificados |

Todos os quatro rankings de quadro inteiro apontaram nominalmente
*N. lituratus* para o controle documentado de outro gênero. No focal,
1-NN ainda concordou; o centroide BioCLIP apontou *N. unicornis* enquanto
DINOv2 apontou *N. lituratus*. Nenhum desses nomes é o rótulo de fonte.
Com os dois congêneres da onda anterior, são três exemplos técnicos
distintos de concordância de quadro inteiro fora do conjunto de classes.
Não estimar taxa de falsa aceitação, generalizar a todos os gêneros ou
afirmar que o controle tem identidade independente certificada; a
amostra é pequena, não aleatória, por rótulo comunitário e não calibrada.
As saídas permaneceram **abstain**, sem confiança e sem espécie/rank
confirmado. O piloto brasileiro *Acanthurus* continua inalterado.
