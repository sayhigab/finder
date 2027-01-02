# DINOv2: aumentar a resolução não melhorou a recuperação nesta galeria

02/01/2027 UTC. O preprint [Size Matters in Anomaly Detection, Especially for Small Defects](https://arxiv.org/html/2612.49941v1) diferencia localizar detalhes e ranquear imagens. O resultado industrial motiva investigar a resolução, não fornece uma medida de identificação de peixes. Mantivemos o encoder [DINOv2-S/14 pinado, Apache-2.0](https://huggingface.co/facebook/dinov2-small/tree/ed25f3a31f01632728cabb09d1542f84ab7b0056), sem instalar LiNA ou trocar pesos.

## Ensaio controlado de desenvolvimento

O [plano](ACANTHURUS_DINO_RESOLUTION_PLAN.txt) foi congelado antes da primeira inferência. Três alternativas: manter o pipeline de 224 pixels, comparar 336/448 pixels mantendo a mesma arquitetura, ou investir em múltiplos recortes/modelo de localização (adiado por falta de máscaras anatômicas prospectivas). Reutilizamos os mesmos 14 recortes privados revisados do [ensaio de cor](ACANTHURUS_DINO_COLOUR_STRESS_20270101.pt-BR.md), com exclusão dos vínculos de direitos retidos e a mesma separação por componentes de procedência. O subconjunto estrito de oito fotos naturais não é um novo conjunto independente. Não se acrescentou foto, classe ou rótulo.

O teste usa letterbox bicúbico, normalização e token CLS inalterados; interpola a posição dos tokens na arquitetura oficial. Consulta e referência usam a mesma resolução em cada passagem. O tensor de entrada 224 correspondeu exatamente ao preprocessor anterior em todos os recortes e reproduziu as contagens de vizinhos nominais anteriores. Não há treinamento nem alteração do pipeline em produção. O tamanho é o lado da entrada quadrada; tesselas na margem preenchida não são evidência visual.

| Lado de entrada | Grade de patches | Galeria mista (12 consultas suportadas) | Natural estrita (5 suportadas) | Mediana CPU/recorte, s (duas repetições) |
|---:|---:|---:|---:|---:|
| 224 | 16×16 | 9/12 | 5/5 | 0,169–0,172 |
| 336 | 24×24 | 8/12 | 3/5 | 0,433–0,444 |
| 448 | 32×32 | 7/12 | 3/5 | 1,232–1,294 |

Todos os recortes tinham lado longo nativo ≥336; 12/14 na galeria mista e 7/8 na estrita tinham ≥448. Nas dez consultas suportadas da mista com lado longo nativo ≥448, houve 9, 8 e 7 coincidências nominais, respectivamente. Na estrita, as cinco consultas suportadas já tinham esse tamanho nativo (5, 3 e 3 coincidências). A galeria de comparação de cada consulta pode conter referências menores: esse recorte descritivo não isola a resolução de cada referência. Nas duas coortes não houve nenhuma transição de rótulo nominal incorreto para correto em 336 ou 448 frente a 224; houve perdas. Não equiparar esse resultado retrospectivo, com poucos grupos e rótulos nominais, à acurácia em fotos novas do Brasil. Também não é ensaio de localização de estruturas pequenas.

As duas passagens finais produziram JSON byte-idêntico ao da primeira. A duração da primeira (que incluía checagem adicional de equivalência na região cronometrada de 224) foi descartada; nas duas passagens finais a checagem ficou fora do tempo medido. Tempos de CPU cloud de uma thread em ambiente compartilhado, após aquecimento para cada escala, sem estimar tempo no PC de Gabriel. Versões: Python 3.12.16, PyTorch 2.6.0+cpu, torchvision 0.21.0+cpu, transformers 4.48.3, safetensors 0.5.3, NumPy 2.3.5, Pillow 13.0.0. Modelo SHA-256 `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`; configuração `1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d`.

**Decisão:** não aumentar a resolução padrão para a recuperação global. A mudança não trouxe benefício nominal neste replay e custou mais CPU. Para localizar caracteres anatômicos, uma experiência diferente exigiria marcações prospectivas e medir localização diretamente; não inferir a capacidade de localização pelos vizinhos. Sem refinamento de limiar, treino ou meta de 80% declarada.

```sh
PYTHONPATH=src:. HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  python -m experiments.acanthurus_dino_resolution_replay \
  /privado/bank16 docs/fish-keys/ACANTHURUS_DINO_RESOLUTION_PLAN.txt /privado/dino-runtime
```

[Agregado determinístico](ACANTHURUS_DINO_RESOLUTION_DEV_AGGREGATE.json), SHA-256 `92246a61db9bf4585a434ab3cdf6b281ce16123d7c5c9f618c928b8ae06dc3d4`. Não contém fotos, identificadores de registros, caixas nem pesos.
