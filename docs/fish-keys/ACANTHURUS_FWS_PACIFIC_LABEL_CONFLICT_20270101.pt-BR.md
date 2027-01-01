# Controles do Pacífico — nome de catálogo não comprova identidade

01/01/2027. O piloto brasileiro continua inalterado. Comparamos três rotas:
artigos brasileiros com fotografias de tartarugas e peixes (o artigo de Sazima
et al. de 2010, [DOI](https://doi.org/10.1590/S1679-62252010005000003), é
CC BY-NC e não esclarece direitos individuais de fotografias de terceiros),
séries brasileiras BRUV com metadados, sem arquivos originais públicos identificados, e
fotografias individuais de instituição pública com direitos por ativo. A
terceira rota permite adquirir controles externos reais, não acrescentar
espécies brasileiras ao treino. O protocolo foi fixado antes dos pixels.

## Material adquirido e duas verificações

Duas leituras independentes dos registros oficiais confirmaram o crédito
Ryan Hagerty/USFWS, domínio público por ativo e data 25/04/2023, Palmyra
Atoll National Wildlife Refuge. Os originais JPEG foram transferidos dos
links da própria instituição, HTTP 200; ambos são 6720 × 4480 pixels.
Não atribuímos voucher, indivíduo catalogado ou data de mergulho mais
precisa: o mesmo fotógrafo, dia e local institucional formam **no máximo
um grupo proxy**, sem demonstrar captura independente. Uma terceira foto
com original acima do limite máximo de pixels não foi obtida nem reduzida
para passar o limite.

| Ficha | Nome literal do campo Species | Bytes do original | Disposição |
|---|---|---:|---|
| [Striped surgeonfish](https://www.fws.gov/media/striped-surgeonfish) | *Acanthurus bleekeri* | 15.989.493 | Quarentena por conflito taxonômico |
| [White-cheek surgeonfish](https://www.fws.gov/media/white-cheek-surgeonfish) | *Acanthurus nigricans* | 11.473.972 | Candidato a controle externo de desenvolvimento, não rótulo validado |

A primeira leitura visual da prévia e uma segunda leitura independente da prévia, sem apresentar
o campo Species ao segundo revisor, concordaram que há um peixe focal
completo, em vista lateral, nas duas fotos. Não há meio de conferir dentes,
contagens merísticas, voucher ou genética a partir delas. Os dois nomes
hipotéticos e o literal original permanecem separados:

- **Striped:** o [WoRMS 219647](https://www.marinespecies.org/aphia.php?id=219647&p=taxdetails)
  remete *bleekeri* ao aceito [*A. mata* 219651](https://www.marinespecies.org/aphia.php?id=219651&p=taxdetails),
  não a *A. lineatus*. O peixe tem bandas amarelas e azuis espessas, separadas
  por traços escuros, linhas cefálicas curvas, ventre claro e cauda escura
  profundamente lunada. Ambas as leituras consideraram a combinação fortemente
  compatível com [*A. lineatus*, Museums Victoria](https://fishesofaustralia.net.au/home/species/2186)
  e incompatível com o padrão típico descrito para [*A. mata*](https://fishesofaustralia.net.au/home/species/1026),
  de linhas azuis finas e marca amarela concentrada junto ao olho. O
  [estudo de Palmyra](https://doi.org/10.25349/D9TW33) registra *lineatus* e
  *nigricans* no atol, mas não identifica o peixe desta foto. **Não substituir
  o nome do USFWS por uma conclusão categórica.** A tradução automática de
  sinônimos, sozinha, produziria um rótulo possivelmente errado para a imagem.
- **White-cheek:** corpo escuro, mancha branca abaixo do olho separada da
  boca branca, amarelo junto às bases posteriores das nadadeiras dorsal e
  anal e arco amarelo na cauda clara; concordância visual com o nome de fonte
  *A. nigricans* ([WoRMS 219638](https://www.marinespecies.org/aphia.php?id=219638&p=taxdetails)).
  A hipótese é coerente com ocorrência regional, não autenticação do exemplar.
  [DiBattista et al. 2016](https://doi.org/10.1016/j.ympev.2016.04.036) documentam
  hibridização nesse complexo; não é possível excluí-la pela foto.

## Triagem digital reproduzida no banco conhecido

Os 85 originais do snapshot bank16 foram conferidos por bytes e SHA-256;
1 hold não foi decodificado, 1 TIFF ficou fora do escopo JPEG/PNG e 1
arquivo não pôde ser decodificado na rota existente. Os dois novos ativos
foram comparados com os 82 restantes, entre si e com uma cena contextual
brasileira documental de Athayde et al. 2026. Usamos a família original de
hashes transformados (distância 6) e SIFT/checagem geométrica de
`source_photo_query_copy_guard`, OpenCV 4.13.0.92/NumPy 2.3.5; sem ajuste de
limiar. Foram 167 comparações (82 + 82 + 1 + 2), zero candidatos por hash ou
geometria, zero pares sem descritores e zero SHA-256 iguais. O
[agregado](ACANTHURUS_FWS_PACIFIC_LABEL_CONFLICT_DEV_AGGREGATE.json) não
inclui os pixels, caixas ou resultados de identificação.

**Decisão:** preservar os dois originais e metadados em arquivo privado,
com um conflito explícito e um candidato a contraste externo. Nenhum foi
admitido à galeria nem ao conjunto de validação brasileiro. O segundo
pode fazer parte de um ensaio futuro de desconhecidos congelado antes de
pontuar; o primeiro não deve servir de exemplo rotulado, nem mesmo como
*lineatus*, até resolução do conflito. A ausência de sinal de cópia não
prova independência ou ausência em pré-treino. Nenhum treino ou ranking
foi executado, nenhuma precisão calculada. A fonte institucional e uma
licença clara são condições necessárias de aquisição, não validação do
rótulo.
