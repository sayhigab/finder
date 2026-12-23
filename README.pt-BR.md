<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder: uma lupa sobre uma imagem de armadilha fotográfica" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <strong>Português (BR)</strong> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>Descubra no que um modelo de visão realmente se apoia.</strong></p>
  <p>Auditorias locais e reproduzíveis de aprendizado por atalhos e vazamento de dados em classificadores de imagens.</p>
  <a href="LICENSE">Licença MIT</a> · <a href="docs/METHODOLOGY.md">Metodologia</a> · <a href="experiments/REAL_PILOT.md">Piloto com imagens reais</a> · <a href="CONTRIBUTING.md">Contribua</a>
</div>

> **Protótipo de pesquisa.** O Finder mede a sensibilidade a alterações controladas das imagens e verifica as partições declaradas do conjunto de dados. Ele não certifica um classificador, comprova causalidade nem estabelece que um modelo pré-treinado nunca tenha visto uma imagem de teste.

*Os documentos técnicos vinculados e o gráfico permanecem em inglês.*

## Por que usar o Finder?

Um classificador pode reconhecer o local da câmera, em vez do animal na imagem. Resultados elevados em locais conhecidos podem desaparecer quando o modelo encontra um novo local. O Finder reúne verificações das partições, intervenções pareadas nas imagens, métricas por grupo e um relatório offline em um único fluxo de trabalho.

![Acurácia observada no benchmark sintético controlado e no piloto com imagens reais](docs/assets/benchmark.svg)

O experimento sintético inverte intencionalmente a correlação do fundo nas câmeras reservadas para teste. O modelo que usa a imagem inteira cai de 100% para 0%; um modelo de referência controlado que usa apenas o primeiro plano permanece em 100%. O pequeno piloto do Caltech confirma que a auditoria funciona com fotografias de animais silvestres, mas seu primeiro classificador atinge apenas 50% em câmeras novas. Nenhum desses resultados comprova a eficácia de um modelo em condições reais. Outros dois modelos de referência exploratórios, baseados em características extraídas das imagens, também apresentaram diferenças de desempenho na mesma pequena partição reutilizada: consulte as notas do piloto para ver todos os resultados.

## Início rápido

Requer Python 3.10 ou superior, sem necessidade de GPU ou chave de API.

```bash
git clone https://github.com/sayhigab/finder.git
cd finder
python -m venv .venv
# Activate: source .venv/bin/activate (Linux/macOS)
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[demo]"
finder-audit demo --output runs/demo
```

Abra `runs/demo/report.html` em um navegador. O JSON correspondente inclui as predições pareadas. A demonstração treina classificadores em vez de reproduzir resultados previamente definidos.

## Audite seu próprio modelo

Crie um CSV em UTF-8 com caminhos relativos ao manifesto.

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

Cada linha representa uma única imagem rotulada e uma caixa delimitadora (coordenadas em pixels, com limite superior exclusivo). Os grupos representam os locais das câmeras; as sequências representam eventos de captura independentes. Use um adaptador Python local, importável e **confiável**, cuja função retorne o rótulo e a confiança da predição.

```python
def predict(image):
    # Run your own model on a PIL RGB image; return its predicted label and score.
    ...
```

```bash
finder-audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

O Finder informa sobreposições de grupos e sequências, duplicatas com pixels decodificados idênticos, métricas por grupo e classe, acurácia com peso igual por câmera e resumos de bootstrap por câmera com critérios mínimos de suporte, mudanças pareadas de rótulo, acurácia com o primeiro plano ou o fundo mascarado e controles de fundo com área equivalente, quando viáveis. Ele não copia imagens originais nem caminhos locais de arquivos para os relatórios. Os nomes dos grupos e os rótulos das classes ainda podem ser informações sensíveis.

Opcional: adicione `--near-duplicates` ao comando de auditoria para sinalizar similaridade perceptual entre partições (hash de diferenças de 64 bits). Os pares candidatos exigem revisão, especialmente com fundos de câmeras fixas; uma busca truncada é marcada explicitamente como incompleta. Consulte a [metodologia](docs/METHODOLOGY.md).

## Evidências e status

- [Benchmark sintético controlado](docs/SYNTHETIC_BENCHMARK.md): 200 imagens de treinamento, 160 de teste.
- [Piloto com imagens reais](experiments/REAL_PILOT.md): 120 fotografias, seis câmeras, duas espécies, uma imagem selecionada por evento.
- [Metodologia e limitações](docs/METHODOLOGY.md): desenho experimental, interpretação e critérios de evidência.
- [Roadmap](ROADMAP.md): modelo de referência mais robusto para dados reais, incerteza que considera os grupos e integrações.

## Desenvolvimento

```bash
python -m unittest discover -s tests -v
```

O código está sob a [licença MIT](LICENSE); isso não altera as licenças dos dados externos nem dos pesos dos modelos. Nenhuma imagem de animais silvestres nem pesos de modelos de fontes externas estão incluídos neste repositório.

Fundamentos científicos: [Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
