# Triagem offline de previews de desenvolvimento

Antes da aquisição de originais, duas pessoas podem registrar visibilidade e
caixa focal sobre cada preview previamente autorizado. Este gate não confere
espécie, direitos de mídia, evento, autenticidade das declarações ou
independência. Não baixa, cria rótulo, altera imagem em disco, treina ou executa
modelo. A seleção é apenas uma lista privada para possível aquisição posterior,
não prova de que o original é semelhante/adequado. Reavaliar o original por
revisão dupla antes de qualquer uso, verificar direitos e proveniência na fonte.

## Contrato

Manifesto JSON UTF-8 máximo 2 MiB, chaves exatas, 1–512 linhas. Raiz POSIX
privada absoluta fora do Git (0700), todos os arquivos 0600, regulares sem
links, três tipos de basename simples, nenhum arquivo de saída pré-existente.
Fixar SHA-256 do manifesto e bytes individuais antes da execução. Exemplo de
estrutura (IDs/hash ilustrativos, não representam qualquer foto real):

```json
{
  "schema": "finder-source-photo-preview-gate-v1",
  "usage": "development_only_not_independent",
  "rows": [{
    "record_id": "private-a",
    "preview_file": "preview-a.png",
    "preview_sha256": "REPLACE_WITH_ACTUAL_SHA256",
    "preview_bytes": 12345,
    "reviews": [
      {"reviewer": "reader-a", "focal": "unambiguous", "pose": "lateral", "box": [100,100,900,900], "visible_label_or_marker": false},
      {"reviewer": "reader-b", "focal": "unambiguous", "pose": "oblique", "box": [110,100,900,900], "visible_label_or_marker": false}
    ]
  }]
}
```

IDs, nomes de arquivo e SHA individual únicos. `focal` = `unambiguous` ou
`context_only`; `pose` = `lateral`, `oblique`, `other` ou `unknown`; `box` =
`null` ou quatro inteiros 0–1000 válidos na orientação EXIF. Toda flag de
marcação é booleana explícita. Cada linha deve ter exatamente duas declarações.
Bytes e SHA devem corresponder mesmo se a foto não for adequada. Manifesto
malformado, arquivo de entrada inseguro, tamanho ou pin incorreto bloqueiam antes de qualquer saída;
preview autenticado que não decodifica em JPEG/PNG RGB opaco é quarentenado,
sem conversão de alfa ou reparo de EXIF. Não use resultados como atestado de
visibilidade por máquina: a revisão é humana e declarativa.

Ordem fixa de motivo principal (uma contagem por preview): decodificação,
mesmo revisor normalizado, marcador, focal contextual, pose inadequada, caixa
ausente, IoU <70%, área da união <5%, recorte <160×90 pixels, aceito. As duas
caixas aprovadas são unidas por limite externo arredondado para fora; o piso
em pixels vale **para o preview**, conservador e capaz de excluir um original
potencialmente bom. Não se ajusta o piso após os resultados. Pose lateral e
oblíqua são permitidas, sem alegar que sejam equivalentes morfometricamente.

```bash
PYTHONPATH=src python -m finder_audit.source_photo_preview_gate \
  --private-root /absolute/private-dev \
  --manifest previews.json --manifest-sha256 "$MANIFEST_SHA256" \
  --usage development_only_not_independent \
  --output selection.json
```

`--output` opcional. JSON stdout contém apenas agregados, pin do manifesto,
regra e flags de desenvolvimento. A seleção privada, criada exclusivamente e
sem sobrescrita, contém somente registros aceitos (`record_id`,
`preview_sha256`, `box`), schema `finder-source-photo-preview-selection-v1`,
regra, pin e flags de desenvolvimento; nenhum caminho, URL ou rótulo.
Ambas as saídas declaram `review_status: externally_declared_not_authenticated`,
`rights_verified: false` e `original_quality_verified: false`. Revisão humana,
direitos na fonte e qualidade do original exigem verificações posteriores
obrigatórias; a seleção não constitui autorização para baixar, nem licença,
nem prova de independência; conservar a custódia privada. Não usar holdout neste processo.

```bash
PYTHONPATH=src python -m unittest discover -s tests \
  -p test_source_photo_preview_gate.py -v
```

## V2: modalidade natural subaquática explícita

O [lote exploratório de oito originais Diodon](DIODON_EXPLORATORY_DEVELOPMENT_WAVE1_20261231.pt-BR.md) confirmou que direitos individuais, rótulo comunitário e resolução não bastam: todos estavam emersos/manuseados ou deteriorados. A geometria da foto pode ser boa mesmo quando a modalidade é inadequada.

Para novos previews de campo natural, use o schema `finder-source-photo-preview-gate-v2`. Cada uma das duas declarações deve incluir, além dos cinco campos anteriores:

- `environment`: `natural_underwater`, `controlled`, `emersed_uncontrolled`, `unknown`.
- `condition`: `apparently_intact`, `deteriorated_or_remains`, `unknown`.
- `handling`: `none_observed`, `held_or_handled`, `unknown`.

A modalidade é apenas aparente, e ausência de manuseio visível não garante ausência de manipulação. O estado aparentemente íntegro não confirma vida. O gate requer concordância positiva das duas leituras em ambiente natural subaquático, condição aparentemente íntegra e nenhum manuseio observado; qualquer divergência ou desconhecido produz contexto, sem seleção do original. Esses motivos antecedem geometria depois da checagem de leitores distintos; em seguida mantemos o v1 de marcador, focal, pose, caixa e resolução sem alterar limites. O v1 legado continua reproduzível e só mede geometria/focalidade, não modalidade. Não usar v1 como atestado de foto subaquática.

A saída v2 usa schema `finder-source-photo-preview-selection-v2`, inclui o alvo `natural_underwater`, `modality_verified: false` e a regra declarativa `two_declarations_intact_no_handling_observed`. O [planejamento de aquisição](SOURCE_PHOTO_ACQUISITION_PLAN_DEV.pt-BR.md) reproduz o mesmo schema e seleção, não admite rebaixamento silencioso para v1. Os direitos, condição real, rótulo taxonômico, independência e qualidade do original permanecem não comprovados pelo gate.

### Replay em material real de desenvolvimento já visto (31/12/2026)

| Origem de controle | Prévia(s) | Aceitas | Contexto por ambiente |
|---|---:|---:|---:|
| Diodon onda1, negativa de modalidade previamente observada | 8 | 0 | 8 |
| Naso, três primeiras anteriormente aceitas em geometria | 3 | 3 | 0 |
| Acanthurus, duas primeiras da galeria natural já exposta sem direitos retidos | 2 | 2 | 0 |

As oito declarações negativas foram transcritas das duas revisões independentes originais. Para os cinco controles positivos, duas novas leituras visuais separadas confirmaram ambiente aparentemente natural subaquático, condição aparentemente íntegra e nenhum manuseio observável; caixas das leituras de geometria anteriores foram preservadas, sem escolher novos recortes por resultado. Um peixe do Naso tinha indivíduos ao fundo junto à cauda e a foto Acanthurus mais suave manteve o focal aparente. Não se abriram reservas nem imagens sob retenção. [Agregado versionado](SOURCE_PHOTO_PREVIEW_MODALITY_V2_DEV_AGGREGATE.json).

É um replay funcional de regras em treze fotos já expostas, controles escolhidos de forma didática e declaração por leitores assistidos por IA, não um classificador de modalidade treinado ou validado. Os 5 positivos pertencem a fontes/táxons diferentes dos 8 negativos, não são amostra representativa nem medida de sensibilidade/especificidade. O gate evita baixar automaticamente um original com prévia manifestamente incompatível quando as declarações de modalidade foram registradas; não prevê sozinho a condição de uma imagem nova.
