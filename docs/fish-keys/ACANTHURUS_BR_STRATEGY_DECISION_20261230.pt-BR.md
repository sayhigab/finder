# Decisão técnica de coleta e focal, 30/12/2026

Continuar *Acanthurus*, pelo qual o piloto já foi aprovado. A proposta não é acumular fotografias indiscriminadamente. Comparamos estratégias por qualidade de evidência, escala, custo e capacidade de suportar teste prospectivo, antes de treinar ou selecionar classes por desempenho.

| Caminho | Benefício | Limite observado |
|---|---|---|
| Busca direta por espécie em museus e artigos | Exemplares ou fotos com legendas e procedência, complementa lacunas | Trabalho manual e direitos heterogêneos; não escala sozinho |
| Pré-triagem GBIF/iNaturalist por foto | Reproduzível; 85 novas observações candidatas em uma execução | Só um observador novo; comunidade/espelho não equivalem a confirmação independente |
| Encoder visual pré-treinado + caracteres taxonômicos | Evita começar pesos do zero; primeiro ensaio local de vizinhança é executável | Ainda precisa de exemplares verificados e teste independente; sem acurácia validada |

Escolha: combinar as duas últimas estratégias, mantendo a primeira para lacunas de fonte/identificação. O [levantamento API](ACANTHURUS_BR_API_INTAKE_01.pt-BR.md) e a [prova DINOv2](ACANTHURUS_BR_DEV_RETRIEVAL_01.pt-BR.md) têm denominadores e limites próprios.

## Não aprovar automaticamente o recorte

Comparamos dupla leitura de foco com uma proposta de detector zero-shot [OWLv2-base-patch16](https://huggingface.co/google/owlv2-base-patch16) (Apache-2.0, revisão 2a1560802f8cf3c408fec9b809d705f56a2f7146, pesos safetensors SHA-256 c4a566429e6b2c015abacb53087bf673260486c369a84e626e9b09fe57ca316d, 619.918.824 B). Um detector específico, [MegaFishDetector](https://huggingface.co/FathomNet/megafishdetector), tem pesos pequenos disponíveis em formatos .pt; não executamos o checkpoint nem seu código neste ensaio. O OWLv2 foi escolhido para uma comparação local por formato seguro e suporte ao runtime já verificado, não por desempenho esperado.

Mesmas 21 fotos pré-expostas da primeira prova, excluindo quatro com texto ou marcador editorial. Prompt genérico "a fish", limiar de escore 0,20, NMS IoU 0,50, área mínima de caixa 5% e maior caixa pelo menos duas vezes a segunda. Entre as oito referências com caixa acordada, houve seis sugestões e cinco IoU ≥ 0,70; entre as nove restantes inelegíveis àquela prova, houve quatro sugestões. Mediana 13,249 s/foto na CPU cloud, 2.448.416 KiB de pico RSS. Não é acurácia de detecção generalizável e as referências são revisões AI-assisted, não gabarito taxonômico. Não ajustar limiares nestas fotos.

**Decisão:** não implementar aceitação automática por este detector pesado. Recortes podem ser sugestões para revisão; as etapas de foco, caracteres e identidade continuam separadas. É melhor investir o esforço seguinte em fontes diversificadas e fotos de alta qualidade.

## Verificação de alternativas de gênero (não mudar escopo)

Classes fixadas antes de consulta por presença em estudos brasileiros: [Haemulon — estudo de comunidade NE](https://www.sciencedirect.com/science/article/abs/pii/S2352485519308916), [Chaetodon — Costa dos Corais](https://doi.org/10.1590/1982-0224-2021-0071). Nomes conferidos em WoRMS. Mesma consulta iNaturalist BR, observações research grade, não cativas, taxon e taxon comunitário exatamente iguais, zero desacordo, dia e observador declarados; fotos individuais CC BY/CC0; recorte 2024 em diante. Observador-dia é proxy, não captura independente. Dados GBIF derivados do iNat não foram somados.

| Espécie | Observações | Fotos abertas | Observadores | Observer-days |
|---|---:|---:|---:|---:|
| *A. bahianus* | 9 | 15 | 4 | 7 |
| *A. chirurgus* | 32 | 50 | 8 | 19 |
| *A. coeruleus* | 24 | 37 | 7 | 14 |
| *H. plumierii* | 4 | 6 | 2 | 3 |
| *H. aurolineatum* | 23 | 37 | 6 | 11 |
| *H. squamipinna* | 4 | 8 | 2 | 2 |
| *C. striatus* | 17 | 27 | 9 | 14 |
| *C. ocellatus* | 5 | 6 | 1 | 4 |
| *C. sedentarius* | 1 | 2 | 1 | 1 |

A variação visual adulta de *Chaetodon* sugere potencial (barras, manchas, zonas de pigmento), mas os juvenis mudam padrão, e fontes mais escassas não suportam um teste por classe. *Haemulon* demanda distinguir linhas e manchas próximas; os juvenis também se aproximam. Nenhum dos três conjuntos demonstra os pisos prospectivos, e não há razão empírica para substituir já o piloto. Avançar gênero por gênero, com motor compartilhado, sem reduzir o critério de 80% em teste independente nem prometer acurácia.

A tabela é metadado, sem inspeção ou aquisição de novas imagens dessas duas alternativas. O teste OWLv2 é desenvolvimento apenas, sem treinamento ou identificação de espécie; nenhum arquivo bruto/identificador individual é publicado.

Fontes diagnósticas institucionais: [H. aurolineatum](https://biogeodb.stri.si.edu/caribbean/en/thefishes/species/3718), [H. plumierii](https://biogeodb.stri.si.edu/caribbean/en/thefishes/species/3727), [C. striatus](https://biogeodb.stri.si.edu/caribbean/en/thefishes/species/3845), [C. ocellatus](https://biogeodb.stri.si.edu/caribbean/en/thefishes/species/3843), [C. sedentarius](https://biogeodb.stri.si.edu/caribbean/en/thefishes/species/3844). [H. squamipinna, descrição original](https://doi.org/10.2307/1447491) não foi acessível integralmente, portanto a análise dessa espécie fica apenas contextual. A fonte controlada externa PLOS de Saba Bank possui fotos de algumas dessas espécies, não de todas; não foi adquirida para esta comparação. Nenhum gênero foi escolhido por resultado de um classificador.

## Rota alternativa com vouchers e barcodes — 31/12

[Triagem BOLD/GBIF e três fotos controladas](ACANTHURUS_BOLD_CONTROLLED_20261231.pt-BR.md): três mídias históricas de *chirurgus/coeruleus* nominal, com licença individual e dupla leitura visual, mas sem uso como referência de campo. Nenhuma mídia BOLD brasileira nas três espécies; a coincidência de BIN entre *bahianus* e *tractus* exige cautela e não autoriza redeterminação automática. A rota complementa documentação controlada, não resolve o teste independente de campo.

[Triagem DeepScan](ACANTHURUS_DEEPSCAN_OVERLAP_20261231.pt-BR.md): 10/22 observações e 19/35 fotos brasileiras recentes de *coeruleus* coincidem em identidade de origem com a compilação, que não traz *bahianus*. Não constitui fonte independente; triagem sem acesso a pixels.

[Triagem Fishial](ACANTHURUS_FISHIAL_MODEL_PREFLIGHT_20261231.pt-BR.md): o classificador especializado não lista *bahianus*; o mapa de 775 rótulos diverge das versões anunciadas e a licença dos checkpoints não foi confirmada. Não importar corpus/pesos nem contar a API como validação independente.

[NOAA SEAMAP, acervo primário atual](ACANTHURUS_NOAA_SEAMAP_20270101.pt-BR.md): cinco quadros novos de cinco rastros nominais de A. coeruleus no Golfo do México, vindos de 61 anotações; nenhuma vista adequada para reconhecimento em dupla leitura. Manter como controles documentais externos, não galeria ou validação brasileira.

## Proteção operacional contra cenas de origem compartilhada — 01/01/2027

O [fluxo integrado de entrada de foto](SOURCE_PHOTO_UPLOAD_DEV.pt-BR.md)
exige revisão focal declarada e rastreio geométrico. O banco16 privado
restaurado contém 85 originais e 14 referências previamente vistas após
holds, sendo 8 de modalidade estrita; não é teste independente. Uma
[figura oficial NOAA](ACANTHURUS_FGB_SCHOOL_COPY_20270101.pt-BR.md)
mostrou cena compartilhada com um cardume já registrado, omitido da
busca nominal. A cobertura contextual ampliada reteve essa consulta na
revisão em quatro caminhos de despacho; nenhuma execução de encoder ou
novo grupo independente. A meta de 80% top-1 permanece não validada.

A [verificação de dois originais USFWS](ACANTHURUS_FWS_PACIFIC_LABEL_CONFLICT_20270101.pt-BR.md)
mostrou por que direitos por ativo e fonte institucional não bastam:
num deles, o nome literal normaliza para *A. mata*, mas duas leituras
visuais favorecem *A. lineatus*. Quarentena taxonômica, sem relabelar;
o outro é um candidato externo a controle, com rótulo concordante,
não validado. Os dois compartilham fonte, dia e fotógrafo; não aumentam
a galeria ou o teste independente brasileiro. Zero sinal de cópia em
167 comparações com o conjunto conhecido e entre as novas fotos.
