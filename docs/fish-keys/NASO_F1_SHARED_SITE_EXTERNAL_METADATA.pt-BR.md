# F1 Naso: desafio de sítio compartilhado, fontes suplementares de metadados
Data: 30/12/2026 UTC. Triagem documental independente, sem pixels, aquisição, nova consulta iNaturalist ou coordenadas/identificadores pessoais retidos. **Mesmo antes de qualquer divisão**, os 161 proxies recentes de *N. lituratus* e 47 de *N. elegans* do manifesto conjunto compartilham apenas duas células, com 7 e 3 proxies respectivamente. Portanto a meta de pelo menos 10 capturas por táxon nos sítios compartilhados é matematicamente impossível nesse conjunto candidato, independentemente do algoritmo de divisão. Nenhum rearranjo de bancos resolve essa insuficiência.

## GBIF
Consulta por gênero 2379541, ano de evento 2024–2026, StillImage, países/territórios ID/CX/CC:
https://api.gbif.org/v1/occurrence/search?taxonKey=2379541&year=2024%2C2026&mediaType=StillImage&facet=datasetKey&facetLimit=100&limit=0&country=ID&country=CX&country=CC

864 ocorrências, exclusivamente o dataset iNaturalist Research-grade Observations:
https://api.gbif.org/v1/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7
Recorte de país amplo para prospecção, não prova distribuição ou sítio de mergulho compartilhado.

Consulta global correspondente:
https://api.gbif.org/v1/occurrence/search?taxonKey=2379541&year=2024%2C2026&mediaType=StillImage&facet=datasetKey&facetLimit=100&limit=0
5.819 ocorrências: 5.816 iNaturalist, 3 em dois outros datasets.
Consulta dos 3 registros não-iNaturalist:
https://api.gbif.org/v1/occurrence/search?taxonKey=2379541&year=2024%2C2026&mediaType=StillImage&limit=10&datasetKey=e3ce628e-9683-4af7-b7a9-47eef785d3bb&datasetKey=8a863029-f435-446a-821e-275f4f641165
* N. vlamingii, Papua Nova Guiné, 1 ocorrência, 2 mídias sem licença individual.
* N. brevirostris, Egito, 1 ocorrência, 1 mídia sem licença individual.
* N. elegans, Egito, 1 ocorrência, 3 mídias CC BY-NC-ND 4.0.
* N. lituratus, 0 ocorrências.
Nenhum candidato permissivo comprovado desses datasets. A categoria StillImage e licença do registro não demonstram foto subaquática.

## FathomNet
Documentação oficial: https://fathomnet-py.readthedocs.io/en/latest/api.html
Implementação oficial: https://github.com/fathomnet/fathomnet-py/blob/main/src/fathomnet/api/boundingboxes.py
Base de API: https://github.com/fathomnet/fathomnet-py/blob/main/src/fathomnet/api/__init__.py
Consulta agregada inicial https://database.fathomnet.org/api/boundingboxes/list/counts retornou apenas a página 0 de 4, 1.000 de 3.002 conceitos, sem conceito contendo Naso nessa página. Isso não implica ausência global; não houve paginação.
Em seguida, duas consultas específicas:
https://database.fathomnet.org/api/boundingboxes/query/count/Naso%20lituratus
HTTP 200, concept Naso lituratus, count 0.
https://database.fathomnet.org/api/boundingboxes/query/count/Naso%20elegans
HTTP 200, concept Naso elegans, count 0.
A contagem se refere a bounding boxes do conceito literal, não a indivíduos, sítios ou toda a cobertura biológica/semântica; não exclui organismos sem rótulo, rótulos em outro nível taxonômico ou nomes históricos. Não houve candidato com licença/data/independência comprovadas. A documentação AWS do conjunto https://diw9s4r18eiyi.cloudfront.net/fathomnet/ descreve licenças individuais de imagem e anotação, não permissão uniforme de todo o acervo.

## Reef Life Survey / IMOS

O [registro institucional do website RLS](https://researchdata.edu.au/reef-life-survey-conservation-website/1730400) distingue acesso público de licença das fotografias e exige permissão de titulares para seu uso/distribuição. A [metodologia RLS 2025](https://repository.oceanbestpractices.org/items/0bc63a6a-56e3-411c-8023-e586ed3999e2) separa o censo visual de peixes dos quadros fotográficos do fundo; o [catálogo de quadrats](https://portal.aodn.org.au/details/6e9c4980-1005-11dd-b28e-00188b4c0af8) registra o habitat, não fotos individuais rotuladas de peixes. Não converter coocorrências de censo em imagens de indivíduos; não baixar quadrats e não deduzir licença individual de uma licença de dados. Nenhum candidato adicional de *Naso* com data, captura e direitos verificados. Avaliação apenas documental.

Duas leituras pontuais de legendas FoA confirmaram três referências individuais com indicação de atribuição CC BY (sem versão explícita): [*brevirostris* /2195](https://fishesofaustralia.net.au/home/species/2195), recife australiano julho/2010; [*unicornis* /2201](https://fishesofaustralia.net.au/home/species/2201), Mar Vermelho, sem data declarada; [*elegans* /4961](https://fishesofaustralia.net.au/home/species/4961), Mar Vermelho agosto/2011. O crédito RLS é explícito; não há vínculo documental do arquivo original, identificador de captura, pose, estado do organismo ou revisão de identidade do indivíduo. Dois casos anteriores a 2024 e um sem data, nenhum satisfaz o teste temporal. Não inferir autorização específica de reutilização a partir do rodapé de texto FoA quando o direito do arquivo original e os termos RLS não estão reconciliados. Apenas referências contextuais, não adquiridas. As fotos das fichas *lituratus* e *vlamingii* exibem restrições reservadas ou NC-SA respectivamente, excluídas.

## Conclusão biológica
Lim e Tan 2023: https://lkcnhm.nus.edu.sg/wp-content/uploads/sites/10/2023/10/NIS-2023-0103.pdf relata possível sobreposição em Bali e maior abundância de lituratus, além de reidentificação de exemplar histórico de origem de mercado duvidosa. História taxonômica e possibilidade de erro de identificação tornam a região uma hipótese útil para amostragem, nunca um label taxonômico ou veto geográfico. A evidência não estabelece duas localidades com pelo menos 10 capturas por táxon em comum.
Manter desafio F1 não verificado e limiares intactos. Zero candidatos novos comprovados, sem generalizar ausência de imagens disponíveis fora das fontes consultadas. Sem nova classe, treinamento, compra, publicação de dados brutos ou contato externo.
