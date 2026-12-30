# Naso — observabilidade anatômica cega em fotografias controladas

**Estado:** estudo qualitativo executado em 30/12/2026 UTC. Não é treinamento, teste de identificação, validação de espécie por especialista, nem demonstração da meta de 80%. Etapa 2 subaquática permanece separada. [Pré-registro](NASO_PILOT_PROTOCOL.pt-BR.md), [auditoria documental anterior](NASO_STAGE1_METADATA_PREFLIGHT.pt-BR.md).

## Aquisição e limites

Após delimitação do piloto e verificação individual de direitos, foram recuperadas 32/32 cópias JPEG de fotografias de exemplares do acervo FDA/RSSL-Bemis et al. ([RSSL](https://hfpappexternal.fda.gov/scripts/fdcc/?set=RSSL_seafood_barcode_data&type=basic&search=Naso&startrow=1&order=ASC&sort=), [artigo](https://doi.org/10.1038/s41597-023-02306-9)). Cada imagem possui um voucher USNM distinto e uma declaração de liberdade de uso na página de publicação FDA/Flickr. Atribuição: Jeffrey T. Williams, colaboração BFAR-NFRDI / Smithsonian NMNH / FDA. A licença desta cópia não é automaticamente transferível a outras distribuições. A auditoria documental registra seis entradas ainda sem direitos individuais confirmados; elas não foram adquiridas.

As 32 imagens têm SHA-256 de bytes distintos, total de 939.012 bytes, largura 498–500 px e altura 190–332 px. São imagens de exemplares frescos de mercado em vista controlada, provenientes de uma mesma colaboração e fotógrafo; idade, sexo, independência de eventos e estado cromático em vida não foram confirmados. Os caracteres nas imagens não equivalem a regras diagnósticas universais. Nenhuma imagem original, derivada, ID de voucher, mapeamento, arquivo de anotação ou coordenada é publicada neste repositório.

## Cegamento e revisão

1. Preservar originais e proveniência individual no armazenamento privado; usar nomes aleatórios sem ligação visível a espécie/voucher para cópias PNG após remover metadados.
2. As fotografias contêm identificadores impressos e crédito no canto superior esquerdo e margem inferior. Suprimir apenas essas regiões nas cópias privadas por retângulos cinza neutros (OCR, revisão manual e fallback geométrico); não inpaintar nem alterar cor/forma do peixe. Registrar retângulos separadamente. Fragmentos de borda muito próximos de fins/artefatos devem ser tratados com cautela; as estruturas ocultas nunca recebem estado por inferência. Originais com crédito preservados.
3. Dois leitores automatizados de visão, em contextos independentes sem rótulo, voucher, origem ou anotações do outro, leram individualmente as mesmas 32 cópias. Pedir observação de atributos, não identificação de espécie. A condição de fotografias controladas de exemplares frescos foi informada. O cegamento é operacional, não uma garantia de que nenhum leitor reconheça padrões ou conheça fontes fotograficamente semelhantes.
4. Igualdade de IDs conferida somente após o encerramento de ambas as leituras. O = detalhe suficiente para julgar a região/característica; N = não visível, oculto ou recortado; I = região presente, mas insuficiente ou ambígua. Registrar literalmente estados visíveis e dano/iluminação; não inferir sexo, idade, contagem de raios ou caracteres de uma região indeterminada. Interpretações discordantes ficam indeterminadas no consenso conservador. Essas anotações são de leitores automatizados, não anotações taxonômicas certificadas.

Os totais foram reproduzidos pelo comando privado `finder-audit naso-reconcile` após a entrega de ambas as leituras e conferidos contra uma agregação independente. [Resultado agregado legível por máquina](NASO_STAGE1_VISIBILITY_AGGREGATE.json); o manifesto e o registro de integridade com hashes dos insumos permanecem privados.

## Resultados de observabilidade e concordância (32 imagens)

| Característica avaliada | O leitor A | O leitor B | O em ambos | Acordo O/N/I | Discordância |
|---|---:|---:|---:|---:|---:|
| Contorno inteiro lateral | 32 | 32 | 32 | 32 | 0 |
| Perfil cefálico/rostro | 32 | 32 | 32 | 32 | 0 |
| Padrão visível do flanco | 32 | 32 | 32 | 32 | 0 |
| Estruturas superficiais pedunculares discerníveis | 12 | 7 | 7 | 27 | 5 |
| Forma da caudal | 32 | 32 | 32 | 32 | 0 |
| Pigmento visível da dorsal | 32 | 32 | 32 | 32 | 0 |
| Pigmento visível da anal | 32 | 32 | 32 | 32 | 0 |

Em estruturas pedunculares, os pares foram 7 O/O, 5 O/I, 20 I/I; não houve N. Em 7/32 (21,9%) ambos discerniram duas marcas/estruturas superficiais, não necessariamente placas confirmadas por exame físico. Nas 25 restantes não há consenso suficiente: **não** significa ausência de placas. Isso explicita um gargalo para regras que dependem dessas estruturas. O acordo de disponibilidade das demais regiões não significa concordância no valor do pigmento, nem prova que a cor represente o peixe vivo.

Entre as 32 imagens com cabeça observável por ambos, o estado categórico do rostro coincidiu em 28 (87,5%), e a forma da cauda em 27 (84,4%). Estas são proporções de **concordância entre leitores**, jamais acurácia de identificação. Dos acordos do rostro, 22 foram ausência de projeção visível, 3 projeção longa pontuda, 2 curta arredondada e 1 curta pontuda. Forma caudal acordada: 13 bifurcadas, 10 lunadas, 4 outras. Não converter formas intermediárias ou projeções não visíveis em ausência biológica. Quatro discordâncias de rostro e cinco de caudal foram mantidas sem adjudicação artificial.

### Consenso de visibilidade peduncular por rótulo de origem

| Espécie do voucher (rótulo da fonte) | Fotos/vouchers | Pedúnculo O/O |
| --- | ---: | ---: |
| *N. annulatus* | 1 | 0 |
| *N. brachycentron* | 1 | 0 |
| *N. brevirostris* | 3 | 1 |
| *N. caeruleacauda* | 1 | 0 |
| *N. hexacanthus* | 4 | 0 |
| *N. lituratus* | 4 | 0 |
| *N. lopezi* | 2 | 0 |
| *N. minor* | 3 | 0 |
| *N. reticulatus* | 1 | 1 |
| *N. thynnoides* | 3 | 0 |
| *N. tonganus* | 2 | 1 |
| *N. unicornis* | 4 | 4 |
| *N. vlamingii* | 3 | 0 |
| Total | 32 | 7 |

Rótulos foram revelados após a leitura, exclusivamente para agregar suporte e explorar hipóteses. Exemplos: nos três rótulos *brevirostris* os leitores concordaram em projeção longa pontuda; nos quatro *lituratus* concordaram em ausência de projeção visível e caudal lunada. *Unicornis* exibiu estados variados e uma discordância de rostro. Em *tonganus*, ambos observaram a região mas não concordaram sobre o estado em nenhum dos dois exemplares. Os três *vlamingii* apresentaram perfil sem projeção visível para ambos; isso não invalida a descrição de projeção em adultos na [matriz bibliográfica](NASO_PHOTO_PREFLIGHT.pt-BR.md), porque o estágio dos exemplares não foi estabelecido. *Elegans* não foi representado; nenhum contraste de cor com *lituratus* foi validado neste conjunto. Não extrapolar esses exemplos de n pequeno; não criar novos atributos elegíveis automaticamente.

## Quase duplicatas e independência

Aplicadas as funções existentes `difference_hash` e `perceptual_hash` de `finder_audit.near_duplicates` em todos os 496 pares possíveis entre 32 imagens, tanto nos JPEG originais quanto nas cópias mascaradas. Limiar de distância de Hamming ≤6 em qualquer método, como triagem, não prova de igualdade.

| Versão | Pares comparados | dHash ≤6 | pHash ≤6 | Ambos | União |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 496 | 1 | 2 | 0 | 3 |
| Mascarada | 496 | 2 | 1 | 1 | 2 |

Três pares únicos na união das duas versões, um intra-rótulo e dois entre rótulos diferentes. A revisão visual encontrou diferenças de forma, pigmento e dano das nadadeiras, não uma duplicação evidente dos pixels; o fundo padronizado e silhuetas semelhantes podem explicar proximidade. Não promover isso a prova de indivíduos ou eventos independentes. Máscaras mudaram as distâncias: manter auditoria em originais e versões efetivamente usadas, com revisão humana/especialista no eventual conjunto de treino/teste.

## Decisão científica

As imagens demonstram que a observação qualitativa de vários atributos é factível sob condição controlada, mas revelam limite relevante para estruturas pedunculares e ambiguidades categóricas. Apenas 1–4 exemplares por espécie e uma única coorte/fonte não satisfazem os pisos de suporte e separação do pré-registro (20 treino/10 calibração/20 teste independentes por espécie, além de controles e teste externo nesta versão). Não houve treinamento ou identificação cega de espécie; a acurácia top-1 é **não medida**. Não publicar pesos, imagens ou métricas de modelo. A busca por outros acervos controlados, licença individual, identificação e independência continua; a pré-triagem subaquática é outra modalidade e não será misturada para inflar o conjunto controlado.
