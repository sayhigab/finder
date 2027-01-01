# Naso — um holótipo pode aparecer em mais de um número de catálogo

01/01/2027 UTC. Bancada técnica Naso anteriormente aprovada, separada
de Acanthurus da costa brasileira. Nenhum exemplar novo de foto elegível,
treino, classe, split ou teste independente. O objetivo desta etapa é
evitar que uma vinculação explícita de coleção se transforme em apoio
estatístico duplicado.

## Alternativas e diligência de origem

1. Fotos NHMUK: dez candidatos fora de páginas de registros de acesso,
   com crédito de mídia a James Maclaine, mas rótulos históricos e
   determinação individual em geral ausente. Duas URLs individuais
   fixadas antes da leitura visual retornaram HTTP 403. Não insistimos.
2. UCMP: o registro [787036554](https://www.gbif.org/occurrence/787036554)
   de *N. brevirostris* explicita preparação esquelética. Não adquiri-lo
   como fotografia externa de peixe.
3. [MNHN — coleção de ictiologia](https://doi.org/10.15468/tm7whu):
   o próprio publicador permite localizar fotografias de material-tipo,
   mas há diferença entre integridade do rótulo taxonômico, condição
   fotográfica e unidade de coleção. Esta foi a fonte escolhida para
   cruzamento real de metadados, ligação e tentativa seletiva de mídia.

Duas leituras independentes consultaram as fichas MNHN e ocorrências
GBIF de cada registro. Não se presumiu independência a partir de
`individualCount=1` ou da existência de números de catálogo distintos.

| Registro do acervo | Conceito nomenclatural e preparação | Mídias declaradas |
|---|---|---:|
| [MNHN-IC-A-7487](https://science.mnhn.fr/institution/mnhn/collection/ic/item/a-7487?listCount=18415&listIndex=365), [GBIF](https://www.gbif.org/occurrence/583664991) | Holótipo de *Naseus brachycentron* Valenciennes, 1835; montagem seca, coleta em 1825, Indonésia. | 2 |
| [MNHN-IC-A-7764](https://science.mnhn.fr/institution/mnhn/collection/ic/item/a-7764?listCount=7210&listIndex=66), [GBIF](https://www.gbif.org/occurrence/583641835) | Holótipo de *Naseus tuberosus* na ficha (Lacépède, 1802) e síntipo de *Naso tuber* (Valenciennes, 1835); preparação marcada como herbário, coleta em 1770 nas Maurícias; revisão de Johnson 2002. | 1 |
| [MNHN-IC-2009-0140](https://science.mnhn.fr/institution/mnhn/collection/ic/item/2009-0140?listIndex=230), [GBIF](https://www.gbif.org/occurrence/583641833) | A ficha declara que foi extraído de A-7764, mesma preparação e origem, com registro de não localizado em 2017. Também consta como holótipo. | 0 |

Os dois registros de *tuberosus* permanecem ligados conservadoramente;
a ficha não determina se a extração foi parte de um espécime ou um
espécime de um lote histórico. Não afirmar que a mesma entidade física
foi comprovada, nem tratá-los como dois indivíduos estatisticamente
independentes. O GBIF mostra contagem individual de 1 em cada voucher
e `isInCluster=false`, mas não resolve a vinculação textual da coleção.

A autoridade de *Naso tuberosus* no
[WoRMS 219675](https://www.marinespecies.org/rest/AphiaRecordByAphiaID/219675)
é Lacepède, **1801**, em vez do 1802 literal do museu. Preservar ambos
os campos com fonte, sem corrigir silenciosamente o catálogo;
GBIF sinaliza `TAXON_MATCH_HIGHERRANK` nos dois registros tuberosus.
O nome aceito de [*N. brachycentron* 219664](https://www.marinespecies.org/rest/AphiaRecordByAphiaID/219664)
é (Valenciennes, 1835). O material histórico é informativo para referência
nomenclatural, não prova ausência/presença de caráter em peixe vivo.

A licença do conjunto GBIF e o campo de licença individual nas três
mídias são CC BY 4.0 declarados pelo publicador MNHN. O crédito da ficha
do museu é RECOLNAT (ANR-11-INBS-0004), L. Randrihasipara, 2016.
Isso não resolve eventuais diferenças entre cópias ou permissões
de alta resolução. Tentamos **uma única** URL individual por holótipo,
identificadas antes dos pixels, e ambas retornaram HTTP 403.
Nenhuma imagem recuperada, nenhum desvio para mirrors, nenhuma
inspeção dos pixels nem avaliação de qualidade. O material de herbário
e montagem também não pode ser tratado como exemplar fresco.

Como rota adicional foi verificado o registro SAIAB
[1230404528](https://www.gbif.org/occurrence/1230404528), *N. mcdadei*,
espécie ausente da galeria FDA de 13 nomes. É um lote nominal de um
espécime, coletado em 2008, identificação J. Randall em 2011, direito
de mídia CC BY 4.0 declarado, sem fotógrafo preenchido. Foi selecionado
antes dos pixels apenas como futuro controle de congênere fora da
galeria; a URL original retornou HTTP 403 e não foi repetida. Nenhum
rótulo foi promovido. O lote de *N. elegans* tinha dois exemplares e
descrição de duplicata; dois *N. fageni* não atendiam ao recorte
(uma parte de espécime; outro sem data/determinação). Não substituímos
candidatos bloqueados apenas para aumentar contagem.

## Preflight executável: a relação explícita evita separação indevida

O CLI `finder_audit.catalogue_linkage_preflight` recebe manifestos de
metadados pinados localmente, com identidade de coleção/catálogo,
URLs de mídia literais e relações declaradas por dois leitores
distintos com referências. Relaciona somente identificadores exatos
ou vínculos explicitamente revisados, sem usar nome de espécie,
sem aproximação de strings ou resolução de URL pela rede. Liga
componentes de forma transitiva inclusive quando há registros sem
mídia; conflitos nominais são sinalizados, não resolvidos. Não confunde
a ligação com duplicação digital confirmada nem emite identificadores,
membros do componente, atribuições reais ou pixels. O teste de
sobreposição é hipotético, não uma partição criada.

Comparação de abordagens: contar números de catálogo (poderia
contar a unidade extraída como nova); agrupar pela espécie (poderia
misturar espécimes de origens diferentes); usar relações de coleção
expressas e revisadas, sem promover nome, foto ou independência
(implementado). A terceira opção conserva as duas unidades
documentais sem inventar a identidade física.

| Ensaio em metadados reais | Registros | Componentes | Ligações cruzando papéis hipotéticos |
|---|---:|---:|---:|
| Sem papéis | 3 | 2 (3 antes do vínculo revisado) | não aplicado |
| Apenas números distintos, A-7764 em treino e extraído em teste (exemplo hipotético) | 3 | 2 | 1 componente, 2 registros |
| A-7764 e extraído no mesmo papel hipotético | 3 | 2 | 0 |

Três declarações distintas de mídia, duas unidades de coleção
conservadoras, um registro sem mídia. A ausência de sobreposição
no cenário agrupado não torna segura uma partição nem confirma
independência. O exemplo é anterior à aquisição: não há imagens
capazes de ocupar um papel científico. Esta verificação evita que
relações de origem sejam perdidas quando a mídia de um registro
intermediário é inexistente.

[Saída agregada das três execuções reais](NASO_MNHN_TYPE_LINKAGE_DEV_AGGREGATE.json).
Os manifestos privados foram pinados SHA-256, respectivamente
`fdd9494045dcda0f1cc1cc4ced376def9f6c3a404a4a94f0c5d9220bce261c91`,
`3b3cbfcb2ed53ea28c41bd247371dc94d9c7c55a50780b956032c5917a9e91b0`,
`ba0a84fd4284f8b4f921bd5618efcbf9d4e074e11afde8bc96025285f2f7df7b`.
Reprodução:
```sh
PYTHONPATH=src python -m finder_audit.catalogue_linkage_preflight \
  --private-root /caminho/privado --manifest manifesto.json \
  --manifest-sha256 "$PIN" --usage development_only_not_independent
```

Caso exista mídia futura, a revisão do vínculo deve anteceder a
formação dos manifestos de foto e dirigir as exclusões conservadoras
do [registro de componentes](../../src/finder_audit/source_photo_components.py).
O CLI não converte automaticamente os registros em `capture_group`
nem substitui a revisão humana/AI-assisted, o gate de modalidade ou
o teste de quase duplicatas. Nenhum dado novo de espécie entrou no
banco brasileiro. Nenhum resultado equivale à meta de 80%.

Sete regressões de metadados e a suíte completa passaram: 877 testes, 855 aprovados, 22 opcionais omitidos.
