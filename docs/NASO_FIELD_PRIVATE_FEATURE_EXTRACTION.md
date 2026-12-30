# Extrator privado de features F1 — contrato experimental / engineering only

**Bloqueado para dados reais sem revisão externa independente.** Não foi executado com fotografias de pesquisa nem checkpoint DINOv2 real. Não cria autorização, atestado, classificador, métrica, identificação ou validação científica. Nenhum download/instalação automática. Não interpretar artefatos sintéticos como ciência.

## Separação de fases

O ponto de entrada é `python -m finder_audit.naso_field_features` com um subcomando obrigatório `train`, `validation` ou `test`. Cada invocação lê metadados globais de manifesto/revisão apenas para conferir cobertura, grupos e representantes pré-escolhidos; nunca abre pixels nem arquivos de features de outra partição. O índice de imagens é exclusivamente da partição solicitada. Não há busca de arquivos, rede, Hub ou `from_pretrained`. Encoder fixo CPU, config e bytes safetensors locais verificados por hash/tamanho, entrada JPEG/PNG RGB opaca com orientação EXIF válida (1–8), letterbox 224 e CLS 384. Transparência RGBA/LA/tRNS, modos não RGB e orientação inválida são bloqueados; não descartar alpha para expor cores ocultas. Bytes da imagem original e de cada view são conferidos antes da codificação; o encoder recebe os bytes imutáveis verificados, não reabre o caminho. A imagem original também é decodificada dentro dos limites de formatos/dimensões já existentes.

Estrutura privada externa a qualquer repositório, com diretórios owner-only e arquivos regulares owner-only (sem links simbólicos ou hard links):
- `metadata/`: plan, rationale, manifesto F1 CSV, revisão pré-extrator, evidência externa; `metadata/{split}/`: aprovação externa e índice da partição.
- `encoder/`: config exata e pesos safetensors.
- `train/`, `validation/`, `test/`: originais e views conforme índice da partição (sem obrigação de arquivos heldout no momento da extração train).
- `features/`: destino pré-existente owner-only. Saída nova exata `features/{split}.json` por invocação: publicação atômica, sem sobrescrever.

Os argumentos de arquivo são caminhos relativos canônicos sob `--private-root` absoluto (POSIX). Os paths de imagem começam pela partição exata. Não reutilizar arquivo entre diferentes assets/views (original e full frame podem compartilhar caminho somente se o digest coincidir). Diretórios Git ancestrais (incluindo bare padrão com HEAD/objects/refs), links e permissões a terceiros são rejeitados. Destino existente é bloqueado antes de qualquer leitura de aprovação, encoder ou pixels; a publicação atômica mantém a proteção contra sobrescrita se outro processo criar o destino depois. O extrator não recebe uma pasta genérica para varrer. Limites de 4.096 linhas de features e 64 MiB de JSON por invocação, além dos limites existentes de manifesto, imagem e pesos.

## Revisões e aprovação externa — não usar arquivos fabricados

A revisão pré-extrator (`finder-naso-field-feature-input-review-v1`) é **anterior às features**, distinta da revisão do fitter que vincula o hash das features já extraídas. Usa campos exatos:
- `schema`, `plan_sha256`, `rationale_sha256`, `manifest_sha256`, `evidence_sha256`, `assets`;
- todos os seis flags booleanos externos `REVIEW_FLAGS` do fitter: revisão pixel/direitos/rótulo, duplicatas exatas, semelhantes, entre etapas, views pareadas e seleção de representantes anterior ao modelo.
- `assets`: um registro por asset incluído, exatos campos `asset_id`, `original_sha256`, `full_frame_sha256`, `fish_only_sha256`, `background_only_sha256` e `primary_for_capture`. Para teste de peixe, três views únicas verificadas; não-peixe só full frame; outros splits só full frame. Cobertura global, hashes sem duplicatas, exatamente um representante por captura. Atestações não são provas de veracidade; custódia e aprovação independente são externas ao software.

O índice privado `finder-naso-field-feature-input-index-v1` tem `schema`, `split`, `assets`; cada registro tem exatamente `asset_id`, `original`, `full_frame`, `fish_only`, `background_only` (string caminho relativo para view requerida; null para view não aplicável). Só representantes da partição. O índice inteiro é preso pelo hash de aprovação.

A aprovação específica de **train/validation** `finder-naso-field-feature-stage-approval-v1` tem exatamente `schema`, `split`, `source_review_sha256`, `index_sha256`, `evidence_sha256`, `backbone_sha256`, `preprocess` e `feature_extraction_approved` (true somente após aprovação real). O hash da aprovação e o hash da revisão fonte são fornecidos independentemente via `--approval-sha256` e `--source-review-sha256`. Cuidado: um hash apenas prova identidade dos bytes, não a validade científica da declaração. Não há gerador de revisão/aprovação. A aprovação de extração não substitui a aprovação independente da avaliação/calibração, nem a autorização do usuário ou porta de validade de coorte/anatomia. Os mínimos de metadados da auditoria e a cobertura das views são exigidos; a porta adicional de locais compartilhados continua científica, e não é declarada aprovada pelo extrator.

### Porta adicional obrigatória para abertura dos pixels de test

**Mudança incompatível, prospectiva e fail-closed:** a aprovação de extração test v1 anterior NÃO é aceita, mesmo com hash correto; não reutilize aprovação anterior ou gere atestado novo fictício. Antes de abrir encoder ou qualquer pixel test, o extrator exige calibração viável congelada, revisão real e **nova aprovação independente de estágio posterior ao congelamento**. O esquema de aprovação test passa a `finder-naso-field-feature-test-stage-approval-v2` com todos os campos stage v1 anteriores mais exatamente:
- `calibration_sha256`: pin do registro de calibração congelado, candidato viável, mesmas regras/dados do avaliador;
- `fit_review_sha256`, `fit_receipt_sha256`, `head_sha256`: pins da revisão de ajuste, recibo e cabeça numérica privada;
- `test_approval_evidence_sha256`: bytes de evidência externa de autorização de abertura test **pós-congelamento**, distinta da evidência de revisão pré-extrator;
- `partition_not_previously_inspected_for_selection:true` somente se externamente verificado; a revisão humana obrigatória de imagens para direitos/qualidade antes de treino não constitui seleção pelo desempenho do modelo.

A invocação `test` exige ainda seis caminhos privados específicos: `--calibration metadata/validation/calibration.json`, `--fit-review metadata/train/fit-review.json`, `--fit-receipt metadata/train/receipt.json`, `--head metadata/train/head.json`, `--train-features features/train.json` (nome exato) e `--test-approval-evidence metadata/test/post-freeze-evidence.txt`. Nomes ilustrativos; exigem esses diretórios de papel e arquivos distintos, todos owner-only. Entradas treino/validation não aceitam opções de gate test e não leem test. Não abre arquivos de features validation/test na porta (somente registro de calibração e features treino verificadas).

O extrator verifica pins da nova aprovação e da evidência independente, compara revisão fonte e de fit (mesmos plano, justificativa, manifesto, evidência, flags e **todos** ativos/vistas/digests/representantes), fixa os bytes exatos de revisão/recibo/cabeça e features treino no recibo. Reutiliza integralmente `naso_field_eval._context` e `_frozen_calibration` em snapshots privados locais imutáveis: confirma revisão, runtime do fit, pesos/descritores declarados, plano/rationale/manifesto, head unvalidated, coorte e denominadores de validation, status candidato viável, regra de avaliação congelada, pin da calibração e limiar válido. Não ajusta cabeça, não recalibra, não lê features test ou validation, não usa score test para decidir abertura. Exige as dependências locais de metadata/runtime já usadas no fit; não instala nada.

A aprovação test é independente e precisa ser efetiva de fato: hashes/flags não autenticam cronologia, identidade humana ou verdade científica. A custódia externa mantém test protegido, não reabre test para seleção, registra execuções e não altera corpus. Não modifica os arquivos test existentes e não cria autorização automática. A porta de avaliação test posterior continua separada (aprovação própria, hash das features test já extraídas, calibração congelada).

## Exemplo de sintaxe (não executar com dados reais nesta fase)

```bash
python -m finder_audit.naso_field_features train \
  --private-root /absolute/private-directory \
  --plan metadata/plan.json --rationale metadata/rationale.json \
  --manifest metadata/manifest.csv --source-review metadata/pre-extraction-review.json \
  --source-review-sha256 <externally-pinned-hash> --evidence metadata/external-evidence.txt \
  --approval metadata/train/approval.json --approval-sha256 <independently-pinned-hash> \
  --index metadata/train/index.json --backbone encoder/model.safetensors \
  --backbone-config encoder/config.json --output features/train.json
```

Validação/teste usam invocações separadas com seus índices, aprovações, hashes e saídas; test requer adicionalmente o novo esquema v2 e os seis caminhos da porta congelada descrita acima. A saída treino segue exatamente `finder-naso-field-train-features-v1` do fitter: asset_id, split, aphia_id, image_sha256 e feature. Val/teste seguem exatamente `finder-naso-field-heldout-features-v1`: campos anteriores + view + label_kind; aphia_id null para nonfish. Val somente full frame, teste três views pareadas para peixes, full frame para nonfish. Ordem dos tokens determinística. As features são vetores numéricos privados, **não** logits, probabilidades, rótulos ou resultados validados. A saída pública é somente resumo de contagens e SHA-256 da saída; sem paths, assets ou dados pessoais. O fitter e avaliador exigem aprovações independentes próprias, não produzidas por este módulo.

## Verificação de engenharia
Fixtures PNG sintéticas e encoder mock only; testes de pin, paths, permissões, separação de splits, validação de schema, bytes/hash, transparência/EXIF inválido, destino pré-existente bloqueado, calibração sintética produzida pelo contrato real do avaliador e gate test antes de encoder/pixels, ausência de feature inválida publicada e regressões F1. Nenhum pacote instalado, nenhum checkpoint baixado. O verdadeiro DINOv2 com checkpoint oficial e dados reais continua não executado.
