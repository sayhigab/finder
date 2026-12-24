# Substituição pareada de canais de microscopia

[English](MICROSCOPY_ABLATION.md)

Após a [verificação ONNX local confiável](MICROSCOPY_ONNX.pt-BR.md),
use a substituição de canais para investigar a sensibilidade do modelo
a uma **constante de referência declarada**. Isso não é atribuição causal,
acurácia nem pontuação de importância biológica. Substituir um canal
inteiro pode deixar a entrada fora da distribuição de treino.

Prepare baseline.json para o contrato exato de entrada. Exemplo para
dois canais (substitua o hash ilustrativo e os IDs pelos reais):

```json
{
  "schema_version": 1,
  "tensor_contract_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
  "repeat_abs_tolerance": 0.000001,
  "channels": [
    {"channel_id": "DNA", "raw_value": 0},
    {"channel_id": "RNA", "raw_value": 256}
  ]
}
```

Use o SHA-256 exato e a ordem de IDs do contrato. A referência é um
inteiro no intervalo sem sinal do canal (0–255 ou 0–65535), em
unidades brutas antes da escala declarada. Não há média ou fundo
inferidos: zero não significa neutralidade biológica. Declare uma
tolerância absoluta de probabilidade entre 0 e 0,001.

```sh
finder-audit microscopy-ablation --metadata selecionados.csv --contract contrato.json --image-root imagens-locais --onnx-model modelo.onnx --model-config config-modelo.json --baseline baseline.json --max-inferences 4096 --trusted-local-model --output runs/ablacao --report-locale pt-BR
finder-audit render-metadata-report --run runs/ablacao --output runs/ablacao-en
```

Para cada sítio selecionado, a auditoria:

1. Executa o modelo original e fixa a classe originalmente prevista
   para todas as variantes (empates seguem a ordem declarada).
2. Repete a entrada **sem alterações**. Se qualquer probabilidade
   variar além da tolerância ou a classe prevista mudar, a execução
   falha.
3. Substitui um único canal por sua constante explícita, aplicando
   a mesma escala; todos os demais canais permanecem intactos.
   Cada variante parte dos valores originais. Se a substituição
   não alterar a entrada, também deve passar pelo controle repetido.
4. Mede a probabilidade do alvo original menos a probabilidade
   desse mesmo alvo na variante. Resultado positivo é queda;
   negativo é aumento, mesmo quando a classe prevista muda.

O orçamento é calculado antes de carregar o modelo: C + 2 chamadas
por sítio, onde C é a quantidade de canais. Todos os canais, inclusive
substituições sem mudança, são avaliados. Limite padrão 4.096
chamadas, ajustável até 20.000; até 512 sítios e os limites já
existentes de tensor/modelo. Uma execução que excede o orçamento
falha, sem excluir silenciosamente sítios ou canais.

O relatório agregado inclui índice do canal na ordem do contrato
(iniciando em 1), referência bruta, sítios e poços físicos pareados,
queda média por sítio, queda média balanceada por poço (peso igual
à média de cada poço), mudança absoluta média, quedas/aumentos
além da tolerância, mudanças de classe e entradas sem alteração.
O HTML apresenta mudanças de probabilidade em pontos percentuais
(pp); o JSON guarda frações. Partições vazias têm média ausente,
não zero. A tolerância é um controle numérico de repetição, não
um limiar de significância estatística. As médias são descritivas;
não comprovam replicação biológica independente. Não são exportados
IDs brutos, imagens, pontuações individuais ou nomes de classes.

[Conferência numérica do modelo não treinado em TIFFs CPJUMP1 reais](../experiments/CPJUMP1_ABLATION_RESULTS.md).
