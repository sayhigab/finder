# Acanthurus — prova técnica de vizinhança, rodada 01

30/12/2026. **Exploração de desenvolvimento com fotos já vistas; não é treinamento, teste independente, acurácia taxonômica ou confiança calibrada.** O resultado é só uma indicação operacional de que um encoder visual local permite comparar fotos e de como o enquadramento altera essa comparação.

## Escolha antes dos escores

- Registro de 37 ativos: 35 das três espécies piloto (28 brasileiros e sete externos), um congênere e um exemplo de outro gênero. Em 21 imagens subaquáticas dos lotes 5–7, duas leituras AI-assisted independentes receberam PNGs anonimizados, sem metadados. Ambas sinalizaram três legendas taxonômicas embutidas no pixel e uma marcação editorial; os casos foram excluídos, não remascarados após a exposição. Essa limitação demonstra que anonimizar o nome do arquivo não garante cegamento.
- A regra foi fixada antes de qualquer escore: dois focais inequívocos, pose lateral/oblíqua, ausência de rótulo/marcador, IoU ≥ 0,70, área do recorte-union ≥ 5% e dimensões ≥ 160 × 90. Oito fotos passaram (3 *A. bahianus*, 3 *A. coeruleus*, 2 *A. chirurgus*); seis continham contexto adicional. Nenhum congênere de controle passou. Os 13 outros casos foram excluídos por condições de foco/pose/legendas/área. A identidade individual de captura permanece desconhecida.
- Para as oito fotografias, seis atributos visuais por foto foram confrontados: 43/48 regiões ou aspectos tinham observabilidade concordante, com tokens descritivos conservadores; cinco permanecem nulos, sem imputar estado por rótulo. Isso não constitui anotação especializada ou verdade de treino.
- Galeria exclui mesma mídia, evento declarado e crédito de autor normalizado; nomes de evento e autor não demonstram independência biológica, e a ausência de quase duplicatas ou contaminação de pré-treino não foi demonstrada. Os rótulos são de fontes documentais/comunitárias, não revisões taxonômicas independentes.

## Resultado executável

O CLI [source-photo retrieval](SOURCE_PHOTO_RETRIEVAL_DEV.pt-BR.md) comparou três descritores clássicos e DINOv2-small congelado (CPU, PyTorch 2.6.0+cpu, Transformers 4.48.3, Safetensors 0.5.3). Nenhum parâmetro foi ajustado. O mesmo conjunto e galeria foram usados para foto inteira e recorte, sem seleção após os escores.

| Método | Vizinho nominal concordante, foto inteira | Vizinho nominal concordante, recorte |
|---|---:|---:|
| Cor | 0 de 8 | 1 de 8 |
| Forma | 3 de 8 | 4 de 8 |
| Forma + cor | 0 de 8 | 2 de 8 |
| DINOv2 congelado | 4 de 8 | 5 de 8 |

É apenas vizinhança dos rótulos nominais na coleção preexposta. Todos os oito casos tinham um exemplar nominal correspondente e um contraste disponível; ainda não existe conjunto de teste, congênere controle elegível, avaliação de desconhecidos, treino da cabeça própria ou confirmação científica. **Não converter 5/8 em acurácia do Finder e não usar para selecionar classes/hiperparâmetros.** A diferença de uma consulta é pequena; o resultado serve para justificar experimentar enquadramento consistente e comparar encoders sob protocolo prospectivo quando houver suporte.

A saída agregada [JSON](ACANTHURUS_BR_DEV_RETRIEVAL_01_AGGREGATE.json) contém apenas contagens, hashes de entrada e pin do encoder. Imagens, identificadores, localizações, credenciais, caixas e observações individuais permanecem privados. Fonte do encoder: [facebook/dinov2-small](https://huggingface.co/facebook/dinov2-small), licença Apache-2.0, revisão pinada no JSON. O teste científico brasileiro e os critérios de aquisição permanecem inalterados.
