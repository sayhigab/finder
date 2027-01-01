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

## Resultado dos encoders após congelar a seleção

Restauramos byte a byte as mesmas cinco referências antigas (dois
*N. lituratus*, três *N. unicornis*), nenhuma negativa na galeria. Plano
original SHA-256 `0da2f35a01a361321c6d40f18e57aad5a3ecf8e0d9f0ea59fdb593a3bb9e2e03`.
O novo plano experimental privado foi congelado antes de previews e
scores; as duas caixas aceitas e a lista de consultas foram fixadas antes
dos modelos. Os mesmos DINOv2 e BioCLIP congelados executaram localmente
em CPU, sem rede, e os mesmos dois métodos: 1-NN e centroide L2; vistas
inteira e focal. Não aprendemos limiar, não incluímos os nomes negativos
no espaço fechado e não selecionamos modelos pelos resultados.

| Método comparado | Inteiro: concordância errônea se aceita | Focal: concordância errônea se aceita |
|---|---:|---:|
| DINOv2 + BioCLIP 1-NN | 2/2 | 2/2 |
| DINOv2 + BioCLIP centroide | 2/2 | 1/2 |
| Abstenção explícita (saída experimental) | 0/2 identificados | 0/2 identificados |

Ambas as imagens do congênere não representado receberam nominalmente
*N. unicornis* dos quatro métodos de quadro inteiro. No recorte, só
um centroide DINOv2 apontou *N. lituratus*, ainda fora do rótulo de fonte.
O consenso fechado seria enganoso: dois encoders **podem concordar em
um nome errado quando o nome correto não está na galeria**. Não chamar
isso de taxa de falsa aceitação validada: os dois rótulos são de fonte
comunitária, amostra pequena, sem negativos de outros gêneros e sem
certificação independente. Toda saída experimental continua abstain,
sem nome identificado, sem confiança, sem treino. A próxima etapa é
obter controles adicionais realmente diversos e calibrar/avaliar
prospectivamente a rejeição com positivos independentes, não transformar
consenso em autorização para um nome. O contraste anterior positivo de
duas espécies permanece desenvolvimento, sem alegação de 80%.

### Seguimento: fonte institucional externa

[NOAA corl0234, Naso caesius](NASO_NOAA_CORL0234_CONTEXT_20270101.pt-BR.md)
é uma nova referência publicada de campo com licença individual CC BY
2.0, duas revisões cegas e identidade de espécie ainda nominal. Não
a incorporamos aos controles avaliados acima: as regiões diagnósticas
não são suficientemente resolvidas, e não há voucher ou individuação
do evento. Nenhuma nova pontuação ou estimativa de falsa aceitação.
