# Acanthurus: comparação de segmentação por caixa focal em campo

1/1/2027 UTC. A [comparação anterior](ACANTHURUS_CONTROLLED_SILHOUETTE_20270101.pt-BR.md)
mostrou que o branco funciona em dois espécimes controlados e perde
contenção nas 14 fotos naturais. A questão agora é se métodos
orientados pela caixa focal já disponível melhoram a extração de
contorno no ambiente natural, mantendo o veto quando não há
visibilidade anatômica. Isso é etapa de desenvolvimento, não
identificação de espécie.

## Métodos independentes e população fixada

Comparamos três famílias de solução:

- Diferença simples do branco e da mediana da borda, os baselines
  anteriores congelados (limiar 35).
- [GrabCut do OpenCV](https://docs.opencv.org/5.0/js_tutorials/js_imgproc/js_grabcut/js_grabcut.html),
  corte de grafo condicionado à caixa de união de dois leitores.
  Cinco iterações, RNG 1701, uma thread, sem ajustes posteriores.
  Custo e dependências modestos, mas a caixa impõe o fundo externo
  e a cor/contraste internos podem enganar o método.
- [MobileSAM](https://github.com/ChaoningZhang/MobileSAM), encoder
  leve e decoder condicionado por prompts. Comparador pré-treinado,
  não treinado pelo Finder, através de uma [conversão ONNX pública
  de Moonbox](https://huggingface.co/moonbox-dev/MobileSAM-ONNX),
  revisão `4d1aa89869b3e82cd7e60b0cee1725ce78d84a55`, licença
  Apache 2.0 declarada na fonte e na conversão. Encoder FP16,
  decoder FP32, 14.073.062 + 16.497.093 bytes, SHA-256 pinados.
  Não redistribuímos os pesos. CPUExecutionProvider, uma thread,
  sem script remoto ou provedor remoto, com conexões Python bloqueadas
  durante inferência. A conversão
  publicada não é validação biológica. O encoder recebe imagem
  RGB normalizada com lado maior de 1024, preenchimento; o decoder
  recebe dois cantos da caixa (labels 2/3) e usa somente a máscara
  zero, logit >0. Não escolhemos pelo score do decoder.

Para GrabCut e MobileSAM também fixamos contrafactual de caixa
expandida 5% por lado (arredondada para fora, cortada na borda
da imagem), sem escolher a caixa que obtém melhor resultado.
Todas as máscaras passam pela mesma seleção de maior componente
8-conectada e preenchimento de buracos. A execução não escala
o resultado a confiança.

Seleção de quatro vistas previamente expostas, congelada por
metadados antes de abrir as imagens: uma por cada três nomes
alvo e o congênere controle, com modalidade subaquática natural
(não cardume), pose lateral dos dois leitores anteriores e sem
marcador declarado. Menor digest de cada grupo nominal, ordenado
por digest para anonimizá-las. Não selecionado por acerto ou
desempenho prévio. Todos os originais e caixas recuperados do
banco 16 exato; nenhum ativo novo e nenhum pixel retido por
direitos foi decodificado.

Dois leitores independentes, cegos para nome/fonte e saídas
algorítmicas, receberam quatro prévias sem sobreposição de
caixas na imagem (largura máxima 960 sem ampliação, proporção
preservada) e os retângulos de contexto. Traçaram apenas
contornos visíveis e completos, 30–70 vértices, com marcação
de incerteza. Critérios fixados antes: IoU entre leitores ≥85%
e diferença relativa de aspecto ≤5%; cada método deve satisfazer
ambos os critérios em relação a **cada** traçado. A declaração
de ausência de marcador próximo não foi uma medida de distância
autenticada. Não tratar os traçados como anatomia verdadeira.

## Resultado real

Ambos os leitores deixaram os mesmos dois casos sem polígono:
nadadeiras pouco distinguíveis de estruturas escuras do fundo
ou extrema caudal em região de baixo contraste. Eles **não**
foram submetidos aos métodos, mesmo com caixas focais
concordantes anteriormente. Os outros dois casos tiveram
IoU entre leitores de 95,73% e 98,13%, diferenças relativas
de aspecto 0,45% e 0,13%. Portanto a cobertura do portão manual
foi 2/4 nestas vistas, não 50% estimados para uma população.

| Método | Passou no critério técnico (2 avaliáveis) | IoU contra os dois leitores, caso 2 | Caso 4 |
|---|---:|---:|---:|
| Diferença de branco | 0/2 | 3,42% / 3,38% | 22,54% / 22,46% |
| Mediana da borda | 1/2 | 5,08% / 5,02% | 98,42% / 97,75% |
| GrabCut, caixa exata | 2/2 | 89,78% / 89,75% | 98,52% / 98,10% |
| GrabCut, caixa expandida | 1/2 | 86,88% / 86,84% | 98,53% / 98,06% |
| MobileSAM, caixa exata | 2/2 | 95,07% / 96,32% | 98,71% / 98,39% |
| MobileSAM, caixa expandida | 2/2 | 95,11% / 96,35% | 98,79% / 98,44% |

GrabCut expandido não passou no caso 2 por diferença de aspecto
6,07%/6,54%, apesar de a IoU das máscaras passar. MobileSAM
manteve os dois critérios nos quatro pares de caixa/entrada;
no caso 2, obteve maior concordância que GrabCut e os baselines.
Não contar duas caixas como dois peixes. Com somente dois
quadros geometricamente avaliáveis, não há capacidade de
estimar superioridade geral, precisão da medida ou acerto de
espécie.

O ensaio atual em CPU cloud foi repetido: o programa clássico
com verificação de arquivos e todos os métodos clássicos tomou
7,40 s na repetição; o programa completo (inclui mesmos métodos,
carregamento e inferência ONNX) 12,56 s e 11,45 s nas duas
execuções. São tempos ponta a ponta do ensaio, **não**
latência individual do modelo, nem medida no Ryzen ou Latitude.
Os dois JSONs foram byte-idênticos entre as respectivas
reexecuções.

## Decisão para a próxima etapa

Manter GrabCut como comparador simples de baixo custo e MobileSAM
box como comparador adicional, prospectivamente. Em dois
exemplos ele reduziu a sensibilidade à expansão de caixa,
mas ainda depende de prompt, seleção e qualidade da foto.
Nenhuma integração ao identificador até termos mais máscaras de
referência de condição diversa (incluindo cenas de múltiplos
peixes, pose, oclusão, iluminação e ausência de alvo), suporte de
origens e evidência de que contorno ajuda a ler caracteres
diagnósticos. Quando contorno estiver oculto ou ambíguo, não
forçar máscara ou forma de espécie. O Finder não identificou
nenhum peixe nesse ensaio, não forneceu descritores de campo à
inferência, não mudou galeria, não criou split ou treino. A meta
de 80% top-1 em teste independente continua pendente.

### Reprodução

Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0, SciPy 1.17.0,
OpenCV headless 4.14.0.94, ONNX Runtime 1.28.0. Esses três
últimos são requisitos opcionais deste experimento, não
dependências novas do aplicativo. Uso dos arquivos privados
pinados da seleção, dois leitores e protocolo, e três ZIPs
anteriores do banco 16. Para comparar MobileSAM, seguir o
protocolo de obtenção dos pesos explícitos, verificar seus
digests, e colocar encoder/decoder diretamente na subpasta
privada `mobilesam-weights`. Nenhum peso/pixel foi publicado.

```bash
PYTHONPATH=src:. python -m experiments.acanthurus_field_mask_comparison \
  --private-folder /absolute/private/folder \
  --selection-sha256 "$SELECTION_PIN" --readings-sha256 "$READINGS_PIN"
# Repetir exatamente os argumentos, acrescentando --mobilesam.
PYTHONPATH=src:. python -m unittest discover -s tests -p test_acanthurus_field_mask_comparison.py -v
```

[Agregado clássico](ACANTHURUS_FIELD_MASK_CLASSICAL_DEV_AGGREGATE.json)
e [agregado com MobileSAM](ACANTHURUS_FIELD_MASK_MOBILESAM_DEV_AGGREGATE.json).
Identificação/confiança/rank nulos; `abstain`.

Continuação sem ajuste dos métodos: [quatro vistas restantes](ACANTHURUS_FIELD_MASK_REMAINDER_20270101.pt-BR.md).
