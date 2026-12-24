# Verificação de compatibilidade ONNX multicanal local

[English](MICROSCOPY_ONNX.md)

Prepare um [manifesto TIFF e contrato de tensor](MICROSCOPY_TENSORS.pt-BR.md)
que correspondam ao modelo treinado. A partir do repositório, instale
as dependências opcionais:

```sh
python -m pip install ".[microscopy-onnx]"
```

Declare o SHA-256 exato do contrato, a ordem real das classes e a
semântica da saída do modelo. Para obter o hash de contrato.json,
use Python (Windows, Linux ou macOS):

```sh
python -c "import hashlib,pathlib;print(hashlib.sha256(pathlib.Path('contrato.json').read_bytes()).hexdigest())"
```

Exemplo de config-modelo.json (substitua o hash ilustrativo e nomes de
classes pelos reais):

```json
{
  "schema_version": 1,
  "tensor_contract_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
  "labels": ["classe-a", "classe-b"],
  "output": "logits"
}
```

A saída deve ser logits (convertidos por softmax estável) ou probabilidades
já normalizadas. Declare de 2 a 4.096 classes únicas na ordem real da
saída. O hash verifica os bytes exatos do contrato, não comprova que
o treinamento utilizou aquela ordem e escala.

```sh
finder-audit microscopy-onnx --metadata selecionados.csv --contract contrato.json --image-root imagens-locais --onnx-model modelo.onnx --model-config config-modelo.json --trusted-local-model --output runs/auditoria-onnx --report-locale pt-BR
finder-audit render-metadata-report --run runs/auditoria-onnx --output runs/auditoria-onnx-en
```

São aceitos apenas arquivos ONNX locais, regulares, autocontidos e
explicitamente confiáveis. Dados de tensores externos são rejeitados
antes de abrir a sessão ONNX Runtime. A execução usa CPU, uma thread
e chama a API para desativar telemetria do runtime. Isso não é um
ambiente isolado para modelos maliciosos; não abra modelos desconhecidos.
Nenhum modelo é baixado. Limites: modelo até 256 MiB, config até 64 KiB,
512 sítios por execução e os limites TIFF/tensor existentes.

O modelo deve ter uma entrada float32 NCHW e uma saída de ponto
flutuante com forma [1, quantidade de classes]. Dimensões fixas devem
corresponder ao contrato; entradas e saídas reais são verificadas
mesmo com dimensões simbólicas. Valores não finitos e distribuições
inválidas interrompem a execução. Não há conversão RGB,
redimensionamento, inferência de rótulos nem transformação fora do
contrato explícito de tensor.

O relatório apresenta sítios com distribuições válidas, quantidade de
classes previstas distintas, empates exatos na maior pontuação,
contagens por partição e proveniência agregada. Não inclui IDs brutos,
pontuações individuais, nomes de classes nem arrays de imagens.
O hash ordenado de entrada/previsão registra a execução e pode variar
entre versões do runtime. **Sem rótulos de referência, não se mede
acurácia, calibração, validade biológica ou generalização.**
Diversidade de classes é apenas um indicador de compatibilidade.

A [conferência numérica fixa](../experiments/CPJUMP1_ONNX_RESULTS.md)
compara a saída com um decodificador e cálculo de referência
independentes; o modelo é deliberadamente não treinado.

Para conferir sensibilidade pareada com alvo fixo e referência explícita,
consulte a [auditoria de substituição de canais](MICROSCOPY_ABLATION.pt-BR.md).
