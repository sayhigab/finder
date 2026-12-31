# Viabilidade de uma identificação parcial no nível de gênero

31/12/2026 UTC. O objetivo já aprovado de identificar as espécies brasileiras
de *Acanthurus* com teste independente continua inalterado. A falta de
exemplos adequados de *A. bahianus* não justifica declarar desempenho a
partir de uma lista fechada. O usuário também quer reconhecer o rank
mais específico que a evidência sustenta, sem forçar a espécie.

## Três caminhos

1. Continuar somente na coleta de fotos de cada espécie, sem nenhum novo
   rank enquanto a validação de espécie não for possível. É importante,
   mas não investiga a utilidade de uma identificação parcial.
2. Usar o [contraste nominal de 127 gêneros](ACANTHURUS_BR_BROAD_GENUS_DEV_20261231.pt-BR.md)
   e o banco que já foi visto. É rápido e executável, mas o conjunto
   não é independente; a coincidência do gênero não pode ser promovida
   a identificação validada.
3. Investigar uma coorte prospectiva separada, destinada exclusivamente
   ao rank de gênero/rejeição de alternativas. Começar por metadados
   e grupos, antes de abrir qualquer foto recente. É o caminho escolhido
   para esta etapa, além de preservar a busca de espécie. Não reutilizar
   o futuro conjunto independente de espécies para desenvolver a regra
   de gênero; manter a exposição separada. Um exame de viabilidade não
   constitui uma partição pronta nem autorização de treino.

A pergunta aqui é quantitativa: existem observações suficientes e
observadores distintos para planejar um ensaio posteriormente? Não é
uma medida de capacidade visual do modelo. Não mudar os pisos do
[piloto brasileiro de espécie](ACANTHURUS_BR_INTAKE_GATE.pt-BR.md).

## Estratos fixados antes da consulta detalhada

| Estrato | Gênero | iNaturalist taxon ID | WoRMS AphiaID | Família aceita |
|---|---|---:|---:|---|
| Brasil | Acanthurus | 55382 | 125908 | Acanthuridae |
| Brasil | Abudefduf | 48312 | 126044 | Pomacentridae |
| Brasil | Stegastes | 49306 | 203822 | Pomacentridae |
| Brasil | Chaetodon | 47317 | 125954 | Chaetodontidae |
| Brasil | Pomacanthus | 49258 | 159286 | Pomacanthidae |
| Havaí (controle externo) | Acanthurus | 55382 | 125908 | Acanthuridae |
| Havaí (controle externo) | Naso | 52453 | 205230 | Acanthuridae |
| Havaí (controle externo) | Zebrasoma | 49642 | 204630 | Acanthuridae |

Os gêneros brasileiros de contraste combinam grupos de peixes recifais
presentes nas investigações anteriores, inclusive famílias de peixes
lateralmente comprimidos. Havaí é um estrato separado para contraste
mais difícil entre gêneros da **mesma família**, evitando comparar
*Acanthurus* apenas a famílias diferentes. Não se afirma ocorrência
brasileira de *Naso* ou *Zebrasoma*, e nenhum desses gêneros substitui
o piloto Acanthurus aprovado. Não usar localização como diagnóstico rígido.
No Brasil, a célula-alvo inclui somente os três nomes de espécie já
aprovados (*bahianus*, *chirurgus*, *coeruleus*).

IDs taxonômicos iNaturalist investigados por nome exato e rank ativo;
IDs/famílias WoRMS conferidos por
[`AphiaRecordsByName`](https://www.marinespecies.org/rest/), `like=false`,
`marine_only=true`, `status=accepted`, valid AphiaID idêntico,
`isMarine=1`. Atribuição: WoRMS Editorial Board (2026),
[DOI 10.14284/170](https://doi.org/10.14284/170). A conferência do gênero
não confirma o rótulo de cada espécie/foto.

## Critério de metadados e política conservadora de grupos

[API iNaturalist v1](https://api.inaturalist.org/v1/docs/), `observations`,
`quality_grade=research`, `captive=false`, `photo_license=cc-by,cc0`,
`d1=2024-01-01`, `d2=2026-12-31`; `place_id=6878` Brasil e
`place_id=11` Hawaii, US. Escopo apenas de metadados. Até 600 linhas
por célula, paginar completamente em ordem ID ascendente 100/descendente
50 e exigir igualdade da projeção necessária, sem misturar respostas
instáveis. Nenhum dado individual é persistido ou publicado.

A triagem estrita considera somente espécie ativa com nome nominal no
gênero exato, ancestral iNaturalist coerente, táxon comunitário exatamente
igual e nenhum desacordo declarado; pesquisa/wild não cativo, dia,
observador e região disponíveis. Na foto, exigir ID do ativo em URL CDN
reconhecida, CC BY/CC0 individual declarado, crédito, flag de ocultação
false e flags vazias, dimensão original declarada de no mínimo 400 px
em cada lado e dentro do limite de pixels. Observações com um ID de
foto compartilhado por observações distintas, ou uma observação em duas
células, são conservadoramente excluídas. Não abrir pixels, não contar
uma foto como observação adicional. Identificadores de usuários são
somente proxies numéricos transitórios usados para agrupar, e a
corroboração de outros identificadores comunitários não prova expertise.

A unidade de planejamento conservadora é um **observador distinto** por
slot, nunca um ID de foto. Computar observadores e proxies observador-dia
por célula e o máximo de slots atribuíveis sem reutilizar um observador
em nenhuma célula (matching bipartido). Dois cenários ilustrativos:
20 slots por célula para um futuro teste, ou 30 slots (10 calibração
e 20 teste). Estes números são apenas teste de capacidade estrutural
mais conservador de grupos de observadores: não são uma nova meta
de acurácia ou demonstração de independência científica. Uma falha no
matching não prova que não haja mais capturas com documentação suficiente;
um sucesso não prova boa identificação, licenças, visibilidade, ausência
de duplicatas ou grupos de evento/sítio/coorte independentes.

## Resultado real, sem abrir fotos

| Célula | Observações nominais | Observações após triagem | Mídias com metadados estritos | Observadores | Proxies observador-dia |
|---|---:|---:|---:|---:|---:|
| Brasil / Acanthurus | 65 | 59 | 96 | 11 | 27 |
| Brasil / Abudefduf | 89 | 86 | 136 | 33 | 59 |
| Brasil / Stegastes | 86 | 83 | 164 | 21 | 40 |
| Brasil / Chaetodon | 23 | 22 | 33 | 10 | 17 |
| Brasil / Pomacanthus | 25 | 24 | 29 | 10 | 15 |
| Havaí / Acanthurus | 480 | 437 | 565 | 51 | 160 |
| Havaí / Naso | 158 | 142 | 184 | 35 | 90 |
| Havaí / Zebrasoma | 110 | 100 | 138 | 31 | 55 |

No Brasil, as 59 observações-alvo são 7 de *A. bahianus*, 30 de
*A. chirurgus* e 22 de *A. coeruleus*. Três IDs de foto repetidos em
observações distintas foram excluídos na triagem global. Nenhum ID de
observação apareceu em mais de uma célula.

| Atribuição de slots, sem reutilizar observador | 20 por célula | 30 por célula |
|---|---:|---:|
| Brasil separado (5 gêneros) | 40/100 | 40/150 |
| Havaí separado (3 gêneros) | 60/60 | 60/90 |
| Conjunto das oito células | 100/160 | 100/240 |

A soma de observações brasileiras não resolve o problema: sob a política
conservadora de um observador por slot, *Acanthurus* tem apenas 11,
mesmo juntando as espécies. Os 27 proxies observador-dia não são 27
eventos independentes comprovados. No Havaí, a possibilidade estrutural
de 20 slots por célula existe, **sem margem de um único observador** para
exclusões por exposição prévia, direitos, duplicata, modalidade ou
identidade. Não há capacidade de 30 por célula sob esta política. O
conjunto dos estudos de gênero não pode tomar parte do teste de espécies
do Finder, nem da reserva Naso. Não abrir esses pixels antes do desenho
independente e da separação da exposição.

Conferência WoRMS adicional dos 33 nomes nominais de espécie presentes
nas observações estritas: 31 nomes corresponderam a uma única espécie
marinha aceita de mesmo nome; `Acanthurus sandvicensis`
(AphiaID 1043087) retorna uma representação alternativa com ID aceito
219630, *A. triostegus*, e `Naso brevirostris` retorna dois registros,
um aceito (219671) e outro não aceito (367724) que remete ao mesmo
aceito. São divergências de autoridade no nível de espécie, mantendo
o mesmo gênero. Preservamos o nome iNaturalist de origem nas contagens,
sem transferir as 164 observações de `sandvicensis` como validação de
*triostegus*, nem criar nova classe a partir de ID não aceito. O
reconhecimento científico do indivíduo continua não comprovado.

As duas ordens de consulta foram reconciliadas em cada uma de duas
execuções completas; a última contagem deduplicou os usuários atuais
que corroboram o nome e acrescentou o matching por estrato. Todas as
contagens anteriores foram reproduzidas exatamente. O cálculo não
publica a atribuição individual dos slots, não monta seleção privada
e não é um algoritmo de divisão em treino/teste já aprovado.

## Decisão prática

A coorte brasileira de gênero ainda é insuficiente sob a política
conservadora; não usar a escassez de espécie para afirmar um gênero
validado. O contraste havaiano permite estudar uma alternativa **técnica**
de teste, mas não é ainda uma coorte defensável: a capacidade teórica está
exatamente no limite e não há calibração separada, revisão de identidade,
evento/sítio/coorte, conferência de licença por ativo, exclusão integral de
exposição, deduplicação de pixels, focal ou condição natural subaquática.

A próxima decisão deve comparar uma coorte extra de contraste Acanthuridae
com origem documentada e margem de exclusão, uma seleção binária
Acanthurus versus controles previamente definidos (mantendo métricas
separadas para os gêneros difíceis) e uma calibração por dados históricos
de procedência diferente. Não reduzir o suporte apenas para gerar uma
taxa de acerto. O trabalho brasileiro continua prioritário, e mesmo um
eventual acerto de gênero não conta para a meta de espécie independente.

[Agregado](ACANTHURUS_GENUS_GROUP_FEASIBILITY_AGGREGATE.json) e
[script](../../experiments/inat_rank_group_preflight.py), versão final
SHA-256 `6c49c5007c412ae7ca560e7927149f31fd5ca16be2f05b0582ef0ab0fd55338e`.
Reexecutar a consulta pública opcionalmente com `--verbose`, que exibe
somente os nomes das células e contagens agregadas; dados vivos podem
mudar no futuro:

```sh
PYTHONPATH=src:. python -m experiments.inat_rank_group_preflight --verbose
```

Quatro testes sintéticos cobrem paginação e ordem, rejeições estritas,
identificador repetido, grupo/ID de foto compartilhado e solução de
matching em vez de uma alocação gulosa. Nenhuma imagem foi baixada,
nenhum observador contatado, nenhum treinamento realizado e nenhuma
identificação ou taxa de desempenho medida.
