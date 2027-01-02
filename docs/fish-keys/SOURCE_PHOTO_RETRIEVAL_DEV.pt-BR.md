# Recuperação nominal de fotos-fonte (desenvolvimento)

Este CLI é uma bancada offline para comparar descritores congelados, não um
classificador, treino, benchmark ou validação. A população é pequena,
previamente vista e não independente; rótulos são nominais, declarados pelas
fontes. Não use um resultado para admitir fotos, selecionar método ou declarar
a espécie a partir de uma foto inédita.

## Entradas privadas e fixadas antes dos resultados

Use o registro V1 do `source_photo_registry` sem edição, com todas as originais
locais de acordo com seu conteúdo. O CLI recomputa o audit do registro; não
confia em estados editados, mesmo se alguém repinar um arquivo. Todos os arquivos
são basenames distintos na mesma raiz POSIX absoluta, owner-only e fora do Git,
sem links simbólicos ou hard links. Nenhuma imagem é regravada.

O segundo JSON, também owner-only, é preparado por dois leitores antes dos
resultados. Exemplo **sintético**, substitua referências/pins apenas por dados
privados legítimos:

```json
{
  "schema": "finder-source-photo-boxes-v1",
  "usage": "development_only_not_independent",
  "exposure": "previously_viewed",
  "registry_sha256": "<SHA-256 real do registro>",
  "crop_rule": "exif_oriented_normalized_1000_union_iou70_area5_min160x90",
  "boxes_frozen_before_scores": true,
  "rows": [
    {
      "record_id": "fixture-id",
      "original_sha256": "<SHA-256 real da foto>",
      "readings": [
        {"reviewer": "reader-A", "focal": "unambiguous", "pose": "lateral", "visible_label_or_marker": false, "box": [100, 100, 900, 900]},
        {"reviewer": "reader-B", "focal": "unambiguous", "pose": "oblique", "visible_label_or_marker": false, "box": [110, 110, 890, 890]}
      ]
    }
  ]
}
```

As duas caixas inteiras usam [x0,y0,x1,y1], coordenadas normalizadas
0–1000 na imagem decodificada e orientada por EXIF. Os leitores devem declarar
um único foco inequívoco, pose lateral ou oblíqua, e ausência de rótulos/marcas
visíveis em toda foto. Se houver dúvida, marca, texto, foco ambíguo ou
discordância, não inclua essa foto no manifesto; uma declaração inválida de
qualquer item bloqueia ambas as vistas, não há mascaramento. O manifesto contém
somente itens com revisão aprovada antes de scores; omissões são contabilizadas,
sem pressão para obter suporte. As identidades dos leitores são declaradas,
não autenticadas pelo código.

A interseção sobre união deve ser pelo menos 0,70; o recorte é a união das duas
caixas, arredondada para fora em pixels, sem reorientação adicional. A área da
união deve ser pelo menos 5% da imagem e o recorte, pelo menos 160 × 90 pixels.
Somente JPEG/PNG opaco RGB, com orientação EXIF válida, é aceito pelo decodificador
compartilhado. Sem preenchimento, limpeza ou exclusão de fundo adicional.

## Execução

```sh
PYTHONPATH=src python -m finder_audit.source_photo_retrieval \
  --private-root /caminho/privado \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes boxes.json --boxes-sha256 "$BOXES_SHA256" \
  --holds current-holds.json --holds-sha256 "$HOLD_SHA256"
```

O manifesto atual de retenções por direitos é obrigatório, mesmo quando a lista está vazia.
Deve corresponder ao registro pinado; use caixas e regiões filtradas se houver retenções.
O recibo contém `rights_hold_manifest_sha256`. Resultados antigos continuam históricos,
não constituem revisão atual dos direitos. Veja [o protocolo de retenção](SOURCE_PHOTO_RIGHTS_HOLD_DEV.pt-BR.md).

Opcionais, juntos: `--backbone model.safetensors --backbone-config config.json`.
São os basenames dos artefatos locais DINOv2-small já pinados pelo módulo
`naso_field_head` (revisão e bytes oficiais), na mesma raiz privada. Sem download,
instalação, login ou fallback automático. A execução é em CPU, e conexões
Python são bloqueadas dentro do trecho do encoder. Os descritores shape, color,
combined e DINOv2 opcional são os já fixados em `fish_dev_retrieval`, aplicados
igualmente à foto inteira e ao recorte.

## População e saída

O escopo é exclusivamente fotos-fonte com rótulos nominais de espécie
*A. bahianus*, *A. chirurgus*, *A. coeruleus* ou controle *A. tractus*, modalidade
subaquática natural e estado `dev_visual_reviewed` ou
`contextual_visual_reviewed`. Contexto só entra com o foco inequívoco declarado
pelos dois leitores. Não assume que uma foto de cardume contém vários exemplares
independentes. O controle é apenas distrator.

Para cada consulta-alvo com caixas aprovadas, excluem-se da galeria o mesmo SHA,
um evento-fonte não nulo literalmente igual e crédito fotográfico igual após
casefold e colapso de espaços. A regra atual
`leave_declared_provenance_component_out_v2` exclui toda a componente
transitiva de proveniência (incluindo voucher, captura e documento) calculada
no registro completo, mesmo por pontes fora da galeria. Pares com evento
ou crédito ausentes em qualquer lado também são excluídos, e uma consulta
com evento/crédito ausente em qualquer registro da sua componente não tem
suporte. A versão 2 acrescenta identificadores explícitos de observação e
foto iNaturalist (incluindo tamanhos da mesma foto) e a variante literal de
atribuição CC BY do iNaturalist; o nome de exibição igual é apenas um proxy
conservador de exclusão, não identidade verificada. A versão 1 permanece nos
ensaios históricos; ver [replay de procedência](ACANTHURUS_EXPLICIT_PROVENANCE_REPLAY_20261231.pt-BR.md).
Empates usam SHA lexicográfico. Uma consulta precisa de pelo menos um vizinho
nominal da mesma espécie e um de outra classe; sem ambos é contabilizada como
sem suporte, não pontuada ou imputada. Contagens das duas causas podem se
sobrepor. Controle não é uma consulta-alvo. Nenhuma dessas regras garante
independência verdadeira entre fotos, indivíduos ou coortes.

A saída JSON contém status de desenvolvimento, pins dos dois manifestos, pin e revisão do encoder (se usado), flags explicitamente negativas e contagens agregadas:
ativos-alvo/controle, contexto, omissões de caixa, consultas com/sem suporte e
acertos do vizinho nominal por descritor/vista. Não imprime dados pessoais,
IDs, caminhos, imagens, medidas percentuais ou classificação. A confiança é sempre null; model_eligible, training_performed, scientific_validation e independence_certified são sempre false. Erros são genéricos. Não há treinamento.
