# Ensaio real de vazamento entre trajetórias — Fish4Knowledge

**Não é avaliação de espécie, não muda o piloto Acanthurus brasileiro.**
Quadros consecutivos do mesmo peixe podem aparecer em todos os conjuntos
de uma divisão por imagem, mesmo sem duplicatas digitais. Verificamos
esse problema com metadados reais, antes de treinar.

## Fontes e escolha

- [OzFish (AIMS, UWA, Curtin, 2019)](https://doi.org/10.25845/5e28f062c5097)
  oferece metadados de espécie, recortes e medições sob CC BY 3.0 AU,
  segundo [documentação institucional](https://github.com/open-AIMS/ozfish).
  O portal listou dois CSVs (6,414/6,427 MB); o download normal dos
  quadros expirou e o link público exibido para recortes retornou 404.
  Não houve aquisição ou contagem de classes.
- [WIO-ReefFish (Gerard et al. 2026)](https://doi.org/10.64898/2026.08.19.745797)
  é um pré-print CC BY 4.0 com 891 caixas Acanthuridae, não 891 espécies
  identificadas; usa 50 transectos de duas campanhas. DataCite confirma
  CC BY 4.0 para [dataset](https://doi.org/10.5281/zenodo.21360120).
  A API do repositório retornou 403; nenhum acesso alternativo à mídia
  foi tentado nem há verificação de pixels.
- [Fish4Knowledge Recognition Ground-Truth](https://homepages.inf.ed.ac.uk/rbf/Fish4Knowledge/GROUNDTRUTH/RECOG/)
  contém tabela original de nome de imagem e cluster disponível, com
  definição explícita de trajetória. Entre 23 classes há dois
  acanturídeos nominais não-alvo: *A. nigrofuscus* (cluster 8) e
  *Zebrasoma scopas* (14). Escolhemos a terceira fonte para testar
  **somente o contrato de separação de amostras**, não para ampliar o
  banco de treinamento. Não usamos imagens. A licença própria permite
  uso, modificação e distribuição, exigindo aviso de copyright, a página
  original e citação de Boom, Huang, He e Fisher (ICPR, 2012),
  [Supporting Ground-Truth annotation of image datasets using clustering](https://homepages.inf.ed.ac.uk/rbf/PAPERS/PID2432553.pdf).
  Fonte © 2013 Robert Fisher (página criada por Phoenix X. Huang, Bastiaan B. Boom e Robert B. Fisher).
  Não é uma licença CC BY/CC0/PD; o banco elegível continua intacto.

Segunda leitura independente da página e do artigo ([2] da página):
tracking ID comum indica trajetória comum; apenas fish ID é declarado
globalmente único (imagem, não animal identificado). O artigo metodológico
trata de outra amostra experimental (3.678 imagens, 32 categorias),
anotação humana apoiada por agrupamento e intervenções de especialista;
não comprova a identidade de todos os 27.370 rótulos. A classe 18 é
Scaridae, não uma espécie. Não há campo de câmera, sítio, campanha ou
identidade biológica na tabela de correspondência. Não inferir essas
variáveis a partir de prefixos de IDs.

## Experiência pré-especificada, sem scores visuais

Tabela original [class_id.csv](https://homepages.inf.ed.ac.uk/rbf/Fish4Knowledge/GROUNDTRUTH/RECOG/class_id.csv),
SHA-256 c00365e97f7370afb39c52bc99074defd4a4f37da221c1df250148cc624c16fc.
Antes de calcular o resultado, implementamos três caminhos, com seed fixa
finder-f4k-metadata-v1 e proporções nominais de linhas 70/15/15:

1. Hash por imagem (controle de prática inadequada);
2. Hash pelo token de trajetória inteiro (agrupa os quadros);
3. Atribuição determinística da trajetória inteira em ordem decrescente de
   tamanho, minimizando o incremento de desvio quadrático por classe,
   normalizado pelo total de linhas de cada classe. Grupos multiclasse, se
   existirem, são tratados em conjunto, nunca partidos pela classe.

O importador bloqueou a tabela na primeira tentativa: 233 das 27.370
linhas tinham 12 dígitos no token de trajetória, em vez de 11. Corrigimos
o parser para os dois formatos observados, como strings exatas, com teste
de regressão (não alteramos a divisão ou os critérios). Todos os rótulos
continuam nominais e a saída deliberadamente não contém os IDs originais.

## Resultados

27.370 linhas, 8.725 tokens observados; maior trajetória com 92 quadros,
zero tokens multiclasse. Uma segunda contagem independente do CSV original
por outro leitor, sem acesso ao resultado inicial, confirmou digest,
contagens das 23 classes, total de trajetórias, ausência de conflitos
entre classes e tamanho máximo, de acordo com a tabela do publicador.

| Estratégia | Trajetórias cruzadas | Quadros nessas trajetórias | Células classe×split sem grupo | Linhas treino/val/teste |
|---|---:|---:|---:|---|
| Hash por imagem | 3.101 | 19.150 | 0 | 19.189 / 4.018 / 4.163 |
| Hash por trajetória | 0 | 0 | 7 | 19.257 / 4.103 / 4.010 |
| Trajetória balanceada | 0 | 0 | 0 | 19.157 / 4.110 / 4.103 |

A divisão por imagem faria 35,5% dos tokens aparecerem em mais de um
split e 70,0% das linhas pertencerem a trajetórias cruzadas. Não significa
70% de imagens idênticas nem quantifica inflação de acurácia.

| Classe nominal | Grupos treino/val/teste por hash de trajetória | Grupos pela divisão balanceada |
|---|---|---|
| 8 — *A. nigrofuscus* | 48 / 11 / 12 | 33 / 19 / 19 |
| 14 — *Z. scopas* | 19 / 1 / 3 | 11 / 6 / 6 |

A terceira estratégia atende melhor ao objetivo puramente de metadados:
zero cruzamentos e nenhum estrato vazio, mas balanceia **linhas**, não
indivíduos ou câmeras. Não garantiu os pisos de grupos independentes do
Finder, não é plano de treino e não substitui o grafo completo de
identidade/evento, fotógrafo, sítio, coorte e duplicatas. Nem toda unidade
de trajetória corresponde a um animal distinto. Mesmo para controles de
gênero/família, faltam verificação de pixel, direitos por ativo no esquema
adotado, grupos de câmera/sítio e ausência de sobreposição de pré-treino.

Executar sem rede ou pixels, após obter a tabela original:

    PYTHONPATH=src python -m finder_audit.f4k_trajectory_preflight --metadata /path/to/class_id.csv --sha256 c00365e97f7370afb39c52bc99074defd4a4f37da221c1df250148cc624c16fc

Duas execuções produziram JSON byte a byte idêntico,
SHA-256 5186e20f791f3b6130811d915f08ca2eae37098abd589c8990fc709b09d278a1.
[Agregado](F4K_TRAJECTORY_PREFLIGHT_AGGREGATE.json).
Nenhuma imagem, rótulo individual, divisão final ou modelo foi publicado.
O leitor pode reproduzir a análise usando apenas a fonte pública e o código.
