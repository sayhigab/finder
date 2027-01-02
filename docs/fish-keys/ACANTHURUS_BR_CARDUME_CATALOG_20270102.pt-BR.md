# CARDUME: acervos brasileiros e confronto de registros do MNRJ

**02/01/2027 UTC.** Triagem documental de disponibilidade, sem fotografias,
rótulos de treino, contato externo ou revisão taxonômica dos espécimes.

## Via nova: fonte institucional antes do agregador

A [Sociedade Brasileira de Ictiologia](https://www.sbi.bio.br/cardume/)
publica a versão de dezembro de 2026 do diretório CARDUME, atualizada pelos
curadores. O texto remete a Birindelli et al. (2025), DOI
[10.1093/biolinnean/blaf088](https://doi.org/10.1093/biolinnean/blaf088).
A interface viva apresenta 81 coleções, 25 UFs, 9.301.181 exemplares,
975.360 lotes, 2.768 lotes de tipos primários e 37 coleções com dados
on-line (46% arredondados). São números de cobertura de coleções, não
de fotos. A publicação original tinha 74 coleções; não confundir as versões.
O mecanismo de consulta lista GBIF, speciesLink, SiBBr, e eventualmente
busca própria. A ficha do acervo da UNIVALI em Balneário Piçarras foi revista
em 27/11/2026, apresenta 8.480 lotes e não exibe o selo de consulta on-line.
Não inferir falta de fotos ou disponibilidade de cada alvo a partir disso.

Triagem dos links de 18 das 37 fichas com consulta, selecionadas pelo
interesse em acervos de regiões costeiras, sem excluir acervos internos:
CIUFES, CIUFPB, ColBIO, CZDP-Pisces, DZSJRP, IctioPk, LEP-UFRRJ, MBML,
MCP, MHNCI, MNRJ, MPEG, MZFS, MZUSP, NPM, UESPIPHB, UFRGS e ZUEC.
A maioria encaminha aos agregadores já pesquisados e/ou a páginas
institucionais informativas. Destacam-se:
- [MNRJ, busca própria](https://cristianomoreira.pythonanywhere.com/):
  catálogo de lotes pesquisável e exportável, ligação indicada pelo CARDUME,
  consultado diretamente conforme abaixo.
- [CIUFPB, Dataverse](https://doi.org/10.48472/DATAPB/QL6VGJ):
  metadados públicos da API 200, versão 2.6, publicada em 24/03/2026,
  dois CSVs de 2024 e 2025, nenhum arquivo de imagem no pacote; licença
  declarada CC BY-NC-SA 4.0. Não baixar as tabelas para formar corpus.
- UFRGS: a ligação à busca própria no CARDUME aponta ao login do Specify.
  Nenhuma tentativa de autenticação. CIUFES continua como pista de galeria,
  já auditada [anteriormente](ACANTHURUS_BR_COLLECTION_METADATA.pt-BR.md).
  A amostra de fichas não é um levantamento completo das 81 coleções.

## Museu Nacional: três consultas e comparação

Na busca própria do [Museu Nacional](https://cristianomoreira.pythonanywhere.com/),
a consulta textual `Acanthurus` retornou 75 lotes, abaixo do limite
informado de 300 por exportação. As exportações CSV e Darwin Core
independentes de formato têm exatamente os mesmos 75 identificadores e
nomes/países concordantes; todas as linhas pertencem ao gênero textual
Acanthurus, não uma seleção de registros de outros gêneros. A lista contém
24 bahianus, 26 chirurgus, 11 coeruleus, 7 sp., 5 hepatus, 1 chirurgos
e 1 triostegus. 67 linhas dizem Brasil, 7 não têm país, 1 Austrália.
Não corrigir os nomes históricos, incompletos ou discrepantes automaticamente.
A segunda busca dirigida a `Teuthis` retornou 7 lotes, 6 bahianus e 1
hepatus; 3 dos 6 bahianus declaram Brasil.

O GBIF foi consultado por três chaves taxonômicas fixas, dataset
[cb692845-d58d-4171-a544-bfbf6d93f1da](https://www.gbif.org/dataset/cb692845-d58d-4171-a544-bfbf6d93f1da),
país BR, PRESERVED_SPECIMEN e limite 300. Os resultados são completos em
uma página para cada espécie (18/13/6), sem mídia. O vínculo de catálogo
é específico à coleção MNRJ de ictiologia, explicitamente indicada nos
dois portais, com códigos de coleção Ichthyology e MNRJ_Ictiologia;
não se aplica a outras coleções nem usa correspondência de sufixo genérica.
As discrepâncias não constituem autorização para alterar as identificações.

| Alvo | Lotes BR, literal na fonte direta | Registros BR GBIF | Identificador + literal + país concordantes | Correspondência sob sinônimo histórico | Divergência literal | Lotes BR literais locais fora da consulta GBIF |
|---|---:|---:|---:|---:|---:|---:|
| bahianus | 22 | 18 | 15 | 3 | 0 | 7 |
| chirurgus | 24 | 13 | 12 | 0 | 1 | 12 |
| coeruleus | 11 | 6 | 6 | 0 | 0 | 5 |
| Total | 57 | 37 | 33 | 3 | 1 | 24 |

A busca pelo sinônimo histórico recuperou os três identificadores
que a busca textual por Acanthurus não mostrava. A divergência de
chirurgus é grafia `chirurgos` no portal direto: não promover a registro
validado por comparação numérica. Assim, os 37 identificadores GBIF
foram encontrados em uma das duas consultas diretas, mas 4 não têm nome
literal concordante com o rótulo moderno. A diferença de 24 se refere
à cobertura entre consultas e não certifica nova amostra, material
existente atualmente, espécie correta, fotografia ou indivíduo distinto.
Não somar 57 + 37 lotes.

| Alvo | Lotes BR com contagem álcool positiva | Soma campo álcool | Soma campo esqueleto | Ano informado (lotes) | Faixa de anos |
|---|---:|---:|---:|---:|---|
| bahianus | 22 | 50 | 0 | 16 | 1944–2013 |
| chirurgus | 23 | 89 | 1 | 16 | 1958–2023 |
| coeruleus | 11 | 17 | 0 | 9 | 1944–2002 |

A interface de detalhe de um lote chirurgus assinalava esqueleto/material
taxidermizado, confirmando que contagem de espécime não significa corpo
fresco lateral. Não há coluna de mídia em nenhum dos dois formatos,
nem menções a foto/imagem/URL nos campos de notas dos 57 alvos BR.
A ficha amostral não mostrou foto nem licenciamento; o GBIF tampouco.
Nenhum dos anos informados dos alvos é 2024+. Não presumir que os lotes
sem ano sejam recentes. Esta é uma auditoria de presença documental no
catálogo, não prova de que o acervo não possui fotos em outros sistemas.

## Comparação e próximos passos

1. **Busca direta de instituição:** prioridade para confirmar disponibilidade
   de mídia e identificar cobertura/nomes que agregadores não mostram.
   Aumentou o alcance documental em 24 lotes, sem achar fotos.
2. **Agregador:** barato para comparar cobertura global, mas nomes corrigidos
   no backbone e omissões de registros exigem verificação da fonte.
3. **Fotos públicas avulsas e relatórios:** úteis apenas após licenciamento,
   ligação de identidade e evento. EcoRegistros tem fotos nominais brasileiras
   mas proíbe reprodução sem autorização do autor ([termos, item 7](https://www.ecoregistros.org/site/terminosycondiciones.php)).
   O [relatório regional IUCN de 2026](https://ecoevorxiv.org/repository/view/15667/)
   DOI 10.32942/X2X984 mostra uma foto rotulada chirurgus na figura 6,
   mas CC BY-NC 4.0; os dados são censos de programas, não catálogo individual
   de imagens permissivas. O [Reef Fish ID Tools de Tübingen](https://uni-tuebingen.de/es/251585)
   declara CC BY-NC para suas imagens Indo-Pacíficas, 7.836 imagens de 1.057
   espécies em Sulawesi (edição 05/04/2026); não é coorte brasileira.
   Nenhuma destas fontes foi baixada como banco de imagens.

Decisão: manter a rota de consulta direta para outros bancos originais
quando houver portal público e licença de mídia verificável. Não pedir
material a terceiros nem reduzir critérios; **zero fotos ou grupos
novos elegíveis para o piloto Acanthurus**. Dados de identidade e
captura reais continuam indispensáveis. O resultado não mede classificação.

Reproduzir localmente com os sete arquivos originais, sem colocar dados
de coletores, coordenadas, catálogos ou CSVs no Git. Os hashes e tamanhos
estão em `experiments/cardume_catalog_preflight/plan.json`; executar
`python -m experiments.cardume_catalog_preflight.screen DIRETORIO`.
O resultado contém exclusivamente estatísticas agregadas e permite
distinguir correspondência histórica, discrepância, cobertura e ausência
de campos de mídia.
