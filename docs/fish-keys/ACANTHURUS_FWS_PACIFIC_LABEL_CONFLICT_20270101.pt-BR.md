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

## Da revisão documental à retenção operacional

O problema foi reproduzido no registro incremental da versão
`d2e2f6a229b6d171a354572af049ef26bedff358` com os mesmos dois originais
e as duas revisões já realizadas. As observações livres mencionavam o
conflito, mas a CLI registrou ambos como `dev_visual_reviewed`. Isso não
os tornava exemplos de treino, mas o estado ativo não expressava a
restrição científica do primeiro. Três alternativas: manter a imagem
inteiramente fora do registro (perderia a rastreabilidade), inventar um
segundo rótulo de fonte para gerar conflito (falsificaria a origem), ou
anexar uma revisão com uma declaração estruturada de retenção. Escolhemos
a terceira, sem modificar os rótulos ou as revisões anteriores.

Replay de uma atualização normal da CLI `finder_audit.source_photo_registry`:
o lote inicial continha os dois rótulos literais e duas revisões por
imagem; o lote seguinte continha apenas o primeiro registro, acrescido da
reconciliação `source_taxon_conflict: true`. O snapshot anterior foi
revalidado pelos bytes originais e ficou intacto. Resultado:

| Estado do banco isolado | Antes | Depois |
|---|---:|---:|
| Registros | 2 | 2 |
| Desenvolvimento com revisão visual | 2 | 1 |
| Quarentena por conflito de rótulo declarado | 0 | 1 |
| Grupos focais individuais conhecidos | 0 | 0 |
| Novas referências da galeria brasileira | 0 | 0 |

Com o snapshot novo, o caminho comum de seleção de galeria abortou
explicitamente a consulta pelo SHA do primeiro original antes de inspecionar
imagens do registro. O preflight de upload abortou tanto o original quanto
um vínculo declarado de recorte com essa origem antes da decodificação;
nenhum modelo foi carregado. O segundo original não foi bloqueado pelo
conflito do primeiro, apesar da campanha comum; continua candidato externo,
não identificado ou validado. Testes sintéticos adicionais verificam
propagação transitiva por identidade focal/digital, recusa de caixa
nominal de ativo em quarentena, imutabilidade das revisões e bloqueio de
valores falsos ou ambíguos. Os metadados do replay são privados; os pins
do snapshot inicial e seguinte são
`26e481eb1dbf1fcab21f91d7c2d10749d786c3fecbefbc4637723728404d3c56` e
`4b2f20ae8a077a089f5b5a29feef904a8ee51e12d74ad40b00a59bbe192adb6e`.
Não há detecção automática de conflito nem garantia para outras versões
digitais não vinculadas. Nenhum treino, ranking ou validação de espécie.

### Replay de cópias transformadas sem vínculo declarado

O bloqueio por SHA exato do snapshot anterior era insuficiente: no commit
`7f59370f1e7c6da51d5d85db6d131c9f5c2b3cd4`, o rastreio de cópia de
contexto retornava `None` para todas as consultas deste registro sem cena
contextual. Comparamos (1) aceitar apenas a identidade exata, (2) ampliar
o limiar de hash, sem evidência de melhor especificidade, e (3) rastrear
separadamente as referências contestadas com os mesmos critérios fixados.
A terceira opção não cria uma galeria e mantém os rótulos e direitos.
Exige o manifesto de retenção corrente antes de inspecionar a galeria,
não permite os modos `off` ou `hash` em consultas com conflito taxonômico
declarado e conserva o orçamento de 128 referências do rastreio adicional.

Antes de observar o resultado, fixamos as três consultas, sempre em
memória, JPEG qualidade 85, sem metadados de captura, redimensionamento
Lanczos. O primeiro original tem 6720×4480; o recorte assimétrico fixado
em pixels é (420, 350, 5712, 3800), espelhado horizontalmente. O controle
é a outra foto USFWS já revisada, da mesma campanha, não uma amostra
independente. Não foi necessário baixar outra imagem.

| Entrada | Dimensão | Referências antes/depois | Hash | Geometria | Resultado novo |
|---|---|---:|---:|---:|---|
| Striped, imagem inteira reencodada | 1008×672 | 0/1 | 1 | 1 | revisão |
| Striped, recortada e espelhada | 1008×657 | 0/1 | 0 | 1 | revisão |
| White-cheek, imagem inteira reencodada | 1008×672 | 0/1 | 0 | 0 | sem candidato |

A variante de recorte confirma por que elevar o limiar global não é a
solução escolhida. A referência em quarentena taxonômica continua fora
da galeria, e apenas uma candidatura de cópia determina abstinência,
não correção de espécie. Retenções de direito, aliases digitais
vinculados e referências com outros conflitos não são decodificados
pelo rastreio novo. O controle é outro peixe na campanha comum,
não um teste de falsa aceitação do classificador.

O [replay executável](../../experiments/acanthurus_fws_dispute_copy_replay.py)
revalida os manifests e bytes privados do snapshot isolado da etapa
anterior. O recorte passou pelos quatro fluxos (DINO, dual sem cache,
dual com cache e upload com contexto documental); todos devolveram
`digital_copy_candidate_review_required`, zero sugestões e zero
chamadas a encoders. O recibo com cache vazio é idêntico ao sem cache.
O teste isola somente os pré-requisitos de artefatos/runtime dos modelos,
não os rastreios ou a leitura dos manifests. Não houve galeria nominal
neste banco; o teste sintético adicional com duas classes suportadas
verifica que o bloqueio também impede ranking que de outro modo seria
permitido. O [agregado](ACANTHURUS_FWS_DISPUTE_COPY_DEV_AGGREGATE.json)
registra os resultados exatos. Exemplo de reprodução (originais e
manifests previamente restaurados em diretório privado fora de Git):

```sh
PYTHONPATH=src:. python experiments/acanthurus_fws_dispute_copy_replay.py \
  /abs/private-fws-bank /abs/private-temp docs/fish-keys/knowledge
```

Sem ampliação de limiar, novo banco brasileiro, classificação visual
validada ou alegação de acurácia; tampouco é garantia de cobertura de
recortes arbitrários, baixa resolução ou imagens de outro evento.
