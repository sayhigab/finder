# Acervos abertos podem conter nomes históricos: Naturalis e Openverse

31/12/2026 UTC. Buscamos fontes alternativas de fotos de *A. bahianus*
por nome científico, sem depender de autorização individual de pesquisadores.
No [Openverse](https://api.openverse.org/v1/), consulta exata pelo nome e
licenças BY/CC0/domínio público, cinco páginas de até vinte, retornaram 89
IDs únicos de 93 resultados anunciados. Os 36 resultados Europeana
apontavam para o acervo Naturalis, não para 36 peixes independentes. Muitas
outras ocorrências eram espelhos Flickr/Wikimedia/iNaturalist ou fotografias
com nomes históricos de animais das Bahamas/Caribe. A licença de um índice
não autentica o rótulo nem substitui a licença do ativo original.

Consultamos diretamente as APIs oficiais de
[espécimes](https://docs.biodiversitydata.nl/en/latest/doc-spec-services/specimen/)
e [multimídia](https://docs.biodiversitydata.nl/en/latest/doc-spec-services/multimedia/),
campos `identifications.defaultClassification.genus=Acanthurus` e
`identifications.defaultClassification.specificEpithet=bahianus`, com retorno
completo de metadados (95 registros de espécime, 204 registros de multimídia).
A união por `associatedSpecimenReference` e o campo de país do registro
original identificaram 201 itens de mídia associados a espécimes: 197 com
coleta declarada nas antigas Antilhas Holandesas e quatro nas Índias Ocidentais.
Todos esses itens declaram CC0 1.0, mas nenhum corresponde a exemplar
brasileiro. Os três outros itens associados ao táxon remetem a imagens do
Caribe, inclusive Saba Bank; uma licença BY sem versão explícita, uma CC0,
uma NC-ND. O material Saba Bank usa o conceito anterior à revisão.

A revisão de [Bernal e Rocha, 2011](https://mapress.com/zt/article/view/zootaxa.2905.1.5)
separa *A. tractus* de *A. bahianus* no Atlântico ocidental. O nome antigo
em um acervo sério não é validação do conceito atual. Não admitimos esses
201 itens como fotos de *bahianus* e tampouco os renomeamos automaticamente
para *tractus* com base apenas na região. Não abrir os pixels dessa fila
como corpus sem identificação moderna verificável; licença permissiva
não autoriza misturar conceitos taxonômicos. Também não são fotos de
peixe vivo natural e não devem entrar no banco dessa modalidade.

Para as outras duas espécies, o índice oficial trouxe três itens de
*chirurgus* e dez de *coeruleus*, associados ao registro caribenho de táxon
(em vez de voucher individual). Alguns declaram CC BY sem indicar a versão;
a página de termos fotográficos não estava acessível. Os CC0 de Saba Bank
já remetem à fonte de imagens controladas avaliada anteriormente. Não houve
nova admissão, cópia de fotos ou solicitação de licença. Externalizar esse
problema em novos e-mails não resolve a distinção dos conceitos.

O [agregado](ACANTHURUS_BR_NATURALIS_PREFLIGHT_AGGREGATE.json) é apenas a
proveniência da decisão: seguir com imagens individuais comprováveis,
combinar revisão moderna + licença por arquivo + modalidade + qualidade,
e não inflar a coleção a partir de buscas nominalmente corretas.
