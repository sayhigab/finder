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

## Experimental: verificar se existe um animal na imagem

Agora existe um segundo classificador próprio, treinado com 22 pares de
imagens vazias/com animal, cada par de uma mesma localização de câmera.
Ele não precisa de recorte feito à mão. Para testar com a foto anterior,
acrescente `--presence`:

```powershell
.\.venv\Scripts\python.exe -m finder_audit.species_engine --head experiments\SPECIES_ENGINE_TRAINING_ONLY_HEAD.json --presence experiments\SPECIES_ENGINE_PRESENCE_HEAD.json --backbone runs\species-model\mobilenet_v3_small-047dcff4.pth --image "C:\caminho\foto.jpg"
```

O campo `presence` inclui pontuações experimentais `animal` e `empty`.
Não use essas pontuações como certeza de que há um animal. Em uma coleção externa (Island Conservation), ele ordenou a foto
com animal acima da foto vazia em 14 de 17 pares de câmeras (82,4%).
No corte exploratório de 0,90, detectou 12 dos 17 animais e não aceitou
nenhuma das 17 imagens vazias. O limite superior unilateral de 95% para
a taxa de falsos positivos ainda é 16,2%, sob hipótese simplificadora
de independência das câmeras. Isso não valida um limiar nem a identificação
de espécies; cinco animais passaram despercebidos. A amostra de treino e
a amostra de teste são pequenas. Identificar uma espécie desconhecida
continua um problema distinto. Por isso a opção não libera nenhuma identificação automática.
O primeiro gate de três grupos, com 178 imagens, foi preservado para
comparação científica, mas não é recomendado como filtro de produção:
as imagens vazias vinham de câmeras diferentes das imagens de animais.

[Resultados e limitações dos artefatos](../experiments/SPECIES_ENGINE_GATE_RESULTS.md) · [Teste externo de presença](../experiments/SPECIES_ENGINE_PRESENCE_ISLAND_RESULTS.md) · [Limitação do teste WCS](../experiments/SPECIES_ENGINE_PRESENCE_HELDOUT_RESULTS.md).
O rótulo histórico `Dasypus novemcinctus` também precisa passar por revisão
taxonômica antes de ser apresentado como espécie moderna confirmada.

## Experimental: localizar o animal antes de sugerir a espécie

Agora há um localizador próprio treinado em 136 fotos revisadas com caixas
anotadas e uma cabeça de classificação treinada nos recortes de 100 fotos
das seis espécies. O Finder tenta localizar o animal e usa o recorte que
ele mesmo produziu, não uma caixa informada pelo usuário. A base visual
MobileNetV3 continua pré-treinada em ImageNet.

```powershell
.\.venv\Scripts\python.exe -m finder_audit.species_localization --localizer experiments\SPECIES_ENGINE_LOCALIZATION_LOCALIZER.json --crop-head experiments\SPECIES_ENGINE_LOCALIZATION_CROP_HEAD.json --backbone runs\species-model\mobilenet_v3_small-047dcff4.pth --image "C:\caminho\foto.jpg"
```

A saída inclui `proposal.box_xyxy_normalized` (esquerda, topo, direita,
base, entre 0 e 1) e as três sugestões de nome científico. A caixa é apenas
uma proposta experimental: mesmo uma imagem vazia poderá receber uma caixa.
O classificador das seis espécies continua retornando `abstain`.
Os resultados de treino não medem a capacidade de identificar uma espécie
nova ou reconhecê-la em outra câmera. [Protocolo e resultados do localizador](../experiments/SPECIES_ENGINE_LOCALIZATION_RESULTS.md).

**Resultado externo mais recente:** em uma pequena seleção da Costa Rica,
o novo localizador não generalizou bem. Só duas fotos de paca restaram após
a revisão e a triagem de imagens semelhantes; nenhuma foi reconhecida no
top 3 por nenhuma das abordagens. O recorte proposto ainda classificou todos
os 16 exemplos retidos como irara, inclusive espécies fora do escopo. A
inspeção mostrou caixas recorrentes sobre o chão e o bebedouro, sem
acompanhar o animal. Isso mostra por que não liberamos uma identificação
automática. [Teste, falhas e próximos passos](../experiments/SPECIES_ENGINE_LOCALIZATION_COSTA_RESULTS.md).

## Segunda geração do motor de localização (V2)

A V2 possui um detector neural leve treinado pelo Finder com 249 fotos de
animais em 199 locais de câmera e 19 fotos vazias de locais também
representados por animais. A cabeça de ranking agora usa 213 fotos revisadas
das seis classes. A base MobileNetV3 pré-treinada permanece congelada;
os pesos do detector e das cabeças são próprios do Finder.

```powershell
.\.venv\Scripts\python.exe -m finder_audit.species_detector --detector experiments\SPECIES_ENGINE_EXPANSION_DETECTOR.json --crop-head experiments\SPECIES_ENGINE_EXPANSION_CROP_HEAD.json --backbone runs\species-model\mobilenet_v3_small-047dcff4.pth --image "C:\caminho\foto.jpg"
```

Em uma foto, a saída propõe uma área do animal e até três nomes científicos.
Mesmo quando uma pontuação é alta, a saída continua `abstain`. A V2 ainda
não foi avaliada em um conjunto externo. As pontuações não são probabilidades
calibradas de existência do animal ou de identificação correta.

[Resultados de treinamento e limites](../experiments/SPECIES_ENGINE_EXPANSION_RESULTS.md).

### Teste independente da localização (Oregon)

O detector V2 foi comparado ao V1 em 43 fotos de mamíferos de espécies
fora das seis classes de treinamento. O número de localizações com IoU
de pelo menos 0,5 subiu de 4/43 para 10/43; ainda é insuficiente, e duas
fotos vazias receberam escores elevados no V2. Isso não mede a taxa de
identificação de espécies. A abstenção continua obrigatória.
[Protocolo e resultados completos](../experiments/SPECIES_ENGINE_OREGON_RESULTS.md).
