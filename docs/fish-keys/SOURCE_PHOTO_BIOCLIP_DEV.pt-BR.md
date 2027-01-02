# BioCLIP congelado: recuperação nominal (desenvolvimento)

Esta bancada compara vizinhos nominais de fotos-fonte já vistas e não
independentes. Não usa o encoder textual do CLIP, prompts, probabilidades,
classificador, treinamento ou validação. A sobreposição de dados de
pré-treinamento com fotos públicas (inclusive iNaturalist) **não é conhecida
nem certificada**. Não use os resultados para escolher o método depois do
ensaio, afirmar acurácia ou promover um modelo científico.

## Artefatos e ambiente opcionais

O encoder é [imageomics/bioclip](https://huggingface.co/imageomics/bioclip)
ViT-B/16, revisão exata `ce901ab3c6a913f9e9ef94ce6d27761069f4f01c`.

| Artefato | SHA-256 |
|---|---|
| Pesos oficiais (598.599.013 bytes) | `e380384f0c30d425d8c6c40f24471f9dd497fbdfa734a89c461a94aee95f0ef4` |
| Configuração oficial | `86d418d7046fa9212ab70eb7cb3deeef02be46f39d7948bad5dc7649f8277208` |

O CLI exige o ambiente local exato já preparado: PyTorch **2.6.0+cpu**,
OpenCLIP **2.32.0**, torchvision **0.21.0+cpu**. Não há dependência obrigatória
nova para o Finder nem instalação automática. Não usa Hub, chamadas externas,
acesso a GPU ou alternativa de versão silenciosa.

A raiz é POSIX absoluta, owner-only e fora do Git, basenames distintos, sem
symlinks/hard links. As configurações e pesos são lidos pelo descritor de
diretório privado e verificados por tamanho e SHA antes da desserialização;
nenhuma reabertura por caminho nem mmap do checkpoint. O carregador usa
`BytesIO` dos mesmos bytes verificados, limpa a allowlist de globals somente
do processo CLI, exige `get_unsafe_globals_in_checkpoint == []` e
`torch.load(weights_only=True, map_location="cpu")`. Exige dicionário de
chaves string e tensores CPU, e carrega estritamente a arquitetura da
configuração pinada. Sem pickle irrestrito, permissões extras, fallback ou
download. A limpeza da allowlist é local ao processo, não altera arquivos de
configuração ou instalações; execute como CLI separado.

## Execução

Reutilize os artefatos privados de
[SOURCE_PHOTO_RETRIEVAL_DEV.pt-BR.md](SOURCE_PHOTO_RETRIEVAL_DEV.pt-BR.md),
incluindo o registro, todas as originais e as caixas aprovadas por revisão
dupla antes dos resultados. Exemplo (variáveis representam hashes reais):

```sh
PYTHONPATH=src python -m finder_audit.source_photo_bioclip \
  --private-root /caminho/privado \
  --usage development_only_not_independent \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes boxes.json --boxes-sha256 "$BOXES_SHA256" \
  --holds current-holds.json --holds-sha256 "$HOLD_SHA256" \
  --bioclip-weights model.bin --bioclip-config config.json
```

O manifesto atual de retenções por direitos é obrigatório, mesmo quando a lista está vazia.
Deve corresponder ao registro pinado; use caixas e regiões filtradas se houver retenções.
O recibo contém `rights_hold_manifest_sha256`. Resultados antigos continuam históricos,
não constituem revisão atual dos direitos. Veja [o protocolo de retenção](SOURCE_PHOTO_RIGHTS_HOLD_DEV.pt-BR.md).

DINOv2-small opcional, somente com par de basenames locais distintos e pins
oficiais já definidos: `--dino-weights model.safetensors --dino-config dino-config.json`.
Quando ambos são usados, comparam o MESMO conjunto, mesmos recortes e filtros.
Os encoders são carregados em sequência para evitar manter ambos os modelos
inteiros simultaneamente; não há cache ou gravação de descritores/imagens.
O formato binário BioCLIP exige memória adicional: pesos brutos ~571 MiB,
estado tensorial e modelo durante a carga. O smoke test sintético de ambos os
encoders no cloud, quatro fotos e duas vistas, usou ~2,10 GiB de pico RSS
e 10,77 s (uma execução, CPU). Isso não é medição no hardware do Gabriel,
garantia de RAM mínima ou benchmark de tempo de resposta.

## Comparação fixa

BioCLIP autoconstrói a arquitetura oficial
`open_clip.CLIP(**config["model_cfg"])`, congela parâmetros em eval CPU e chama
somente `encode_image(normalize=True)` sob inference_mode. O transform oficial
de avaliação usa 224 pixels, bicubic, lado menor e recorte central, mean/std
do config. Isso pode cortar partes do corpo na vista inteira; não representa
equivalência entre o pré-processamento BioCLIP e o DINOv2. A transformação é
fixa, sem retune. Os vetores de imagem têm 512 dimensões.

O CLI recompõe o audit do registro, exige originais com bytes/pins verificados,
caixas de foco aprovadas e reusa o agregador de recuperação anterior. Compara
whole e crop separadamente, usa o mesmo cosseno e desempate por SHA, exclui
pares de SHA/evento/crédito iguais ou proveniência ausente e toda componente
transitiva declarada da consulta no registro completo, incluindo pontes
fora da galeria (`leave_declared_provenance_component_out_v2`). Uma consulta só
tem suporte nominal quando resta outro exemplo da classe e contraclasse.
Controle `A. tractus` é distrator, não consulta-alvo. Não há teste independente,
a população é de desenvolvimento. A saída contém contagens agregadas de
vizinho nominal e denominador por vista/método, pins de artefatos e flags
negativas de elegibilidade, treino, validação e independência, confiança null;
não imprime IDs, caminhos, imagens, vetores ou escores individuais. Erros
de hash, formato, ambiente ou carregamento são genéricos, exit 2, sem resultado.
