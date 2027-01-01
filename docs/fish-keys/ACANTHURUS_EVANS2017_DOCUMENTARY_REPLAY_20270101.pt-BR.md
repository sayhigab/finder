# Acanthurus chirurgus — caso merístico real submetido ao comparador documental

1/1/2027 UTC. A base taxonômica não deve excluir uma espécie com
base em um caráter incompatível com uma amostra publicada. O problema
é demonstrado por uma nova [leitura dupla do exemplar de Malta,
Evans et al. (2017)](reports/SUP-ACANTHURUS-EVANS2017-MALTA-CASE.pt-BR.md),
cuja contagem de cinco espinhos anais foi observada em um jovem
identificado pelos autores como A. chirurgus. Não transformamos essa
exceção em regra típica.

## Comparação de caminhos para o problema atual

- Continuar buscando mídia de observações em campo: uma consulta já
  explorada, incluindo vídeo de recifes, não sustentou novos grupos
  brasileiros. Não repetir contagens ou downloads sem sinal novo.
- Vincular a foto lateral a um espécime molecular recente:
  [Nature Communications 2026](https://www.nature.com/articles/s41467-026-73110-3)
  e [NCBI BioSample SAMN55282821](https://www.ncbi.nlm.nih.gov/biosample/SAMN55282821)
  documentam SIO 24-10, A. chirurgus de janeiro de 2023 nos EUA,
  material muscular para genoma. A instituição esclarece que
  [o número SIO identifica evento de coleta, não necessariamente um
  espécime único](https://scripps.ucsd.edu/marine-vertebrate-collection/special-collections);
  busca específica de número + taxon no GBIF retornou zero, catálogo
  direto HTTP 503, metadados Figshare HTTP 403. Sem presumir ausência
  de foto ou tentar contornar a restrição. Não baixamos genoma.
- Vincular a imagem de literatura a espécime medido e examinar o
  comportamento da nossa comparação documental: Evans e coautores
  publicaram foto lateral de um exemplar com medidas, estado de
  preservação e discrepância merística. Atribuição individual
  presente, licença específica da mídia não confirmada; escolhemos
  registrar **fatos de caso sem adquirir a foto** e verificar se
  a discrepância pode alterar as comparações ou promover indevidamente
  um relato isolado. Não alegar que isso cria um banco de treino.

A foto em campo de Langeneck et al. 2015 (Elba, DOI
[10.12681/mms.1239](https://doi.org/10.12681/mms.1239)) é outro exemplo
de identificação publicada, mas a [política do periódico](https://ejournals.epublishing.ekt.gr/index.php/hcmr-med-mar-sc/about/submissions)
declara licença não comercial; não adquirir para a coleção. A
telemetria de 25 A. chirurgus de Arraial do Cabo de 2024,
[EBI 2025](https://2025.sinageo.org.br/artigo/visualizar/119992) e
[ITRS 2025](https://itrs-home.org/habitat-use-by-herbivorous-fish-and-sea-turtles-using-acoustic-telemetry.html),
relata animais marcados e vídeo-transectos para habitat, não 25
fotos com identificação individual e licença. Sem somar as duas
publicações como coortes independentes.

## Replay real da base de conhecimento

A base anterior possuía um fato admissível de três espinhos da anal
para A. chirurgus, oriundo de cinco espécimes de Miller & Jorgenson
(1973), examinados radiograficamente e com anomalias excluídas.
Esse escopo está expresso na própria linha existente de
KEY-1091. Também possuía 21–23 raios moles da anal e 23–24 da dorsal.
Não os alteramos para ajustar ao exemplar novo.

Antes de adicionar sete fatos de contexto, pinamos o corpus ordenado
e o ledger. Após a inclusão, com o mesmo ledger, requisições por
caráter e modalidade confirmaram que os registros admissíveis nas
cinco consultas comparadas são exatamente iguais (inclusive conteúdo,
linhas de origem e digest de cada arquivo). Houve incremento das
exclusões explícitas, não ampliação de diagnósticos. Os sete fatos
ficaram fora de inferência. O corpus cresceu de 45.588 a 45.595
linhas, não de sete indivíduos ou sete imagens.

Reproduzimos com os módulos existentes `taxonomic_context.query` e
`taxonomic_compare.compare`, usando os três valores da contagem
publicada como observações documentais e estado de exame de espécime.
Também fizemos um contrafactual de modalidade: o mesmo número declarado
numa fotografia lateral com nadadeira estendida, **não uma contagem
obtida daquela foto**. Esse contrafactual não afirma que a foto
publicada permite contar elementos ou que os procedimentos são
equivalentes.

| Caráter, valor do caso | Exame de espécime (realmente publicado) | Contrafactual lateral em relação ao único registro anterior |
|---|---|---|
| Espinhos anais: 5 | 0 registros comparáveis admissíveis | fora do valor 3 |
| Raios moles anais: 21 | 0 registros comparáveis admissíveis | dentro de 21–23 |
| Raios moles dorsais: 25 | 0 registros comparáveis admissíveis | fora de 23–24 |

São relações literais do comparador, não aceitação/rejeição do
nome: todas resultaram `taxonomic_inference_performed=false` e
nenhuma identidade do exemplar foi verificada pelo Finder. Quesitos
inusuais e ausência de registro não equivalem a ausência de traço.
Nada foi ajustado no motor para fazer o caso passar. O
[agregado](ACANTHURUS_EVANS2017_DOCUMENTARY_REPLAY_DEV_AGGREGATE.json)
registra os pins e relações. A referência antiga e o caso anômalo
permanecem separados sem misturar condições, modalidades, amostras
ou licenças.

**Resultado:** novo caso de variabilidade real, comparador preserva
a distinção entre discrepância documental e identificação de espécie.
Nenhum pixel adquirido, nenhum treino/teste independente ou score de
acurácia; não confundir este replay com desempenho de um modelo visual.
