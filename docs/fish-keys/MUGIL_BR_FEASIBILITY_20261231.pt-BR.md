# Mugil: comparação preliminar de viabilidade do piloto

31/12/2026 UTC, pré-triagem de um gênero futuro; não muda o escopo já iniciado
em Acanthurus. Lista de sete nomes brasileiros conforme [Nascimento et al. 2022](https://doi.org/10.1590/1982-0224-2022-0061),
fixada antes da consulta de metadados; nomes conferidos aceitos via
[WoRMS](https://www.marinespecies.org/rest/). Não usar nomes populares
como rótulo de espécie.

Consulta iNaturalist BR place 6878 e período desde 2024-01-01, research grade,
não cativo, licença individual CC BY/CC0, taxon e taxon comunitário exatos,
zero desacordo registrado, observação datada e observador conhecido.
A API de contagens agregadas do gênero retornou HTTP 503 na verificação
adicional; os sete endpoints individuais completaram, sem paginação adicional.
Sem pixels, identificadores individuais ou coordenadas.

| Espécie | Observações | Fotos | Observadores | Dias-observador |
|---|---:|---:|---:|---:|
| *M. curema* | 4 | 9 | 4 | 4 |
| *M. liza* | 1 | 1 | 1 | 1 |
| *M. brevirostris* | 0 | 0 | 0 | 0 |
| *M. curvidens* | 0 | 0 | 0 | 0 |
| *M. incilis* | 0 | 0 | 0 | 0 |
| *M. rubrioculus* | 0 | 0 | 0 | 0 |
| *M. trichodon* | 0 | 0 | 0 | 0 |

Zero significa nenhum candidato nesta consulta, não ausência de peixes.
Dia-observador é proxy de diversidade, não prova de independência e não deve
ser somado como total global de observadores. [Preflight JSON](MUGIL_BR_METADATA_PREFLIGHT_AGGREGATE.json).

## Alternativas

1. **Pesquisa de publicações e acervos por espécie:** forte para exemplares
   em vista lateral e caracteres específicos, mas a auditoria real de S2/S3/S4
   detectou três conflitos de numeração em oito fotografias, e nenhum
   voucher individual está no suplemento.
2. **Aquisição programática de fotos em ambiente natural:** escala e
   rastreabilidade melhores, mas apenas cinco observações estritas em sete
   espécies no filtro; os três Acanthurus tinham 9/32/24 no levantamento
   comparável já registrado. Não substituir o piloto para buscar uma taxa
   aparente mais alta.
3. **Motor morfológico reutilizável e fotos controladas:** adequado como
   complemento, pois a revisão de 2015 identifica diferenças morfológicas
   em conjunto com citogenética e dados moleculares. Ainda exige fontes
   permissivas e qualidade suficiente para ler raios, escamas e fins.
   A discussão etnotaxonômica não é chave científica primária, e as
   observações populares não substituem caracteres verificáveis.

Decisão: manter Acanthurus em desenvolvimento, separar documentação
prospectiva de Mugil e não promover as imagens desta fonte. O resultado
mostra que buscar diretamente em artigo científico é uma boa rota **de
prospecção** quando há auditoria do painel e fonte, mas não uma garantia
de rótulo ou independência. Não afrouxar o gate de 80% em teste independente.

**Atualização 1/1/2027:** [reprodução numérica de Silva et al. 2026](MUGIL_PUBLISHED_MORPHOMETRY_20270101.pt-BR.md)
verificou os quatro exemplos publicados de forma, mas não confirmou
independência, direitos das fotografias ou robustez diagnóstica.
Mantém-se Acanthurus como prioridade sem promover Mugil.
