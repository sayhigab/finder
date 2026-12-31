# Comparação documental de cor aparente (desenvolvimento)

Ponte explícita entre anotações humanas de **matiz aparente na foto** e fatos
categóricos documentais por fonte. Não lê pixels, não confirma pigmentação
biológica, não consulta modelo, não identifica, não exclui espécie e não
atribui pontuação, probabilidade ou ranking. Todas as espécies pré-declaradas
são consultadas, mesmo quando não aparecem numa lista de similaridade visual.
Esta versão usa somente margem posterior caudal e margem dorsal; o catálogo
de espécies e o mapeamento literal são configuráveis separadamente.

## Manifestos privados

UTF-8 JSON estritos, até 2 MiB cada, raiz POSIX absoluta fora Git 0700, arquivos
regulares 0600 sem links, basenames distintos e SHA-256 fixos. Observações
com esquema `finder-source-photo-documentary-observations-v1`, uso
`development_only_not_independent`, `rows` (1–512, IDs únicos). Cada linha:

```json
{
  "record_id": "private-observation",
  "focal_width": 320,
  "focal_height": 200,
  "regions": {
    "caudal_posterior": [
      {"reviewer":"reader-a","visibility":"observable","visible_label_or_marker":false,"box":[700,200,990,800],"appearance":"warm_yellow_orange","illumination_uncertain":true,"acquisition_uncertain":false},
      {"reviewer":"reader-b","visibility":"observable","visible_label_or_marker":false,"box":[700,200,990,800],"appearance":"warm_yellow_orange","illumination_uncertain":true,"acquisition_uncertain":false}
    ],
    "dorsal_margin": null
  }
}
```

Dimensões inteiras positivas da união focal já EXIF-orientada (até 40M
pixels), ou ambas nulas se desconhecidas. As regiões são exatamente as duas
chaves acima, cada qual `null` ou duas declarações exatas. Visibilidade
`observable`, `unobservable`, `indeterminate`; marcador booleano ou
`uncertain`; caixa nula ou quatro inteiros normalizados 0–1000 do focal.
Aparência `warm_yellow_orange`, `light_blue_white`, `other`, `unknown`.
As duas flags de incerteza são booleanas. Concordância geométrica usa o
validador existente: dois leitores distintos declarados, observável, sem
marcador, IoU≥70%, área da união≥2%, mínimo 50×30 pixels com arredondamento
externo. Dimensões declaradas, não verificadas em pixels; os leitores e suas
declarações não são autenticados. Falta de geometria ou discordância gera
`unknown`. Se ambos concordam sobre a aparência, preserva-se essa categoria
em `apparent_category_counts`, mesmo com incerteza de iluminação/aquisição;
esta é contabilizada separadamente em `apparently_agreed_but_uncertain_counts`
e convertida para `unknown` em `comparison_ready_category_counts`. Portanto
uma cor anotada sob iluminação duvidosa não vira comparação de cor física.

O mapeamento separado, schema `finder-source-photo-documentary-mapping-v1`,
chaves exatas `schema`, `usage`, `ledger_sha256`, `corpus_sha256`, `taxa`,
`mappings`, `cautions`. `taxa` contém 1–32 objetos únicos `{aphia_id,name}`
convertidos por consulta exata WoRMS à base já pinada. `mappings` contém até
2048 objetos exatos, exemplificados abaixo; valores são ilustrativos:

```json
{
  "aphia_id": 10,
  "character_id": "caudal_posterior_margin_colour",
  "corpus_file": "KEY-1-data.jsonl",
  "line": 1,
  "source_url": "https://example.invalid/source",
  "source_locator": "p. 10",
  "value": "yellow",
  "category": "warm_yellow_orange"
}
```

`character_id`: `caudal_posterior_margin_colour` ou `dorsal_margin_colour`.
O arquivo/linha identificam um fato admissível retornado no corpus cujo hash
foi verificado; taxon, caráter, URL HTTPS, localização e literal devem
corresponder exatamente. Apenas fatos `equals`, `categorical`, `lateral` ou
`extended_lateral`, de fonte permissiva aceita por `taxonomic_context.query`,
são emitidos. Não se recupera ou traduz fonte restrita. A categoria mapeada
é declaração externa de semelhança semântica ampla (`warm_yellow_orange`,
`light_blue_white`, `other`); não é equivalência de estados biológicos.
Não mapear ausência de margem pálida, tons ambíguos ou escopos inadequados
como cor negativa. Uma entrada por arquivo/linha/táxon; fonte não encontrada,
incompatível ou duplicada bloqueia a execução toda.

`cautions`: até 2048 declarações únicas `{aphia_id,character_id,evidence}`,
com 1–8 citações `{url,locator}` distintas HTTPS e sem texto literal da fonte.
São advertências documentais externas de conflito, verificadas por curadoria
antes do congelamento; a CLI somente valida estrutura e pins e não autentica
seu conteúdo nem faz requisições externas. Uma advertência explícita tem
precedência sobre qualquer outra comparação nesse táxon/caráter. Fatos
conflitantes permanecem separados, nunca fundidos. Ausência de advertência
não prova inexistência de conflito; o manual de mapeamento deve preservar
escopo, fontes e taxonomia de cada registro.

## Comando

```bash
PYTHONPATH=src python -m finder_audit.source_photo_documentary_observation \
  --private-root /absolute/private-dev \
  --observations observations.json --observations-sha256 "$OBS_PIN" \
  --mapping mapping.json --mapping-sha256 "$MAP_PIN" \
  --knowledge /checkout/knowledge --species-ledger /checkout/species-ledger.json \
  --ledger-sha256 "$LEDGER_PIN" --corpus-sha256 "$CORPUS_PIN" \
  --usage development_only_not_independent
```

A consulta usa página completa de no máximo 200 fatos por espécie; se não
couber, falha (nunca trunca silenciosamente). Todos os táxons listados são
emitidos em ordem alfabética documental, com registros exatos e contagens por
estado de comparação: `documentary_conflict_caution` (precedência),
`unavailable_or_uncertain` (sem anotação utilizável ou sem evidência),
`unmapped_source_literal` (literal sem mapeamento admissível),
`categorical_overlap_only` (categorias amplas se sobrepõem) e
`categorical_difference_not_exclusion` (diferença, **não exclusão**). A classe
`other` continua ampla e nunca prova valor específico. Não somar estados por
espécie como uma métrica; múltiplos registros podem descrever o mesmo caráter
ou amostra. `source_inference_eligibility: unspecified_legacy` quando o
campo não existia, nunca interpretado como elegibilidade afirmativa. A saída
sempre `abstain`, `inference_eligible: false`, `identified_taxon: null`,
`supported_taxonomic_rank: null`, `confidence: null`, sem estado biológico
confirmado, validação científica ou treinamento. Sem IDs/nomes de leitores,
coordenadas/caixas, caminhos privados nem pixels. Nenhum resultado autoriza
uso como rótulo ou comparação operacional de espécie.

```bash
PYTHONPATH=src python -m unittest discover -s tests \
  -p test_source_photo_documentary_observation.py -v
```
