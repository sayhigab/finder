# Entrada única de desenvolvimento: foto, revisão focal e contexto

O comando anterior de consulta dual e recuperação documental já executou
as duas etapas reais, mas exigia um recibo intermediário e podia gerar
pistas para uma cena inadequada. A comparação em
[controles fora do focal](ACANTHURUS_OUTSIDE_FOCAL_DEV_20261231.pt-BR.md)
demonstrou que até um recorte sem peixe óbvio pode coincidir nominalmente
com a espécie de origem. A caixa proposta por um detector também não
comprova presença ([ensaio DeepFish](ACANTHURUS_BR_DEEPFISH_PRESENCE_DEV_20261231.pt-BR.md)).

Três alternativas: (1) manter duas chamadas e avisar apenas na documentação;
(2) aceitar automaticamente a caixa do detector, sem suporte científico
para presença/aprovação; (3) integrar revisão declarada, consulta e contexto
em uma chamada de desenvolvimento, recusando pistas sem evidência focal.
Escolhemos a terceira. Sem nova dependência obrigatória, limiar aprendido
ou alteração do comportamento histórico dos dois comandos anteriores.

## Como usar

Com a raiz privada POSIX e os artefatos oficiais já verificados, como
nos guias [consulta dual](SOURCE_PHOTO_DUAL_QUERY_DEV.pt-BR.md) e
[contexto documental](SOURCE_PHOTO_CANDIDATE_CONTEXT.pt-BR.md):

```sh
PYTHONPATH=src python -m finder_audit.source_photo_upload \
  --private-root /caminho/privado \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes boxes.json --boxes-sha256 "$BOXES_SHA256" \
  --holds holds.json --holds-sha256 "$HOLDS_SHA256" \
  --dino-weights dino.safetensors --dino-config dino-config.json \
  --bioclip-weights bioclip.bin --bioclip-config bioclip-config.json \
  --knowledge docs/fish-keys/knowledge \
  --species-ledger docs/fish-keys/knowledge/taxonomy-identities.json \
  --ledger-sha256 "$LEDGER_SHA256" --corpus-sha256 "$CORPUS_SHA256" \
  --usage development_only_not_independent \
  --focal unambiguous --pose lateral --marker absent \
  --query-box 100 100 900 900 < /caminho/minha-foto.jpg
```

A caixa acima é ilustrativa, não recomendação para toda foto. Use a menor
caixa que cubra o peixe focal visível, em coordenadas 0–1000 da imagem
orientada por EXIF. Declare `unambiguous` somente ao ver claramente um
indivíduo e `lateral` ou `oblique` conforme sua pose; `absent` somente
quando não houver rótulo/marcador visível. Em dúvida, use `unknown` ou
`context_only`. As três declarações têm padrão `unknown`. Uma imagem
RGB opaca JPEG/PNG, até 32 MiB e dentro do limite de pixels já estabelecido,
é obrigatória; a orientação e bytes são verificados em memória.
`--query-sha256` pode vincular um pin explícito da foto.

A ordem de abstenção na entrada é ausência de focal inequívoco declarado,
marcador presente/desconhecido, pose inadequada/desconhecida, caixa ausente,
caixa inválida/pequena (5% de área e 160×90 pixels no recorte). O estado
`review_required` retorna `query: null`, `documentary_context: null`
e não acessa a galeria, encoders, cache ou corpus. Falha de formato ou pin
é erro genérico exit 2 sem saída JSON. É revisão **declarada por operador
não autenticado**, não verificação por máquina de presença, foco, pose
ou espécie. Não invente declarações para liberar a consulta.

Quando a geometria declarada passa, a consulta dual é executada com uma
caixa manual, a guarda obrigatória `hash_geometry` (extra `geometry`,
sem fallback) e os mesmos filtros de procedência da galeria. O manifesto
atual declarado de holds e seu pin são obrigatórios, mesmo se a lista
for vazia após revisão. O comando verifica o manifesto antes de inspecionar
imagens da fonte. Caixas obsoletas que incluam um ativo em hold ou alias
digital da mesma foto bloqueiam toda a consulta. O registro histórico
preserva esses vínculos e seus metadados de inspeção congelados; bytes
são verificados, mas não se abre o ativo em hold como imagem para
reanalisar formato, geometria ou vetores. A consulta por SHA conhecido em
hold também é recusada pelo motor antes da inferência; a declaração de
direitos não é uma certificação jurídica.
Os dois modelos são os oficiais congelados, não um classificador
treinado pelo Finder. O recibo dual exato é transmitido em memória ao
leitor documental, com verificação de tamanho, SHA e estrutura; não se
grava a consulta nem o recibo. Se houver indicação de cópia, o motivo
e as listas vazias são preservados. Uma falha em qualquer fase impede
saída parcial. O cache dual, se utilizado, continua exigindo os dois
argumentos e pins prévios.

O rastreio geométrico também inclui representantes contextualizados de
cardumes/documentos que não entraram na seleção nominal, sem duplicar
comparações da galeria e sem ler pixels de ativos em hold. Uma versão
recomprimida ou reenquadrada de uma cena conhecida pode acionar revisão
mesmo quando o SHA não é conhecido; não há garantia de detectar toda
cópia nem de reconhecer a espécie.

O envelope `finder-source-photo-upload-dev-v1` contém `intake`, `query`
e `documentary_context` separados. Todo resultado permanece `abstain`,
sem táxon identificado, sem rank suportado e sem probabilidade. A
documentação da espécie não afirma que o Finder observou seus caracteres
na foto. Esta não é uma interface de classificação validada nem uma
aprovação de imagens de treino/teste. O intake informa
`declared_rights_hold_checked` e o pin somente quando o motor efetivamente
verifica o hold; uma decisão focal anterior mantém o campo false e pin
null. Desde 01/01/2027 UTC, o campo adicional
`query_rights_preflight_checked` sinaliza a verificação das identidades
digitais declaradas nos metadados pinados **antes** de abrir uma consulta
com declaração favorável. A declaração insuficiente recusa sem decodificar,
e não certifica os bytes como imagem válida. Uma identidade exata em hold
é recusada; uma foto conhecida de cardume (ou alias digital declarado)
recebe abstensão antes da decodificação, mesmo se o focal for declarado
favorável. Veja o [replay real do gate](ACANTHURUS_UPLOAD_PREDECODE_20270101.pt-BR.md).
Os comandos antigos permanecem disponíveis para reproduções
históricas sem esse novo gate; não os confundir com o fluxo de entrada
recomendado.

## Testes e replay do intake (31/12/2026 UTC)

- Cinco testes sintéticos exercitam validação das declarações/caixas,
  pin incorreto, ausência de saída parcial, nenhuma cópia intermediária,
  envio real do recibo à camada documental e a guarda fixada. O recibo
  de modelo para o caso aceito é sintético; não é nova inferência.
- Replay das 14 referências da galeria filtrada com caixas e declarações
  existentes: 14/14 passam a geometria. Não constitui nova leitura,
  porque são precisamente caixas que já passaram a regra original.
- Cinco fotos históricas antes de 2024, já vistas e anteriormente
  excluídas da comparação por focal não resolvido, foram submetidas via
  stdin real com `context_only`. Cinco retornaram
  `focal_unclear_or_unknown`, sem listas, contexto ou modelo. As
  referências aos artefatos inexistentes no comando dessa prova confirmam
  que o caminho de bloqueio não os acessa. Nenhuma foto em hold foi aberta.
  Nada prova rejeição automática de peixe ausente ou espécie desconhecida.

Reproduzir somente a checagem de entrada com os ZIPs privados fixados:

```sh
PYTHONPATH=src:. python -m experiments.source_photo_upload_intake_smoke \
  /privado/banco16 /privado/b-historico.zip /privado/cd-historico.zip
```

[Agregado de replay](ACANTHURUS_UPLOAD_INTAKE_DEV_AGGREGATE.json).
A cadeia anterior foi [executada com modelos reais](ACANTHURUS_BR_STDIN_CONTEXT_DEV_20261231.pt-BR.md).
O novo comando integrado também foi executado integralmente com os pesos
pinados, incluindo o controle de cópia e a verificação de não inspeção do
ativo em hold: [replay real da entrada](ACANTHURUS_UPLOAD_REAL_DEV_20261231.pt-BR.md).
Nenhuma nova foto, modelo treinado, teste independente ou medida de 80%
foi produzida.

## Recorte com original disponível

Para um arquivo de recorte nativo, acrescente os quatro argumentos abaixo
à chamada acima e envie o recorte via stdin (não o original). As coordenadas
`--query-box` continuam relativas ao recorte; `--source-rect` é o retângulo
original orientado por EXIF, em pixels inteiros semiabertos. Exemplo apenas
ilustrativo, a ser substituído pelas coordenadas reais:

```sh
--source-file original.jpg --source-sha256 "$ORIGINAL_SHA256" \
--source-rect 100 200 750 600 --source-focal unambiguous
```

`original.jpg` deve estar na raiz privada owner-only; SHA independente
obrigatório. A declaração focal refere-se ao original, e em dúvida deve ser
`context_only` ou `unknown`. O original e o recorte são conferidos por
igualdade de pixels RGB, sem redimensionamento. Área e piso de pixels
referem-se à imagem original; uma cena de cardume contextual conhecida
continua bloqueada. O motor recebe a identidade do original, preservando
a exclusão de procedência. O campo `source_crop_provenance` distingue
recorte verificado de origem não fornecida. Nenhuma das opções autentica
a declaração visual ou confirma espécie. [Ensaio real de dispatch](ACANTHURUS_BOUND_CROP_UPLOAD_20270101.pt-BR.md).

## Entrada de campo natural: declaração de ambiente e orientação (02/01/2027)

No [novo lote antigo de Acanthurus](ACANTHURUS_PRE2024_MULTIVIEW_20270102.pt-BR.md),
19 das 31 fotos mostravam superfície/refração incerta e uma ambiente incerto;
apenas oito eram vistas subaquáticas com indivíduo focal e pose utilizável.
Aumentar o número de fotos da mesma observação não recuperou os grupos sem
vista adequada. A entrada anterior exigia apenas foco, marcador, pose e
caixa; uma declaração favorável podia não distinguir superfície de imersão.
Escolhemos acrescentar uma declaração explícita de ambiente de campo, em
vez de usar automaticamente a caixa do detector ou exigir muitas fotos.

Ao comando acima, acrescente `--field-environment natural_underwater`
**somente** se a fotografia mostrar claramente um peixe em ambiente
subaquático natural. `surface_uncertain`, `controlled`, `other` ou `unknown`
são alternativas explícitas que retornam revisão, sem decodificar pixels,
acessar a galeria ou executar encoders. Quando a entrada é um recorte
vinculado ao original, declare também `--source-environment natural_underwater`
se o **original** mostrar o mesmo ambiente; ausente, incerto ou diferente
bloqueia a revisão antes da confirmação de pixels. Não alterar ou omitir o
original para obter passagem pelo gate. A versão sem `--field-environment`
permanece o fluxo legado por compatibilidade, **não** um atestado de campo.
Não é válido fornecer `--source-environment` sem modo de campo e original
vinculado. Todas as verificações anteriores de direitos, identidade,
focalidade, geometria e cópia continuam necessárias quando passam as novas
declarações. A saída preserva abstenção e nenhuma confiança/calibração.

O objeto `intake.field_capture` aparece somente quando o modo de campo
é solicitado; declara ambiente e ambiente da origem, ambos não autenticados
(`field_environment_verified: false`), e um `guidance_code` de orientação,
não um caráter ou identificação. Exemplos:

- `capture_clear_submerged_view_if_safe`: evite fotografar pela superfície
  com refração; uma foto diferente só se for possível sem perturbar o peixe.
- `review_unmodified_original_environment`: reveja o contexto original,
  não a mera aparência do recorte.
- `choose_one_visible_fish`: destaque um único candidato; não atribuir a um
  cardume a espécie de uma legenda.
- `seek_side_view_of_same_fish_if_safe`: preferir outro ângulo lateral do
  mesmo indivíduo, nunca capturar/punir o animal para obter a foto.
- `select_manual_focal_box` / `seek_larger_clear_focal_view_if_safe`: faltou
  caixa ou detalhe suficiente; não ampliar artificialmente a origem.
- `review_missing_diagnostic_regions_if_available`: a declaração passou;
  ainda não é uma identificação, e uma segunda vista só ajuda se mostrar
  detalhe faltante do mesmo indivíduo sem misturar observações.

### Replay de entrada com fotografias reais

[Script](../../experiments/acanthurus_field_environment_replay.py) usa hashes
pinados das 31 fotos e revisão cega sequencial, sem abrir modelos, galeria ou
decodificar a imagem dentro da entrada. Todas 31 retornaram abstenção:
20 por ambiente não declarado natural; três por focal; oito por marcador
não revisado. Não inventamos marcação ou caixa. Num contrafactual com
marcador favorável, oito continuam a exigir caixa manual. Outro
contrafactual, com declaração artificial de foco/pose/caixa favoráveis,
bloqueou as 20 cenas não naturais/incertas antes da entrada visual; 20/20
com original de ambiente não natural declarado também ficaram bloqueadas.
Não afirmamos que o caminho legado teria aprovado direitos, geometria ou
inferência: apenas a declaração favorável anterior não verificava ambiente.
Duas chamadas CLI reais (<em>sem</em> arquivos de modelos e galeria) confirmaram
as duas rejeições esperadas, de ambiente e de ambiente da origem. Nenhuma
identidade, região ou espécie foi verificada automaticamente pelo gate.
[Agregado](ACANTHURUS_FIELD_ENVIRONMENT_REPLAY_DEV_AGGREGATE.json).

## Alternativa local com DINOv2 FP32 ONNX (02/01/2027)

A entrada acima exige os dois encoders e o runtime pesado do BioCLIP.
Uma alternativa seria quantizar o DINOv2, mas a
[comparação anterior](ACANTHURUS_DINO_ONNX_PARITY_20270102.pt-BR.md)
já demonstrou mudanças nas sugestões nominais em INT8. Outra alternativa
é manter a consulta ONNX separada da revisão focal e do contexto, que
obriga o usuário a recompor a cadeia manualmente. A variante abaixo integra
o grafo FP32 já verificado, sem PyTorch/BioCLIP, **sem** substituir a
consulta dual ou simular concordância entre modelos.

No comando anterior, retire os quatro argumentos `--dino-weights`,
`--dino-config`, `--bioclip-weights` e `--bioclip-config` e qualquer cache
dual; em seu lugar acrescente:

```sh
--onnx-graph dino-a.onnx
```

O grafo permanece privado e deve ser exatamente o artefato FP32 reproduzido
no [ensaio ONNX](ACANTHURUS_DINO_ONNX_QUERY_20270102.pt-BR.md), 88.453.520
bytes, SHA-256 `f012208167b8c368806a8e2ca9ae4566045facb1efa0806a09dd3fd8a1b3a356`.
Requer ONNX Runtime CPU **1.22.1** e OpenCV para a guarda obrigatória de cópia;
não baixa pesos nem instala dependências automaticamente. A verificação
de direitos, procedência, geometria, campo/original, contexto de cópia e
corpus continua obrigatória. Um pacote misto (ONNX com artefatos ou cache
dual) é recusado; nenhum fallback. A seleção explícita não altera a
modalidade dos registros nem permite contornar holds.

A modalidade produz `finder-source-photo-upload-onnx-dev-v1` e, se a
entrada passar, uma receita de consulta única e contexto
`finder-source-photo-candidate-context-onnx-v1`. O leitor verifica o
contrato e os pins exatos do grafo, a receita e o corpus, e preserva a lista
alfabética de candidatos nominais, não uma segunda lista nem um indicador
de concordância. O contexto continua documental: nenhum caráter da foto
é dado como observado. O resultado é sempre abstenção, não classificação
confiável, e não prova 80% ou independência científica. O cache dual e o
esquema da variante anterior não mudaram.

### Replay do comando real ONNX

02/01/2027 UTC, Linux x86-64, ONNX Runtime 1.22.1, NumPy 2.6.0,
OpenCV 4.11.0.86. Ambiente sem Torch, torchvision, Transformers,
safetensors ou OpenCLIP; o pacote ONNX de exportação não foi importado.
Restauro verificado de 85 originais do acervo privado já visto, 14
referências revisadas e um hold. A primeira tentativa com quatro registros
encontrou uma abstenção de contexto antes da consulta; sem usar scores
para escolher exemplos, ampliamos a sequência para **todos os 14** na
ordem congelada, preservando as caixas e declarações existentes.
[Script de replay](../../experiments/acanthurus_onnx_upload_replay.py),
SHA-256 `8472540cd7e754f9d3114be3ab309a7590d228ab38fe39c255fb7e48ed0b358f`
antes da execução completa.

- 14 chamadas reais de `main` via stdin: seis recusadas pelo contexto
  conhecido antes de executar consulta; oito produziram listas nominais
  (32 sugestões ao todo) e contexto documental.
- Nos oito casos, a lista documental coincide com os nomes nominais,
  nunca observações dos caracteres; pin corresponde exatamente à receita
  emitida, sem acordo de dois modelos.
- Controle de identidade exata em hold recusado antes de abrir pixels;
  declaração de superfície incerta recusada sem consulta. Nenhum
  arquivo intermediário na raiz privada.
- A construção e instalação de wheel em alvo local isolado também
  passaram; CLI instalada demonstrou o bloqueio de ambiente sem sequer
  exigir os artefatos existentes. Suíte local: 1.137 testes, 1.129 passaram,
  oito pulados.

[Agregado](ACANTHURUS_ONNX_UPLOAD_DEV_AGGREGATE.json), nenhuma foto ou
identificador individual publicado. Esta não é avaliação independente
de desempenho, nem demonstra rejeição de todos os desconhecidos. Zero
novas amostras ou treino; nenhuma alegação de 80%. Não medimos latência
no PC do Gabriel e não recomendamos abandonar a comparação dual por
acurácia.
