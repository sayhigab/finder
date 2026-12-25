# Auditoria controlada de posição

Um classificador pode ser sensível à posição absoluta da imagem mesmo quando todo o conteúdo visual permanece igual. Este comando opcional mede essa sensibilidade em um conjunto de teste declarado e fixo. A inspiração é [When Where Obscures What](https://arxiv.org/abs/2612.39544), que estuda correspondência de representações em modelos de imagens mascaradas. O Finder avalia previsões de classificadores, não reproduz aquele estudo nem estabelece as mesmas conclusões.

## Entradas e comando

Forneça um CSV local UTF-8 com `image,label,split,group,sequence`. Os caminhos devem ser arquivos únicos relativos à pasta do manifesto. As partições são `train`, `validation` ou `test`; o par (group, sequence) identifica um evento declarado com mesma classe e partição. Colunas de caixas delimitadoras são ignoradas. Não são necessárias caixas, rótulos presumidos, coleta nem treinamento. Declare todos os quadros dos eventos que deseja avaliar; o Finder não comprova a inexistência de quadros ausentes.

Para um classificador ONNX local e confiável, com probabilidades completas (ou logits convertidos pelo adaptador) e JSON descrito em [Modelos locais](LOCAL_MODELS.pt-BR.md):

```sh
finder-audit position-audit --manifest data/manifest.csv --onnx-model classifier.onnx --model-config model.json --canvas 3240 2500 --shift 324 250 --fill 127 --output runs/position
```

Defina largura/altura da tela e deslocamentos positivos **antes** da avaliação. O exemplo comporta uma imagem de 2592×2000. Não há recorte, redimensionamento ou rotação na composição das cinco entradas; cada imagem precisa caber em todas as posições. A borda tem um preenchimento cinza constante. O limite padrão é de 6.000 inferências (seis por quadro de teste, máximo configurável de 60.000) e 16 milhões de pixels por tela. O modelo pode aplicar redimensionamento, recorte ou normalização posteriormente; documente e examine o pré-processamento real. O preditor Python confiável precisa retornar `(label, confidence, full_class_probabilities)`; o retorno de dois valores é recusado. Adaptadores TorchScript legado e torch.export seguem as regras da auditoria normal.

## O que é medido

Cada quadro de teste é decodificado em RGB (tons de cinza são convertidos para RGB) e colado integralmente na tela constante, no centro, à esquerda, à direita, acima e abaixo. O centro é repetido. Só se aceitam JPEG/PNG de um quadro, sem transparência e com orientação EXIF identidade. A previsão principal deve permanecer igual na repetição, com diferença máxima de probabilidade de 1e-6. Exige-se o mesmo conjunto completo de classes em todas as inferências. Nenhum par faltante, orçamento excedido ou controle reprovado é descartado silenciosamente.

Cada evento agrega probabilidades dos quadros pela média aritmética, com o mesmo peso por evento. O relatório compara acurácia por evento, mudanças da classe prevista, mudança assinada da probabilidade da classe verdadeira e mudança absoluta média em relação ao centro. Empates usam a ordem lexicográfica dos rótulos. Grupos conhecidos/novos dependem do treino declarado e ficam indisponíveis sem essa partição. Os rótulos são de eventos, não verdade verificada quadro a quadro.

`position_audit.json` e o HTML bilíngue offline contêm agregados, sem caminhos, identificadores ou previsões individuais. `run.json` registra hashes do manifesto, bytes de entrada ordenados e proveniência configurada. Use `--report-locale pt-BR` ou regenere com `render-metadata-report`. Revise contagens pequenas antes de compartilhar.

A referência é a imagem centralizada com borda, e não a imagem original sem borda. Bordas e pré-processamento podem introduzir pistas artificiais. O diagnóstico não demonstra que uma diferença é causada pela posição do animal ou pela paisagem, que uma característica é um atalho ou que a observação generaliza. Estabilidade tampouco prova ausência de atalhos. Não há limiar de significância ou alegação de independência.

## Exemplo com dados reais

A [comparação de Karoo](../experiments/KAROO_RESNET_POSITION_RESULTS.md) aplica esses controles a um classificador de pixels brutos e outro com ResNet50 congelada. Nos mesmos 50 eventos, a acurácia da ResNet50 caiu de 74% para 68% nos deslocamentos para a direita e para cima, embora a composição tenha preservado todos os pixels da imagem. O recorte central posterior pode influenciar o resultado: a comparação descreve os dois fluxos completos, não a invariância intrínseca das arquiteturas.

O [experimento complementar sem recorte](../experiments/KAROO_RESNET_FULL_FRAME_RESULTS.md) removeu o recorte central, mantendo os pesos congelados e o classificador já ajustado. A sensibilidade persistiu: nas câmeras inéditas, a acurácia caiu de 65% no centro para 52,5% com deslocamento para cima ou para baixo. A acurácia sem a borda artificial também caiu ao mudar o pré-processamento. Como essa intervenção altera o campo de visão e a distribuição de entrada do classificador, não equivale a treinar um modelo sem recorte nem estima um efeito causal do recorte.
