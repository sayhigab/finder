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
