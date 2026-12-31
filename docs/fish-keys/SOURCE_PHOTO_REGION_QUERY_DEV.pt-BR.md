# Consulta regional externa (desenvolvimento, abstinência)

Consulta uma foto-desafio conhecida no registro, separada do conjunto fixo de
referências. Não é leave-one-out, não treina, não calibrará confiança e não
certifica independência. A foto-desafio já foi vista em desenvolvimento; as
novas caixas são declaradas congeladas **antes dos resultados da nova
comparação regional**, não antes de resultados anteriores de corpo inteiro,
consulta dupla ou outros experimentos. Pins não provam ordem temporal nem
revisão independente. Não é identificação científica nem teste cego.

Usar a versão operacional **mais recente** das caixas de galeria filtradas
por direitos e manifesto regional vinculado exatamente a ela, com o registro
completo pinado. A consulta nunca adiciona uma foto ao conjunto. A foto deve
estar no registro, com declaração válida de revisão/uso de desenvolvimento,
modalidade subaquática e fora de todas as caixas focais da galeria (inclusive
caixas sem regiões utilizáveis). O filtro não autentica direitos atuais; a
verificação documental independente é obrigatória para a foto e referências.

## Manifesto privado de revisão da consulta

Chaves exatas, UTF-8, uso de desenvolvimento explícito. O exemplo é uma
estrutura ilustrativa, não representa foto ou medidas reais:

```json
{
  "schema": "finder-source-photo-region-query-v1",
  "usage": "development_only_not_independent",
  "exposure": "previously_viewed",
  "registry_sha256": "REGISTRY_PIN",
  "boxes_sha256": "LATEST_FILTERED_BOXES_PIN",
  "regions_sha256": "GALLERY_REGIONS_PIN",
  "role": "challenge",
  "record_id": "private-record",
  "original_sha256": "ORIGINAL_PIN",
  "crop_rule": "exif_oriented_normalized_1000_union_iou70_area5_min160x90",
  "region_rule": "focal_exif_crop_normalized_1000_union_iou70_area2_min50x30",
  "regions_frozen_before_scores": true,
  "focal_readings": [
    {"reviewer":"reader-a","focal":"unambiguous","pose":"lateral","box":[100,100,900,900],"visible_label_or_marker":false},
    {"reviewer":"reader-b","focal":"unambiguous","pose":"lateral","box":[100,100,900,900],"visible_label_or_marker":false}
  ],
  "regions": {
    "caudal_posterior": [
      {"reviewer":"reader-a","visibility":"observable","visible_label_or_marker":false,"box":[700,200,990,800]},
      {"reviewer":"reader-b","visibility":"observable","visible_label_or_marker":false,"box":[700,200,990,800]}
    ],
    "dorsal_margin": [
      {"reviewer":"reader-a","visibility":"observable","visible_label_or_marker":false,"box":[100,0,800,300]},
      {"reviewer":"reader-b","visibility":"observable","visible_label_or_marker":false,"box":[100,0,800,300]}
    ]
  }
}
```

Validadores existentes: união focal de duas caixas normalizadas na imagem
EXIF-orientada, IoU≥70%, 5% de área, 160×90 pixels. Regiões posteriores de
cauda e margem dorsal normalizadas na **mesma união focal**, duas declarações
observáveis concordantes, sem marcador, IoU≥70%, 2% de área, 50×30 pixels.
Uma região ausente, ambígua ou abaixo do piso impede todos os três métodos
(nenhuma imputação). Caixa focal inválida ou pin/registro incoerente bloqueia.

O conjunto comum regional é filtrado por identidade digital/voucher/captura
transitiva, evento e crédito normalizado da foto-desafio, com origem
incompleta excluída. Seu rótulo nominal não é lido para definir candidatos
nem calcular ranks. Suporte de desenvolvimento mínimo: ≥2 nomes alvo
**distintos** e ≥1 referência regional *A. tractus* de controle/distrator
após exclusões. Não há piso de duas referências por nome nesta comparação
exploratória; um nome disponível pode ter somente uma referência. Os nomes
omitidos por ausência/exclusão simplesmente não fazem parte da comparação,
inclusive o eventual rótulo nominal da foto-desafio. Isso não constitui
rejeição validada de desconhecidos ou avaliação de acerto taxonômico.

## Comando

Raiz POSIX privada absoluta fora Git (0700); arquivos regulares 0600,
basenames distintos sem links. Mesmo DINOv2 congelado pinado do comparador
regional existente (CPU, sem download). Todos os pins verificados, inclusive
a consulta, antes de executar o modelo.

```bash
PYTHONPATH=src python -m finder_audit.source_photo_region_query \
  --private-root /absolute/private-dev \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes latest-filtered-boxes.json --boxes-sha256 "$BOXES_SHA256" \
  --regions gallery-regions.json --regions-sha256 "$REGIONS_SHA256" \
  --query-review challenge-regions.json --query-review-sha256 "$QUERY_REVIEW_SHA256" \
  --backbone dinov2.safetensors --backbone-config config.json \
  --usage development_only_not_independent --top-k 4
```

Três métodos fixos sobre as mesmas referências: afinidade DINO focal,
média igual cauda/dorsal e híbrido 50% focal +25% cauda +25% dorsal (mesmo
vizinho individual, não combinar melhores regiões de vizinhos diferentes).
Para cada método, melhor vizinho por nome nominal, ordenação determinística
por afinidade/sha da referência; saída somente nomes ordenados, não afinidades
ou scores. `--top-k` 1–4, por padrão 4. `available_nominal_taxa` e suporte
agregado indicam conjunto de comparação finito. Sempre `status: abstain`,
`confidence: null`, `identified_taxon: null`, `supported_taxonomic_rank: null`,
`scientific_validation: false`, `rights_certified: false` e
`unknown_rejection_validated: false`. Se faltar suporte ou região utilizável,
listas vazias e modelo não executado. O consenso entre métodos não estabelece
identificação, confiança, rejeição de desconhecidos ou validação científica.

```bash
PYTHONPATH=src python -m unittest discover -s tests \
  -p test_source_photo_region_query.py -v
```

## Alternativa explícita: região caudal isolada

`--region-policy caudal_only` é **opt-in**, não fallback. A política padrão
`both` é invariável (mesmo conjunto, validações, métodos e saída). Documentar
e congelar a escolha de política, parâmetros, hashes, desafios e critérios
antes de executar/inspecionar resultados da **nova alternativa**; a CLI não
autentica a data de pré-registro. Esta alternativa pode ser formulada após
revisão de visibilidade dorsal e não implica que resultados anteriores eram
cegos. Não ativá-la automaticamente após conhecer scores. `--region-policy
both` equivale à omissão do parâmetro.

O modo `caudal_only` usa **exatamente** a mesma galeria conjunta (aprovada
para caudal *e* dorsal), com os mesmos vínculos, exclusões e pisos de suporte.
Não admite referências novas por aceitar somente a cauda. Na consulta, apenas
a declaração caudal é usada; a dorsal pode estar ausente, nula ou inutilizável.
Caudal ausente/inutilizável, focal inválida ou apoio de controle insuficiente
continuam bloqueando pontuação. Focal e caudal seguem mesmas caixas e pisos.

Três comparações fixas (não combinar vizinhos diferentes):

- `dinov2_focal`: corpo focal;
- `dinov2_caudal_only`: margem posterior caudal;
- `dinov2_body_caudal_hybrid`: 50% focal + 50% caudal do mesmo vizinho.

Apenas duas vistas são codificadas por foto neste modo; a dorsal não é usada
na afinidade. Output inclui `region_policy: caudal_only` e regra
`external_challenge_fixed_joint_gallery_focal_caudal_hybrid_v1`; mesmos
campos de abstinência e nenhuma probabilidade, confiança ou confirmação de
caráter biológico. É uma hipótese de representação visual, não uma regra
universal de identificação taxonômica. Não alterar pesos/métodos após scores.
