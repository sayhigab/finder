# BioCLIP: duas alternativas textuais de cor de margem (fase 1)

Experimento de desenvolvimento de atributos visuais, **não** classificação
de espécie, observação confirmada de caráter, calibração, treinamento ou
validação. Uma lista de afinidades textuais de um modelo não estabelece
que a cor biológica esteja presente. O estado permanece sempre unknown,
inclusive se uma alternativa nominal vem primeiro.

## Prompts fixos antes dos resultados

Fase 1 cobre somente as duas regiões já revisadas (caudal posterior e
margem dorsal). O caráter de barras no flanco fica para uma fase futura
com região/visibilidade e leitura específicas, sem inferir presença ou
ausência do rótulo da espécie.

| Caráter | Estado nominal | Prompt literal |
|---|---|---|
| caudal_posterior_margin_colour | yellow_orange | A close-up underwater photograph of a fish tail fin with a yellow or orange posterior edge. |
| caudal_posterior_margin_colour | white_light_blue | A close-up underwater photograph of a fish tail fin with a white or light blue posterior edge. |
| dorsal_margin_colour | orange_red | A close-up underwater photograph of a fish dorsal fin with an orange or red margin. |
| dorsal_margin_colour | light_blue_white | A close-up underwater photograph of a fish dorsal fin with a light blue or white margin. |

Regra `bioclip_two_fixed_english_colour_contrasts_regional_v1`,
SHA-256 da representação canônica das quatro alternativas, IDs de caráter
e respectivas regiões:
`347edf09298a64dd5a77ee88a47681eb343f6ca656ffe6ddf3e3fedde980df56`.

Nenhum nome taxonômico nos prompts. São duas alternativas positivas e
incompletas de cor por atributo, não diagnósticos nem lista exaustiva de
estados possíveis. Não modificar prompts após visualizar resultados.

## Uso privado

Reutiliza exatamente os manifestos de registro, caixas focais e caixas
regionais aprovados e pinados por dois leitores conforme
[SOURCE_PHOTO_PARTS_DEV.pt-BR.md](SOURCE_PHOTO_PARTS_DEV.pt-BR.md).
O CLI seleciona **um** record_id privado do desenvolvimento já visto,
não uma nova consulta ou dado de teste. O rótulo nominal de espécie da
referência não entra nos prompts, no ranking ou na saída. O registro
determina somente o universo documental autorizado de referências.

Todas as originais/manifestos são verificados pelos guardas existentes,
raiz POSIX absoluta, owner-only, fora de Git, sem symlinks/hard links.
Os pesos/config BioCLIP oficiais são locais, exatos e verificados antes
de importar/carregar o modelo, pelo mesmo mecanismo restrito
[SOURCE_PHOTO_BIOCLIP_DEV.pt-BR.md](SOURCE_PHOTO_BIOCLIP_DEV.pt-BR.md).
Não há instalação, download, Hub, API, rede ou fallback automáticos.
Ambiente CPU opcional já pinado (Torch 2.6.0+cpu, OpenCLIP 2.32.0,
torchvision 0.21.0+cpu). Nenhuma dependência obrigatória nova.

```sh
PYTHONPATH=src python -m finder_audit.source_photo_bioclip_trait \
  --private-root /caminho/privado \
  --usage development_only_not_independent \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes boxes.json --boxes-sha256 "$BOXES_SHA256" \
  --holds current-holds.json --holds-sha256 "$HOLD_SHA256" \
  --regions regions.json --regions-sha256 "$REGIONS_SHA256" \
  --record-id "$PRIVATE_RECORD_ID" \
  --bioclip-weights bioclip.bin --bioclip-config bioclip-config.json
```

O manifesto atual de retenções por direitos é obrigatório, mesmo quando a lista está vazia.
Deve corresponder ao registro pinado; use caixas e regiões filtradas se houver retenções.
O recibo contém `rights_hold_manifest_sha256`. Resultados antigos continuam históricos,
não constituem revisão atual dos direitos. Veja [o protocolo de retenção](SOURCE_PHOTO_RIGHTS_HOLD_DEV.pt-BR.md).

As duas regiões devem ser perceptíveis segundo dois leitores, sem marca,
IoU ≥0,70, união ≥2% do focal e recorte ≥50×30 pixels, como no protocolo
comum. Se qualquer região não pertencer ao subconjunto comum aprovado,
ambos os atributos ficam inconclusivos, sem carregar encoder. Não
procurar outra região, alterar crop, imputar visibilidade ou deduzir
ausência. A revisão de região **não é** anotação do estado de cor.

O modelo BioCLIP congelado usa o mesmo transform oficial de imagem dos
experimentos anteriores, aplicado à respectiva região. O tokenizer
`open_clip.tokenize` usa o BPE local empacotado na versão pinada,
context_length 77, sem prompt fornecido externamente. Os tokens e
vetores são validados; `encode_text(normalize=True)` e
`encode_image(normalize=True)` rodam em CPU/inference_mode. Não há
softmax, score exportado, ajuste, limiar de cor ou limiar de confiança.
O BPE é vinculado pela versão do pacote local, não por um segundo pin
independente de arquivo de vocabulário nesta fase.

## Interpretação e limites

Por atributo, compara apenas as duas afinidades internas dos vetores
normalizados da região e dos prompts. Em empate exato, lista vazia e
condição equal_nominal_affinity. Caso contrário, emite somente os dois
IDs de estados ordenados e condição de região declarada observável.
A observabilidade declarada não foi verificada pelo modelo. Afinidades
diferentes não implicam que nenhuma alternativa seja de fato observável
ou correta; se a margem é de outra cor, o ranking ainda é incompleto.
Nenhum estado confirmado, nenhum táxon, rank taxonômico suportado ou
probabilidade. A resposta sempre abstain, confiança null e state unknown.

Não calcula acurácia, contagem de acertos, confusão ou métrica de
caráter, porque dois rótulos de estado concordantes e congelados antes
dos scores não são fornecidos por esta entrada. Para uma comparação real
futura, seriam necessários rótulos de estado independentes, pré-fixados,
visibilidade adequada, estados desconhecidos e protocolo de avaliação
separado. Eventual sobreposição entre fotos públicas e pré-treinamento
é desconhecida. Luz/água, ganho espectral, reflexo e fundo podem dominar
a aparência; o transform central pode cortar partes de uma margem.

A saída não inclui prompts arbitrários, IDs/caminhos privados, imagens,
tokens, vetores, afinidades numéricas ou o rótulo da espécie. Inclui pins
dos manifestos/encoder, hash dos prompts fixos e flags explicitamente
negativas. Não grava foto nem descritor. Os testes são sintéticos com
tokenizer/encoders simulados; nenhum peso real ou foto privada foi usado
para desenvolver esta implementação.
