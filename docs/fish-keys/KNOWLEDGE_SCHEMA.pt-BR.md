# Finder — base de conhecimento taxonômico para modelos

**Reorientação de 26/12/2026 (Gabriel):** aprender as características que distinguem as espécies, e não apenas auditar a literatura. A investigação anterior das chaves permanece como controle de qualidade. O corpus de conhecimento é separado dos dados de treino visual. Nenhum modelo foi treinado ou validado nesta etapa.

## Entregáveis de cada chave

- Relatório individual em `reports/KEY-ID.pt-BR.md`: perfis por espécie, combinação de caracteres, confrontação com congêneres, quantitativos e condições, método de observação, referência exata; a crítica fica em seção secundária. Uma espécie não estudada fica explicitamente pendente.
- Dados em `knowledge/<source-id>.jsonl` (um fato por linha, não um registro falso de imagem). Cada item tem identidade, caráter normalizado, valor, unidade, modalidade observacional, escopo empírico e fonte por observação. Uma chave pode remeter a fontes complementares com licenças claras. Não duplicar a mesma evidência nem contar uma revisão complementar como leitura do original.
- Síntese em [README.pt-BR.md](README.pt-BR.md): diferenciar chaves lidas, perfis disponíveis, escopo dos perfis, pendências e validação. Dados/fatos de fontes abertas têm licença e atribuição próprias; não são automaticamente MIT. Não redistribuir chaves restritas, suas ilustrações ou compilações protegidas.

## Formato v1.0 (JSON Lines UTF-8)

| Campo | Significado |
| --- | --- |
| schema_version | Versão do esquema, inicialmente 1.0. |
| taxon, taxon_source | Binômio e referência taxonômica temporal; nome conforme fonte, não declaração de validade atual. |
| character_id, label_pt | Identificador estável e rótulo em português; não combinar características anatomicamente distintas. |
| unit | count, mm, percent_SL (comprimento padrão), percent_TL (comprimento total explicitamente definido pela fonte), percent_HL (comprimento da cabeça), percent_BL (comprimento corporal segundo o protocolo e o estágio explicitados pela fonte larval; não presumir SL), ratio, scale_rows (fileiras de escamas na convenção de contagem da fonte, inteiros ou incrementos de 0,5) ou categorical. Não converter sem definição. |
| operator | equals (value), interval (min/max inclusivos), gte ou lt (value). |
| observation | lateral (perfil), extended_lateral (nadadeira estendida), calibrated_lateral (landmarks e geometria confiáveis), macro_lateral (alta resolução), specimen_exam (exame de espécime), laboratory_larva (exame de larvas em laboratório). É requisito proposto de observação, não promessa de reconhecimento automático. |
| scope | Fonte/amostra/estágio/sexo/condições; quando ausentes, não inferir. |
| evidence_kind | observed_sample, descriptive_observation, published_diagnostic, cited_sample (amostra de outra fonte relatada pela publicação), institutional_secondary (descrição institucional compilada). Intervalo amostral não equivale a limite universal. |
| source | DOI ou identificador quando disponível, URL, página/tabela/diagnóstico, licença, atribuição quando exigida. |
| status | literature_not_model_validated até revisão biológica e validação própria. |

Fatos de conceitos taxonômicos antigos que incluem espécies hoje separadas ficam em `historical/`, **fora de knowledge/** e excluídos de inferência moderna por padrão. Todo registro desse diretório também declara explicitamente `inference_eligible: false`; isso preserva o bloqueio mesmo se os dados forem carregados fora de sua hierarquia de arquivos. Não juntar por binômio antigo; o contexto e a versão de circunscrição são parte da identidade. `taxonomy-identities.json` mapeia nome conforme fonte a identidade de autoridade, ID, rank e parent ID verificados; nunca reidentifica vouchers antigos. Classificações de autoridades divergentes permanecem separadas. O arquivo [taxonomy-pending.json](knowledge/taxonomy-pending.json) enumera rótulos principais sem identidade verificada, com `accepted_aphia_id: null` e `inference_eligible: false`. Não preencher a lacuna com o nome semelhante mais próximo, nem promover uma observação de rank superior. A cobertura estrutural deve ser recontada após cada reconciliação.

A comparação de fatos usa pelo menos o par (character_id, unit) e o protocolo de medição, nunca apenas character_id: medidas em mm, %SL, %HL e razões não são diretamente intercambiáveis. Presença/proeminência de uma estrutura e contagem dessa estrutura têm identificadores distintos. Não preencher características desconhecidas com zero, falso ou média; ausência de registro não é ausência do caráter. A camada de observações tem estados separados: observado, ausência confirmada por exame, não observável, indeterminado. Os perfis são referências científicas, não exemplos de treinamento independentes. Faixas em porcentagem SL/HL exigem que o denominador e os marcos sejam anotados corretamente; escalas em uma imagem oblíqua podem ser enviesadas. Para dados de uma mesma espécie em estudos diferentes, preservar conjuntos e contexto, sem fundir intervalos cegamente. Não inferir combinação conjunta que nunca foi observada por indivíduo a partir de marginais da tabela. Para consulta de agente, carregar perfis do grupo candidato e suas fontes, entregar hipótese e evidência faltante; não alucinar característica ou identificação definitiva.

## Dupla verificação obrigatória

Primeira leitura integral da chave e fontes diagnósticas → relatório e dados preliminares → releitura independente da mesma fonte sem consultar as notas anteriores, registrar separadamente os achados → confrontar as duas análises/relatório e corrigir ou sinalizar divergências → verificar fontes, unidades, licenças e publicar com estado explícito. Um segundo leitor deve receber apenas a fonte/escopo, não resultados iniciais. Relatórios já publicados ficam preliminares até essa verificação. Registro por chave em `reviews/`. A checagem não é validação de modelo ou prova de cobertura de espécies.

## Hipótese de arquitetura a testar após delimitação biológica

1. Detector/segmentador do peixe e landmarks (cabeça, linha lateral, nadadeiras, pedúnculo); controle de qualidade da imagem e visibilidade. Classificador visual de referência para comparação.
2. Modelo supervisionado de atributos e contagens (incluindo incerteza/abstenção por caráter); cada exemplo de treino exige anotação de imagem, identidade e verificação. Fotos sem atributo visível não recebem rótulo negativo inventado. Não se aprende percepção visual apenas tokenizando este texto.
3. Motor que compara evidências observadas com perfis: considerar compatibilidade e discriminação entre espécies, exceções, variação de amostra, candidatos desconhecidos. A saída inclui candidatos, caracteres a favor/contra e observações faltantes; não transforma uma chave regional em filtro universal.
4. Validar em conjuntos independentes por indivíduo/evento/fonte/observador com espécies próximas e desconhecidas; métricas por caráter (contagem, erro de medida, visibilidade, categoria), classificação top-1, cobertura, falsa aceitação e qualidade da abstenção. Critério mínimo prévio de 80% top-1 independente para validar identificação, não top-3 ou treino. A meta não está atingida.

Primeiro exemplo: [Roa, relatório](reports/SUP-ROA-LEE-2022.pt-BR.md) e [dados](knowledge/SUP-ROA-LEE-2022.jsonl). O artigo de Lee, Chiu & Chen 2022 é CC BY 4.0; os perfis derivados conservam esta atribuição. A informação ainda não equivale a revisão monográfica de todas as espécies.

Os registros supraespecíficos (gênero, subgênero, tribo, subfamília, família ou outro rank realmente descrito por fonte) permanecem em `rank-evidence/`, com `rank` e `inference_eligible: false`. O [crosswalk nominativo supraespecífico](knowledge/taxonomy-rank-identities.json) é independente do crosswalk binomial e não significa transferência de estados de caráter. O nome e a circunscrição da fonte continuam preservados; não promover espécie a gênero por monotypia, nem generalizar um espécime aos descendentes.

O status de identidade `authority_spelling_variant` denota grafia corrigida/variável entre autoridades do mesmo nome nominal confirmado por nome original, autoria/ano e, quando disponíveis, tipo. `source_id_basis` explicita quando o ID associado não corresponde à busca literal da grafia da fonte; `other_authority_name/source` preserva a autoridade alternativa. Não é sinonímia biológica nem reidentificação de exemplar.

O status `historical_replacement_name` preserva o vínculo nomenclatural que a autoridade registra para um nome substitutivo desnecessário; não o interpreta como sinonímia subjetiva por semelhança morfológica. Em KEY-402, a proposta Kottelat2013, a interpretação de lectótipo do Catalog of Fishes e os registros WoRMS de Paraplagusia/Cynoglossus são preservados separadamente, sem unir caracteres dos terminais históricos.

A unidade scale_rows conserva explicitamente valores fracionários de fileiras transversais (p.ex. 7,5 em Nakayama2020). Não são contagens inteiras de escamas individuais, não arredondar e não fundir com outras contagens sem comprovar marcos e protocolo idênticos. Inteiros e meios incrementos na mesma modalidade são admitidos; não converter em unidades convencionais de comprimento.

O status `authority_combination_variant` representa a correspondência nominal de uma combinação aceita por uma autoridade a outra combinação/grafia aceita por outra autoridade, demonstrada pelo nome original, autoria e respectivos identificadores: por exemplo Altigena lippa em CAS versus Bangana lippus em WoRMS, ambas ligadas a Labeo lippus Fowler1936. `source_id_basis` distingue um ID do nome original de uma busca literal do rótulo moderno. O mapeamento não reidentifica espécimes nem garante equivalência de circunscrição.

Rank subgenérico histórico: `rank: subgenus` distingue o conceito explicitamente descrito no nível de subgênero (por exemplo KEY-521) do gênero homônimo. A resolução nominal supõe correspondência exata do rank, não a promoção a gênero ou outra circunscrição; ausência de registro ou rank divergente permanece pendente e `inference_eligible: false`.

A unidade `percent_BL` preserva proporções larvais publicadas como porcentagem de comprimento corporal (BL). O denominador pode ser comprimento notocordal ou padrão conforme o estágio e protocolo da publicação. Não converter em `percent_SL` ou misturar pré-flexão, flexão e pós-flexão, mesmo que uma fonte use uma faixa combinada. O estágio e a ausência de n por caráter permanecem no registro; fatos de conceitos históricos continuam não elegíveis para inferência.

`percent_TL` conserva medidas explicitamente denominadas pelo comprimento total na fonte. Não converter em `percent_SL`, `percent_BL` ou `percent_HL` sem geometria e protocolo comprovados. Na conversão exata de cm ou polegada para mm, os campos opcionais `source_unit`, `source_value`, `source_min` e `source_max` preservam a medida tal como publicada; conversão dimensional não define o eixo corporal.

Evidência de ordem: `rank: order` registra somente o nível taxonômico explicitamente tratado pela fonte (por exemplo KEY-685). Não equivale a diagnóstico de família, gênero ou espécie e não autoriza propagar características; `inference_eligible: false` permanece obrigatório. Ordens históricas ou nomes em uso divergente são resolvidos exclusivamente por correspondência inequívoca e anotação da autoridade.

Estatísticas amostrais (por exemplo médias ± desvio padrão em KEY-804) podem ser preservadas no corpus específico para contextualização, com identificador próprio do caráter de média, unidade e escala da fonte, n e local quando informados, sem deduzir mínimos/máximos, razões individuais ou exemplos artificiais. Esses registros declaram `inference_eligible: false` e não são usados para aceitar ou excluir um indivíduo. Média de contagem não equivale a contagem inteira individual; não arredondar nem tratar como tal.
