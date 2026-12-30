# Reconciliador documental offline de ranks (sem classificação)

Implementação conservadora do requisito de hierarquia de Gabriel: não forçar espécie, permitir espécie/gênero/família/ordem somente com evidência independente explicitamente avaliada no rank, ou abster-se. **Não é um identificador, motor de caracteres, classificador, avaliação científica ou gerador de confiança.** A cabeça de campo F1 existente continua abstendo; nenhum fallback automático a partir de logits, lista fechada, nome popular ou ancestral comum. Nenhuma imagem/label empírico foi utilizado nestes testes.

## Autoridade e versões

O módulo `finder_audit.taxonomic_reconcile` lê offline os dois ledgers selecionados WoRMS existentes [espécies](knowledge/taxonomy-identities.json) e [ranks](knowledge/taxonomy-rank-identities.json) por SHA-256 previamente verificados; exige mesma autoridade e data de consulta, valida nós, pais, ordem parcial dos ranks, IDs exatos e ausência de conflito/ciclo. Não achata a cadeia nem combina CAS e WoRMS. Ranks intermediários permanecem na linhagem; apenas espécie, gênero, família e ordem são conclusões candidatas nesta versão. IDs de ancestral podem ser resolvidos documentalmente, mas uma conclusão tentativa requer registro direto de nome/rank aceito, não somente presença como ancestral. Não completa nomes por aproximação nem inventa status/rank/autor.

Registros diretos e citações são preservados, inclusive autores quando presentes; lacunas continuam lacunas. Correspondências históricas não entram na avaliação. `historical_references` requer ID/nome/rank de origem e relatório exato da ledger; mapeamento retornado apenas como contexto com `inference_eligible:false`, sem reidentificação de conceito/voucher. O ledger de espécies não fornece rank original explícito para suas associações históricas (incluindo trinômios), usando o marcador documental `not_explicit_in_species_crosswalk`, sem forçar espécie/subespécie. O ledger de ranks fornece rank de origem explícito; preservá-lo. Não inferir linhagem original histórica ausente a partir da classificação moderna.

Complemento separado: [status aceito Naso](knowledge/taxonomy-naso-accepted-status-supplement.json) registra duas consultas WoRMS diretas de 30/12/2026 (HTTP 200) efetuadas para Acanthuridae AphiaID 125515 e Acanthuriformes AphiaID 1517548, ambas status accepted, valid_AphiaID igual ao próprio ID e nome/rank exatamente correspondentes ao respectivo nó da linhagem de 27/12/2026. A data de status não atualiza a data da linhagem: não se verificou independentemente o campo explícito de pai imediato nessas duas consultas, portanto a cadeia permanece congelada. Fontes diretas: [Acanthuridae](https://www.marinespecies.org/rest/AphiaRecordByAphiaID/125515), [Acanthuriformes](https://www.marinespecies.org/rest/AphiaRecordByAphiaID/1517548). SHA-256 do complemento: `4af69a45d61f0129a8f1948577e695a953b579d588f16ceb87477c24b2586ad0`. Sem o complemento fixado, esses nós só são ancestrais documentais (não possuem registro direto aceito nos dois ledgers existentes). O complemento não fornece diagnóstico nem altera os pais.

A custódia externa deve verificar autenticidade e pin de ledger/complemento: hash é integridade de bytes, não autenticação da fonte. Dados de autoridade selecionados, WoRMS Editorial Board (2026), DOI 10.14284/170, [CC BY 4.0](https://www.marinespecies.org/imis.php?dasid=1447).

## Pedido JSON estrito

Campos superiores exatos: `schema` = `finder-taxonomic-reconcile-v1`, `authority` = `WoRMS`, `retrieved_on` igual ao snapshot das duas ledgers, `candidate_list_exhaustive:false`, `unknowns_outside_catalog_possible:true`, `known_authority_conflict` booleano (se conhecido, bloquear conclusão), `candidates`, `unresolved_candidates`, `observations`, `historical_references`, `limitations` (lista não vazia de limitações). Cada candidato tem exatamente `aphia_id` inteiro, `accepted_name`, `rank`: identidade aceita verificável, não pontuação. `unresolved_candidates` contém descrições de alternativas plausíveis ainda não resolvidas, bloqueando conclusão tentativa. Possibilidade de desconhecidos fora do catálogo é sempre verdadeira; não confundir com afirmar um novo taxon específico.

Cada observação deve conter exatamente:
- `observation_id`, `character`, `modality`, `source_reference`, `limitations` não vazias. Referência e revisão do observador externo devem sustentar efetivamente a afirmação; o programa não avalia seu conteúdo científico.
- `target`: mesma tripla exata do candidato (nulo permitido apenas quando não avaliado). `state`: `observed_present` com `observed_value:"present"`, `observed_absent` com `observed_value:"absent"` explicitamente observado, `observed_value` textual documentado, `unknown` ou `not_observable` sempre com valor nulo. Não inferir ausência pela invisibilidade.
- `evidence_kind`: somente `direct_observed_character` pode sustentar/contradizer rank. `geography_context`, `literature_sample_interval`, `historical_context`, `model_score_context` e `other_unassessed_context` são exclusivamente contexto não avaliado, nunca filtro. Não há computação de distância, intervalo, probabilidade ou score.
- `assessment`: `supports`, `contradicts` ou `unassessed`. Para suporte/contradição, exige observação efetiva, `basis:"external_rank_specific_review"`, `rank_specific_independent:true`, `externally_reviewed:true` e `independence_group` não vazio. O grupo não pode ser reutilizado em outro rank. Não contar votos ou converter valores observados em evidência automaticamente. Para não avaliada (incluindo desconhecido/não visível), `basis:"unassessed"`, `rank_specific_independent:false`, grupo nulo; não há relação de suporte/contradição. Declarações de revisão/independência são humanas externas, não verificadas cientificamente pelo módulo.

Cada `historical_references` contém `source_aphia_id`, `source_rank`, `name_in_source` e `report` exatos, só contexto separado. Dados de observação podem ser sensíveis: execute localmente e não publique registros brutos automaticamente. Os ledgers não são espelhos de toda taxonomia.

## Regra de reconciliação

Lista de candidatos não fornece suporte. Ancestralidade serve exclusivamente para compatibilidade lógica: um rank candidato com suporte direto pode reconciliar alternativas comparáveis na mesma cadeia (qualquer lado ancestral/descendente). Para cada proposta com suporte externo específico, bloquear se outra alternativa plausível ou outra observação de suporte for incompatível pela cadeia, se alternativa explícita não resolvida ou conflito de autoridade for conhecido, ou se houver contradição explícita do próprio taxon ou de um ancestral. Contradição dirigida a descendente não vira atributo/contradição de seu pai; não eliminar automaticamente outros candidatos ainda plausíveis, nem usar intervalos amostrais absolutos. Selecionar a proposta compatível mais específica dentre as que têm suporte externo próprio; sem proposta defensável, abster-se. Não derivar suporte da união de descendentes, não herdar caracteres de pai/especie, não agregar logits, não construir probabilidade.

Saída válida tem `identification_status:"abstain"` ou `"tentative_rank"`, `taxon` nulo ou com ID/nome/rank/linha de pais, `calibrated_confidence:null`, `scientific_validation:false`, alternativas, evidência direta do rank, outras observações (não promovidas), conflitos, observações ausentes/não visíveis, limitações e contexto histórico. Não há estado supported_rank emitido ou confiança numérica. Entradas inválidas/contraditórias no contrato bloqueiam o comando (exit 2), não são convertidas em identificação. Uma proposta tentativa não é prova de que há peixe daquele taxon, e validação independente por rank é etapa separada.

## Invocação offline após registros reais revisados

```bash
python -m finder_audit.taxonomic_reconcile \
  --species-ledger docs/fish-keys/knowledge/taxonomy-identities.json --species-sha256 PIN_SPECIES \
  --rank-ledger docs/fish-keys/knowledge/taxonomy-rank-identities.json --rank-sha256 PIN_RANK \
  --accepted-supplement docs/fish-keys/knowledge/taxonomy-naso-accepted-status-supplement.json \
  --supplement-sha256 4af69a45d61f0129a8f1948577e695a953b579d588f16ceb87477c24b2586ad0 \
  --request PRIVATE_REVIEWED_OBSERVATIONS.json
```

A saída é JSON local, não publicada. O suplemento e seu pin são opcionais conjuntamente. Nenhum modelo, rede, imagem, teste empírico ou aprendizado é invocado. Os testes de software usam taxonomia/observações sintéticas para regras e um único teste somente leitura da cadeia documental Naso + complemento (não usa labels de imagens nem mede identificação). Preservar as etapas prospectivas de validação, incluindo desconhecidos, métricas e abstenção por rank antes de qualquer liberação.
