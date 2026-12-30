# Acanthurus — proveniência de mídia Fish-AIR

**30/12/2026 UTC. Pré-triagem documental; nenhuma imagem lida ou adquirida.** Mantém os três alvos brasileiros (*bahianus*, *chirurgus*, *coeruleus*) e os dois controles (*tractus*, *monroviae*). Identificadores multimídia e permissões declaradas de um agregador não validam identidade individual, modalidade de captura ou confiança de classificação.

O [Fish-AIR](https://fishair.org/data.html) reúne mídia de coleções e repositórios, além de produtos de processamento; a [página de acesso](https://fishair.org/access.html) declara CC BY-NC para a compilação e orienta conferir a licença de cada item. A consulta à [API documentada](https://fishair.org/api/docs) foi realizada diretamente aos endpoints públicos de metadados, que responderam HTTP 200 sem autenticação; não foi solicitado acesso reservado nem arquivo de imagem. Duas leituras independentes do inventário e dos CSVs Fish-Vista; conferência individual dos 58 candidatos na primeira leitura, com segunda leitura independente de sete fichas (uma NHMUK por táxon e as três CC0).

| Nome literal | Total da API (inclui derivados) | ARKs originais únicos | BY4 — NHMUK | CC0 — YPM/USNM |
|---|---:|---:|---:|---:|
| *A. bahianus* | 90 | 65 | 14 | 0 |
| *A. chirurgus* | 48 | 39 | 20 | 0 |
| *A. coeruleus* | 63 | 51 | 15 | 3 |
| *A. tractus* | 9 | 5 | 0 | 0 |
| *A. monroviae* | 17 | 16 | 6 | 0 |
| **Total** | **227** | **176** | **55** | **3** |

## Inventário e dependência entre fontes

Consulta `https://fishair.org/api/fish-images/?scientific_name=Acanthurus%20bahianus&dataset=original&limit=100&per_page=100&page=1` (substituir epíteto para cada táxon). O campo `total` inclui registros derivados apesar do filtro; o endpoint `/fish-images/stats/` confirmou respectivamente 25, 9, 12, 4 e 1 registros `bounding_box` além dos `original`. As páginas retornaram as contagens de originais explicitamente filtrados, todos com nome literal exato, sem ARK repetido entre os táxons e sem `parent_ark_id` preenchido. Não equivalem a 176 exemplares. Origens: 99 GBIF, 41 FishBase, 36 iDigBio. Licenças declaradas: 55 CC BY 4.0, 3 CC0 1.0; outras 57 Usage Conditions Apply, 35 vazias, 16 CC BY-NC, seis CC BY-NC-SA 3.0, três direitos reservados e uma CC BY-SA 4.0 (fora da política atual do piloto).

Os 58 itens de licença de mídia declarada permissiva são todos derivados do GBIF. Os demais acervos de origem não geraram candidato permissivo. As duas leituras compararam os três CSVs de classificação da [revisão Fish-Vista pinada](https://huggingface.co/datasets/imageomics/fish-vista/tree/2ad04be108c9d1c27aea5e9b0d98825836073afd): 32 linhas, 15 ARKs únicos nos cinco táxons; todos coincidem exatamente com os originais Fish-AIR (12 *bahianus*, três *tractus*). A primeira leitura encontrou 20/4/8 linhas relevantes em treino/validação/teste, com todos os ARKs presentes no inventário Fish-AIR. As fontes não são independentes e não acrescentam 15 exemplares. Não misturar derivados nem espelhos em treino e teste.

## Direitos, modalidade e cadeia de custódia

O endpoint documentado `/multimedia/{ARKID}` retornou 58/58 fichas JSON para os candidatos BY4/CC0. A primeira leitura integral encontrou 58 nomes/ARKs concordantes com a lista, licença principal idêntica, 58 arquivos de formato JPG, sem pai e três com um descendente. As sete fichas da releitura independente confirmaram esse padrão por instituição e tipo de licença (quatro NHMUK BY4 e os três CC0, dois YPM e um USNM, todos *coeruleus*). Todas as 58 fichas apresentam também um campo de licença **CC BY-NC** na camada `extended_metadata`, publicado por BGNN e com instituição TUBRI, além de lote único `GBIF-API-20220516`, pipeline Source File, [download GBIF](https://doi.org/10.15468/dl.6q4p5u) de 2022. Na amostra independente de sete, isso também se confirmou integralmente. O nome/data do lote não é data de fotografia nem de coleta. A camada NC pode licenciar os metadados estendidos/compilação, não necessariamente substituir os direitos do arquivo original; não interpretar automaticamente como proibição definitiva nem autorização de uso da mídia. A cadeia deve ser reconciliada na ficha original da instituição antes de qualquer inclusão.

Nenhuma ficha examinada tem `quality_metadata` preenchido. Metadados estendidos dão dimensões/tamanho e campos administrativos, não lateralidade, condição viva/fresca/preservada, voucher, identificação individual revisada, data ou país de captura. A maioria da mídia permissiva deriva de NHMUK, fonte já investigada na [auditoria de espécimes](ACANTHURUS_BR_COLLECTION_METADATA.pt-BR.md), mas não afirmar igualdade de arquivo pela instituição: a segunda leitura não encontrou igualdade literal de nomes de arquivo numéricos com os basenames das URLs atuais GBIF. Falha dessa correspondência não demonstra novidade ou independência, porque o lote é anterior e os arquivos podem ter sido renomeados. Nenhuma foto foi aberta, nenhum dado do compilado NC redistribuído, nenhum identificador de mídia ou dado pessoal publicado.

**Resultado:** zero novos ativos elegíveis confirmados. Fish-AIR/Fish-Vista/GBIF são cadeias relacionadas, não fontes automaticamente independentes. Os registros BY4/CC0 são pistas para investigar os originais, não 58 imagens laterais verificadas. Manter a avaliação por gênero e os gates de independência, permissões e validação brasileira recente; sem treino, alteração de classes ou alegação de acurácia.
