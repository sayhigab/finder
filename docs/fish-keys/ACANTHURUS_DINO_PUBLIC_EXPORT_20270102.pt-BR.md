# Exportar DINOv2 FP32 sem foto ou banco privado

02/01/2027 UTC. **Reprodutibilidade do encoder, não validação de identificação.**
A experiência anterior de [paridade ONNX](ACANTHURUS_DINO_ONNX_PARITY_20270102.pt-BR.md)
aprovou um grafo específico em FP32 com todas as 51 listas de vizinhos nominais
iguais à referência PyTorch, mas exigia o banco privado bank16 na exportação.
Um usuário do Finder não deve depender desse banco para produzir o encoder.

Três opções comparadas no [plano pré-fixado](ACANTHURUS_DINO_PUBLIC_EXPORT_PLAN.txt),
SHA-256 `dbd985c58814730585dd4ec447956999596adcb74d05f45964b82cb6844d111a`:
distribuir o grafo com pesos embutidos (não escolhido: o projeto não redistribui
pesos), exigir o ensaio integral com as imagens privadas (reprodutibilidade de
acesso insuficiente), ou exportar os mesmos pesos oficiais com tensor sintético e
verificar o **hash exato do grafo já aprovado**. Escolhemos a terceira. Não
ampliamos tolerâncias nem substituímos a versão FP32 por INT8. Não é necessário
ter qualquer foto, voucher, registro, galeria de peixe ou serviço remoto no
momento da execução.

## Insumos oficiais e dependências

- [DINOv2-small, revisão oficial pinada](https://huggingface.co/facebook/dinov2-small/tree/ed25f3a31f01632728cabb09d1542f84ab7b0056),
  [licença Apache-2.0](https://github.com/facebookresearch/dinov2/blob/main/README.md#license)
  do código/pesos. Obter explicitamente os dois arquivos no diretório local
  privado. Não enviar os pesos a Finder ou colocar em Git.
- [model.safetensors](https://huggingface.co/facebook/dinov2-small/resolve/ed25f3a31f01632728cabb09d1542f84ab7b0056/model.safetensors):
  88.249.960 bytes, SHA-256
  `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`.
- [config.json](https://huggingface.co/facebook/dinov2-small/resolve/ed25f3a31f01632728cabb09d1542f84ab7b0056/config.json):
  547 bytes, SHA-256
  `1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d`.
- Runtime de exportação efetivamente executado no Linux cloud: Python 3.12.16,
  NumPy 2.3.5, PyTorch CPU 2.6.0+cpu, torchvision 0.21.0+cpu, transformers 4.48.3,
  safetensors 0.5.3, onnx 1.17.0 e onnxruntime 1.22.1. Os pesos e configuração
  são lidos e verificados antes de qualquer importação opcional; versões de
  exportador divergentes e hash final diverso bloqueiam, sem fallback.
  Não medimos instalação ou suporte a hard links no Windows.
- O módulo usa o construtor local DINOv2 já pinado e o exportador estático
  opset 17, entrada (1,3,224,224), saída (1,257,384), uma thread CPU.
  A entrada de traçado é zeros FP32; não há nenhum pixel de peixe.
  O aviso de traçado do Transformers refere-se à verificação de canais,
  resolvida pelo contrato fixo de entrada. O contrato ainda é fixo e não
  suporta arbitrariamente outras resoluções.

## Resultado reproduzido

Duas execuções em processos distintos, primeiro pelo código-fonte e depois pelo
wheel instalado fora do repositório sem PYTHONPATH, produziram o **mesmo grafo
FP32 de 88.453.520 bytes**, hash
`f012208167b8c368806a8e2ca9ae4566045facb1efa0806a09dd3fd8a1b3a356`.
É byte a byte igual ao grafo escolhido no estudo anterior, sem recuperar o
bank16. Também reproduziram byte a byte o [recibo agregado](ACANTHURUS_DINO_PUBLIC_EXPORT_DEV_AGGREGATE.json),
SHA-256 `a61a7da78d47dbb82dd205588df7a3f910a78b3f7b8331e6ce0c18f9f432d0d9`.

| Tensor sintético | Erro absoluto máximo em todos os tokens | Cosseno CLS |
|---|---:|---:|
| Zeros | 0,00020933151245117188 | 0,999999999998858 |
| Padrão modular | 0,00007560849189758301 | 0,9999999999988467 |

Ambos cumprem os critérios numéricos do plano (≤0,001 e ≥0,99999).
São testes de reprodução de exportação e runtime; o hash exato liga
o resultado à experiência anterior. Não são uma nova avaliação de
imagem, desempenho taxonômico, ou teste independente.

O grafo temporário só é publicado localmente após validar todos os bytes e
executar as duas comparações, usando diretório temporário privado no mesmo
filesystem e hard link exclusivo. Destino existente (inclusive criado entre
as checagens) não é sobrescrito; filesystem sem hard link falha sem tentativa
de fallback. Teste real da CLI instalada rejeitou sobrescrita com saída 2,
sem stdout e sem alteração do hash. O diretório temporário foi removido.
Testes unitários cobrem inputs/pins inválidos antes de importação, valores
não finitos, geometria do tensor, conflito de destino e publicação exclusiva.
O wheel instalado executou ainda o encoder já existente sobre um PNG sintético:
`embedding_only`, 384 dimensões, `identified_taxon: null`, sem confiança.

## Como executar

O ambiente de exportação é separado do runtime de uso. Em Linux CPU compatível
com os wheels oficiais, primeiro prepare um venv local, instale as dependências
exatas e depois o Finder; instruções de instalação não fazem parte do comando de
exportação. Por exemplo, na raiz do repositório:

```sh
python -m venv .venv-export
. .venv-export/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu \
  'torch==2.6.0+cpu' 'torchvision==0.21.0+cpu'
python -m pip install 'transformers==4.48.3' 'safetensors==0.5.3' \
  'onnx==1.17.0' 'onnxruntime==1.22.1' 'numpy==2.3.5' 'Pillow==13.0.0'
python -m pip install --no-deps .

HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  python -m finder_audit.source_photo_dino_export \
  --weights /privado/model.safetensors --config /privado/config.json \
  --output /privado/dinov2-fp32.onnx --usage development_only_not_independent

# Em ambiente de inferência, apenas dependências básicas + ORT 1.22.1.
python -m finder_audit.source_photo_dino_onnx \
  --graph /privado/dinov2-fp32.onnx --usage development_only_not_independent \
  < /privado/imagem_rgb_autorizada.png
```

O diretório de destino precisa existir e o arquivo de saída deve ser novo.
A exportação não consulta rede, Hugging Face Hub, imagens, nem grava
dados de qualquer usuário; obtém os pesos exclusivamente dos caminhos locais.
A instalação e aquisição inicial dos arquivos oficiais exigem rede, não a
exportação. Nenhum grafo/peso foi publicado. O produto continua sem cabeça de
espécie validada, usando a política anterior de abstenção. A meta de 80%
independente no Brasil não é atingida por esta reprodução técnica.
