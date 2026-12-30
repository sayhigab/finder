# Bancada de recuperação visual, somente desenvolvimento exposto
Esta ferramenta mede recuperação leave-one-voucher-out sem treino, em **um único
acervo já visto**. Usa rótulos nominais declarados e imagens privadas existentes.
Não usa teste/validação F1, não valida identificação, não produz confiança, não
autoriza treino ou aquisição, não demonstra generalização ou independência.
As declarações são externas ao software, não provas de exposição/identidade.

O manifesto JSON privado (diretório owner-only, fora de Git, sem links) requer
exatamente schema, usage, exposure, source_scope, crop_rule,
crop_reviewed_before_scores e rows. Campos por linha: file (basename),
voucher (identidade privada única), label (nominal), sha256, bytes, rectangles.
Cada rectangle é [descrição privada, x0, y0, x1, y1], coordenadas inteiras inclusivas
na orientação EXIF correta. Deve-se declarar previamente todos os marcadores/texto
relevantes; vazio só se efetivamente inspecionado. O corte fixo mantém largura
total e y=ceil(0,17*h) até floor(0,85*h) exclusivo; rejeita interseção com
qualquer retângulo declarado. Não modifica originais nem salva vistas. Não
promete remover texto não declarado, padrões de captura, fundo ou metadados
visuais. Só JPEG/PNG RGB opacos, uma imagem por voucher, digest/arquivo únicos.

Exemplo de forma do envelope (rows deve conter pelo menos 2 arquivos válidos):
```json
{"schema":"finder-fish-dev-retrieval-v1","usage":"development_only",
 "exposure":"previously_viewed","source_scope":"same_source",
 "crop_rule":"oriented_full_width_y_ceil17_floor85",
 "crop_reviewed_before_scores":true,"rows":[]}
```
Não usar declarações fabricadas; não incluir fotos heldout, ainda que o nome
do arquivo não as revele. Fixar hash do manifesto antes dos resultados.

```sh
PYTHONPATH=src python -m finder_audit.fish_dev_retrieval \
 --private-root /absolute/private-root --manifest manifest.json \
 --manifest-sha256 SHA256_FIXADO
```

Descritores congelados shape (gradiente de luminância, 9 bins sem sinal em
células 16x16, 128x64), color (histograma RGB de 8 bins, raiz e normalização L2),
combined (concatenação /sqrt(2)); ranking por produto interno, desempate pelo
SHA-256 original. Consulta apenas quando há outro voucher nominal naquela
classe; galeria todos os demais vouchers, inclusive singletons. Micro e macro
por classe consultada, referência uniforme pela frequência de galeria.
Saída stdout agregada (sem labels, IDs, imagens, vetores ou caminhos).
Nenhum score deve ser interpretado como acurácia de campo, probabilidade,
calibração, confiança ou teste independente. Não modificar protocolo F1.

Opcionalmente, adicionar `--backbone model.safetensors --backbone-config config.json`
ao mesmo comando. Os dois arquivos precisam estar na mesma raiz privada com
permissões owner-only; o loader existente exige bytes e configuração exatos do
DINOv2-S/14 pinado (sem download, treino, Hub ou fallback). O encoder recebe
o mesmo crop em PNG RGB em memória e usa o preprocessing congelado existente.
Descritores CLS de 384 dimensões normalizados, CPU uma thread, sem acesso à rede
via sockets Python durante a execução. A opção mantém status desenvolvimento;
o teste sintético dessa integração usa encoder mock, não pesos reais.

## Reprodução real do ensaio técnico Naso — 30/12/2026

A execução do módulo integrado, em CPU, reproduziu exatamente os resultados do
script experimental prévio sobre os 32 originais [FDA/RSSL de espécimes Naso](NASO_STAGE1_METADATA_PREFLIGHT.pt-BR.md)
com direitos individuais já verificados (crédito das fotos: Jeff Williams/FDA,
conforme a ficha original de cada ativo). Nenhum novo exemplar, partição de teste,
modelo ajustado ou peso especializado foi introduzido. Todos os 32 vouchers já
haviam sido vistos em revisão qualitativa, vêm de uma única colaboração e têm
rótulos nominais documentados na fonte. Os bytes e SHA-256 dos originais foram
reconferidos; o manifesto de replay privado preserva os retângulos anteriores,
limitando somente cinco extremos ao último pixel da imagem quando coincidiam
com o tamanho da dimensão. Essa conversão não muda o corte nem sua disjunção
com os retângulos; a revisão e os originais foram preservados.

As consultas são os 28 vouchers de nove rótulos com ao menos outro voucher do
mesmo rótulo; cada galeria tem os outros 31 vouchers dos 13 rótulos nominais,
incluindo os singletons como distratores. O método de recuperação é fixo, sem
ajuste de pesos, e as classificações por similaridade são comparações internas:

| Descritor | Correspondências / consultas | Micro | Macro |
|---|---:|---:|---:|
| Forma | 3/28 | 10,71% | 11,11% |
| Cor | 4/28 | 14,29% | 11,11% |
| Combinado | 3/28 | 10,71% | 9,26% |
| DINOv2-S/14 genérico congelado | 18/28 | 64,29% | 61,11% |

A referência uniforme da galeria é 7,37% em expectativa micro. O encoder oficial
Apache-2.0, revisão `ed25f3a31f01632728cabb09d1542f84ab7b0056`, foi carregado dos
bytes oficiais já pinados; os vetores de 384 dimensões foram finitos, sem rede
ou treinamento. O replay confirmou as contagens e médias dos quatro métodos.
Não foi possível descartar sobreposição com imagens do pré-treinamento.
Possíveis atalhos incluem fundo, coloração de captura e padrão do acervo;
consulta e galeria não são fontes independentes e labels com dois a quatro
exemplares são amostras mínimas. **O resultado de 64,29% é recuperação interna
exploratória de Naso, não acurácia do Finder, não validação de espécies no
Brasil e não satisfaz a meta de 80% em teste independente.** Nenhuma imagem,
identificador individual, manifesto privado ou peso é publicado. A seleção do
piloto brasileiro não foi alterada; aquisição e avaliação independentes
continuam necessárias.

## Opção experimental: três regiões horizontais de tokens (sem treino)

A opção explícita `--experimental-regions` só funciona junto de
`--backbone model.safetensors --backbone-config config.json` e não altera
os descritores, resultados ou saída padrão. Ela mantém todas as verificações
do manifesto e da origem/crop, o verificador dos pesos/configuração e o
encoder congelado sem acesso a sockets Python. Nenhum arquivo de holdout é
necessário.

No mesmo forward pass que produz o CLS, os 256 tokens não-CLS são organizados
em grade 16 × 16 de patches de 14 × 14 pixels. O retângulo real do letterbox
é obtido pela mesma função usada pelo preprocessing. Somente tokens cujos
centros estão dentro desse retângulo são usados. Dividem-se as coordenadas
horizontais normalizadas do retângulo em três intervalos de mesma largura
(esquerda, centro, direita), sem segmentação anatômica. Para cada intervalo,
calcula-se a média dos tokens e sua normalização L2. Formatos/dtype inválidos,
NaN/Inf, norma nula/não finita ou região vazia bloqueiam a execução. O método
não afirma que os tokens sejam livres de influência de padding ou fundo.

Além de todos os métodos fixos de referência, a opção registra somente
agregados dos três métodos abaixo:

- `three_regions_direct`: média dos três produtos internos correspondentes.
- `three_regions_reverse_max`: máximo entre a média direta e a média após
  inverter a ordem das regiões de um dos descritores.
- `cls_and_regions_equal_weight`: 50% produto interno CLS e 50% máximo acima.

A comparação direta/reversa não espelha nem reencoda a imagem. Consultas,
galerias, critérios de inclusão, desempate por SHA-256 e política de
abstenção de alegações permanecem exatamente os mesmos. Nenhum ajuste de
pesos, treinamento, confiança, imagem, nome individual, vetor ou resultado
por espécime é exportado pelo módulo.

A implementação foi testada com entradas sintéticas de ambas orientações,
exclusão dos centros no padding, regiões vazias, forma/dtype e valores
inválidos, comparação reversa, desempate, bloqueio de sockets e manifesto
holdout, ausência de pesos, e estabilidade dos métodos padrão. O caminho
positivo do CLI usa tokens simulados; o subprocesso real testa a execução
padrão e a falha segura do argumento experimental sem pesos. Não foi feita
nova execução com pesos ou fotos reais nesta implementação. O ensaio prévio
separado nas fotos já vistas não demonstra identificação independente,
e não constitui validação científica ou critério de seleção do método.

### Replay real da opção experimental — 30/12/2026

Depois da implementação e revisão, o responsável pela integração executou
novamente o CLI com `--experimental-regions`, os mesmos 32 originais verificados,
manifesto privado pinado e os pesos genéricos oficiais. Os quatro resultados de
referência foram reproduzidos sem mudança. A extensão não fez treinamento;
nenhum pixel novo ou conjunto independente foi aberto.

| Comparação fixa | Correspondências / consultas | Micro | Macro |
|---|---:|---:|---:|
| CLS genérico (referência) | 18/28 | 64,29% | 61,11% |
| Três regiões diretas | 20/28 | 71,43% | 69,44% |
| Máximo direto/reverso | 20/28 | 71,43% | 69,44% |
| CLS + regiões, peso igual | 18/28 | 64,29% | 61,11% |

O replay corresponde exatamente ao ensaio de desenvolvimento anterior. Os dois
acertos adicionais no mesmo acervo são evidência exploratória para uma hipótese
de representação por posição, **não** melhoria confirmada de generalização,
reconhecimento de estruturas anatômicas, seleção do método final ou validação
do piloto de espécies brasileiras. A hipótese e a referência precisam ser
comparadas prospectivamente quando houver dados independentes; não escolher
um método com base no futuro teste cego.
