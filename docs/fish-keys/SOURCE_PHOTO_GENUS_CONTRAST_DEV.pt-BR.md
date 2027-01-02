# Consulta exploratória de contraste finito de gêneros com BioCLIP

CLI opcional separada; não integra a consulta dupla, não classifica e não valida
identidade taxonômica. Este ensaio de desenvolvimento usa uma foto local e o
BioCLIP congelado (ViT-B/16), sem treinamento, galeria, lookup taxonômico,
metadados de rótulo, prompts livres, rede ou download automático. A abundância e
sobreposição de gêneros no pré-treino continuam desconhecidas.

O conjunto explícito, fixado antes dos resultados, é: **Abudefduf, Acanthurus,
Chaetodon, Haemulon, Halichoeres, Mugil, Naso, Scarus, Sparisoma, Stegastes**.
Para cada gênero `G`, as duas entradas de texto são exatamente `G` e
`a photo of G` (sem pontuação adicional). O tokenizer BPE local do OpenCLIP
usa 77 tokens, vocabulário 49.408. Os vetores normalizados de imagem/texto
(512 float32, norma unitária, finitos) produzem duas ordens nominais de
afinidade por produto escalar. Posições iguais no caso de empate exato são
mantidas e apresentadas alfabeticamente; não são desempates científicos.
A imagem inteira e o recorte manual opcional são exibidos em vistas separadas,
sem fusão de listas, calibração, limiar, softmax ou probabilidade.

## Comando

Preparar previamente diretório POSIX absoluto fora do Git, dono atual, modo
0700, com arquivos regulares distintos, sem links, modo 0600. Usar somente
foto de desenvolvimento autorizada, não reservar/abrir holdout neste CLI.
O SHA-256 da foto deve ser fixado antes da consulta. Pesos/config oficiais já
locais (nenhuma busca automática), as mesmas constantes e o carregador
restrito do comparador BioCLIP; PyTorch CPU 2.6.0+cpu, torchvision 0.21.0+cpu,
OpenCLIP 2.32.0. O checkpoint é o oficial `imageomics/bioclip` revisão
`ce901ab3c6a913f9e9ef94ce6d27761069f4f01c`, 598.599.013 bytes, SHA-256
`e380384f0c30d425d8c6c40f24471f9dd497fbdfa734a89c461a94aee95f0ef4`; config
SHA-256 `86d418d7046fa9212ab70eb7cb3deeef02be46f39d7948bad5dc7649f8277208`.
O carregamento exige apenas tensores CPU, `weights_only=True`, scanner de
classes inseguras vazio, sem fallback para pickle arbitrário. O Python de
inferência deve ser aquele com as dependências opcionais já preparadas.

Desde 02/01/2027, os dois contrastes exigem também o registro e manifesto
de retenções atuais, ambos com pin, inclusive se não houver retenções.
O mesmo preflight de metadados do upload rejeita a identidade digital
retida (incluindo alias vinculado), conflito taxonômico ou contexto
documental conhecido **antes de ler/decodificar a consulta**. Não lê
originais da galeria nem usa seus rótulos como prompts; a identidade
da foto não registrada continua não certificada. O recibo vincula os
dois pins e mantém `rights_authority_certified: false`.

```bash
PYTHONPATH=src python -m finder_audit.source_photo_genus_contrast \
  --private-root /absolute/private-dev \
  --query development.png --query-sha256 "$QUERY_SHA256" \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --holds holds.json --holds-sha256 "$HOLDS_SHA256" \
  --bioclip-weights model.bin --bioclip-config open_clip_config.json \
  --usage development_only_not_independent \
  --query-box 100 100 900 900
```

Retirar `--query-box` para uma consulta só da imagem inteira. Caixa manual da
imagem orientada por EXIF (`x0,y0,x1,y1`, inteiros 0–1000) com área mínima 5%
e recorte mínimo de 160×90 pixels; não é detecção automática. JPEG/PNG RGB
opaco, limites de tamanho/decodificação e SHA são validados antes do runtime.

A saída JSON contém schema `finder-source-photo-genus-contrast-v1`, pins
públicos do encoder/prompts e as listas dos dez gêneros com posições nominais
para cada vista e cada formato. Não contém hash/identidade da foto, caminhos,
vetores, afinidades numéricas ou metadados privados. A resposta é **sempre**
`status: abstain`, `confidence: null`, `identified_taxon: null`,
`supported_taxonomic_rank: null`, `unknown_rejection_validated: false`,
`scientific_validation: false`, `model_eligible: false`. Nenhuma posição alta,
mesmo concordante entre vistas e formatos, estabelece gênero ou exclusão de
outros gêneros que nem estão nesse universo finito. Não comparar CPU/qualidade
biológica a partir dos testes sintéticos; são testes de contrato de software.

```bash
PYTHONPATH=src python -m unittest discover -s tests \
  -p test_source_photo_genus_contrast.py -v
```
