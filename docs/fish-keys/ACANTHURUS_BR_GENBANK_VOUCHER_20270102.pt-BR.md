# Acanthurus: rastreabilidade de imagens a partir de sequências moleculares

02/01/2027. A identificação molecular com voucher fotográfico
individual é uma alternativa à busca de imagens pelo nome e à
consulta de bancos genéricos de fotografias. Comparamos as três
rotas: literatura por espécie (identificação do nome, não do indivíduo
da foto), BOLD/GBIF (metadados de ocorrências e licenças, já auditados)
e busca de sequência molecular com origem e voucher explícitos.
Escolhemos a terceira para procurar uma ponte entre o material
biológico identificado e uma fotografia verificável. Não transformar
genomas ou sequências em exemplos de imagem.

## Publicação e arquivo de dados

[Alvarenga et al. 2024, BMC Genomics 25:215](https://doi.org/10.1186/s12864-024-10035-5)
descreve 70 genomas mitocondriais de teleósteos e amostras da RENIMP com
atribuição morfológica por especialistas; DNA proveniente de tecido
preservado ou arquivo de DNA. Fig. 1 mostra outras espécies, não
uma foto do exemplar de Acanthurus. A [versão Dryad](https://doi.org/10.5061/dryad.rr4xgxdg4)
(versão 275925, API de listagem de arquivos, 2 páginas, 144 itens)
tem 140 FASTQ e quatro arquivos de código/documentação (Python, R,
shell, Markdown), nenhum arquivo de fotografia declarado.
O par de FASTQ nominal de *bahianus* é uma amostra sequenciada em duas
leituras; não são dois peixes nem duas fotos. Não baixamos esses FASTQ.
O cruzamento por PubMed 38413941 com ELink nuccore retornou 120
registros de sequência, dois títulos de Acanthurus, correspondentes ao
GenBank original e ao RefSeq explicitamente derivado do mesmo registro.
O original público no NCBI e no ENA indica a mesma origem em Pernambuco,
coleta em 2009 e identificação nominal; não contém um voucher de museu
ou link a fotografia, e a coleta antecede a revisão discriminando
*tractus* (não inferir que o rótulo esteja errado nem que foi
revalidado pela fotografia). O artigo de 2024 é posterior à revisão.
Não somar o RefSeq como outra amostra.

## Consulta e escopo

[Plano prospectivo](ACANTHURUS_BR_GENBANK_VOUCHER_PLAN.txt) com
emendas documentadas antes da enumeração ampliada e da recuperação de
tamanho de resposta. [NCBI E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25499/)
ESearch nuccore por nome exato em Organism AND Brazil[All Fields]
e, independentemente, somente o nome exato. Limite de 500 por táxon;
todas as listas ficaram abaixo. EFetch GenBank XML de source:
consulta Brasil completa; consulta ampla em lotes de 35 com recorte
seq_start=1, seq_stop=1 após um lote completo superar o teto de 25 MB.
A comparação empírica dos cinco registros Brasil entre XML completo
e recorte mostrou mesmos cinco acessos, campos source e comentários.
Não se presume que um recorte de uma base contenha todos os campos
de source de uma montagem multiconteúdo. A contagem ampla se refere
às features source retornadas no primeiro ponto, não é um inventário
de todos os tecidos/vouchers. A seleção brasileira exige organismo
literal idêntico e country ou geo_loc_name explicitamente Brasil;
país ausente não é país estrangeiro. Não inferir origem por menção
ao Brasil em autores, título ou descrição.

## Resultado

| Táxon | Busca exata global | Brasil explícito (source) | País ausente | Outro país | Links de espécime em registros Brasil | Registros Brasil após alias RefSeq explícito |
|---|---:|---:|---:|---:|---:|---:|
| *bahianus* | 59 | 2 | 30 | 27 | 0 | 1 |
| *chirurgus* | 87 | 2 | 12 | 73 | 0 | 2 |
| *coeruleus* | 83 | 1 | 12 | 70 | 0 | 1 |
| Total | 229 | 5 | 54 | 170 | 0 | 4 |

Nenhum registro brasileiro adicional foi recuperado fora da consulta
com Brazil, incluindo os genomas e marcas moleculares; o levantamento
anterior era mais estreito por gene COI, agora verificamos todos os
registros nominais retornados pelo índice, com recorte controlado.
As duas sequências de *chirurgus* e uma de *coeruleus* registram
origem Bahia (2014–2015, conforme a auditoria anterior), mas nenhum
campo specimen_voucher, bio_material, culture_collection ou db_xref
BOLD. Um isolate é um identificador de amostra, não por si um voucher
catalogado. O número quatro após deduplicação explícita ainda não
certifica quatro indivíduos independentes.

Entre os 54 registros sem país há 20 com algum campo de vínculo
molecular (17/1/2 por espécie); são candidatos a investigação de
proveniência separada, não observações brasileiras. Entre registros
explicitamente de outros países, 96 têm vínculo (27/35/34).
Não admitir nenhum para validação brasileira com base nesses números.

[Código reprodutível](../../experiments/acanthurus_br_genbank_vouchers.py),
[agregado](ACANTHURUS_BR_GENBANK_VOUCHER_AGGREGATE.json). Cinco testes
sintéticos cobrem associação explícita, país, alias, completude e
exclusão de sequências. Nenhum pixel, sequência bruta ou identificador
individual de amostra publicado; nenhum treino ou acurácia visual.
