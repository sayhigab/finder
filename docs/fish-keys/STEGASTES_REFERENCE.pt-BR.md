# Bancada experimental de referências: Stegastes × outros Pomacentridae

Esta CLI offline é uma prova binária **de gênero, dentro da família Pomacentridae**.
A [seleção de candidatos e a custódia dos conjuntos reservados](STEGASTES_FREEZE_SEALED.md) são etapas separadas, anteriores à extração ou avaliação. Não substitui o piloto de espécies de Acanthurus; não identifica outros gêneros,
não decide se um peixe pertence à família e não faz rejeição open-set. Não é
um gate de produção. Nenhum pixel, peso, download, ajuste de pesos ou treino
é realizado pela bancada.

## Protocolo v1 prospectivo

O objeto `SPEC` em `finder_audit.stegastes_reference` é a única definição
aceita do protocolo. Os embeddings de 384 entradas são declarados como CLS
final do DINOv2 small na revisão, SHA-256 de pesos e pré-processamento já fixados
no projeto. O programa não autentica a extração realizada externamente.

- A galeria é **development** e só contém exatamente 20 referências por rótulo;
  não é um conjunto de treino. Development e validation usam exclusivamente
  registros históricos globais até 2023-12-31; todo Brasil recente fica
  reservado para teste externo. Escolhe-se o menor HMAC do asset por evento
  proxy/rótulo e, antes dos scores, os 20 menores HMACs de cada categoria.
- **Validation** usa todos os representantes, mínimo de 10 eventos proxy por
  categoria. As maiores similaridades cosseno (vetores normalizados L2) dentro
  de cada uma das duas categorias definem a decisão. Margem = maior cosseno
  menos o maior da outra categoria. Empate abstém; a margem deve ser positiva
  e maior ou igual ao limiar. Entre as margens positivas observadas em
  validation, seleciona-se a de maior recall macro (abstenção é erro), com
  desempate pelo maior limiar. Se nenhum acerto, o limiar nulo abstém sempre.
  Esta regra não promete uma taxa mínima de erro ou de cobertura.
- **Test** só aceita coleta externa declarada, no Brasil, com captura de
  2024-01-01 em diante (não futura), no mínimo 20 eventos proxy por categoria.
  Os representantes selecionados devem abranger, por categoria, pelo menos
  cinco componentes transitivos, cinco observadores e dois sítios.
  O teste usa o limiar e as referências congeladas; não refaz calibração.
  Métricas top1 sem limiar calibrado também são reportadas (empates abstêm).
- Os HMACs de observador, sítio, crédito, evento, grupo de asset e coorte formam
  componentes por união transitiva. Nenhum grupo ou hash pode aparecer em
  mais de uma partição, mesmo em colunas distintas (conservador).
  Eventos compartilhados dentro da partição são permitidos. Um grupo de
  identidade focal (asset_group) nunca pode abarcar mais de um evento proxy
  ou receber rótulos contraditórios; se ocorrer, a entrada é rejeitada. Eventos proxy não são capturas cuja
  independência foi certificada. Cada evento misto continua sendo um só
  evento, podendo contribuir um representante por rótulo de focais distintos. Componentes
  transitivos, inclusive mistos, continuam sendo **um só cluster**, ainda
  que contribuam vários eventos e rótulos. Métricas macro/micro são sobre
  representantes evento-rótulo, não sobre indivíduos independentes.
  O relatório explicita os números de eventos e componentes únicos,
  mistos, selecionados, por rótulo, observadores e sítios selecionados por
  rótulo e grupos distintos por coluna. Não produz IC nem probabilidade.
- SHA-256 do arquivo inteiro e do vetor canonical JSON detectam mudanças
  exatas; não detectam near-duplicates, disfarces, ou pré-treino contaminado.

## Entradas privadas e revisão

Usar ambiente POSIX, pasta absoluta fora de Git, proprietário atual, modo
0700; arquivos regulares modo 0600, sem links simbólicos ou hardlinks. Somente
basenames. Não colocar fotos, pesos, identificadores crus ou segredos HMAC
nesta interface. Os limites são 4096 linhas e 64 MiB de vetores por partição.
Nenhum registro individual é emitido no stdout. O CLI não abre fotos.

Todos os objetos JSON são fechados (campos extras/ausentes rejeitados).
O operador autorizado e o revisor independente devem entregar o material
privado, inclusive evidência de revisão, e congelar os SHA-256 **fora** desta
CLI; não basta editar flags para simular revisão. A CLI valida coerência
e pins, não assinatura digital nem veracidade da revisão/identificação.

`manifest-v1` (schema completo prefixado `finder-stegastes-reference-`):
`schema`, `stage` (development, validation ou test), `protocol` (SPEC exato),
`group_domain` (token 64 hex identificando namespace/derivação HMAC
consistente entre partições), `rows`, `independently_reviewed`,
`before_scores`, `groups_complete`, `licenses_checked`,
`labels_reviewed` (todos true), `external_collection` (true só test).
Cada linha: `label` (`stegastes` ou `other_pomacentridae`),
`source` (texto privado de proveniência), `date` (ISO data de captura),
`country` (ISO alpha-2 em maiúsculas), `asset` (HMAC individual),
`observer`, `site`, `credit`, `event`, `asset_group`, `cohort` (HMACs de grupos),
`image_sha256`, `embedding_sha256`. Todos os tokens/digests têm 64 hex
minúsculos. Não inventar grupos para metadados ausentes; impedir uso do
registro até revisão. Coortes devem representar grupo conhecido ou proxy
  defendido na revisão, não inventado individualmente para burlar disjunção.
  Grupos devem capturar vínculos inclusive entre fontes.
Licenças e a taxonomia binária são verificadas externamente antes do score.

`features-v1`: `schema`, `manifest_sha256`, `encoder` (SPEC.encoder),
`rows` (exatamente todo o manifesto). Cada linha: `asset`,
`image_sha256`, `vector` (384 números finitos, não nulos, sem booleans).
`embedding_sha256` é SHA-256 dos bytes UTF-8 de
`json.dumps(vector, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)`.
A CLI valida as ligações e normaliza L2; a identidade do encoder e a origem
das features são declarações a revisar externamente.

`approval-v1`: `schema`, `stage`, `protocol`, `manifest_sha256`,
`features_sha256`, `evidence_sha256` (arquivo privado de evidência não vazio),
`previous` ({} em development; {"gallery_sha256":...} em validation;
{"gallery_sha256":...,"calibration_sha256":...} em test),
`approval_effective`, `independent_review`,
`partition_not_used_for_selection` (true). O último indica ausência de
seleção prévia com resultados daquele split; validation é usada exclusivamente
para calibração, e development exclusivamente para constituir a galeria.
O operador deve fixar o pin da aprovação com o revisor antes da execução.
A evidência é verificada por digest, não interpretada como assinatura.
Sem prova externa legítima, não executar.

## Execução

Exemplo de argumentos (nomes e pins são marcadores, não autorizações).
Obtenha SPEC como JSON com
`python -c 'from finder_audit.stegastes_reference import SPEC; import json; print(json.dumps(SPEC))'`.

```sh
python -m finder_audit.stegastes_reference development \
 --private-root /abs/private \
 --approval dev-approval.json --approval-sha256 REV_PIN_DEV \
 --evidence dev-evidence.txt --manifest dev-manifest.json --features dev-vectors.json \
 --output gallery.json

python -m finder_audit.stegastes_reference validation \
 --private-root /abs/private \
 --approval val-approval.json --approval-sha256 REV_PIN_VAL \
 --evidence val-evidence.txt --manifest val-manifest.json --features val-vectors.json \
 --gallery gallery.json --gallery-sha256 FROZEN_GALLERY_PIN \
 --gallery-manifest dev-manifest.json --gallery-features dev-vectors.json \
 --output calibration.json

python -m finder_audit.stegastes_reference test \
 --private-root /abs/private \
 --approval test-approval.json --approval-sha256 REV_PIN_TEST \
 --evidence test-evidence.txt --manifest test-manifest.json --features test-vectors.json \
 --gallery gallery.json --gallery-sha256 FROZEN_GALLERY_PIN \
 --gallery-manifest dev-manifest.json --gallery-features dev-vectors.json \
 --calibration calibration.json --calibration-sha256 FROZEN_CAL_PIN \
 --calibration-manifest val-manifest.json
```

As duas primeiras fases criam recibos privados sem sobrescrever existentes,
com pins exibidos para revisão/congelamento independente. O teste não lê os
vetores de validation; verifica o manifesto correspondente e pin do recibo.
A seleção da galeria é reproduzida contra seu pin, sem usar scores.
O teste não lê vetores do teste se approval, pins, revisão, escopo,
suporte ou disjunção falharem. Reexecução idêntica para reprodução é possível;
não reajustar galeria, limiar ou protocolo com base no teste. A CLI não
autentica timestamps de decisões externas nem impede um operador de fabricar
outros arquivos; supervisão independente e custódia prévia são indispensáveis.

Testes sintéticos de CLI, componentes mistos e transitivos, manipulação de
pin, vetores inválidos, caminho/symlink, limiares, empate, escopo geográfico
e cronológico, número mínimo, muitos eventos em poucos componentes, piso
de diversidade externa, coortes compartilhadas entre partições, exclusão de
registros recentes de development/validation, identidade focal cruzando eventos
ou rótulos e bloqueio de leitura
sem aprovação. Nenhuma
avaliação biológica, validação científica ou acurácia real foi executada.
