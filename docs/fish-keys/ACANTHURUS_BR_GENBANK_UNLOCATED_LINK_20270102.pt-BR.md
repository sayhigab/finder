# Acanthurus: crosswalk de vouchers moleculares sem país

02/01/2027. Continuação da [auditoria GenBank](ACANTHURUS_BR_GENBANK_VOUCHER_20270102.pt-BR.md)
dos 20 registros que possuíam algum identificador de espécime, mas não
país no source retornado. [Plano](ACANTHURUS_BR_GENBANK_UNLOCATED_LINK_PLAN.txt)
congelado antes da nova consulta, SHA-256
8aae72c9c200977e5521ac0a296b03728738b0bdd6d4372992cef5e0430107d2.
Repetimos a busca global exata e o recorte de source de uma base,
confirmando os 17/1/2 registros sem país com links. Todos têm
specimen_voucher; nenhum tem cross-reference BOLD nessa amostra.
Agrupando pelo valor literal do voucher, **20 sequências vêm de
somente cinco identificadores documentais**, não 20 indivíduos.

## Verificação pública de origem

A [API GBIF de ocorrências](https://api.gbif.org/v1/occurrence/search)
foi consultada por instituição e catálogo exatos, e por catálogo
e nome científico como checagem suplementar. Números numéricos com
zeros à esquerda também pesquisados sem zeros, preservando a
distinção de coleções. Não tratar coincidência numérica como
correspondência automática.

| Táxon nominal | Grupo documental | Sequências | Resultado de proveniência |
|---|---|---:|---|
| *bahianus* | ANSP | 1 | Catálogo numérico literal na coleção de peixes, Bahamas; nome no registro GBIF só Acanthuridae; zero mídia. Segundo resultado com mesmo número é ave, excluída. |
| *bahianus* | KU:IT | 6 | Literal com zeros não retornou; forma numérica na coleção de tecidos KUIT, registro nominal de *bahianus* em Belize, mídia declarada PDF, não foto confirmada. |
| *bahianus* | YFTC | 10 | GBIF não retornou correspondência literal; catálogo LUX Yale respondeu HTTP202 sem corpo, não interpretar como zero. |
| *chirurgus* | USNM:FISH | 1 | GBIF não retornou correspondência literal; BioSample vinculado ao voucher exato declara Atlântico/EUA e coleta de 2024. |
| *coeruleus* | IRGN | 2 | Mesmo voucher em dois registros, BioSample repete identificador, não informa país; GBIF zero na consulta literal. Sem confirmação de origem. |

A denominação KU:IT (coleção de tecidos de ictiologia) foi conferida
no [dicionário NCBI](https://www.ncbi.nlm.nih.gov/IEB/ToolBox/CPP_DOC/lxr/source/src/objects/seqfeat/institution_codes.inc)
e na [coleção KU](https://biodiversity.ku.edu/ichthyology/fish-tissue-collection).
O resultado KUIT normalizado é uma correspondência documental
compatível, não uma identidade individual biologicamente validada.
A instituição ANSP aparece como voucher em tabela científica de
[filogenia de acantomorfos](https://www.faircloth-lab.org/assets/pdf/ghezelayagh-et-al-2022-nature-ecol-evol.pdf),
mas o registro de peixes no GBIF está identificado apenas em família.
BioSample repete o voucher ANSP e tecido muscular, sem localização;
região das Bahamas no catálogo não é classificação moderna confirmada
de *bahianus*. Não forçar reidentificação para *tractus*.
A [coleção ictiológica de Yale](https://peabody.yale.edu/explore/collections/ichthyology)
declara abrigar a Yale Fish Tissue Collection. Seu
[endpoint LUX de pesquisa](https://github.com/project-lux/lux-middletier/blob/main/docs/api-endpoints.md)
por identifier ou name retornou 202 sem corpo. A falta de resposta
não prova ausência. NCBI BioSample, consultado via
[E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25499/), retornou
os três registros que tinham xref explícito nos seis acessos
representativos: confirmou identificação do voucher em todos, um
país explicitamente EUA (USNM) e dois sem país (ANSP/IRGN).
O grupo IRGN inclui um registro de WGS e outro cujo título de
referência menciona cloroplasto para o peixe: metadata atípico,
sem avaliação da sequência; não usá-lo como confirmação taxonômica.

## Decisão

Três grupos têm evidência documental de local fora do Brasil
(o de Bahamas apenas em família, o de Belize com normalização de
número e o dos EUA com voucher explícito em BioSample). Dois grupos
permanecem sem país confirmado. Zero candidato brasileiro adicional,
zero foto vinculada com licença individual, nenhum espécime
independente certificado. A vantagem desta rota foi recuperar
proveniência e detectar relações muitos-para-um, não gerar positivos.
Os 20 registros não podem ser somados ao conjunto visual. Sem
publicação de números de voucher, IDs, coordenadas ou mídia; não
houve download de fotos nem treinamento.
