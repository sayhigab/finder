# Contexto documental das pistas duplas (offline)

Este módulo **não analisa a foto**, não compara caracteres observados, não
transforma concordância em identificação e não determina espécie, gênero
ou família. Ele explica o que fontes nomeadas dizem sobre a **união
alfabética** das duas listas nominais da consulta de desenvolvimento,
sem preservar a ordem dos modelos como classificação. O controle
*A. tractus* continua explicitamente distrator.

## Entrada e execução

Congele o JSON de saída válido de
[SOURCE_PHOTO_DUAL_QUERY_DEV.pt-BR.md](SOURCE_PHOTO_DUAL_QUERY_DEV.pt-BR.md)
(`finder-source-photo-dual-query-v1`) em uma raiz privada POSIX absoluta
owner-only e fora do Git, como arquivo owner-only de basename simples,
sem symlink/hardlink. Passe o SHA-256 desse JSON, não da foto.
O pin garante identidade de bytes, **não** autentica que a execução dos
encoders foi realizada. O módulo valida o esquema da entrada, abstain,
flags negativas, confiança/táxon/rank nulos, listas, papéis, suporte e
consistência da indicação de concordância. Aceita tanto o v1 histórico sem
`copy_screen` quanto o v1 que inclui a guarda de cópias, validando todos os
campos e contagens do novo bloco. Se a consulta foi bloqueada por
`digital_copy_candidate_review_required`, exige listas vazias, zero
referências usadas no ranking e preserva o motivo; não recupera fatos de
uma espécie que não foi sugerida. Nenhuma das listas admite
nomes fora dos quatro táxons abaixo.

Passe o ledger WoRMS e seu SHA independente, mais o SHA do corpus no formato
`ordered_names_and_bytes_sha256` do `taxonomic_context`, fixado antes da
consulta. Exemplo com pins do corpus de referência no checkout
`b1bb003b255fe95eec43c9ad72bf318e4452d8a9`; em outra revisão, verifique
explicitamente os pins correspondentes, não os atualize silenciosamente:

```sh
PYTHONPATH=src python -m finder_audit.source_photo_candidate_context \
  --private-root /caminho/privado \
  --dual-query dual-result.json --dual-query-sha256 "$DUAL_RESULT_SHA256" \
  --knowledge docs/fish-keys/knowledge \
  --species-ledger docs/fish-keys/knowledge/taxonomy-identities.json \
  --ledger-sha256 d7da1c47df8441a1d2bfa32c9b74db440af3a4d9070d797f8a73f930694c92a4 \
  --corpus-sha256 fb4479abca13b09b791bbb930df0fc105c8a6367be47b757fb9ab2b123994e1b
```

Só biblioteca padrão Python. Nenhuma dependência de imagens, modelos,
pesos, conta, rede ou consulta a APIs. Nenhuma foto é lida. Não grava
resultados nem altera os manifestos. Erro de esquema, pin, caminho,
identidade ou paginação gera exit 2, mensagem genérica e sem saída parcial.

## Escopo documental fixo

Mapeamento nominal direto do ledger: *A. bahianus* 159578, *A. chirurgus*
159580, *A. coeruleus* 159581, *A. tractus* 301914.
O módulo reusa `taxonomic_context.query` uma vez por candidato, limite 200
e offset zero, exigindo resultado completo (sem próxima página), SHA de
corpus/ledger idênticos ao pin e nome aceito exato. Se as listas estiverem
vazias, verifica os mesmos pins com uma consulta documental de controle
de integridade (bahianus), sem emitir um candidato ou fato não solicitado.

Somente registros devolvidos pelo filtro documental de nomes aceitos
exatos e licença permissiva no diretório `knowledge` (não históricos
quarentenados, rank-evidence ou conhecimento CC BY-SA). Mantém apenas
unidade categorical, operator equals, valor textual literal e modalidades
lateral/extended_lateral, dos seguintes IDs:

- caudal_posterior_margin_colour, dorsal_margin_colour, vertical_body_bars;
- caudal_peduncle_colour, caudal_base_colour, body_ground_colour, body_pattern;
- body_profile, caudal_fin_shape, anal_margin_colour;
- pectoral_fin_colour, dorsal_fin_pattern.

O output mantém o registro retornado original, inclusive fato, valor,
escopo, modalidade, source/locator/licença/atribuição, mapping nominal,
arquivo e linha do corpus público, sem fundir divergências entre fontes.
O motor documental exclui explicitamente `inference_eligible:false`;
registros antigos sem campo explícito são sinalizados como
`source_inference_eligibility: unspecified_legacy`, nunca como true e
nunca promovidos à inferência. A ausência desse campo é uma limitação do
corpus, não aprovação científica. A origem histórica de uma descrição
pode constar numa declaração atualmente mapeada de espécie; seu escopo
original permanece literal.

Todo candidato tem todos os IDs permitidos. Para cada caráter:

- `observed_in_query_photo: null`: este CLI nunca inspecionou a imagem;
- `evidence_status: source_specific_documentary`, com as declarações
  recuperadas; ou
- `evidence_status: not_retrieved_unknown`, com lista vazia; não recuperação
  **não** significa ausência biológica ou estado desconhecido da espécie
  em toda literatura.

A resposta conserva `dual_query_reason` e `copy_screen_status`
(`legacy_not_reported` quando o JSON antigo não possui a guarda), distinguindo
consulta bloqueada de insuficiência de suporte.
A resposta sempre contém `status: abstain`, identificação e rank
suportado nulos, `confidence: null`, `inference_eligible: false` e as
demais flags negativas de treino, modelo, independência, validação e
rejeição de desconhecido. Os pins emitidos são os artefatos JSON de consulta
documental, ledger e corpus, e o SHA-256 do manifesto de suspensões se o
recibo dual o reportar. Esse último campo é validado sintaticamente e
preservado; não constitui atestado de direitos, nem uma confirmação de que
o manifesto é o mais recente. Recibos históricos sem o campo são aceitos
sem alegar que o manifesto foi usado. Não emite nomes de arquivo ou
caminhos privados, IDs de fotos, rankings, scores, limiares diagnósticos
ou medidas inventadas.
