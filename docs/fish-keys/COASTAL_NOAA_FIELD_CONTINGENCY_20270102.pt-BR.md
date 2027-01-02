# Contingência costeira: desembarques brasileiros e vídeos NOAA

02/01/2027 UTC. **Pesquisa prospectiva para a fila futura, não troca de piloto.** Acanthurus continua prioritário. Reutilizamos os 11 nomes pré-fixados da [contingência anterior](COASTAL_CONTINGENCY_METADATA_20270102.pt-BR.md), sem escolher as espécies pelas contagens. A triagem anterior examinou exemplares preservados, iBOL e FDA; agora comparamos outras três vias.

## 1. Anotações de campo na fonte primária NOAA

A [fonte primária SEFSC](https://github.com/SEFSC/SEAMAPD21) encaminha ao [acervo NOAA NODD](https://console.cloud.google.com/storage/browser/nmfs_odp_sefsc/PEMD/Gulf%20of%20Mexico%20Reef%20Fish%20Annotated%20Library), no Golfo do México. O [FAQ NODD](https://www.noaa.gov/big-data-project-frequently-asked-questions) declara acesso público sem inscrição nem restrições de uso; não certifica autoria individual de cada câmera. A [revisão Acanthurus](ACANTHURUS_NOAA_SEAMAP_20270101.pt-BR.md) já examinou os cinco rastros do cirurgião-azul. Não recontamos esses materiais como nova aquisição.

Verificamos os mesmos dois arquivos oficiais de julho de 2026 por SHA-256: planilha tracking de 16/07 (154.617 B), vocabulário do classificador (4.779 B). Recontamos 3.846 linhas preenchidas da aba Counts by File; o programa agrega apenas o rótulo nominal exato, arquivos e campos station_name distintos, sem publicar identificadores individuais. A soma de linhas por arquivo é preferida à aba Total Counts quando houver diferença (synagris: 12.342 versus 12.225; não inferimos a causa). Uma estação é um proxy, não um indivíduo nem unidade independente comprovada.

| Táxon da fila | Anotações | Arquivos | Proxies de estação |
|---|---:|---:|---:|
| Caranx crysos | 6.250 | 28 | 23 |
| C. hippos; C. latus | 0 cada | 0 | 0 |
| Lutjanus alexandrei | 0 | 0 | 0 |
| L. analis | 7.824 | 64 | 38 |
| L. jocu | 48 | 1 | 1 |
| L. synagris | 12.342 | 92 | 56 |
| L. vivanus | 6.549 | 30 | 10 |
| Scomberomorus brasiliensis; S. cavalla; S. regalis | 0 cada | 0 | 0 |

Zero significa ausência do rótulo exato neste vocabulário, não ausência biológica. A fonte mostra potencial de desenvolvimento externo maior para **Lutjanus**, especialmente *analis* e *synagris*, não para o conjunto inteiro de cinco espécies. São arquivos de monitoramento com possíveis visões monocromáticas/oclusões, não fotografias laterais controladas nem teste brasileiro. Não baixamos imagens do NOAA para os novos candidatos, não promovemos o rótulo de gênero ou outros congêneres a espécie, nem afirmamos independência.

## 2. Pesquisa brasileira com figuras individuais: material efetivamente localizado

[Begossi et al. 2011, DOI 10.1186/1746-4269-7-11](https://doi.org/10.1186/1746-4269-7-11), método de coleta em cinco pontos de desembarque entre abril de 2008 e janeiro de 2009. Foram 288 peixes de dez espécies de Lutjanidae, incluindo 88 *synagris*, 45 *analis* e 37 *vivanus*. Os autores identificaram os snappers no campo com chaves; a consulta a especialistas para conteúdo estomacal não confirma individualmente os peixes fotografados. O texto relata correção de um *apodus* para *alexandrei*, ilustrando risco de identificação histórica.

A página do editor declara [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) para o artigo, disponibiliza JPEGs originais submetidos pelos autores, e não registra crédito externo nas legendas examinadas. Obtivemos quatro arquivos do editor: figuras 1, 2, 4 e 5, imagens de origem separadas e hashes fixados. A figura 1 é mapa/fotos dos pontos de desembarque, não referência de peixe. As três outras figuras incluem fotografias e gráficos; o material não constitui 288 fotos, nem os pontos dos gráficos correspondem a fotografias publicadas.

| Figura (original JPEG) | Bytes | Dimensões | SHA-256 | Observação |
|---|---:|---|---|---|
| [1](https://static-content.springer.com/esm/art%3A10.1186%2F1746-4269-7-11/MediaObjects/13002_2010_220_MOESM1_ESM.jpeg) | 253,421 | 993×1403 | 953186d5e109091feddabe1ba4b84ace6e496f93906abed4fd68f9dabf75125c | mapa e pontos de desembarque |
| [2](https://static-content.springer.com/esm/art%3A10.1186%2F1746-4269-7-11/MediaObjects/13002_2010_220_MOESM2_ESM.jpeg) | 77,460 | 960×720 | b2c588c1a4727c2229412e1a228f8b667211c4d117a919e16cb66360c9847894 | duas fotos de *synagris* isoladas (Porto Sauípe e Bertioga), uma cena de vários peixes em Riacho Doce |
| [4](https://static-content.springer.com/esm/art%3A10.1186%2F1746-4269-7-11/MediaObjects/13002_2010_220_MOESM4_ESM.jpeg) | 35,618 | 752×601 | e8c268cf60ca3787610f0862d4b2a419a5e2f78e177d7d81a5cab6b4355103a8 | uma foto de *analis*, Copacabana |
| [5](https://static-content.springer.com/esm/art%3A10.1186%2F1746-4269-7-11/MediaObjects/13002_2010_220_MOESM5_ESM.jpeg) | 43,963 | 869×577 | 907a7e129d4d672ef885ccadffcff11aea5e8f08d12e1738d5cbf9625c073440 | duas fotos de *vivanus*, Riacho Doce (marca de corte) e Porto Sauípe |

Cinco imagens individuais nominais e uma cena de grupo, em três espécies. As fotos dos exemplares são pequenas dentro dos gráficos (painéis de cerca de 167 a 223 px de largura; o peixe ocupa apenas parte do painel). Vistas laterais aparentes, iluminação e fundo heterogêneos; possível alteração de cor pós-captura, etiquetas/réguas e grafismos fora do foco. Não inferir sexo, estágio, medidas ou data individual. Local é o desembarque da legenda, não coordenada comprovada da captura. Um leitor fez esta inspeção preliminar; não é uma dupla revisão cega. Não há voucher por foto ou ligação inequívoca de cada exemplar à planilha/curva, independência por indivíduo e evento não demonstradas. Conservar como pistas licitamente adquiridas para revisão futura, não galeria, treino ou teste. Nenhuma foto será redistribuída.

## 3. Iniciativa brasileira de classificação de pescado

[Monteiro et al. 2023, DOI 10.1007/s43674-022-00048-6](https://doi.org/10.1007/s43674-022-00048-6), [TCC IFCE original](https://gestaoaracati.ifce.edu.br/attachments/download/2677/tcc.pdf), [preprint](https://www.researchsquare.com/article/rs-849174/latest.pdf). O TCC descreve 338 imagens de oito espécies em pontos de venda de Aracati, CE (ago/2019 a ago/2020), incluindo *L. analis, L. synagris, L. jocu, S. cavalla* e *S. brasiliensis*. Proporção 70/30 de treino/teste, dois cenários: no primeiro, o conjunto de teste foi usado na etapa de treino do topo; no segundo, apenas na avaliação. Reportaram 86% (Xception cenário 1), 85% (DenseNet121 cenário 2). Não há demonstração de separação por peixe, sessão, estabelecimento ou fonte independente no método consultado. Não transferir os percentuais para Finder. O artigo final tem direitos exclusivos da editora/licenciante. O TCC e preprint não fornecem link identificado para a coleção integral com licença por foto e IDs de espécimes; não baixamos exemplos nem usamos o dataset. A mera publicação do estudo e do mockup não autoriza reuso de todas as fotos.

## Parecer

A rota NOAA produz escala muito superior nos dois táxons acima, mas apenas fora do Brasil e com qualidade visual desigual. A rota de figuras científicas fornece cinco novos exemplos localizados no Brasil, porém pequenos, sem rastreabilidade de indivíduos e insuficientes para as classes pré-fixadas. A iniciativa IFCE é promissora para imagens de pescado no Brasil, mas não há banco público verificado nem separação de captura comprovada. Nenhuma das três resolve 50 grupos controlados ou 20 de teste natural brasileiro por classe. Não alternamos o piloto aprovado, não contatamos pesquisadores, não treinamos, nem mudamos a meta.

Reexecução (apenas planilha e vocabulário privados pinados):

```sh
PYTHONPATH=src:. python -m experiments.coastal_contingency.noaa_field_screen \
  '/privado/Annotation Library Tracking 2026-07-16.xlsx' \
  /privado/labels_object_classifier.txt
```

[Agregado reproduzível NOAA](COASTAL_NOAA_FIELD_CONTINGENCY_20270102.json). Os JPEGs são os originais submetidos pelo autor na seção Authors' original submitted files for images do artigo Begossi; cada hash acima deve ser conferido antes de futura revisão.
