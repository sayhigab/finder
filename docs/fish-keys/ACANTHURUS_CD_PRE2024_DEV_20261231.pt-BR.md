# Acanthurus chirurgus e A. coeruleus — busca histórica brasileira de desenvolvimento

31/12/2026 UTC. Continuação da coleção histórica de *A. bahianus*, sem
alterar as classes nem consumir observações recentes de potencial teste.
Nesta rodada, comparamos três caminhos para enriquecer a documentação
visual das duas outras espécies costeiras aprovadas:

1. [Langeneck et al. 2015, DOI 10.12681/mms.1239](https://doi.org/10.12681/mms.1239):
   registro científico de *A. chirurgus* observado no Mediterrâneo, de
   provável origem introduzida. O texto e PDF oficiais retornaram 403;
   Crossref confirma artigo e DOI, mas não declara licença. Não copiar
   figura de espelho nem presumir direito; não é registro brasileiro.
2. [Coleman et al. 2004, NOAA 13168](https://repository.library.noaa.gov/view/noaa/13168):
   PDF original (SHA-256 `d11bf55fb1c8861fa214941b1e5e8c5b41cbc2f5d5621a9f1b9b6dd236e50914`)
   coincide com o digest oficial. O atlas lista duas imagens de doctorfish
   na página PDF 76 (750×466 e 1120×798 pixels, objetos JPEG). A folha
   de abertura do atlas informa Florida Middle Grounds, maio de 2003,
   salvo indicações em contrário. Métodos descrevem SCUBA e ROV, imagens
   discretas da equipe de mergulho; a página não especifica fotógrafo,
   sessão, indivíduo ou modalidade de câmera por foto. Metadado NOAA
   marca documento domínio público, mas a equipe inclui instituições
   estaduais, universitárias e federais: não inferir automaticamente
   direitos por imagem a partir da licença do documento. Nenhum recorte
   foi extraído ou incluído no banco. Referência externa, não brasileira.
3. iNaturalist BR, período anterior a 2024, com checagem do GBIF por mídia:
   **escolhida** porque já permite identificar arquivos originais, autoria
   e licença individuais sem contato ou consumo de observações recentes.
   Selecionamos por observador, não por volume de fotografias, para reduzir
   redundância; não equivale a independência biológica.

## Seleção e revisão de mídia

Consultas exatas [*A. chirurgus*](https://api.inaturalist.org/v1/observations?taxon_id=121195&place_id=6878&quality_grade=research&captive=false&photo_license=cc0%2Ccc-by&per_page=100&d2=2023-12-31)
e [*A. coeruleus*](https://api.inaturalist.org/v1/observations?taxon_id=121196&place_id=6878&quality_grade=research&captive=false&photo_license=cc0%2Ccc-by&per_page=100&d2=2023-12-31).
Retornaram 14/15 observações e 15/23 fotos nominais BY/CC0,
respectivamente. Exigimos taxon e comunidade exatos, research, não cativa,
zero desacordo, foto atribuída e ≥400 px em cada eixo. Excluímos três
observações conhecidas por espécie. Restaram 11/12 observações com
candidatos; oito proxies observador-dia por espécie. Por observação,
resolvemos maior área original com desempate por menor ID; depois
escolhemos a maior área por observador e espécie. Antes de abrir os pixels,
foram congeladas quatro fotos de *chirurgus* e três de *coeruleus*, seis
observadores no conjunto e sete proxies observador-dia. O banco operacional
e seis ligações Commons→iNat comprovadas foram usados na triagem de origem;
nenhum dos sete coincidiu. O novo CLI de procedência reproduziu essa
triagem posteriormente, sem conferir independência.

Os sete objetos GBIF correspondem ao objeto de mídia iNaturalist, país BR,
nome nominal e licença CC BY 4.0, com criador declarado. Conferência
[GBIF](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7)
confirma a declaração de direitos/origem do espelho, não uma segunda
identificação especialista. Sete JPEGs originais obtidos, dimensões e hashes
conferidos. Em cada um, 206 comparações de vistas (inteiro/espelho) contra
84 originais da coleção operacional, 14 recortes focais congelados e cinco
originais históricos de *bahianus*. Um original sob retenção de direitos só
teve o digest comparado, sem decodificação. Nenhum SHA-256 idêntico e nenhum
pHash/dHash de 64 bits ≤8. Entre as sete novas fotos, 21 pares de originais,
84 pares de vistas sem candidato no limiar. O resultado não demonstra
independência, ausência de cópias transformadas ou de exposição no pré-treino.

Uma revisão visual AI-assisted, não cega nem independente, encontrou:

- Duas fotos com indivíduo focal principalmente lateral, uma *chirurgus*
  nominal com barras e margens contrastantes, outra *coeruleus* nominal
  azul com uma pequena oclusão ventral. São prioridades de revisão futura,
  não rótulos biológicos autenticados.
- Duas fotos focais oblíquas com pouca visibilidade de caracteres, uma
  frontal parcialmente escondida por algas, uma cena com múltiplos peixes
  e identidade focal indeterminada, e uma vista de cima/refração de baixa
  definição com posição de câmera incerta.

As sete imagens foram preservadas em satélite privado separado com registro,
atribuição, declaração de direitos, seleção congelada, revisão e digests.
Restauro integral verificado. Mantemos 85 originais operacionais e 14
referências da galeria; as cinco históricas de *bahianus* e as sete novas
não são 12 amostras independentes nem elegíveis para treino. Não foi aberto
nenhum pixel de observação recente, nenhuma foto entrou na galeria,
calibração ou teste, e a meta 80% top-1 continua não demonstrada.
[Resultado agregado reproduzível](ACANTHURUS_CD_PRE2024_DEV_AGGREGATE.json).
