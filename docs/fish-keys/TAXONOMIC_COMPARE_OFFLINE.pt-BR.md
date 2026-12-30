# Comparação manual documental — somente leitura

O comparador consulta fatos **atuais no escopo do corpus**, identificados nominalmente por AphiaID aceito no [contexto documental](TAXONOMIC_CONTEXT_OFFLINE.pt-BR.md), sem consultar fotos, modelo, ranks ou nomes históricos. Para cada fato corrente e permissivamente licenciado recuperado pela consulta, retorna a relação entre um valor manual declarado e o valor/operador publicado, preservando fonte, escopo, identidade nominal, modalidade e hash de arquivo. A relação não é compatibilidade biológica, inferência ou diagnóstico; não identifica nem exclui a espécie, não gera escore, confiança ou novo rótulo.

Exemplo **puramente sintético**, para verificar a interface, não examina nenhum indivíduo. Em um arquivo JSON local:

```json
{
  "schema": "finder-taxonomic-manual-observation-v1",
  "accepted_aphia_id": 219671,
  "character_id": "flank_lines",
  "unit": "categorical",
  "modality": "lateral",
  "state": "observed",
  "value": "verticais escuras",
  "examination_confirmed": true,
  "measurement_method": null,
  "denominator": null,
  "conditions": "Exemplo sintético de software, sem peixe observado."
}
```

```bash
python -m finder_audit.taxonomic_compare \
  --knowledge docs/fish-keys/knowledge \
  --species-ledger docs/fish-keys/knowledge/taxonomy-identities.json \
  --ledger-sha256 SHA256_DO_LEDGER_VERIFICADO \
  --corpus-sha256 SHA256_AGREGADO_DO_CORPUS_VERIFICADO \
  --observation observacao.json
```

Alternativa: comando `finder-audit taxonomic-compare` com os mesmos argumentos. Os hashes devem ser fixados a partir da versão verificada, conforme formato de digest ordenado nomes/bytes documentado na consulta de contexto; não aceitar hash recalculado após alteração desconhecida. A consulta é repetida com caracteres e modalidades exatos e rejeita divergência do hash de corpus/ledger antes de emitir relações. Entrada JSON limitada a 16 KiB; paginação `--limit` 1–200 e `--offset` da consulta existente. Resultado vazio ou página vazia não significa ausência, nem ausência de registros em outras páginas. As contagens de paginação referem-se à consulta de contexto antes da exclusão adicional de status/evidências não correntes; não se mesclam fatos.

## Semântica estreita

- Especifique `character_id`, `unit` e `modality` precisamente; unidade diferente retorna `not_comparable`. A observação manual e o exame confirmado são declarações externas não verificadas pelo módulo.
- Estados: `observed` exige exame declarado e valor (string literal para `categorical`; número não negativo finito de até 10¹² para unidades numéricas). `confirmed_absent` exige exame declarado, mas valor nulo; `not_observable` e `indeterminate` também exigem valor nulo. Nenhum desses três últimos estados é convertido em zero ou descrição de ausência. A ausência confirmada permanece `not_comparable` porque o corpus não tem estado canônico estruturado de ausência; um valor zero contado explicitamente em exame é uma observação numérica, não equivalência automática com ausência.
- Categórico: apenas `equals`, igualdade literal (inclusive grafia, espaços e caixa). `outside_documented_value` não é contradição anatômica: sinônimos semânticos não são tratados como equivalentes.
- Numérico: comparações descritivas apenas com método de medição declarado. Contagens de estruturas são inteiras; linhas de escamas (`scale_rows`) mantêm inteiros e meios (por exemplo 7,5), como na [convenção do corpus](KNOWLEDGE_SCHEMA.pt-BR.md), sem arredondar nem fundir protocolos; intervalos fechados, `gte` inclusivo, `lt` exclusivo e igualdade numérica literal. Método explícito diferente no fato bloqueia. Porcentagem `percent_SL`, `percent_HL`, `percent_TL` exige denominador `SL`, `HL` ou `TL` respectivamente, sem transformação. Razão `ratio` exige denominador estruturado explícito e exatamente igual no fato e na observação; o corpus atual não possui esse campo, portanto não se compara razão apenas por nome do caráter ou texto da descrição. Contagem e mm não aceitam denominador adicional. Unidades não implementadas e valores de fonte inválidos ficam `not_comparable`.
- `conditions` informa condição/idade/sexo quando conhecida ou nulo. Sem um escopo e método formalmente equivalentes, **mesmo quando as condições são declaradas**, a comparação é puramente descritiva. Nunca converte intervalos de amostras em limites de espécie ou deposita ausência/presença em chave, matriz ou modelo de inferência.

A saída contém somente relações `within_documented_value`, `outside_documented_value`, `not_comparable`, motivo e referências documentais individuais; sem agregação por acerto, contagem de votos, classificação ou ranqueamento. A mesma autoridade nominal do fato não valida a identidade do indivíduo observado. Ontogenia, sexo, preservação, luz, método e condições de exame podem diferir. Nenhum resultado científico de identificação foi medido.
