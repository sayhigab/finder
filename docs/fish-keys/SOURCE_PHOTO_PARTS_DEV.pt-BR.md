# Comparação de recuperação anatômica (desenvolvimento)

Alternativas de descritores em um único subconjunto previamente visto, não um
treino, classificador ou teste científico. As regiões são caixas manuais de
revisores, não detecção automática de anatomia nem segmentação de peixe.

## Entradas privadas e previamente congeladas

Reutilize o registro V1 e o manifesto focal fixado por dois leitores, conforme
[SOURCE_PHOTO_RETRIEVAL_DEV.pt-BR.md](SOURCE_PHOTO_RETRIEVAL_DEV.pt-BR.md). Todas
as originais locais são verificadas, o audit do registro é recomputado, e o
manifesto focal não é alterado. Os arquivos são basenames distintos na mesma
raiz POSIX absoluta, owner-only, fora de Git e sem symlinks/hard links.

Prepare o manifesto adicional com dois leitores por região, antes de qualquer
resultado. Exemplo **sintético** (os pins são os hashes reais dos artefatos
privados e as caixas do exemplo não são medições de peixe):

```json
{
  "schema": "finder-source-photo-regions-v1",
  "usage": "development_only_not_independent",
  "exposure": "previously_viewed",
  "registry_sha256": "<pin real do registro>",
  "boxes_sha256": "<pin real do manifesto focal>",
  "region_rule": "focal_exif_crop_normalized_1000_union_iou70_area2_min50x30",
  "regions_frozen_before_scores": true,
  "rows": [
    {
      "record_id": "fixture-id",
      "original_sha256": "<pin real da foto>",
      "regions": {
        "caudal_posterior": [
          {"reviewer": "reader-A", "visibility": "observable", "visible_label_or_marker": false, "box": [700, 200, 990, 800]},
          {"reviewer": "reader-B", "visibility": "observable", "visible_label_or_marker": false, "box": [700, 200, 990, 800]}
        ],
        "dorsal_margin": [
          {"reviewer": "reader-A", "visibility": "observable", "visible_label_or_marker": false, "box": [100, 0, 800, 300]},
          {"reviewer": "reader-B", "visibility": "observable", "visible_label_or_marker": false, "box": [100, 0, 800, 300]}
        ]
      }
    }
  ]
}
```

As coordenadas [x0,y0,x1,y1] são inteiros normalizados 0–1000 no **recorte
FOCAL já acordado, oriundo da foto orientada por EXIF**, não na foto inteira.
As regiões descrevem margens visíveis da caudal posterior e dorsal; não
inferir margens ocluídas em uma caixa. Cada região precisa de duas declarações
de leitores distintos (identidades declaradas, não autenticadas), visibility
observable e visible_label_or_marker false. Desacordo espacial (IoU < 0,70),
leitor repetido, região sem duas leituras, marca ou visibilidade incerta
exclui a foto do subconjunto de todas as alternativas. Uma região ausente
pode ser null ou omitida; uma leitura não observável usa visibility
unobservable/indeterminate e box null; marca incerta usa "uncertain".
Não há imputação, ajuste de caixa, máscara ou alteração de pixels.

Use a união das caixas acordadas por região, arredondando para fora na grade
de pixels. A união deve cobrir pelo menos 2% da área focal; a região recortada
deve ter pelo menos 50 × 30 pixels. Ambas as regiões precisam passar.
Campos/IDs/pins adulterados ou caixas malformadas bloqueiam a execução.

## Execução offline

```sh
PYTHONPATH=src python -m finder_audit.source_photo_parts \
  --private-root /caminho/privado \
  --usage development_only_not_independent \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes boxes.json --boxes-sha256 "$BOXES_SHA256" \
  --holds current-holds.json --holds-sha256 "$HOLD_SHA256" \
  --regions regions.json --regions-sha256 "$REGIONS_SHA256" \
  --backbone model.safetensors --backbone-config config.json
```

O manifesto atual de retenções por direitos é obrigatório, mesmo quando a lista está vazia.
Deve corresponder ao registro pinado; use caixas e regiões filtradas se houver retenções.
O recibo contém `rights_hold_manifest_sha256`. Resultados antigos continuam históricos,
não constituem revisão atual dos direitos. Veja [o protocolo de retenção](SOURCE_PHOTO_RIGHTS_HOLD_DEV.pt-BR.md).

Os artefatos já locais DINOv2-small (CPU) têm os pins exatos documentados em
`source_photo_query` e `naso_field_head`. Sem instalação, rede, download ou
fallback. A asserção geométrica é computada para todo o subconjunto comum antes
de carregar o encoder. O CLI não regrava fotos ou recortes.

## Três alternativas fixas, mesma população

1. DINOv2 do recorte focal (corpo).
2. Média igual dos cossenos de caudal posterior e margem dorsal.
3. Combinação híbrida: 0,50 corpo + 0,25 caudal posterior + 0,25 margem dorsal.

Cada combinação usa o MESMO vizinho candidato em todas as regiões, nunca
combina melhores vizinhos de fotos diferentes. O desempate usa SHA lexical.
Todas as alternativas usam exatamente os mesmos originais com regiões
aprovadas e filtros de exclusão já fixados no ensaio focal: imagem SHA igual,
evento-fonte igual, crédito normalizado igual, evento/crédito ausente, e toda
componente de proveniência transitiva da consulta no registro completo
(`leave_declared_provenance_component_out_v2`). Uma ponte fora do subconjunto
regional não é descartada do cálculo.
Não pressupõe que essas declarações garantam independência.

A consulta-alvo precisa de pelo menos um vizinho nominal da mesma espécie
e um de outra classe. *A. tractus*, quando houver, é distrator, não consulta
alvo. Com menos de dois táxons-alvo contendo consulta suportada, retorna
status abstain e comparações vazias. Mesmo quando o suporte operacional
passa, não implica validação, acurácia, confiança ou rejeição de desconhecidos.

A saída JSON contém somente contagens agregadas da população comum,
exclusões por falta de revisão/discordância ou piso de pixels, suporte,
número de controles, acertos nominais e denominador idêntico entre métodos,
pins dos manifestos/encoder e flags explicitamente negativas de treino,
validação, independência e elegibilidade. Confiança null. Não emite IDs,
caminhos, coordenadas, imagens, escores por ativo ou métricas percentuais.
Evite selecionar ou ajustar método por esse exercício; ele só informa
uma comparação exploratória de alternativas previamente fixadas.

Ver também o [ensaio de associação de partes em caixas anatômicas](FISH_PART_ASSOCIATION_20270102.pt-BR.md):
mesmo uma associação espacial exclusiva pode englobar caudas sobrepostas;
a continuidade com o indivíduo focal continua sendo necessária.
