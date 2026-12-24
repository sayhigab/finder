# Contrato explícito de entrada multicanal de microscopia

[English](MICROSCOPY_TENSORS.md)

Use o [manifesto de TIFFs locais](MICROSCOPY_TIFFS.pt-BR.md) após conferir
o inventário e o significado dos canais. O comando prepara os sítios
selecionados como tensores NCHW float32 na memória, sem executar modelos
nem salvar imagens. O contrato deve descrever a entrada pretendida;
o Finder não infere o pré-processamento de um modelo treinado.

Exemplo de contrato.json para um sítio de 1.080 × 1.080 e dois canais:

```json
{
  "schema_version": 1,
  "layout": "NCHW",
  "dtype": "float32",
  "height": 1080,
  "width": 1080,
  "channels": [
    {"channel_id": "DNA", "bit_depth": 16, "scale": "full_range"},
    {"channel_id": "RNA", "bit_depth": 16, "scale": "raw_counts"}
  ]
}
```

O exemplo demonstra as duas escalas disponíveis, não uma receita de
pré-processamento biológico. A ordem dos canais é a do array no JSON.
Cada sítio deve ter exatamente esses canais, largura, altura e
profundidade individual declaradas. Canais ausentes, extras, repetidos
ou incompatíveis interrompem a execução, sem preencher ou converter.
As dimensões não mudam. Profundidades distintas são aceitas somente
quando declaradas explicitamente por canal.

- raw_counts representa exatamente cada inteiro sem sinal de 8/16 bits
  em float32.
- full_range divide por 255 ou 65535 conforme a profundidade declarada.
  Não usa máximo, mínimo ou estatísticas observadas da base.

Escolha a escala que corresponda ao contrato documentado do modelo.
Não há ajuste de média/desvio padrão, equalização de histograma,
recorte, redimensionamento, conversão RGB ou registro óptico. Além
dos limites TIFF: contrato até 64 KiB, até 64 canais e tensor de
até 256 MiB por sítio.

```sh
finder-audit microscopy-tensors --metadata selecionados.csv --contract contrato.json --image-root imagens-locais --output runs/tensores --report-locale pt-BR
finder-audit render-metadata-report --run runs/tensores --output runs/tensores-en
```

O relatório conta sítios preparados, poços, canais, valores/bytes dos
tensores e grupos de tensores idênticos entre partições declaradas.
Inclui os hashes do manifesto, contrato e impressões digitais ordenadas
de entrada/tensor, sem caminhos brutos, IDs de canal ou arrays
individuais. Igualdade dos tensores não comprova identidade biológica
ou independência; cruzamento zero numa única partição não é evidência.

Para integração local e confiável, o iterador expõe cada amostra
privada em memória pelo mesmo contrato validado:

```python
from finder_audit.microscopy_tensors import open_microscopy_tensors

contract, hashes, samples = open_microscopy_tensors(
    "selecionados.csv", "contrato.json", "imagens-locais"
)
for sample in samples:
    tensor = sample.tensor  # forma [1, C, H, W], float32 nativo
    # Use seu modelo validado somente se o contrato corresponder.
    print(tensor.shape)
```

Consuma o iterador uma vez, mantenha os arquivos estáveis e não
acumule lotes sem limite. A impressão digital representa o tensor no
momento da preparação; alterações posteriores estão fora da auditoria.
A CLI não executa inferência.
[Conferência real da entrada CPJUMP1](../experiments/CPJUMP1_TENSORS_RESULTS.md).

Para a conferência de compatibilidade com um classificador local confiável,
consulte a [verificação ONNX multicanal](MICROSCOPY_ONNX.pt-BR.md).
