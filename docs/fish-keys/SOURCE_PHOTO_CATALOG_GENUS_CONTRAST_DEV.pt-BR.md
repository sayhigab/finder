# Contraste finito de gêneros por catálogo (desenvolvimento)

Variante independente de `source_photo_genus_contrast`, com catálogo
pré-declarado e SHA-256 fixado antes dos resultados. Não substitui o
protocolo Acanthurus, não faz identificação/validação, não lista todos os
peixes, não usa família como prompt e não exclui outros gêneros ou regiões.
A linhagem de família vem exclusivamente da declaração do catálogo, ao lado
de cada gênero nominal ranqueado; não é inferência de família pela imagem.

## Contrato de entrada

JSON UTF-8, no máximo 1 MiB, chaves exatas e sem duplicatas:

- `schema`: `finder-finite-genus-catalog-v1`.
- `usage`: `development_only_not_independent`.
- `catalog_note`: texto imprimível não branco, até 500 caracteres; não vai ao modelo ou saída.
- `genera`: 1–512 objetos, ordem lexicográfica estrita por `name`. Cada objeto
  contém exatamente `name`, `aphia_id`, `family_name`, `family_aphia_id`,
  `source_checklists`, `predeclared_contrast`. Nomes científicos nominais de
  gênero/família devem corresponder ao padrão ASCII `[A-Z][a-z]+`, até 80 caracteres, e IDs
  são inteiros positivos (não booleanos). IDs de gênero únicos, relação
  biunívoca nome↔ID para famílias; nenhum ID compartilhado entre ranks.
  `source_checklists` é uma lista ordenada, sem duplicatas, limitada às
  strings `noronha-schmid-2020` e `noronha-soto-2001`. Uma lista vazia só é
  válida com `predeclared_contrast: true` (booleano explícito). A estrutura e
  o pin não autenticam a taxonomia, a presença regional ou a fonte declarada:
  esta verificação documental independente precede o congelamento do catálogo.

Arquivos privados separados, absolutos por diretório raiz POSIX 0700 fora
Git, basenames simples, regulares 0600, sem links. Foto RGB JPEG/PNG de
**desenvolvimento** e seu SHA fixo; pesos/config oficiais locais mesmos do
[comparador BioCLIP](SOURCE_PHOTO_GENUS_CONTRAST_DEV.pt-BR.md), CPU exato,
sem downloads nem fallback em pickle inseguro. Caixa manual facultativa
normalizada 0–1000 após orientação EXIF, área≥5%, recorte≥160×90.

Desde 02/01/2027, os dois contrastes exigem também o registro e manifesto
de retenções atuais, ambos com pin, inclusive se não houver retenções.
O mesmo preflight de metadados do upload rejeita a identidade digital
retida (incluindo alias vinculado), conflito taxonômico ou contexto
documental conhecido **antes de ler/decodificar a consulta**. Não lê
originais da galeria nem usa seus rótulos como prompts; a identidade
da foto não registrada continua não certificada. O recibo vincula os
dois pins e mantém `rights_authority_certified: false`.

```bash
PYTHONPATH=src python -m finder_audit.source_photo_catalog_genus_contrast \
  --private-root /absolute/private-dev \
  --query development.png --query-sha256 "$QUERY_SHA256" \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --holds holds.json --holds-sha256 "$HOLDS_SHA256" \
  --catalog catalog.json --catalog-sha256 "$CATALOG_SHA256" \
  --bioclip-weights model.bin --bioclip-config open_clip_config.json \
  --usage development_only_not_independent \
  --query-box 100 100 900 900
```

Só os nomes de gênero validados, nos formatos exatos `{genus}` e
`a photo of {genus}`, são tokenizados em lotes de 16 por formato (último lote
pode ser menor). Vetores unitários float32/512, afinidade por produto escalar,
listas separadas por formato e vista (`whole` e `manual_crop`, se solicitada).
Empates exatos compartilham posição e são exibidos alfabeticamente. Nenhuma
posterior fusão, limiar ou calibração. A saída fornece `catalog_sha256`,
contagens, pins públicos e cada entrada `genus`, `genus_aphia_id`, `position`,
`family_name`, `family_aphia_id`; não emite notas, origem da foto, SHA da
consulta, vetores, afinidades ou probabilidades. Sempre `status: abstain`,
`identified_taxon: null`, `supported_taxonomic_rank: null`,
`confidence: null`, `scientific_validation: false`,
`catalog_authenticity_certified: false`, `unknown_rejection_validated: false`.
Uma posição nominal alta ou concordância não estabelece espécie, gênero,
família, identidade, exclusão geográfica ou rejeição geral de desconhecidos.
Pré-treino do backbone e sua sobreposição com a foto não são certificados.

```bash
PYTHONPATH=src python -m unittest discover -s tests \
  -p test_source_photo_catalog_genus_contrast.py -v
```
