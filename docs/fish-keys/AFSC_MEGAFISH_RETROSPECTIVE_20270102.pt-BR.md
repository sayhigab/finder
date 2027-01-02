# MegaFishDetector ONNX: teste retrospectivo em arrasto externo

02/01/2027. Um detector supervisionado por caixas é uma alternativa
concreta aos cabeçalhos DINOv2 CLS e tiles. O comparador anterior
[MegaFishDetector](ACANTHURUS_BR_DETECTOR_CONTROL_SOURCE_20261231.pt-BR.md)
era oferecido como arquivo PT com pickle, que não foi carregado.
A descoberta do [Sparrow Model Zoo v0.26.0](https://doi.org/10.5281/zenodo.21832059)
resolveu o obstáculo de formato: o pacote Microsoft contém uma
conversão oficial com pesos ONNX FP32, manifesto de pré/pós-processamento,
licença e proveniência do checkpoint WARPLab/WHOI/FathomNet.

## Escolha e segurança

Compararam-se CLS DINOv2, tiles DINOv2 e MegaFish supervisionado.
Outra alternativa, Community Fish Detector RF-DETR, distingue licença
do código de inferência das licenças variadas dos dados, e publica
pesos PTH, não selecionados nesta rodada. O pacote Sparrow v0.26.0
foi escolhido pela conversão ONNX pequena e manifesto explícito:
24.120.483 bytes, MD5 54c139012b1d5691e5d94ada958287d5 conforme a
página original, SHA-256 3eb9946ffea70d0b59d1a958b999893f82e15bed1a96243eaee7c5356f66cf3d.
O último catálogo GitHub registra versão 0.34.0; a consulta direta
ao arquivo/API Zenodo retornou HTTP403, mas a versão pública
0.26.0 abriu no navegador e o download autorizado foi conferido
contra o checksum exibido. Não houve login ou pickle executado.
[Manifesto de origem FathomNet](https://huggingface.co/FathomNet/megafishdetector/tree/ea16af9d508cdcf0151f89422358e6019fb05f36)
e licença específica MIT no pacote; conversão atribui Yang, Cai,
Jamieson e Girdhar ([artigo](https://arxiv.org/abs/2305.02330)).
O pacote atribui pesos MIT, não inclui o código AGPL usado na conversão.
A linhagem inclui conjuntos de imagens da NOAA e outros corpora;
não auditamos qualquer sobreposição de pré-treino com as imagens do
Finder. O grafo ONNX de 28.106.575 bytes tem SHA-256
ca34a78b2ad2454316ebe9eb09e664e145316a4b4c67034d7e5fdc5def32a250.
Checker ONNX, domínio e opset17, assinatura estática e CPU ORT
conferidos, sem dados externos ou carregamento de código customizado.

## Protocolo e resultado

[Plano](AFSC_MEGAFISH_RETROSPECTIVE_PLAN_20270102.txt) congelado antes
da inferência. Mesma coorte de 7 pares, 14 frames e quatro arrastos
do [estresse AFSC](AFSC_TRAWL_PRESENCE_STRESS_20270102.pt-BR.md),
previamente avaliada pelos cabeçalhos DINO. Somente as 14 imagens
retidas foram extraídas; manifests, MD5/SHA por imagem, dimensão
e orientação conferidos. Sem abrir 30 frames excluídos. Não houve
ajuste no arrasto, nem acesso a NOAA held. Manifesto do detector:
input RGB letterbox 640, CV2 bilinear, pad 114/255, unidade FP32,
confiança objeto×classe 0,2 e NMS IoU 0,45. Caixa bruta convertida
à escala original, descarte de padding, NMS de uma classe.
ONNX Runtime 1.22.1, OpenCV 4.11.0, CPU dois threads.

| Método | BA global | BA macro por arrasto | Peixe detectado | Vazio correto | Peixe com escore maior no par |
|---|---:|---:|---:|---:|---:|
| Sempre peixe ou sempre vazio | 50% | 50% | 7/7 ou 0/7 | 0/7 ou 7/7 | Empate |
| CLS DINOv2, anterior | 50% | 52,08% | 5/7 | 2/7 | 5/7 |
| Tiles DINOv2, anterior | 50% | 52,08% | 6/7 | 1/7 | 3/7 |
| MegaFishDetector, limiar publicado | 42,86% | 54,17% | 3/7 | 3/7 | 3/7 |

MegaFish gerou 11 detecções em imagens positivas e 5 em negativas.
A caixa de maior escore tinha centro dentro de uma caixa anotada
em 2/7 positivas; IoU ≥0,5 em 2/7, sem ganho contando qualquer caixa.
Latência mediana 0,147 s incluindo decodificação e detecção, medida
na CPU nesta execução, não no computador do Gabriel. Macro ligeiramente
maior, global pior que baseline constante; não é evidência de melhor
generalização. Diferença de domínio severa: arrasto do Alaska versus
reconhecimento submarino de campo; sete pares previamente vistos, não
teste independente novo. Não procurar outro limiar no conjunto.
[Agregado](AFSC_MEGAFISH_RETROSPECTIVE_DEV_AGGREGATE.json) e
[código](../../experiments/afsc_megafish_retrospective.py).

**Decisão:** nenhuma promoção de presença genérica em arrasto. O
modelo supervisionado fornece uma proposta rápida de caixa, que
deve ser avaliada no domínio alvo de fotografias subaquáticas.
Não extrapolar acurácia de peixe/não peixe para espécie, costa
brasileira ou segurança de uma decisão automática.
