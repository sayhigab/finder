# Leia e compartilhe um relatório local do Finder

[English](REPORT.md)

O relatório é um arquivo HTML independente, sem scripts, fontes ou serviços
externos. Ele apresenta uma visão geral por modelo, sobreposição das
partições, busca por similaridade, tabelas de mascaramento pareado, incerteza
por câmera e detalhes expansíveis por câmera e classe. Não treina um modelo
nem atribui uma nota de aprovação ou reprovação.

## Crie um relatório em português

Na raiz do repositório, com o ambiente virtual ativado:

```bash
python -m pip install -e ".[demo]"
python -m finder_audit demo --report-locale pt-BR --output runs/report-demo
```

Abra `runs/report-demo/report.html` no navegador. Para inglês, substitua
`pt-BR` por `en`. A opção também funciona com o comando `audit`. O
relatório identifica explicitamente a demonstração sintética, que não
constitui evidência de desempenho em fauna real.

## Traduza ou resuma uma auditoria pronta sem rodar o modelo novamente

```bash
python -m finder_audit render-report --run runs/report-demo --report-locale pt-BR --report-summary-only --output runs/report-share
```

O comando verifica o hash da configuração e o tamanho/hash do JSON da
execução original. Gera um novo `report.html` e um `run.json` que registra
a origem. Não carrega o modelo, não abre as imagens, não altera os arquivos
originais e não copia o JSON detalhado. Use uma nova pasta fora da execução
original.

`--report-summary-only` oculta os detalhamentos por câmera e classe do HTML.
Nomes dos modelos e métricas agregadas permanecem. Ao criar uma nova
auditoria com essa opção, seu `audit.json` **continua detalhado**. Revise o
HTML antes de compartilhar, sobretudo nomes dos modelos e resultados de
grupos pequenos. Não é anonimização nem garantia de confidencialidade.

## Como interpretar

- A visão geral compara a acurácia **original** em câmeras declaradas
  conhecidas e inéditas, com o número de amostras. Quando não houver dados,
  aparece “Indisponível”, nunca zero. A diferença é descritiva: a divisão
  declarada não comprova o que o modelo pré-treinado viu no passado.
- A sobreposição conta chaves que aparecem em várias partições, não imagens
  afetadas. Candidatos por similaridade não são duplicatas confirmadas.
  Uma busca incompleta não demonstra ausência de vazamento.
- O mascaramento tem comparação pareada: a acurácia original usa as mesmas
  amostras de cada intervenção. A máscara aleatória pode ter menos
  amostras. Queda positiva indica piora da acurácia.
- O painel “Primeiro plano versus controle de mesma área” compara as três
  entradas no mesmo subconjunto, informa o suporte e a diferença de quedas.
  Valores positivos indicam maior redução ao mascarar o objeto. A comparação
  de probabilidades exige mapas compatíveis nas três entradas; o intervalo
  por câmera é descritivo e exige cinco grupos com suporte. Auditorias
  anteriores não têm esse resumo registrado.
- A probabilidade da classe verdadeira é comparada apenas quando as duas
  predições fornecem probabilidades compatíveis. O bootstrap por câmera,
  quando disponível, descreve incerteza entre câmeras; não prova causalidade.
- Use as seções expansíveis e role as tabelas horizontalmente em telas
  pequenas. A tradução é somente visual: os dados e chaves do JSON não
  mudam e as métricas não são recalculadas.

**Suporte por evento de captura** compara as médias de resultados com peso
igual por sequência declarada e, depois, por câmera. Mostra suporte de imagens
e eventos, sequências longas ou de rótulos mistos e o intervalo hierárquico
descritivo (ou o motivo de sua ausência). A média por evento não é uma
classificação do evento. Nenhum identificador bruto de sequência é acrescentado
às predições. Consulte a [metodologia de eventos](METHODOLOGY.md#capture-event-weighting-and-hierarchical-uncertainty).
