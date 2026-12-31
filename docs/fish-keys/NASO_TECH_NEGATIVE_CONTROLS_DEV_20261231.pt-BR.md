# Naso técnico: controles negativos prospectivos fora da galeria

31/12/2026 UTC. Ensaio metodológico separado do piloto costeiro brasileiro
*Acanthurus*. A [prova Naso anterior](NASO_TECH_QUALITY_FIRST_DEV_20261231.pt-BR.md)
teve seis consultas de dois rótulos de fonte, sem negativos. A concordância
entre dois encoders congelados não demonstrava rejeição de desconhecidos.
A próxima prova precisa contrastar imagens reais fora dos dois nomes de
galeria, não repetir o mesmo conjunto positivo.

## Seleção anterior às imagens e scores

Três caminhos considerados: continuar a comparar os mesmos dois nomes
(sem testar rejeição), testar se concordância dos encoders seria um sinal
suficiente de aceitação em congêneres não representados, ou calibrar um
rejeitador com negativos e positivos independentes (ainda sem amostra
suficiente). Escolhemos o segundo apenas como teste técnico de uma hipótese
arriscada; não habilitamos rejeição calibrada ou classificação.

Quatro espécies predefinidas por proximidade taxonômica: *Naso brevirostris*
(219671), *N. vlamingii* (219672), *Acanthurus triostegus* (219630),
*Zebrasoma flavescens* (219683); nomes aceitos confirmados via
[WoRMS REST](https://www.marinespecies.org/rest/). As duas primeiras são
congêneres ausentes da galeria anterior, as outras duas são gêneros
diferentes de Acanthuridae. Nenhuma é alvo daquele contraste fechado.
[API iNaturalist](https://api.inaturalist.org/v1/observations), consulta
mundial por espécie desde 2024, research grade, não cativo, CC BY/CC0
individual, comunidade igual à espécie, pelo menos dois acordos e zero
desacordos registrados; menor lado original ≥800 px. A seleção é de
metadados recentes, não aleatória nem verificação de identidade independente.

| Espécie de controle | Total da API | Página consultada | Linhas fotográficas após filtros | Prévias escolhidas |
|---|---:|---:|---:|---:|
| *N. brevirostris* | 115 | 115 | 14 | 3 |
| *N. vlamingii* | 126 | 126 | 9 | 3 |
| *A. triostegus* | 406 | 200 | 46 | 3 |
| *Z. flavescens* | 78 | 78 | 15 | 3 |

A primeira pré-seleção só por metadados comparou indevidamente o texto
de atribuição que contém sufixo de licença aos nomes limpos dos créditos
históricos; seis coincidências de crédito passaram. Corrigimos a
normalização e repetimos a seleção **antes de abrir qualquer preview ou
executar encoder**. A lista final de 12 prévias tinha 12 créditos/observadores
distintos e nenhum crédito coincidente com a seleção Naso anterior ou o
banco brasileiro consultado, pelo nome normalizado; é um proxy, não prova
da independência de fotografias ou identidades. Onze CC BY, um CC0.
Critério de maior recência e desempate determinístico, máximo três fontes
por espécie, papel desafio de desenvolvimento permanentemente fora da
galeria, sem reposição após revisão.

## Triagem visual

Dois leitores cegos inspecionaram as 12 prévias licenciadas, usando o
critério focal anterior, sem acesso aos rótulos ou previsões. A aceitou
duas, B três; duas concordantes passaram também o gate de geometria
(IoU ≥70%, união ≥5%, mínimo 160×90). Nove concordaram como contexto e
uma discordância foi excluída. Foram adquiridos apenas os dois originais
aceitos (4.126.815 bytes, um CC BY e um CC0), evitando dez downloads de
original. Ambos eram de *N. brevirostris* segundo o metadado de fonte;
as outras três espécies não passaram a revisão de prévia e não foram
substituídas. Não extrapolar para as espécies ausentes.

Dois outros leitores cegos aceitaram os dois originais, RGB, quadro
2048×1535 e 2048×1536, um focal dominante inteiro, sem editorial aparente.
IoU de caixas 0,9795 e 0,9873; área união 19,12% e 12,85%.
Triagem digital contra 130 imagens anteriores (incluindo o banco de
*Acanthurus* e as prévias/originais Naso arquivados), excluindo do cálculo
perceptual os formatos não RGB, e comparação entre novos: 257 pares
perceptuais, zero dHash/pHash ≤6, zero igualdade por SHA. A ausência de
candidatos digitais não certifica captura ou identidade independentes.

Não é uma amostra para medir rejeição: só duas imagens nominais de um
congênere sobreviveram. A motivação é averiguar **se um método fechado pode
produzir concordância enganosa**, não estimar uma taxa populacional.
Todos os originais permaneceram privados e fora de galeria/treino/teste.
