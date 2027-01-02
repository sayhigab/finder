# MegaFishDetector: localização do peixe focal em fotos de desenvolvimento

02/01/2027. O [resultado AFSC](AFSC_MEGAFISH_RETROSPECTIVE_20270102.pt-BR.md)
não sustentou promoção de presença genérica no arrasto. No domínio
mais próximo ao objetivo, avaliamos somente a localização do foco de
14 fotografias de Acanthurus anteriormente revisadas. Não houve
classificação de espécie, treino ou ajuste de limiar. A coorte contém
apenas fotos positivas, previamente vistas; por isso o resultado
não mede falsos positivos, acurácia de identificação, independência
ou validação brasileira.

## Procedimento

[Plano prospectivo](ACANTHURUS_MEGAFISH_FOCAL_DEVELOPMENT_PLAN_20270102.txt),
hash 2056b1655713702ceebe10ce2a2dcac9062e7d633d8fe86432f6354beef997da.
Restauração privada do bank16: 85 arquivos, 85 registros, hashes
manifestados, três metadados, um registro em hold e aliases excluídos.
As 14 referências resultantes tinham caixas dos leitores congeladas
antes de escores; não são verdade de referência independente. 14
componentes declarados, oito fotos naturais estritas, seis contextos
de cardume. Mesmo MegaFish ONNX FP32, preprocess RGB 640 e limiares
publicados 0,2/0,45; sem executar pickle ou código do checkpoint.
Comparamos três modos: original inteiro; quatro tiles com 60% de
cada dimensão e sobreposição fixa, unidos por NMS global; e recorte
focal previamente anotado (oracle, informação privilegiada que não
existe em consulta comum). Nenhuma escolha de região pela espécie
ou pelo resultado. CPU ORT dois threads.

## Resultados

| Modo | Alguma detecção | Centro do top dentro do foco | Top IoU ≥0,5 | Alguma IoU ≥0,5 | Detecções | Latência mediana |
|---|---:|---:|---:|---:|---:|---:|
| Original inteiro | 13/14 | 11/14 | 10/14 | 11/14 | 19 | 0,119 s |
| 4 tiles | 14/14 | 9/14 | 3/14 | 4/14 | 47 | 0,469 s |
| Oracle (recorte manual) | 13/14 | 13/14 | 10/14 | 12/14 | 17 | 0,105 s |

No original inteiro, alguma caixa teve IoU ≥0,5 em 8/8 naturais
estritas e 3/6 contextuais. Tiles aumentou presença aparente mas
diminuiu cobertura do foco e elevou custo quase quatro vezes;
não representa ganho generalizado. O recorte manual ajuda o
centro do alvo contextual, mas não é método automático e não
pode ser comparado como solução de detecção do indivíduo.
Cobertura da caixa não demonstra que a margem caudal, espinho
ou outros caracteres diagnósticos sejam observáveis. Os 11/14
focos cobertos no modo inteiro não são 78,6% de acurácia de espécie.

[Agregado](ACANTHURUS_MEGAFISH_FOCAL_DEV_AGGREGATE.json);
[código](../../experiments/acanthurus_megafish_focal_dev.py).
Pesos, dados e coordenadas privadas mantidos separadamente;
nenhuma foto original ou caixa publicada.

**Decisão:** modo inteiro é a opção técnica mais simples para
investigação de localização em fotos naturais, mas não promover ao
produto sem uma coorte independente de cenas naturais negativas
e positivas, incluindo cardumes e focos pequenos. Não aumentar tiles
nem ajustar limiar com base nestes 14. Manter objetivo central de
validar identidade por espécie em fotos brasileiras, separado do
detector de presença.
