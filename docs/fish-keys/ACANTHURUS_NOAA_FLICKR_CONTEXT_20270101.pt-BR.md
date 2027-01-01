# NOAA Photo Library: fotografia de cardume e legenda com duas espécies

Duas representações JPEG publicadas foram adquiridas diretamente de páginas da NOAA Photo Library. A comparação de rotas foi feita antes de pontuar imagens: o guia NOAA de 2009 ([noaa:558](https://repository.library.noaa.gov/view/noaa/558), p. impressa 63) tem fotografia creditada nominalmente a Juan Torres, sem licença individual estabelecida; o [material de imprensa de 2010](https://www.eurekalert.org/multimedia/733253) tem crédito NOAA e 'Usage Restrictions: None', mas licença de conteúdo não específica e legenda mista; as páginas de fotos da NOAA Photo Library foram escolhidas porque cada ativo tem crédito, nome científico e link individual inequívoco para [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). Nenhuma das duas primeiras fotografias foi baixada. Não se trata de uma aquisição indireta de iNaturalist.

## Identidade e qualidade

- [reef1725](https://www.flickr.com/photos/noaaphotolib/9730831687/), NOAA CCMA Biogeography Team / NOAA Photo Library, Coral Kingdom Collection: legenda nominal *A. coeruleus*, La Parguera, Porto Rico. A data escrita (jan/2005) diverge do campo Flickr (10/10/2007); publicação 12/09/2013. Não resolver a data por suposição. A versão publicada de 1024×768 não é o negativo/original da captura. Dois leitores independentes, antes de receber a legenda, constataram cardume sem indivíduo focal unívoco, sobreposições e cortes. Uso exclusivamente contextual.
- [reef1580](https://www.flickr.com/photos/noaaphotolib/9730770753/), Dr. Dwayne Meadows, NOAA/NMFS/OPR / NOAA Photo Library, Coral Kingdom Collection: legenda nominal conjunta *A. coeruleus* e *A. bahianus*, mar do Caribe. Publicação e campo de captura Flickr têm a mesma data 12/09/2013, sem identificação de evento/indivíduo verificável; o nome histórico caribenho *bahianus* permanece sem reatribuição. Versão publicada 1024×708. Ambos os leitores viram um peixe focal contrastante, quase lateral, cauda e pedúnculo visíveis, apesar de múltiplos peixes na cena. Divergência pequena sobre a extensão de uma estrutura escura (possível nadadeira), não sobre o focal. A legenda não vincula o peixe focal a uma das espécies; por isso permanece contexto, não amostra positiva de uma espécie. **Um focal visual claro não torna inequívoca a identidade de um indivíduo dentro de uma legenda mista.**

Os dois JPEGs foram preservados sem edição em arquivo privado atribuído; não são originais de câmera, não se reivindica data, indivíduo, origem brasileira ou independência. Nenhuma foto é publicada neste repo. Não alterar a galeria e não autorizar treino com estes exemplos.

## Repetição do rastreio de cópias

Confirmação dos pins dos três arquivos bank16, 85 entradas e manifesto vigente de direitos. Um ativo em hold não foi aberto; dois formatos não suportados excluídos da comparação visual. Nos 82 restantes e três objetos RGB de NOAA PR2010, o filtro congelado dHash/pHash (inclui espelhamento, rotação e crop central) fez 170 pares com os dois novos JPEGs, sem candidato. O par entre os novos JPEGs também não gerou candidato. Nenhum hash de bytes coincidiu com os 85 registros. Sem geometria; ausência de candidato não confirma novidade nem independência. Dois replays byte-idênticos; [agregado](ACANTHURUS_NOAA_FLICKR_CONTEXT_DEV_AGGREGATE.json).

```sh
PYTHONPATH=src:. python -m experiments.acanthurus_noaa_flickr_replay \
  /privado/noaa-flickr /privado/bank16 /privado/noaa-pr2010/blind
```

Nada de treino, métrica de espécie ou promoção de galeria. O próximo passo continua sendo obter imagens brasileiras com rótulos vinculados a indivíduos/eventos e suporte suficiente; o documento acrescenta dois controles de contexto a futuras verificações do recorte focal, não dois indivíduos independentes.

Pins privados: plano `935875271ead7d1f4ae0aadf7b43e7bddf6a2f540f24b04d512cb8a27228e2cd`, leituras separadas `7e8ded03fe4654968bf793b5ef3836a383030a72b1dbccc4538e8e7904287254`, atribuições `847c38ba6897d7aea70d290e4a1eb895da0ba0c57488e36b80dcf89ced29f73d`, agregado `6415e90855424cb001914ac0d6c9d2f227271af7a9cf0cc21a4ee0aae853168a`.
