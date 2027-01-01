# Naso — quatro fotografias de acervo recuperadas e triagem lateral real

1/1/2027 UTC. **Ensaio de aquisição e qualidade de desenvolvimento**.
O gênero Naso é o banco técnico previamente aprovado, não substitui
Acanthurus, piloto da costa brasileira. Nenhuma imagem é de teste
independente, nem foi usada para treino ou inferência de espécie.

## Escolha da fonte

A [tentativa anterior](SOURCE_PHOTO_CONTROLLED_LATERAL_DEV_20261231.pt-BR.md)
de separar marcadores por caixas e máscaras precisas rejeitou os dois
exemplares aparentemente íntegros. Não reduzimos a margem de segurança.
Comparamos três rotas: (1) catálogo ANFC/Fishmap, com direitos NC-SA
explicitamente auditados no [pré-voo suplementar](NASO_STAGE1_SUPPLEMENTAL_PREFLIGHT.pt-BR.md);
(2) Ifremer/SEANOE, DOI [10.17882/86537](https://doi.org/10.17882/86537),
com três fotos individuais atribuídas ao acervo nos registros Commons
[87346](https://commons.wikimedia.org/wiki/File:Nason_(Naso_elegans)_(Ifremer_00761-87346).jpg),
[87347](https://commons.wikimedia.org/wiki/File:Nason_(Naso_hexacanthus)_(Ifremer_00761-87347).jpg) e
[87348](https://commons.wikimedia.org/wiki/File:Nason_(Naso_tuberosus)_(Ifremer_00761-87348).jpg),
sem confirmação direta da página do proprietário (87347 HTTP 503);
(3) fotografias de lotes vinculadas a vouchers e publicadas pelo próprio
SAIAB via GBIF, com licença individual CC BY 4.0, créditos e arquivos
de mídia diretamente disponíveis no acervo. As três prévias Ifremer
vistas têm perfil lateral, fundo branco sem marcadores inequívocos, mas
sem vínculo individual de voucher ou data de captura demonstrado; não
foram baixadas para a coleção. Escolhemos (3) para confirmar o caminho
original neste ciclo, em vez de multiplicar recortes ou atribuir direitos
de uma coleção a todos os objetos.

[Consulta GBIF do publicador SAIAB](https://api.gbif.org/v1/occurrence/search?taxonKey=2379541&basisOfRecord=PRESERVED_SPECIMEN&mediaType=StillImage&datasetKey=1aaec653-c71c-4695-9b6e-0e26214dd817&limit=100)
(HTTP 200) reproduziu 34 registros, 35 mídias; 32 registros com espécie
nominal. Essa é a mesma fonte documental catalogada no
[pré-voo inicial](NASO_STAGE1_METADATA_PREFLIGHT.pt-BR.md), não um novo
dataset. A diferença real desta vez: recuperação dos **arquivos da
instituição**, não somente contagem de registros. A consulta separada
das três espécies prioritárias brasileiras (chaves GBIF 5209181,
5209174 e 5209188, mesmo dataset/origem e filtro de espécime com mídia)
retornou 0, 0 e 0 registros. Não é ausência biológica nem uma solução
para o piloto brasileiro.

Primeiro escolhemos uma foto com declaração de indivíduo no objeto de
mídia, crédito e data de coleta/identificação. O arquivo foi recuperado,
mas havia fixadores e marcadores no próprio animal. Em seguida, três
fotos com lote de um exemplar, autores creditados e campanhas de datas
distintas foram escolhidas pela procedência, sem observar pixels
previamente ou comparar scores. Dois registros históricos não informam
identificador individual do táxon e não substituem revisão atual.
As consultas não autorizam inferir independência entre indivíduos,
campanhas ou instituições.

## Custódia e fonte por fotografia

Os quatro arquivos JPEG fornecidos pelo servidor do SAIAB retornaram
HTTP 200, sem tentar recuperar páginas restritas. A licença da mídia
é explicitamente `http://creativecommons.org/licenses/by/4.0/` nos
quatro objetos do dataset; os registros atribuem os direitos ao SAIAB.
Os créditos abaixo são os declarados pelo publicador. O original de
câmera/negativo e condição de preservação no momento do disparo não
foram comprovados. Arquivos e manifesto de atribuição foram conservados
privadamente; não redistribuímos pixels no Git.

| Registro GBIF, nome nominal | Crédito | Coleta do lote | Dimensão JPEG / bytes | Triagem |
|---|---|---|---:|---|
| [1230324786](https://www.gbif.org/occurrence/1230324786), N. brevirostris | M. Mwale / SAIAB | 23/9/2007, Tanzânia | 1405 × 957 / 208467 | Rejeição: condição discordante, alfinetes e marcador sobre/ao redor do animal |
| [1230332982](https://www.gbif.org/occurrence/1230332982), N. tuberosus | P.C. Heemstra / SAIAB | 17/10/2001, Maurício | 600 × 400 / 19369 | Rejeição: condição incerta, objeto sob o corpo e reflexos |
| [1230342573](https://www.gbif.org/occurrence/1230342573), N. lituratus | Robin E. Stobbs / SAIAB | abr/1979, África do Sul | 600 × 400 / 50347 | Aceita apenas na geometria; rótulo histórico em quarentena |
| [1230366707](https://www.gbif.org/occurrence/1230366707), N. hexacanthus | P.C. Heemstra / SAIAB | 27/10/1986, Comores | 600 × 365 / 67839 | Aceita apenas na geometria; identidade/condição de captura pendentes |

No primeiro registro, a descrição de mídia vincula explicitamente uma
foto a um identificador de indivíduo e existe etiqueta correspondente no
quadro, mas o lote contém dois exemplares. Contamos uma imagem, não dois
indivíduos. O terceiro registro tem rótulo de 1979, anterior ao conceito
moderno que separa N. elegans de N. lituratus; a distribuição aceita
atual de [N. elegans](https://researcharchive.calacademy.org/research/ichthyology/catalog/fishcatget.asp?spid=20056)
inclui a África oriental e KwaZulu-Natal, enquanto
[N. lituratus](https://researcharchive.calacademy.org/research/ichthyology/catalog/fishcatget.asp?family=Acanthuridae&tbl=species)
é dado para o leste do Índico, oeste/centro do Pacífico e Clipperton. A fotografia tem
caracteres de cor compatíveis com o motivo da dúvida, não uma
redeterminação de espécime. Não relabelar nem usar esse exemplar como
verdade de espécie até uma confirmação independente adequada; também
não converter outras identificações históricas em rótulos modernos
somente pelo nome normalizado.

## Resultado executado no gate existente

As quatro prévias PNG RGB, com dimensão máxima 1000 pixels e sem
metadados de arquivo, foram ordenadas pelo SHA-256 dos JPEGs e nomeadas
por quatro códigos sem identidade de espécie ou fonte. Dois leitores
independentes receberam apenas as prévias, forneceram caixas, ambiente,
condição, posição, localização dos possíveis marcadores e observações,
sem acesso ao mapeamento ou à declaração um do outro. Ambos observaram
ambiente controlado, foco inequívoco e vista lateral nas quatro.
Houve discordância ou incerteza sobre integridade nos outros
dois casos; o gate original sem alteração de limiares bloqueou-os
pela primeira condição aplicável. O artefato de seleção não garante
ausência absoluta de marcadores ou condição fresca; nem atesta direitos,
taxonomia ou independência. A recuperação dos JPEGs ocorreu **antes** e
fora do gate; o flag `original_acquisition_performed=false` do agregado
descreve somente a execução offline desse comando.

- 4 fotografias recuperadas do servidor institucional (346022 bytes).
- 4 prévias revisadas por dois leitores, 2 passaram a triagem geométrica
  (ausência de marcadores visíveis nos dois leitores), 2 permaneceram
  contexto por integridade incerta ou discordante.
- Dos dois aceitos geometricamente, um está retido por conflito
  taxonômico histórico; o outro é um candidato de inspeção de morfologia
  externa, ainda sem verificação do rótulo e condição fotográfica.
- **0 novas imagens liberadas para classificador ou teste independente.
  Nenhum treino, score ou estimativa de acurácia.**

Manifesto privado SHA-256
`7299e2a6cb4b02521d4c4d7c0ddb254a66366598835b19d179990fcb4a5f5a4b`;
seleção SHA-256
`16dbd2e5e5ecaee228f843c39992bdd0e7c318b76219266285b0cd5ff0e1678a`.
[Agregado da execução real](NASO_SAIAB_CONTROLLED_PREVIEWS_DEV_AGGREGATE.json).
Os JPEGs, recortes de prévia, registros por ativo e declarações
separadas foram preservados em arquivo privado, conferido byte a byte.

## Decisão

A fonte SAIAB é uma nova rota de recuperação de pixels **realmente
executada**, complementando a colaboração FDA, não um novo split
certificado. Não há justificativa para relaxar o gate, nem para expandir
o benchmark de espécie com essas quatro imagens. O ganho metodológico
é estabelecer, com exemplos reais positivos e negativos, que
fotografias sem marcadores de outro acervo podem atravessar a triagem
sem alteração do algoritmo. A etapa seguinte útil para Naso é localizar
origem/identificação de exemplares atuais com fotos de qualidade,
evitando repetir lotes e fontes e mantendo condição do animal separada.
A insuficiência do material brasileiro permanece; não substituímos
Acanthurus pelo gênero técnico.

**Seguimento (mesma data UTC):** [segunda onda SAIAB](NASO_SAIAB_WAVE2_CONTROLLED_20270101.pt-BR.md),
quatro JPEGs adicionais e uma nova aprovação geométrica, agora com nome
de identificador taxonômico atribuído no acervo. Não é liberação de
classificador ou teste independente.
