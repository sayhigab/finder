# Relatórios de metadados: como testar

[English](METADATA_REPORT.md)

O Finder gera um relatório HTML que funciona diretamente no navegador,
sem internet, servidor, conta ou treinamento. Ele resume os resultados
de `coco-camtrap`, `camtrap-dp` e `iwildcam`. O JSON original
continua sendo a saída completa e verificável.

## 1. Gere o relatório

Instale o Finder seguindo o [guia de instalação](INSTALL.pt-BR.md).
Escolha um dos comandos, conforme o formato da sua base:

```sh
finder-audit coco-camtrap --metadata runs/local/annotations.json --split-plan runs/local/splits.csv --report-locale pt-BR --output runs/cct-report
finder-audit camtrap-dp --package runs/local/datapackage.json --split-plan runs/local/deployments-splits.csv --report-locale pt-BR --output runs/camtrap-report
finder-audit iwildcam --metadata runs/local/metadata.csv --report-locale pt-BR --output runs/wilds-report
```

No COCO e Camtrap DP, omita `--split-plan` se não houver divisão
elaborada. O relatório indicará que a sobreposição não foi avaliada;
não inventará zeros. Os formatos das divisões são diferentes: confira
os guias [COCO Camera Traps](COCO_CAMTRAP.pt-BR.md) e
[Camtrap DP](CAMTRAP_DP.pt-BR.md).

## 2. Abra o resultado

Abra `report.html` na pasta de saída usando qualquer navegador moderno.
No Windows, clique duas vezes no arquivo pelo Explorador. No Linux/macOS,
abra pelo gerenciador de arquivos. Não é necessário enviar seus dados a
um serviço online.

- **Visão geral:** volume de registros, grupos e elegibilidade declarada.
- **Divisão:** contagens e proporções, indicadores de sobreposição.
- **Grupos conjuntos:** quando disponíveis, ligações por local/dispositivo.
- **Suporte e cobertura:** no COCO Camera Traps, categorias por escopo e
  unidade de observação, e categorias ausentes do treino.
- **Detalhes:** diagnósticos selecionados; a tabela larga pode ser
  deslizada horizontalmente no celular.

Todos os valores são agregados. Nomes, caminhos e IDs dos registros
não são exibidos. O relatório indica limitações e não dá um certificado
de independência. Zero sobreposição não garante independência visual.
Revise os agregados antes de compartilhá-los.

## 3. Troque o idioma de uma execução existente

```sh
finder-audit render-metadata-report --run runs/cct-report --report-locale en --output runs/cct-report-en
```

O Finder verifica o estado concluído, configuração e hash do JSON
original antes de criar apenas um novo HTML e seu `run.json`. Não
modifica a execução anterior, não reabre os metadados originais e
não acessa imagens. Funciona também em execuções antigas compatíveis;
campos que ainda não existiam não são reconstruídos. O próprio
`run.json` registra o hash da saída; os hashes detectam alterações,
mas não são assinaturas de autenticidade.

## Validação

A interface foi gerada com os metadados reais
[Snapshot Karoo](../experiments/KAROO_SEQUENCE_RESULTS.md) e
[La Esperanza](../experiments/GBIF_COMPONENTS_RESULTS.md).
Abrimos os HTMLs localmente, em Chromium sem rede, em larguras
de 1280 e 390 pixels. As tabelas curtas cabem na tela, e tabelas longas
têm rolagem própria. Foram verificadas as versões em inglês e português,
a integridade da re-renderização e a ausência de arquivos externos.
A validação do fluxo iWildCam ainda usa metadados sintéticos;
não é uma avaliação do conjunto oficial completo.

O [sistema visual do Finder](../DESIGN.md) também orienta os relatórios
de classificação e a revisão de candidatas. A comparação de modelos se
adapta a uma lista de métricas no celular, sem esconder as acurácias
de câmeras inéditas.
