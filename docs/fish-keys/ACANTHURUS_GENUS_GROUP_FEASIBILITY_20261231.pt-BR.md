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
[script da execução inicial](https://github.com/sayhigab/finder/blob/2a824bbdf8a126372fa6068f5d744ac7978bbacc/experiments/inat_rank_group_preflight.py), versão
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

## Rota alternativa de calibração externa — comparação de metadados

Sem usar o desempenho de modelos, comparamos os três gêneros da mesma
família em outros recortes marinhos: Grande Barreira de Coral (place
131021, Great Barrier Reef World Heritage Site), Polinésia Francesa
(6748) e Queensland (7308). Os últimos dois são alternativas, não
adicionados ao Havaí por simples soma. Counts nominais com os mesmos
filtros de pesquisa/corte/licença:

| Recorte | Acanthurus | Naso | Zebrasoma |
|---|---:|---:|---:|
| Grande Barreira de Coral | 101 | 73 | 54 |
| Polinésia Francesa | 111 | 30 | 37 |
| Queensland | 64 | 18 | 13 |

Queensland não necessariamente inclui as observações offshore; não
somar Queensland com a Grande Barreira sem resolver aliases. Polinésia
Francesa tem pouco suporte nominal em Naso; Queensland em Naso e
Zebrasoma. A Grande Barreira tem maior margem nominal para os três
gêneros, por isso executamos nela a mesma triagem de grupos, sem
olhar nenhuma foto. Páginas em ordens opostas e tamanhos 100/50
concordaram:

| Gênero GBR | Observações estritas | Mídias declaradas | Observadores | Proxies observador-dia |
|---|---:|---:|---:|---:|
| Acanthurus | 98 | 148 | 28 | 53 |
| Naso | 68 | 113 | 25 | 34 |
| Zebrasoma | 53 | 71 | 19 | 25 |

O mesmo teste de capacidade com um observador por slot encontra
33/60 (20 por célula) ou 33/90 (30 por célula); não é uma coorte
de teste completa. Porém, sob essa política conservadora, as contagens
já implicam capacidade teórica de 10 slots por gênero para uma
calibração **separada**: cada conjunto tem ao menos 10 observadores,
cada par tem união de ao menos 25, e os três têm 33 em conjunto.
Essa consequência do critério de matching usa somente as cardinalidades,
não seleciona dados nem comprova a qualidade da calibração. O possível
teste havaiano continua sem margem de exclusão e a interseção de
observadores/procedência entre GBR e Havaí não foi verificada. Não
somar as capacidades ou abrir imagens para ensaio sem separação de
exposição; ambas as regiões são apenas técnicas, não validação brasileira.

[Agregado GBR](ACANTHURUS_GENUS_GROUP_GBR_FEASIBILITY_AGGREGATE.json).
O mesmo procedimento é reproduzível com
`python -m experiments.inat_rank_group_preflight --region-set gbr --verbose`
na raiz do repositório com `PYTHONPATH=src:.`; a nova opção só fixa
a lista alternativa de três células, sem alterar filtros ou algoritmo.
O [script atualizado](../../experiments/inat_rank_group_preflight.py)
tem SHA-256 `d66c991949b6e373ae42471e38c85c19a03510188f88168ff1c94b674ba1ae77`;
teste sintético adicional cobre as três células fixas da opção GBR.

## Cronologia dos encoders exatos e corte de campo

A revisão atual de BioCLIP tem data de 26/02/2026, porém isso não significa
treino naquele ano. A API oficial do Hugging Face mostra que o arquivo
`open_clip_pytorch_model.bin` com **exatamente o SHA-256 pinado**
`e380384f0c30d425d8c6c40f24471f9dd497fbdfa734a89c461a94aee95f0ef4`
e 598.599.013 bytes já está presente na
[revisão de 28/11/2023](https://huggingface.co/imageomics/bioclip/tree/a14378a4117a27bb592ce902ee9158361654ac2d)
e na [revisão MIT de 07/12/2023](https://huggingface.co/imageomics/bioclip/tree/484209d8e97a4b0bc850392a7b69043022b80d0a).
O upload anterior de 19/10/2023 tem bytes e SHA diferentes e não foi
tratado como a mesma versão. DINOv2-small, SHA
`ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`,
88.249.960 bytes, já consta na
[revisão de 06/09/2023](https://huggingface.co/facebook/dinov2-small/tree/ed25f3a31f01632728cabb09d1542f84ab7b0056).
A existência pública dos **bytes de peso** em 2023 sustenta investigar
fotos com data de captura a partir de 2024 sem depender da data do
README. Não confirma que a data comunitária é autêntica, que não existe
cópia anterior/digitalmente relacionada, que não houve exposição durante
o desenvolvimento, ou que os dados satisfaçam a independência do
protocolo. Continuam indispensáveis conferência de originais e
proveniência, deduplicação e separação de grupos.

## Verificar uma margem em conjunto, sem consumir imagens

31/12/2026 21:29 UTC. A hipótese de GBR apenas para calibração e Havaí
apenas para teste tinha 90 vagas estruturais e nenhuma margem no Havaí.
Também não sabíamos se observadores se repetiam entre regiões. A próxima
comparação usou a Polinésia Francesa (iNaturalist place 6748), já examinada
nominalmente como alternativa de região recifal externa, sem escolher por
escore de modelo. A comparação é para estudo técnico de **gênero** entre
Acanthurus, Naso e Zebrasoma da mesma família, nunca um substituto para o
piloto de espécies brasileiras.

O comando `PYTHONPATH=src:. python -m experiments.rank_joint_strata_preflight`
consulta metadados completos dos nove estratos duas vezes, em ordens e
paginação independentes, com os mesmos filtros prospectivos. As duas ordens
concordaram. Nenhuma foto foi selecionada ou aberta. Excluímos observações
que compartilham uma mídia com outra observação (dois IDs de foto no
conjunto, nenhum ID de observação compartilhado entre estratos). Os grupos
são proxies de observador, não garantias de identidade/independência biológica.

| Região | Observadores distintos globais na região | Acanthurus (obs / observadores) | Naso (obs / observadores) | Zebrasoma (obs / observadores) |
|---|---:|---:|---:|---:|
| Havaí | 60 | 437 / 51 | 142 / 35 | 100 / 31 |
| Grande Barreira de Corais | 33 | 98 / 28 | 68 / 25 | 53 / 19 |
| Polinésia Francesa | 14 | 90 / 13 | 21 / 6 | 28 / 8 |

O conjunto possui 105 observadores distintos, dois compartilhados entre
Havaí e Polinésia Francesa, nenhum entre GBR e as outras. Uma pessoa pode
preencher, no máximo, uma vaga no conjunto inteiro, ainda que tenha
observações em gêneros/regiões distintos. Atribuímos vagas por emparelhamento
bipartido e conferimos a condição de Hall em todos os subconjuntos de
estratos. A menor folga é a quantidade de vizinhos distintos menos vagas no
subconjunto mais restrito; folga de 3 significa que até três exclusões
arbitrárias de observadores preservam a existência de uma atribuição
**estrutural**, não que todos os seus eventos sejam cientificamente válidos.
Nenhum ID de observador ou atribuição individual é publicado.

| Desenho (vagas por gênero) | Vagas possíveis / necessárias | Menor folga |
|---|---:|---:|
| Havaí 20 teste, GBR 10 calibração | 90 / 90 | 0 |
| Havaí 15 + Polinésia 5 teste, GBR 10 calibração | 89 / 90 | -1 |
| Havaí 18 + Polinésia 2 teste, GBR 10 calibração | 90 / 90 | 3 |

**Decisão condicionada:** o terceiro desenho é a melhor estrutura dentre os
três comparados, por menor fragilidade a exclusões (não por acerto de
modelo). Ele não fornece uma comparação estatística entre as regiões de
teste: dois slots por gênero na Polinésia são apenas margem adicional. O
próximo filtro é verificar a exposição prévia das fontes e grupos, licença
individual, identidade, modalidade, data de captura e evento; qualquer
redução que inviabilize as vagas exige outra investigação, não relaxamento
retroativo. A região não deve ser atributo de entrada da classificação.
Não se sobrepõe deliberadamente às reservas de espécie de Acanthurus/Naso;
exclusão exata de toda exposição anterior ainda precisa ser comprovada
antes de fixar amostras. Nenhuma escolha individual, split, treino ou
calibração foi executada. A meta de ≥80% top-1 em espécies com teste
independente continua não demonstrada.

[Resultado agregado dos três desenhos](ACANTHURUS_GENUS_GROUP_JOINT_FEASIBILITY_AGGREGATE.json).

**Adendo 21:48 UTC:** a exclusão de 53 observadores de desenvolvimento previamente expostos mostrou que nenhum dos três desenhos anteriores continua viável. As alternativas incluindo Indonésia também não atingem 90 vagas após a exclusão. Ver [auditoria de exposição conhecida e nova comparação](ACANTHURUS_GENUS_KNOWN_EXPOSURE_20261231.pt-BR.md), antes de qualquer seleção de imagens.
