# Naso — segunda onda de aquisição no acervo SAIAB

1/1/2027 UTC. Desenvolvimento técnico separado do piloto brasileiro
Acanthurus, sem treino, validação independente, substituição de classes
ou inferência taxonômica. A [primeira onda](NASO_SAIAB_CONTROLLED_PREVIEWS_20270101.pt-BR.md)
confirmou quatro arquivos reais recuperados de acervo e dois focos
geometricamente aceitos, um dos quais permanece em retenção por rótulo
histórico. Este lote não repõe os rejeitados.

## Seleção antes de observar os pixels

Alternativas: repetir os vouchers históricos sem identificação
nominal atribuída; aumentar resolução de imagens com marcadores e
tentar novo recorte; buscar outros indivíduos de lote único com
identificador do táxon registrado e direitos individuais, preservando
a origem. Escolhemos a terceira, pois melhorar a identificação
documental e a diversidade de campanhas precede medir o modelo.
Foi fixado um lote de quatro registros da mesma
[consulta do publicador SAIAB](https://api.gbif.org/v1/occurrence/search?taxonKey=2379541&basisOfRecord=PRESERVED_SPECIMEN&mediaType=StillImage&datasetKey=1aaec653-c71c-4695-9b6e-0e26214dd817&limit=100):
dois com fotografia creditada ao próprio identificador e lote de
um exemplar (mesma campanha de Rodrigues em 2001; um só grupo de
campanha defensável), e dois mais recentes de outras campanhas com
identificador nominal registrado, mas sem campo de fotógrafo. Estes
últimos servem apenas à triagem visual, sem inferir autoria a partir
do nome do coletor ou do identificador e sem liberar treino.
Plano privado SHA-256
`b34acad904b9b45f2fc70f88c85aee23979a8583912e3d7693f643c3e14fa35f`.

| Registro, nome nominal do acervo | Data do lote e identificação registrada | Crédito individual da mídia | JPEG entregue |
|---|---|---|---:|
| [1230403465](https://www.gbif.org/occurrence/1230403465), N. unicornis | 11/10/2001, P.C. Heemstra | P.C. Heemstra / SAIAB | 600 × 400, 19003 B |
| [1230404381](https://www.gbif.org/occurrence/1230404381), N. brevirostris | 23/10/2001, P.C. Heemstra | P.C. Heemstra / SAIAB | 600 × 400, 21250 B |
| [1230437343](https://www.gbif.org/occurrence/1230437343), N. unicornis | 9/7/2013, Gavin Gouws | SAIAB, fotógrafo não preenchido | 2592 × 1944, 1857216 B |
| [1230409845](https://www.gbif.org/occurrence/1230409845), N. brevirostris | 13/11/2009, Ofer Gon | SAIAB, fotógrafo não preenchido | 2304 × 1728, 744285 B |

Todos os quatro objetos de mídia têm declaração CC BY 4.0 do
publicador, direitos do registro atribuídos a SAIAB e arquivos de mídia
originais **conforme entregues** pelo servidor institucional (HTTP 200).
Isso não significa RAW da câmera nem confirmação atual do rótulo de
cada exemplar. Os dois maiores têm campos de data fotográfica EXIF,
mas não assumimos relógio calibrado, método de captura, estado fresco
ou ausência de transformação anterior. Não redistribuímos pixels no Git.

## Execução do mesmo gate

Quatro JPEGs recuperados (2.641.754 bytes); quatro prévias PNG em RGB com
lado máximo 1000 e sem metadados, ordenadas por SHA do JPEG. Dois leitores
independentes sem acesso ao mapeamento ou às avaliações do outro fizeram
a triagem. As quatro foram consideradas de foco inequívoco, em ambiente
controlado e vista lateral por ambos; somente uma passou os demais
critérios sem divergência. Mantivemos a regra
`controlled_lateral_iou70_area5_min160x90_marker_clearance10_outward_pixels`
inalterada.

- Foto de espécime da campanha de 2009: etiqueta e cartela de cor
  parcialmente atrás do animal, interferência com a caixa protegida.
- Foto de N. brevirostris da campanha de 2001: divergência de marcação do
  enquadramento superior/inferior do fundo; sem decidir retroativamente
  que esse contorno não conta como marcador.
- Foto da campanha de 2013: discordância de integridade, etiqueta
  diretamente sobre o corpo e outros artefatos incertos.
- Foto de N. unicornis da campanha de 2001: passou a geometria em ambas
  as leituras, foco lateral e ausência de marcações discretas visíveis.
  A baixa luminosidade e a coloração azulada de fundo ainda limitam a
  observação de caracteres. Não há declaração autenticada de frescor,
  condição viva, diagnóstico independente ou ausência absoluta de
  artefatos.

Resultado: **1 aceita geometricamente, 1 contexto por condição, 2
quarentenas (proximidade e desacordo de marcador)**. Zero imagens
liberadas para treino ou teste. Somadas as duas ondas, são oito arquivos
vistos e três aprovações geométricas, incluindo o rótulo histórico
retido na primeira onda; não oito indivíduos independentes.
O agregado é a saída do gate offline, não do comando de recuperação
dos JPEGs, por isso `original_acquisition_performed=false`.

Manifesto SHA-256
`0b95699ea523a6be9ff7e128d1fb2d036b8eeaba16f005a30840b56c7b75457e`;
seleção SHA-256
`dedb20d4b992455885ba8e8d6ebe97dd02708bba2b8aa8035116ead8adf64345`.
[Agregado da triagem real](NASO_SAIAB_WAVE2_CONTROLLED_DEV_AGGREGATE.json).
Arquivos originais, créditos, leituras e planos congelados privadamente,
com verificação de integridade. A fonte acrescenta um exemplo com
identificação nominal atribuída à bancada de desenvolvimento, não uma
classe válida ou uma nova coorte científica.

**Seguimento:** [ensaio SAIAB → FDA com DINOv2 e descritores fixos](NASO_SAIAB_FDA_CROSS_SOURCE_DEV_20270101.pt-BR.md),
duas consultas pré-revisadas contra 32 referências controladas.
Correspondências nominais, nenhuma decisão de espécie e nenhuma
medida de acurácia independente.
