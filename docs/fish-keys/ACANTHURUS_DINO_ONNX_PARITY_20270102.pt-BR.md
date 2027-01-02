# DINOv2 no CPU: ONNX FP32 mantém paridade; INT8 rejeitado

02/01/2027 UTC. **Ensaio operacional de portabilidade, não validação taxonômica.** O projeto precisa de um motor executável localmente, inclusive em computadores sem GPU moderna. A implementação de auditoria já contempla ONNX genérico, mas o encoder visual DINOv2 usado nas experiências de peixes dependia de PyTorch e Transformers. Depois de recuperar o checkout e os pesos pinados, avaliamos três alternativas reais: manter esse runtime, exportar o mesmo encoder FP32 para ONNX CPU, ou quantizar as matrizes do mesmo grafo em INT8 para reduzir disco/latência. Não selecionamos modelos novos, não usamos APIs pagas e não treinamos nada.

A [escolha anterior de backbone](NASO_F1_BACKBONE_DECISION.pt-BR.md) já propunha medir ONNX antes de adotar. Mantivemos [DINOv2-S/14 oficial](https://huggingface.co/facebook/dinov2-small/tree/ed25f3a31f01632728cabb09d1542f84ab7b0056), [Apache-2.0 para código e pesos](https://github.com/facebookresearch/dinov2/blob/main/README.md#license), safetensors original de 88.249.960 bytes SHA `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`, config SHA `1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d`. A conversão é local e contém pesos derivados; eles não foram distribuídos. Respeitar atribuição e licença do modelo original. Direitos das fotografias são questão separada.

## Protocolo congelado

[Plano](ACANTHURUS_DINO_ONNX_PARITY_PLAN.txt) SHA `2c7761e5b4c4913b9cb79a53e70f4551f55fc9dc80d41415e66e33c7c5743fbd`, antes de ver scores. Os quatro arquivos de recuperação bank16 foram materializados novamente e conferidos byte a byte; registro de 85 originais histórico, 14 referências com recortes já revisados (8 naturais estritas), uma identidade em hold excluída sem decodificar seus pixels. Reutilizamos o leitor de arquivos pinados, sem adicionar ou promover fotos. São 28 vistas (14 originais + 14 recortes), **não** 28 observações independentes. As 28 entradas foram pré-processadas uma única vez pelo letterbox RGB 224 previsto no motor. A comparação usa exclusão por componente de procedência do corpus e ordem por SHA exata nos empates, com as três representações: inteiro, recorte e fusão 50/50. Os rótulos continuam nominais, previamente vistos. Na galeria mista, 12 consultas suportadas; estrita 5. Nenhuma expansão de classes ou seleção por desempenho.

Exportamos em opset 17 com entrada fixa `(1,3,224,224)` e saída de **todos** os tokens `(1,257,384)`, não apenas CLS. A primeira exportação deixou a dimensão de tokens simbólica, reprovada pelo contrato estático, antes de inferência. Um reshape explícito fixo na saída resolveu a declaração de forma, sem modificar elementos; a contagem incompatível falharia. Inspecionamos grafo, tipos e dimensões, rejeitamos inicializadores externos, domínios não padrão, funções e subgrafos. Os arquivos são locais, sem carregamento por URL ou código externo. INT8 usa quantização dinâmica QInt8 por canal em MatMul/Gemm somente, mesma entrada e saída. A ferramenta emitiu aviso recomendando pré-processar o grafo antes de quantizar; esta é a rota direta pré-registrada e não fizemos novas variantes após ver resultados. Referências: [ORT quantização dinâmica](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html) e [provedor CPU](https://onnxruntime.ai/docs/execution-providers/).

Medimos três passagens aquecidas por backend, com ordem rotativa, uma thread intra/inter-op e CPUExecutionProvider exclusivo. Repetimos toda a exportação e o ensaio uma segunda vez. Tempos somente do encoder+materialização dos tokens, sem decodificar imagem, sem inicialização, transferência ou interface. O ambiente cloud compartilhado não representa os PCs de Gabriel. Runtime Python 3.12.16, torch 2.6.0+cpu, torchvision 0.21.0+cpu, transformers 4.48.3, safetensors 0.5.3, onnx 1.17.0 e onnxruntime 1.22.1. Nenhuma medida de RAM/VRAM ou promessa de aceleração Windows.

## Paridade e custo observados

| Backend | Arquivo local | Mediana encoder/vista, s (duas execuções) | Erro abs. máx. em todos os tokens | Menor coseno CLS | Maior desvio da matriz de cosenos |
|---|---:|---:|---:|---:|---:|
| PyTorch FP32 | weights 88.249.960 B | 0,148949 / 0,155672 | referência | referência | referência |
| ONNX FP32 | 88.453.520 B | 0,124927 / 0,126179 | 0,000455856 | 0,999999999995 | 0,000000894 |
| ONNX INT8 dinâmico | 25.139.317 B | 0,055110 / 0,056906 | 19,469711 | 0,987154 | 0,0427413 |

FP32 cumpriu os quatro critérios previamente fixados. A rota ONNX FP32 é aproximadamente 1,19–1,23× mais rápida no CPU cloud medido e tem arquivo de tamanho semelhante aos pesos originais. INT8 ocupa 28,4% do arquivo FP32 e leva 44–45% de seu tempo de encoder, mas falhou nos critérios de deriva de tokens, CLS, matriz e ranking. Redução de tamanho não compensa resultados diferentes. Os hashes dos dois grafos foram idênticos entre as duas exportações: FP32 `f012208167b8c368806a8e2ca9ae4566045facb1efa0806a09dd3fd8a1b3a356` (1.131 nós), INT8 `7261cc27f3f2195c7f0158a3ce6f6aa9081effc9dae78d6befdb653761c383fc` (1.395 nós, 144 inicializadores int8). Não usar peso INT8 para o produto.

| Coorte / representação | Correspondências nominais PyTorch e FP32 ONNX | Listas completas alteradas INT8 | Top-1 nominal alterado INT8 |
|---|---:|---:|---:|
| Mista / inteiro | 10/12 | 4 | 1 |
| Mista / recorte | 9/12 | 1 | 1 |
| Mista / fusão | 10/12 | 2 | 1 |
| Natural / inteiro | 3/5 | 1 | 0 |
| Natural / recorte | 5/5 | 0 | 0 |
| Natural / fusão | 3/5 | 1 | 1 |

**FP32: nenhuma alteração nas 51 listas nominais completas** (12×3 + 5×3). INT8 alterou 9 listas completas, incluindo 4 primeiros lugares, apesar de a contagem nominal subir de 10 para 11 no inteiro da mista e de 3 para 4 na fusão estrita. Essas alterações não autorizam escolher o quantizado por aparente melhora num conjunto já visto. Todas as matrizes de tokens se repetiram exatamente no mesmo backend e os dois replays produziram JSON byte-idêntico, SHA `704e824283c2bd1ef8d5b57e916e00cf70a07846768ec0d2ddb54000d4976d77`. [Agregado](ACANTHURUS_DINO_ONNX_PARITY_DEV_AGGREGATE.json). Tempo e exportação são registrados separadamente, variáveis; medianas por passagem Torch `[0,148949;0,148915;0,149460]` / `[0,155672;0,156318;0,154750]`, ONNX FP32 `[0,124785;0,127013;0,124927]` / `[0,125163;0,130157;0,126179]`, INT8 `[0,055110;0,055242;0,054069]` / `[0,054086;0,056906;0,058107]`.

## Decisão e uso local

Manter o encoder PyTorch de referência e preparar a alternativa FP32 ONNX *explicitamente de desenvolvimento*, sem substituir a consulta atual, sem cabeça treinada, sem classificação independente. O novo `finder_audit.source_photo_dino_onnx` só admite os bytes exatos do grafo FP32 verificado e ORT 1.22.1, usa CPU, valida formas finitas e mantém pré-processamento já existente. O grafo INT8, grafos arbitrários e versões de runtime não ensaiadas são recusados. A API devolve tokens ou CLS normalizado, a CLI de smoke test devolve somente dimensões/estado `embedding_only`, sem espécie/confiança. Sem imagem bruta, pesos, vetor ou identidade individual publicados. A galeria de campo não foi alterada nem incluída como teste científico.

Em um segundo ambiente virtual **somente ONNX Runtime** (torch, transformers, safetensors e onnx exportador ausentes por verificação de módulos), duas sessões novas produziram matrizes exatamente idênticas entre si nas 28 vistas, e a síntese de suporte e correspondência nominal coincidiu com a referência PyTorch. A CLI real executou com um PNG sintético, estado `embedding_only`, dimensão CLS 384 e `identified_taxon: null`. Também construímos e instalamos o pacote localmente em ambiente ORT-only, fora da árvore de fontes, e a CLI instalada aceitou FP32 e recusou INT8 com código de saída 2. [Agregado da execução independente de runtime](ACANTHURUS_DINO_ONNX_PORTABLE_DEV_AGGREGATE.json), SHA `d05a25a883ff6915490e3f232f7417f698ca11c1e14978764412429762ae0e2a`. Um segundo replay com o grafo FP32 proveniente da segunda exportação produziu o mesmo JSON byte a byte. Independência aqui significa ambiente de execução sem Torch, **não** independência científica das fotos.

Para reproduzir a exportação, preparar um ambiente isolado com as versões exatas indicadas acima (PyTorch CPU oficial, onnx 1.17.0, onnxruntime 1.22.1). Para usar o grafo FP32 já gerado, basta o runtime CPU `onnxruntime==1.22.1` e as dependências básicas do pacote; nenhum download é feito pelo módulo. O grafo não está incluído no repositório e deve ser derivado localmente dos pesos oficiais pinados.

```sh
PYTHONPATH=src:. HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  python -m experiments.acanthurus_dino_onnx_parity \
  /privado/bank16 docs/fish-keys/ACANTHURUS_DINO_ONNX_PARITY_PLAN.txt \
  /privado/dino-runtime /privado/novo-diretorio-grafos
PYTHONPATH=src python -m finder_audit.source_photo_dino_onnx \
  --graph /privado/novo-diretorio-grafos/dinov2-fp32.onnx \
  --usage development_only_not_independent < foto_autorizada.png
```

**Complemento:** a [exportação reproduzível sem banco privado](ACANTHURUS_DINO_PUBLIC_EXPORT_20270102.pt-BR.md)
gera exatamente o grafo FP32 acima a partir dos dois arquivos oficiais e de
um tensor sintético, sem depender do bank16 para materializar o encoder.
