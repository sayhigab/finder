# Extração de embeddings de desenvolvimento (Stegastes)

Componente experimental **development-only**, complementar à
[referência de gênero](STEGASTES_REFERENCE.pt-BR.md). Não executa scores,
não congela galeria, não calibra, não lê teste, não treina nem publica pesos,
não valida espécies nem indica confiança. Executa somente DINOv2 small
congelado, CPU, CLS final 384, exatamente a revisão, SHA-256 dos pesos,
configuração e letterbox RGB 224 já fixados no projeto. O loader local
verifica os bytes de pesos/configuração e não usa Hub ou pickle; conexões
Python ficam bloqueadas durante a extração. Se faltarem os pesos ou
dependências opcionais, a CLI falha, sem baixar/instalar.

## Custódia privada e revisão

Use POSIX, uma pasta dedicada absoluta chamada `stegastes-development`,
fora de Git, pertencente ao usuário e modo 0700. Não guarde validation/test
ou qualquer dado reservado nela. Todos os arquivos de entrada são
basenames iniciados por `dev-`, modo 0600, sem symlinks/hardlinks.
Nomes/segmentos reservados são rejeitados; a CLI não aceita opções de
validation/test. Imagens só são lidas com os nomes ligados ao HMAC do asset
(`dev-<64hex>.jpg` ou `dev-<64hex>.png`). Esse isolamento não prova que um
operador não renomeou ou copiou indevidamente conteúdo: custody e revisão
independentes são indispensáveis, e permanecem externas.

A revisão independente, anterior a qualquer score, deve confirmar licença,
identificação taxonômica de gênero, relação evento/focal/coorte, metadados
históricos, origem, foto natural opaca, focal no quadro inteiro e ausência
de texto, marcação/contexto artificial ou informação identificadora impressa
na imagem. A CLI verifica declarações e digests; não faz OCR, reconhecimento
de contexto, certificação de taxonomia ou assinatura de revisão.
Fundos naturais ainda podem conter pistas espúrias. Declarações falsas ou
incertas bloqueiam uso; não se fabricam aprovações.

JPEG/PNG RGB opaco, quadro único e dimensões/bytes limitados conforme
guard existente. O arquivo preparado deve estar sem EXIF, XMP, IPTC,
comentários, transparência/alpha ou metadados textuais. Inspeção de Pillow
rejeita EXIF e metadados expostos, exceto cabeçalhos JFIF/dpi inócuos de JPEG;
não é uma auditoria de todos os segmentos proprietários/ocultos. Preparação
e remoção de metadados, se necessárias, são externas e devem preceder revisão
e pin do arquivo final. Não modifica imagem nesta CLI, não corta o quadro,
mantém proporção pelo letterbox já definido, não entrega metadados ao
encoder.

Development é histórico global até 2023-12-31, Brasil recente e dados
reservados não são aceitos. Antes de abrir pesos ou imagens, requer suporte
de galeria de pelo menos 20 eventos proxy por categoria, todos os grupos
revisados e as declarações do protocolo binário. O ativo focal não pode
cruzar eventos ou rótulos; grupo de captura/evento continua proxy, não
prova de independência. O revisor deve usar HMACs consistentes e não
inventar coortes. O extrator não vê metadados das partições reservadas,
portanto não certifica disjunção entre partições; essa checagem continua
na bancada de referência em sua etapa apropriada.

## Contratos JSON fechados

Obtenha os objetos fixos para revisão, sem acessar dados:

```sh
python -c 'from finder_audit.stegastes_dev_extractor import RULE; from finder_audit.stegastes_reference import SPEC; import json; print(json.dumps({"rule":RULE,"protocol":SPEC}))'
```

Manifesto fonte: schema `finder-stegastes-development-source-v1`,
`stage` = `development`, `protocol` = SPEC exato, `rule` = RULE exato,
`group_domain` (HMAC namespace do protocolo), `external_collection` =
false, `independently_reviewed`, `before_scores`, `groups_complete`,
`licenses_checked`, `labels_reviewed` (true) e `rows`.

Cada linha contém os campos do manifesto de referência **exceto** o
`embedding_sha256`: `label`, `source`, `date`, `country`, `asset`,
`image_sha256`, `observer`, `site`, `credit`, `event`, `asset_group`,
`cohort`. Além disso:
- `source_asset` HMAC de identidade única na fonte (não da plataforma).
  Repetir o provedor no campo `source` é permitido, repetir o ativo não.
- `role` = `development`, `family` = `Pomacentridae`, `genus` exato
  revisado, `genus_reference` texto privado da evidência taxonômica.
  `genus` = `Stegastes` exige rótulo `stegastes`; outro gênero revisado
  de Pomacentridae exige `other_pomacentridae`.
- `image` basename exatamente ligado ao asset, `image_bytes` tamanho
  exato do arquivo, `image_sha256` digest revisado da imagem final.
- `natural_focal_reviewed`, `full_frame_reviewed`,
  `opaque_rgb_reviewed`, `no_text_or_context_markers_reviewed`,
  `metadata_and_location_removed_reviewed`, todos true.

Aprovação externa separada: schema `finder-stegastes-development-approval-v1`,
`stage` = `development`, `rule` = RULE, `protocol` = SPEC,
`source_manifest_sha256`, `evidence_sha256` (arquivo privado não vazio
de evidência), `approval_effective`, `independent_review`,
`feature_extraction_approved`, `development_only_no_reserved_access`
(todos true). O revisor fixa SHA-256 da aprovação, que por sua vez fixa
manifesto fonte e evidência. Nenhuma dessas autorizações é produzida pela
CLI. A futura aprovação da galeria exige revisão separada dos dois arquivos
produzidos e de seus pins, conforme a bancada de referência.

## Uso

Copiar (ou fornecer) somente os pesos/configuração locais **já autorizados
e pinados**, com basenames de desenvolvimento. Não obter novos pesos.
Exemplo com marcadores de pin, não autorizações:

```sh
python -m finder_audit.stegastes_dev_extractor \
  --private-root /abs/stegastes-development \
  --approval dev-approval.json --approval-sha256 PIN_EXTERNO \
  --evidence dev-evidence.txt --source-manifest dev-source.json \
  --weights dev-model.safetensors --config dev-config.json \
  --output dev-extracted
```

A pasta de saída **nova** 0700 contém dois arquivos 0600
`dev-manifest.json` e `dev-features.json`, compatíveis com
`stegastes_reference.read_manifest` e `read_features`. Ambos contêm somente
metadados/embeddings privados, sem pixels ou pesos. Os vetores finitos são
serializados por canonical JSON; o hash de cada vetor liga a linha correspondente.
A verificação de compatibilidade e hashes ocorre antes da escrita.
Os arquivos completos são publicados individualmente por link exclusivo
(sem sobrescrever); manifesto por último como marcador de conclusão.
Interrupção pode deixar pasta incompleta, que nunca deve ser reutilizada.
O stdout é somente agregado com SHA-256 dos dois arquivos e suporte,
`model_eligible:false`, `confidence:null`, nenhuma aprovação fabricada.
Depois da revisão externa, os arquivos privados podem ser fornecidos à
CLI de galeria; ainda não representam treino nem uma alegação de acurácia.

Testes: imagens artificiais minúsculas e encoder mockado apenas; ligação
manifesto/vetores, shape/dtype/NaN/zero, aprovação/role/data, duplicação,
symlink, nomes reservados, EXIF/alpha e saída exclusiva. A CLI real em
processo separado falha com pesos/configuração fictícios. Não houve execução
de modelo real, leitura de dados reais nem teste científico.
