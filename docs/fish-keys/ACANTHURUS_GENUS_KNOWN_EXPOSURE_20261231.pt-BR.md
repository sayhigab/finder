# Verificação de exposição anterior no desenho externo por gênero

31/12/2026 UTC. O [desenho condicional anterior](ACANTHURUS_GENUS_GROUP_FEASIBILITY_20261231.pt-BR.md)
parecia viável por metadados, com margem estrutural de três observadores.
A hipótese dependia de verificar se esses observadores já tinham sido usados
em desenvolvimento. Em vez de aceitar o tamanho nominal da amostra,
recuperamos três arquivos privados congelados do ensaio Naso: 12 originais
Havaí, 23 prévias do lote quality-first, 12 prévias de congêneres/desconhecidos
e seis prévias do segundo lote size-first, total de 53 fotos/observações
realmente adquiridas. Contamos inclusive prévias rejeitadas, pois foram
vistas em desenvolvimento. Não abrimos novamente os pixels. Participantes
ou observadores não foram contatados.

`PYTHONPATH=src:. python -m experiments.rank_known_exposure_preflight --archives <diretório-privado>`
verifica as identidades dos arquivos e recupera apenas metadados JSON.
Os dois arquivos de negativos coincidiram com seus digests arquivados; a
versão 0 recuperada do lote quality-first recebeu pin de bytes. Confrontamos
planos congelados e recibos/mapas de prévias. A API pública iNaturalist
resolveu os 53 IDs de observação em duas ordens e tamanhos de lote distintos;
as fotografias declaradas nos arquivos pertencem às observações consultadas.
Identidades de observador são proxies atuais; se uma identidade antiga e uma
atual divergissem, ambas seriam excluídas. Uma URL antiga de formato não
reconhecido foi corroborada pela pertinência exata da foto à observação,
não por heurística de nome. Nenhum conteúdo individual, identificador,
localização, observador ou atribuição de vaga é publicado.

A exclusão é de **todo o observador** no desenho externo se apareceu em uma
foto anterior, inclusive se sua observação atual fosse de outro gênero.
Além disso, procura a identidade de observação/foto anterior no conjunto
prospectivo e estende a exclusão ao observador encontrado. Trata-se de uma
triagem conservadora de exposição conhecida; não prova que a pessoa, evento
ou foto sejam únicos, nem que não houve pré-treino ou exposição por outras
fontes. A lista de desenvolvimento Acanthurus e a separação de reservas
prospectivas de espécies ainda requerem auditoria própria.

## Primeira conclusão: a margem anterior não sobrevive

Na revisão preliminar das nove células do desenho anterior, os 53 registros
correspondiam a 53 observadores declarados. 29 aparecem no conjunto combinado
Havaí/GBR/Polinésia; restaram 76 proxies distintos. A melhor alternativa
anterior (Havaí18 + Polinésia2 de teste, GBR10 de calibração por gênero)
atingiu somente 72/90 vagas após essa exclusão. Não aumentamos o peso de
observações do mesmo observador, nem baixamos o critério retrospectivamente.
O desenho anterior deixou de ser candidato para seleção de amostras.

## Alternativas novas antes de qualquer pontuação

Consideramos três regiões nacionais com recifes do Indo-Pacífico, usando
IDs iNaturalist confirmados via API de lugares. Contagens preliminares de
observações nominais iguais em janela 2024–2026, research/wild e foto
individual BY/CC0, antes dos filtros estritos:

| Região | Acanthurus | Naso | Zebrasoma |
|---|---:|---:|---:|
| Japão (6737) | 27 | 9 | 10 |
| Filipinas (6873) | 74 | 52 | 27 |
| Indonésia (6966) | 353 | 181 | 124 |

A Indonésia foi escolhida como nova alternativa por maior suporte nominal
nas três classes, **não** por resultado de classificador. O teste prospectivo
continua sendo somente uma hipótese técnica de gênero externo da mesma
família; nenhuma substituição do objetivo Acanthurus brasileiro.

## Resultado com quatro regiões e exclusão conhecida

A leitura final às 21:48:13 UTC repetiu os metadados dos 12 estratos em duas
ordens completas, excluindo três IDs de foto compartilhados por observações
diferentes; nenhuma observação compartilhada entre regiões. A consulta
histórica também concordou nas duas ordens: 53 fotos presentes nas 53
observações, 53 proxies de observador, nenhuma divergência entre os IDs
anteriores disponíveis e atuais. Ao incluir a Indonésia, 33 grupos de
observador conhecidos foram excluídos globalmente. Contagens por região:

| Região | Proxies antes | Proxies após exclusão | Acanthurus / Naso / Zebrasoma restantes por gênero |
|---|---:|---:|---:|
| Havaí | 60 | 40 | 38 / 20 / 16 |
| GBR | 33 | 26 | 23 / 19 / 16 |
| Polinésia Francesa | 14 | 12 | 11 / 4 / 6 |
| Indonésia | 38 | 32 | 29 / 25 / 21 |

As contagens por gênero se sobrepõem; não se somam como indivíduos. A
Indonésia teve 348/176/119 observações estritas (469/229/137 ativos), mas
somente 35/31/25 proxies antes da exclusão. Os desenhos mantêm o mesmo
alvo estrutural de 30 vagas por gênero (20 teste, 10 calibração), sem
classificador ou amostra selecionada. Nas linhas, a região GBR fornece
calibração, salvo a alternativa GBR8 + Polinésia2 de calibração; as demais
vagas indicadas são teste. O emparelhamento exige um observador por vaga
em todo o desenho.

| Desenho (vagas por gênero) | Máximo antes / 90 | Máximo após / 90 | Folga após |
|---|---:|---:|---:|
| Havaí20, GBR10 | 90 | 66 | -24 |
| Havaí15 + Polinésia5, GBR10 | 89 | 76 | -14 |
| Havaí18 + Polinésia2, GBR10 | 90 | 72 | -18 |
| Indonésia20, GBR10 | 66 | 55 | -35 |
| Havaí10 + Indonésia10, GBR10 | 90 | 85 | -5 |
| Havaí8 + Indonésia10 + Polinésia2, GBR10 | 90 | 85 | -5 |
| Indonésia20, GBR8 + Polinésia2 | 68 | 61 | -29 |

**Decisão:** nenhum dos sete desenhos regionais permanece viável após
apenas a exclusão conhecida de Naso. O volume de fotos não compensa a
concentração em poucos observadores. Não baixar nem selecionar os casos
prospectivos, não reduzir o alvo como resposta ao resultado e não alegar
que 85 vagas são 85 casos independentes. Uma alternativa futura distinta,
sem reduzir o número de vagas, é comparar alocação estratificada com
calibração/teste em regiões compartilhadas mas observadores e eventos
completamente disjuntos, em vez de exigir generalização entre regiões. Ela
não mede generalização regional e precisa ser congelada antes de imagens;
a auditoria de exposições Acanthurus/Naso, licenças, indivíduos e reservas
permanece incompleta. Esta comparação não muda o piloto de espécies
brasileiras nem demonstra ≥80% top-1 em teste independente.

[Resultado agregado](ACANTHURUS_GENUS_KNOWN_EXPOSURE_AGGREGATE.json).

**Adendo 22:17 UTC:** [desenho misto após ampliar a exclusão de exposição conhecida](ACANTHURUS_GENUS_MIXED_CAPACITY_20261231.pt-BR.md) recupera estruturalmente 90/90 vagas com mínimo de uma vaga por região/gênero/papel e folga de dois, sem demonstrar independência. A exposição antiga de 18 fotos Naso ainda exige recuperação conservadora; não houve seleção.
