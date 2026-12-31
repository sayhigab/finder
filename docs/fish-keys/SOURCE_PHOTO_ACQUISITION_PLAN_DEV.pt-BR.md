# Planejamento offline de aquisição por grupo declarado

Depois da triagem de previews por duas leituras, uma etapa separada escolhe
no máximo um candidato de original por grupo proxy, antes de adquirir
originais. O critério fixo é a área **declarada** do original (largura ×
altura, maior primeiro), seguida do `record_id` lexicográfico para empate.
Não usa pontuação visual do encoder, rótulo, taxonomia, URL ou identidade
real de observadores; não baixa, treina ou determina elegibilidade.

## Declaração prospectiva privada

O plano e seus pins devem ser congelados externamente antes dos resultados,
com custódia apropriada. A ferramenta verifica a consistência de hashes e
conteúdo, mas não consegue autenticar a data/ordem em que os pins foram
criados; isso depende de atestação externa. Não se pode afirmar que o grupo
é independente. Gerar token opaco HMAC-SHA-256 (64 caracteres hexadecimais
minúsculos) localmente com chave privada sobre uma definição consistente de
proxy observador-dia/evento. Não disponibilizar chave, identificadores brutos,
coordenadas ou outros dados pessoais ao planejador. O token identifica apenas
uma declaração de grupo, não prova a identidade de um fotógrafo ou evento.

O manifesto JSON exato (2 MiB, máximo 512 linhas herdado do gate) tem:

```json
{
  "schema": "finder-source-photo-acquisition-plan-v1",
  "usage": "development_only_not_independent",
  "preview_manifest_sha256": "REPLACE_WITH_PREVIEW_MANIFEST_SHA256",
  "rows": [{
    "record_id": "private-a",
    "group_token": "REPLACE_WITH_OPAQUE_GROUP_HMAC",
    "role": "gallery",
    "original_width": 4000,
    "original_height": 3000
  }]
}
```

Exatamente uma linha por **todo** registro do manifesto de previews, inclusive
os rejeitados. Papel `gallery`, `challenge` ou `development` (todos
experimentais, nenhum é holdout científico), fixado por grupo. Conflito de
papéis dentro do mesmo grupo bloqueia o plano, mesmo envolvendo previews
rejeitados. Dimensões são inteiros positivos (não booleanos) limitados ao
máximo suportado pelo leitor de originais, 40 milhões de pixels. A ferramenta
não verifica dimensões reais antes de aquisição. Nenhum campo de score ou
priority arbitrário é aceito.

## Comando e saídas

Três manifestos pinados, arquivos privados distintos e regulares 0600, raiz
POSIX absoluta 0700 fora Git; saída nova sem sobrescrita. A seleção privada
é a gerada por `source_photo_preview_gate` no mesmo manifesto de previews.
Os bytes de **todos** previews são reabertos, pins conferidos e a seleção
reproduzida com o próprio avaliador do gate. Toda a seleção deve corresponder
canonicamente, incluindo a ordem das linhas, transcrição de caixas e flags.
Qualquer divergência bloqueia a criação da saída.

```bash
PYTHONPATH=src python -m finder_audit.source_photo_acquisition_plan \
  --private-root /absolute/private-dev \
  --manifest previews.json --manifest-sha256 "$MANIFEST_SHA256" \
  --selection selection.json --selection-sha256 "$SELECTION_SHA256" \
  --plan declared-plan.json --plan-sha256 "$PLAN_SHA256" \
  --output acquisition-priority.json --usage development_only_not_independent
```

Saída privada `finder-source-photo-acquisition-priority-v1`: somente linhas
selecionadas, com `record_id`, `group_token`, `role`, `original_width`,
`original_height` e `priority` (ordem global determinística, iniciada em 1).
Contém os pins e flags; não contém mídia, URLs ou rótulos. O stdout tem
agregados, contagens por papel, pin da saída, e nenhuma identificação privada.
Não substitui fotos rejeitadas nem muda o conjunto após resultados. O papel
`challenge` não torna as fotos independentes, não certifica rejeição de classes
abertas e não permite avaliação científica. Mantém `group_proxy_only: true`,
`predeclaration_timing_authenticated: false`, `declared_dimensions_verified: false`,
`acquisition_authorized: false`, `rights_verified: false`,
`original_quality_verified: false`, `scientific_validation: false` e
`independence_certified: false`. Qualquer aquisição real exige verificação de
acesso e direitos, correspondência de bytes e revisão dupla de qualidade do
original; não promover automaticamente esta lista a banco de treinamento.

```bash
PYTHONPATH=src python -m unittest discover -s tests \
  -p test_source_photo_acquisition_plan.py -v
```

## Reprodução em lote real brasileiro, 31/12/2026 UTC

O [lote de cinco previews de *A. bahianus*](ACANTHURUS_BR_QUALITY_FIRST_DEV_20261231.pt-BR.md)
foi reprocessado offline depois da aquisição já documentada. Os grupos
autor-dia e papéis foram extraídos do plano original de desenvolvimento,
fixado antes de inspecionar pixels; o novo envelope JSON do planejador
foi vinculado posteriormente ao manifesto de revisão e usa HMACs privados.
Não é alegação de que o novo envelope existia antes da aquisição, nem
autenticação de datas pelo software. O resultado reproduziu os mesmos
três candidatos previamente selecionados a partir de quatro grupos proxy
(um grupo sem preview aceito); todos com papel `challenge`, nenhum
`gallery`. Duas execuções deram exatamente os mesmos bytes; a leitura
conferiu os registros e os papéis, sem novo download. O stdout não contém
grupos ou identificadores. A regra é agnóstica à espécie e pode ser usada
no próximo lote prospectivo antes de baixar qualquer original.

### Compatibilidade com a triagem de modalidade V2

A seleção fornecida deve reproduzir exatamente a versão do [manifesto de preview](SOURCE_PHOTO_PREVIEW_GATE_DEV.pt-BR.md). Para a seleção v2, a recomputação verifica primeiro as duas declarações positivas sobre ambiente natural subaquático, condição aparentemente íntegra e ausência de manuseio visível, antes da geometria. A saída de prioridade privada e o agregado indicam o schema v2 e alvo, com `modality_verified: false`. Um arquivo de seleção re-pinando o schema v1 de um manifesto v2 é inválido. O v1 legado preserva saída histórica e não estabelece modalidade.
