# Finder: primeiro motor experimental de identificação

Este é o protótipo de um classificador próprio do Finder, não só uma auditoria de outros sistemas. O motor reutiliza a base visual genérica MobileNetV3-Small do Torchvision e tem pesos especializados treinados pelo Finder com fotos reais de seis mamíferos. Não foi treinado do zero.

**Atenção:** o conjunto de validação independente ainda não passou pelos critérios de qualidade. A versão abaixo sempre retorna abstenção, mesmo quando o ranking apresenta um valor alto. Ela permite experimentar o fluxo local com uma imagem, mas não deve ser usada como identificação científica.

## Teste local no Windows (PowerShell)

No diretório em que deseja clonar o repositório:

```powershell
git clone --branch dev/species-engine --single-branch https://github.com/sayhigab/finder.git
cd finder
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m pip install torch==2.16.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu
New-Item -ItemType Directory -Force runs\species-model | Out-Null
Invoke-WebRequest https://download.pytorch.org/models/mobilenet_v3_small-047dcff4.pth -OutFile runs\species-model\mobilenet_v3_small-047dcff4.pth
Get-FileHash runs\species-model\mobilenet_v3_small-047dcff4.pth -Algorithm SHA256
```

O SHA-256 esperado é `047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f`. Não prossiga se o valor for diferente. Se a instalação das versões CPU não estiver disponível para o seu Python, interrompa e consulte a distribuição oficial; não substitua os pesos por uma origem desconhecida.

Agora use uma foto sua, substituindo apenas o caminho da imagem (mantenha as aspas):

```powershell
.\.venv\Scripts\python.exe -m finder_audit.species_engine --head experiments\SPECIES_ENGINE_TRAINING_ONLY_HEAD.json --backbone runs\species-model\mobilenet_v3_small-047dcff4.pth --image "C:\caminho\foto.jpg"
```

No Linux/macOS, use `.venv/bin/python` e caminhos com barras normais. A execução da inferência não usa API externa nem envia a foto.

O JSON retorna até três candidatos dentre seis rótulos de origem (paca, tatu-galinha, irara, jaguatirica, quati e mão-pelada). A lista de candidatos é uma demonstração de ranking fechado; não representa a probabilidade de que aquela espécie esteja na foto. O campo `scientific_name` fica nulo e `status` é `abstain` enquanto o modelo não for validado. Não remova esse bloqueio por conta própria. Os dados de treino são armadilhas fotográficas neotropicais WCS, não fotos brasileiras verificadas.

[Protocolo](../experiments/SPECIES_ENGINE_TRAINING_ONLY_PROTOCOL.md) · [Resultados de engenharia](../experiments/SPECIES_ENGINE_TRAINING_ONLY_METRICS.json) · [Limitações e próxima etapa](../experiments/SPECIES_ENGINE_PILOT_STATUS.md).

## Primeiro teste com fotos de outra coleção

O modelo foi avaliado separadamente em uma seleção de armadilhas fotográficas
da Colômbia, sem retreinamento: entre 33 fotos revisadas de quatro espécies
conhecidas, a primeira opção estava correta em 20 (60,6%) e a espécie correta
apareceu entre as três primeiras em 29 (87,9%). A jaguatirica foi a classe mais
difícil (2/9 no primeiro lugar). O modelo também gerou pontuações altas em
animais fora das seis classes e em imagens vazias. Por isso continua sem
emitir identificação automática. A amostra é pequena e não foi coletada
no Brasil. [Resultados completos](../experiments/SPECIES_ENGINE_EXTERNAL_RESULTS.md).
