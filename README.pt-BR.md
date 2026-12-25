<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder: uma lupa sobre uma imagem de armadilha fotográfica" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <strong>Português (BR)</strong> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>Seu modelo de visão está aprendendo o que deveria?</strong></p>
  <p>O Finder audita classificadores de imagens e seus conjuntos de dados. Detecta sinais de aprendizado por atalhos e vazamento de dados por meio de testes locais e reproduzíveis.</p>
  <a href="LICENSE">Licença MIT</a> · <a href="docs/METHODOLOGY.md">Metodologia</a> · <a href="experiments/REAL_PILOT.md">Piloto com imagens reais</a> · <a href="CONTRIBUTING.md">Contribua</a>
</div>

> **Protótipo de pesquisa.** O Finder mede a sensibilidade a alterações controladas das imagens e verifica as partições declaradas do conjunto de dados. Ele não certifica um classificador, comprova causalidade nem estabelece que um modelo pré-treinado nunca tenha visto uma imagem de teste.

*A metodologia detalhada e o relatório com imagens reais acessíveis pelos links estão em inglês; este README, seu gráfico e o benchmark sintético foram traduzidos.*

## Por que usar o Finder?

Uma IA treinada para identificar animais pode acertar por reconhecer o fundo da foto, e não o animal. Quando a câmera muda de local, a acurácia pode cair. O Finder verifica se há sobreposição entre os conjuntos de treino, validação e teste, oculta regiões da mesma imagem para comparar as previsões e mede o desempenho por câmera. Os resultados aparecem em um relatório que funciona sem internet. O Finder é uma ferramenta de auditoria, não um identificador de espécies.

![Acurácia observada no benchmark sintético controlado e no piloto com imagens reais](docs/assets/benchmark.pt-BR.svg)

O experimento sintético inverte intencionalmente a correlação do fundo nas câmeras reservadas para teste. O modelo que usa a imagem inteira cai de 100% para 0%; um modelo de referência controlado que usa apenas o primeiro plano permanece em 100%. O pequeno piloto do Caltech confirma que a auditoria funciona com fotografias de animais silvestres, mas seu primeiro classificador atinge apenas 50% em câmeras novas. Nenhum desses resultados comprova a eficácia de um modelo em condições reais. Outros dois modelos de referência exploratórios, baseados em características extraídas das imagens, também apresentaram diferenças de desempenho na mesma pequena partição reutilizada: consulte as notas do piloto para ver todos os resultados.

**Estudo com 400 imagens:** a [avaliação com protocolo pré-definido](experiments/LOCKED_RESULTS.md) mediu 78% de acurácia em câmeras conhecidas e 56% em câmeras novas com MobileNetV3 congelada, abaixo da meta pré-definida de 65% no teste inédito. O modelo de pixels brutos obteve 72% e 56,5%. O resultado negativo está documentado integralmente; não comprova aprendizado por atalhos causal nem eficácia em condições reais.

**Estudo independente SWG (288 imagens, 18 grupos de locais):** os [resultados do protocolo pré-definido](experiments/SWG_RESULTS.md) atingiram 82,6% de acurácia em locais reservados com ResNet50 congelada e 84,7% com MobileNetV3. A resposta à máscara do objeto variou entre modelos; são resultados descritivos, não causais.

## Teste o Finder você mesmo

Você não precisa de fotos de animais silvestres, de um modelo treinado ou de uma chave de API para o primeiro teste. A demonstração gera 360 imagens sintéticas, treina dois classificadores pequenos em 200 delas e os avalia nas 160 restantes. Requer Python 3.10+, Git e internet para instalar as dependências. Não é necessário ter uma GPU.

[Instale sem Git nem clonar o repositório](docs/INSTALL.pt-BR.md) se quiser apenas usar o Finder.

1. Abra um terminal (PowerShell no Windows; Terminal no Linux/macOS). Copie o bloco correspondente ao seu sistema operacional, uma linha por vez. Os comandos instalam o Finder em um ambiente Python isolado e executam o benchmark. Se git ou python não forem reconhecidos, instale o [Git](https://git-scm.com/downloads) e o [Python](https://www.python.org/downloads/) a partir de seus sites oficiais e reabra o terminal. Se a pasta finder já existir, pule a linha git clone e entre nela.

### 2. Windows (PowerShell)

```powershell
git clone https://github.com/sayhigab/finder.git
cd finder
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[demo]"
.\.venv\Scripts\python.exe -m finder_audit demo --output runs/demo
```

### 2. Linux/macOS

```bash
git clone https://github.com/sayhigab/finder.git
cd finder
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[demo]"
.venv/bin/python -m finder_audit demo --output runs/demo
```

### 3. Abra seu relatório

Quando aparecer `Report:` no terminal, abra `runs/demo/report.html` no navegador. A partir da pasta finder, use o comando abaixo no Windows ou abra o arquivo pelo gerenciador de arquivos no Linux/macOS. O arquivo `audit.json` contém as previsões correspondentes a cada imagem e suas versões alteradas. Para repetir a demonstração, escolha uma nova pasta de saída, como runs/demo-2.

```powershell
Start-Process .\runs\demo\report.html
```

### 4. Entenda o que está vendo

O modelo que usa a imagem inteira obtém 100% em câmeras conhecidas e 0% em câmeras novas neste benchmark sintético deliberadamente enviesado. O modelo de controle que usa apenas o primeiro plano mantém 100% nos dois casos. Observe as linhas das entradas originais e mascaradas, o número de amostras, a queda de acurácia e as mudanças de rótulo. A demonstração verifica um atalho artificial conhecido; não representa o desempenho em condições reais. O [piloto com fotografias reais](experiments/REAL_PILOT.md) é um experimento separado.

### 5. Experimente a auditoria com um exemplo funcional

Após a demonstração, o adaptador de exemplo incluído pode auditar o manifesto gerado usando uma regra simples baseada no formato das figuras. É apenas uma demonstração, não um modelo treinado nem calibrado. Execute o bloco correspondente ao seu sistema operacional e abra runs/demo-custom/report.html. Use uma nova pasta de saída a cada nova execução.

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

## Audite seu próprio modelo (avançado)

[Audite um modelo local ONNX / torch.export ou TorchScript](docs/LOCAL_MODELS.pt-BR.md) — sem precisar programar um adaptador Python.

[Compare experimentos no MLflow local](docs/MLFLOW.pt-BR.md).

[Leia, traduza ou resuma o relatório HTML local](docs/REPORT.pt-BR.md).

Crie um CSV em UTF-8 com caminhos relativos ao manifesto.

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

Cada linha representa uma única imagem rotulada e uma caixa delimitadora (coordenadas em pixels, com limite superior exclusivo). Os grupos identificam os locais das câmeras, e as sequências indicam os eventos de captura declarados. Isso não garante independência estatística. Para outros formatos de modelo ou pré-processamento, use um adaptador Python local, importável e **confiável**, cuja função retorne o rótulo e a confiança da predição.

O exemplo abaixo define o contrato do adaptador; não é um modelo independente. Substitua o código de exemplo pela inferência do seu modelo treinado real; o adaptador precisa ser importável e confiável.

```python
def predict(image):
    # Run your own model on a PIL RGB image; return its predicted label and score.
    ...
```

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

O Finder informa sobreposições de grupos e sequências, duplicatas com pixels decodificados idênticos, métricas por grupo e classe, acurácia com peso igual por câmera e resumos de bootstrap por câmera com critérios mínimos de suporte, mudanças pareadas de rótulo, acurácia com o primeiro plano ou o fundo mascarado e controles de fundo com área equivalente, quando viáveis. Ele não copia imagens originais nem caminhos locais de arquivos para os relatórios. Os nomes dos grupos e os rótulos das classes ainda podem ser informações sensíveis.

Opcional: adicione `--near-duplicates` ao comando de auditoria para sinalizar similaridade perceptual entre partições (hash de diferenças de 64 bits). Os pares candidatos exigem revisão, especialmente com fundos de câmeras fixas; uma busca truncada é marcada explicitamente como incompleta. Consulte a [metodologia](docs/METHODOLOGY.md).

**Auditoria apenas do conjunto de dados:** use `finder-audit scan` para verificar sobreposições e gerar uma fila de revisão sem um modelo. O pHash secundário opcional prioriza candidatos sem remover nenhum. `finder-audit review` valida as decisões humanas, `finder-audit iwildcam` verifica metadados WILDS e cada execução registra a proveniência local em `run.json`. Veja [comandos, fontes e limitações](docs/UPSTREAM_DESIGN.md) e o [desafio com hashes medidos](experiments/HASH_CHALLENGE.md). É possível verificar metadados Camtrap DP e COCO Camera Traps sem baixar fotos. Confira o [guia dos relatórios de metadados](docs/METADATA_REPORT.pt-BR.md) e a [importação revisada de imagens locais](docs/CAMTRAP_DP.pt-BR.md). Em microscopia, a [pré-verificação de poços](docs/MICROSCOPY_WELLS.pt-BR.md) confere as divisões declaradas de poços, placas e lotes sem abrir imagens. O [inventário de sítios e canais](docs/MICROSCOPY_SITES.pt-BR.md) confere a cobertura dos arquivos por aquisição, poço e campo de visão. A [conferência de TIFFs locais](docs/MICROSCOPY_TIFFS.pt-BR.md) verifica canais de escala de cinza selecionados sem reduzir a profundidade de bits. O [contrato explícito de entrada](docs/MICROSCOPY_TENSORS.pt-BR.md) prepara canais ordenados em float32 sem converter para RGB nem ajustar a escala pelos dados. A [verificação ONNX local confiável](docs/MICROSCOPY_ONNX.pt-BR.md) confere a compatibilidade da entrada e da saída do classificador sem alegar acurácia. A [auditoria de substituição pareada de canais](docs/MICROSCOPY_ABLATION.pt-BR.md) mede mudanças na probabilidade de um alvo fixo, com referência explícita e controle sem alteração. O [piloto treinado com placas reservadas para teste](experiments/CPJUMP1_CELLLINE_RESULTS.md) audita um modelo simples de dois canais em imagens reais e aponta a confusão com a ordem de aquisição (resultados em inglês). A [pré-verificação da ordem de aquisição](docs/MICROSCOPY_ACQUISITION.pt-BR.md) sinaliza a separação dos rótulos pela ordem declarada, mesmo em placas distintas. Para rótulos por sequência, as [métricas de previsão por evento](docs/SEQUENCE_PREDICTIONS.pt-BR.md) avaliam eventos completos sem tratar seus quadros como individualmente rotulados. Use `finder-audit sequence-scores` para avaliar as probabilidades fornecidas de todos os quadros com rótulos por evento e métricas por grupo conhecido/novo. A [auditoria de proximidade temporal](docs/EVENT_TEMPORAL.pt-BR.md) conta pares de eventos entre partições usando intervalos de grupo e relógio explicitamente declarados. Os [componentes temporais para revisão](docs/TEMPORAL_COMPONENTS.pt-BR.md) agrupam vizinhos por cadeia com um intervalo explícito e quantificam eventos compartilhados sem reatribuir registros. O [suporte de candidatos por evento](docs/CANDIDATE_SUPPORT.pt-BR.md) conta pares únicos de eventos a partir da busca verificada, sem tratar cada par de quadros semelhantes como independente. A [cronologia de teste fixo](docs/EVENT_CHRONOLOGY.pt-BR.md) compara o suporte hipotético do treino antes de uma janela futura de teste inalterada, com intervalos de tempo explícitos. A [comparação pareada de previsões](docs/PAIRED_EVENT_PREDICTIONS.pt-BR.md) compara dois conjuntos completos nos mesmos eventos declarados de teste, sem descartar registros sem correspondência. A opção `--class-support` acrescenta acurácia balanceada e indica concentração de previsões em uma só classe. Para exportações completas de probabilidades por quadro, use `finder-audit paired-sequence-scores` com ordem de classes compartilhada. Acrescente `--class-support` para obter revocação anônima por classe e acurácia balanceada em cada escopo fixo de teste. Nos dois comandos de probabilidades por sequência, acrescente `--calibration` para inspecionar o escore de Brier, a perda logarítmica e a confiabilidade da confiança por evento; amostras pequenas limitam a interpretação.

[Auditoria controlada de posição](docs/POSITION_AUDIT.pt-BR.md): compare o conteúdo visual intacto deslocado em tela fixa com bordas, usando probabilidades de eventos completos e repetição do centro. Sensibilidade à posição não comprova aprendizado de atalhos.

[Desafio independente Copydays](experiments/COPYDAYS_RESULTS.md): os hashes fixos perderam a maioria das cópias fortemente editadas (apenas 8/229 encontrados mesmo na união). Um scan completo não prova ausência de vazamento.

[Revisão visual local](docs/VISUAL_REVIEW.pt-BR.md): compare as miniaturas e baixe o CSV completo de revisão. O HTML privado contém imagens.

A [busca geométrica experimental](docs/GEOMETRY.pt-BR.md) procura regiões locais correspondentes sem pré-filtro de hashes.

## Evidências e status

- [Benchmark sintético controlado](docs/SYNTHETIC_BENCHMARK.pt-BR.md): 200 imagens de treinamento, 160 de teste.
- [Piloto com imagens reais](experiments/REAL_PILOT.md): 120 fotografias, seis câmeras, duas espécies, uma imagem selecionada por evento.
- [Metodologia e limitações](docs/METHODOLOGY.md): desenho experimental, interpretação e critérios de evidência.
- [Roadmap](ROADMAP.md): modelo de referência mais robusto para dados reais, incerteza que considera os grupos e integrações.

## Desenvolvimento

```bash
python -m unittest discover -s tests -v
```

O código está sob a [licença MIT](LICENSE); isso não altera as licenças dos dados externos nem dos pesos dos modelos. Nenhuma imagem de animais silvestres nem pesos de modelos de fontes externas estão incluídos neste repositório.

Fundamentos científicos: [Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
