# Auditar um classificador ONNX, torch.export ou TorchScript

[English](LOCAL_MODELS.md)

O Finder pode executar um **modelo local e confiável** na CPU, sem que você
precise programar um adaptador. As integrações opcionais aceitam um classificador
RGB com uma entrada e uma saída multiclasse de ponto flutuante, com formato
`[1, número de classes]`. Não há envio de dados a serviços externos.

## 1. Teste o fluxo completo

Execute na raiz do repositório com Python 3.10+ e um ambiente virtual, como
descrito no [README em português](../README.pt-BR.md). Se o ambiente não estiver
ativado, substitua `python` por `.\.venv\Scripts\python.exe` (Windows
PowerShell) ou `.venv/bin/python` (macOS/Linux).

### ONNX (recomendado para um modelo exportado e portátil)

```bash
python -m pip install -e ".[onnx]" onnx
python examples/local_model_demo.py --backend onnx --output runs/onnx-fixture
python -m finder_audit audit --manifest runs/onnx-fixture/manifest.csv --onnx-model runs/onnx-fixture/classifier.onnx --model-config runs/onnx-fixture/model.json --output runs/onnx-audit
```

### torch.export (recomendado para PyTorch atual)

```bash
python -m pip install -e ".[torch-export]"
python examples/local_model_demo.py --backend torch_export --output runs/pt2-fixture
python -m finder_audit audit --manifest runs/pt2-fixture/manifest.csv --torch-export-model runs/pt2-fixture/classifier.pt2 --model-config runs/pt2-fixture/model.json --output runs/pt2-audit
```

### TorchScript (legado, somente PyTorch anterior a 2.16)

O PyTorch [removeu as APIs públicas do TorchScript na versão 2.16](https://docs.pytorch.org/tutorials/intermediate/torch_compile_tutorial).
Use um ambiente separado para a dependência legada `torch` ou prefira ONNX ou `torch.export`.

```bash
python -m pip install -e ".[torch]"
python examples/local_model_demo.py --backend torchscript --output runs/torch-fixture
python -m finder_audit audit --manifest runs/torch-fixture/manifest.csv --torchscript-model runs/torch-fixture/classifier.pt --model-config runs/torch-fixture/model.json --output runs/torch-audit
```

Abra `runs/onnx-audit/report.html` ou `runs/torch-audit/report.html`, ou `runs/pt2-audit/report.html`. Os exemplos
criam um classificador simples de vermelho/azul, duas imagens sintéticas e o
arquivo de configuração. O resultado esperado é duas amostras de teste,
100% de acurácia original e queda média positiva na probabilidade da classe
verdadeira quando o primeiro plano é mascarado. Isso testa a integração, não
o desempenho em fotos reais. Escolha outras pastas de saída ao repetir.

## 2. Audite seu próprio modelo

Mantenha modelo, dados e configuração no seu computador. Prepare o manifesto
CSV conforme o README. Os rótulos precisam corresponder às classes do modelo.
Crie um arquivo JSON, por exemplo:

```json
{
  "labels": ["opossum", "raccoon"],
  "image_size": [224, 224],
  "mean": [0.485, 0.456, 0.406],
  "std": [0.229, 0.224, 0.225],
  "output": "logits"
}
```

**Adapte todos os campos ao modelo real.** Os rótulos seguem exatamente a ordem
dos índices de saída; tamanho é `[altura, largura]`; média e desvio padrão
usam a escala RGB de 0 a 1. A saída é `logits` (aplica softmax) ou
`probabilities` (valida sem aplicar softmax novamente). O pré-processamento
fixo converte para RGB, redimensiona por interpolação bilinear, divide por 255
e normaliza os canais em float32 NCHW, com lote de uma imagem. Para recorte
central, letterbox, outros layouts, entradas quantizadas ou modelos
multirrótulo/detecção, use um adaptador Python confiável com
`--predictor módulo:função`.

```bash
python -m finder_audit audit --manifest data/manifest.csv --onnx-model data/classifier.onnx --model-config data/model.json --output runs/my-model
```

Para um modelo CPU no formato `torch.export`, substitua o argumento ONNX por
`--torch-export-model data/classifier.pt2`. Exporte com `torch.export.export` e
`torch.export.save`, com o modelo em modo de avaliação e a entrada compatível.
Use a mesma versão do PyTorch utilizada para exportar; arquivos podem não ser
compatíveis entre versões. Para TorchScript legado, use `--torchscript-model data/classifier.pt`. Um state dict, um pickle comum,
repositório Hugging Face ou checkpoint bruto não é um módulo TorchScript.
Carregue apenas arquivos e adaptadores confiáveis; eles podem conter operações
executáveis ou que consomem muitos recursos. CPU não é uma sandbox de segurança.

## 3. Interprete o resultado

- `report.html`: acurácia original e após mascaramento, queda de probabilidade da classe verdadeira.
- `audit.json`: dados detalhados, incluindo a probabilidade de todas as classes.
- `run.json`: SHA-256 do modelo, configuração, código do adaptador, versões e
  arquivos de saída. Não cobre arquivos de pesos externos do ONNX, procedência
  do treinamento ou correção do pré-processamento.

Compare as predições originais com a inferência confiável do seu modelo antes
de interpretar o mascaramento. Rótulos, normalização ou pré-processamento
incorretos invalidam a auditoria. Confiança não implica calibração, e as
intervenções são diagnósticas, não prova causal. Anonimize identificadores e
rótulos sensíveis antes de compartilhar os relatórios.
