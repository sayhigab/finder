# Consulta completa DINOv2 ONNX FP32, 02/01/2027

**Resultado técnico:** o caminho CPU ONNX explícito preservou as receitas
semânticas das 28 consultas emparelhadas de desenvolvimento do banco já visto.
Não é validação científica de identificação.

## Alternativas, escolha e recuperação

Torch FP32 é a referência funcional, porém com dependências pesadas.
INT8 foi rejeitado na [comparação anterior](ACANTHURUS_DINO_ONNX_PARITY_DEV_AGGREGATE.json)
por alterações das sugestões nominais. ONNX FP32 explícito foi escolhido
como variante de inferência mais enxuta, sem mudar filtros ou ranking.
O [exportador](ACANTHURUS_DINO_PUBLIC_EXPORT_20270102.pt-BR.md) reproduziu
o mesmo grafo 88.453.520 bytes, SHA
f012208167b8c368806a8e2ca9ae4566045facb1efa0806a09dd3fd8a1b3a356.
Sem fallback para outro encoder ou guarda de cópia mais fraca.

O reset do ambiente interrompeu a primeira execução completa. A
retomada recuperou os 85 originais pinados, 14 revisados, um hold e
metadados, e fixou a mesma sequência antes de executar por sete
segmentos contíguos de quatro chamadas. O
[plano](ACANTHURUS_DINO_ONNX_QUERY_PLAN.txt) SHA
af14085d13a65633b385d51c188e649b56c47b41e614902b59b06e686fa387e0
define a igualdade criptográfica por receita canônica, retirando
exclusivamente os três campos explícitos do backend ONNX. Os
28 digests individuais e os agregados de cada segmento coincidiram,
sem omissão, substituição ou mudança de ordem. SHA da lista ordenada
dos digests (não o SHA de uma única execução não segmentada):
631141d18bcdb2054f697ca858f4f85a0fb671d8e0164a41a0fca1c7f044d081.

| Modalidade | Consultas por backend | Revisão de contexto requerida | Listas nominais | Entradas nominais |
|---|---:|---:|---:|---:|
| Inteira | 14 | 6 | 8 | 32 |
| Inteira e recorte aprovado | 14 | 6 | 8 | 32 |
| Total | 28 | 12 | 16 | 64 |

Todas as respostas mantiveram `abstain`, confiança nula e flags de
validação/treinamento falsas. A CLI real via stdin coincidiu com a
consulta conhecida nos dois backends; a identidade digital exata em hold
foi bloqueada antes da decodificação e da inspeção de imagem. O ambiente
ORT-only CPU 1.22.1 não tinha Torch, torchvision, Transformers,
safetensors ou ONNX instalados e não os importou. A referência Torch
2.6.0+cpu usou torchvision 0.21.0+cpu, Transformers 4.48.3,
safetensors 0.5.3; ambos NumPy 2.3.5, Pillow 13.0.0 e OpenCV 4.14.0.94.
O replay recuperado usou instalações locais editáveis, não Windows.

## Controle não pisciforme

Uma imagem RGB sintética 400 × 250 de padrão modular foi consultada
nas CLIs reais: as receitas normalizadas também foram iguais
(SHA 299478c2db76d91ca930612af33220aaf394042ddee7aee200d8476480206270).
Houve quatro nomes nominais, sem confiança e com abstinência.
Logo, a classificação nominal da galeria não demonstra sequer a
presença de peixe. Este controle motiva o estudo separado
[NOAA](NOAA_PRESENCE_METADATA_20270102.pt-BR.md), sem promover
nomes nominais a identificação.

## Limites e verificação

[Agregado](ACANTHURUS_DINO_ONNX_QUERY_DEV_AGGREGATE.json) SHA
40daff585dc8bf308c0a809c6bdab9518d9d536cbd99e55664b1bfdef78ff36a,
sem digests individuais de receita, fotos, recortes, identificadores,
pesos ou vetores. Código de replay e agregação em experiments.
Suite local anterior à adição do agregador: 1065 passaram, três
skips (1068 no total). Nenhuma nova amostra científica independente,
nenhum treinamento ou limiar calibrado, nenhuma evidência de
80% top-1 brasileiro. Acanthurus permanece o piloto.
