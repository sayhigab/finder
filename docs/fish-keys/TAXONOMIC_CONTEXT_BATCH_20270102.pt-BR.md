# Consulta documental de candidatos em lote

02/01/2027 UTC — otimização de uma etapa do Finder, não melhoria medida de
reconhecimento visual. Nenhuma imagem, observação nova ou regra de diagnóstico.

A união de candidatos nominais dos dois encoders requer buscar fatos
documentais de vários táxons. O fluxo anterior relia e validava o ledger
WoRMS e o corpus inteiro separadamente por candidato. Comparamos três
alternativas de execução no corpus real, não reduzido:

| Método | Leituras lógicas do ledger | Varreduras do corpus | Mediana, 3 execuções |
|---|---:|---:|---:|
| Consulta independente, revisão anterior | 5 | 5 | 3,878 s |
| Varredura única, validação repetida do ledger | 5 | 1 | 1,926 s |
| Validação única do ledger + varredura única | 1 | 1 | 0,755 s |

O terceiro método foi 5,14× mais rápido neste ambiente (80,5% menos
tempo de etapa). Cada método recebeu os mesmos cinco AphiaIDs fixos:
três alvos brasileiros e dois controles nominais. Os resultados conservaram
as contagens respectivas 2/17/25/30/0, registros originais, limites,
exclusões e paginação. **Todas as nove execuções** produziram exatamente o
mesmo JSON canônico da revisão anterior; SHA-256
`31d2da08aa01b562f9b0fdfde48d37d379ea003215f96e9a460fe32c12172013`.
Uma segunda comparação, com recibo sintético de quatro candidatos e o
corpus real, preservou byte a byte a saída do módulo de contexto, incluindo
abstenção e ausência de identificação/confiança.

A revisão original foi fixada por commit
`151fbdb847001cd5b51fb41dc50484f13c3ed962` e o ledger por SHA-256
`d7da1c47df8441a1d2bfa32c9b74db440af3a4d9070d797f8a73f930694c92a4`.
O corpus de 935 arquivos/45.595 fatos tem hash ordenado
`e90ec351c83b1639290dedfb42b0610433a6131a154edbbb1e986e691f33a1f0`,
reconciliado com os bytes do Git archive do mesmo commit. É a revisão
mais recente da base, incluindo sete fatos de contexto adicionais
já existentes; este trabalho não altera o corpus. A execução alternou
a ordem dos métodos em três rodadas, sem descarregar o cache do SO.
Medição CPU local no ambiente cloud, não velocidade garantida em
Windows ou em hardware específico. Mede **só a consulta documental**,
não inferência de foto, extração de características ou precisão de espécie.

## Decisão de engenharia
Escolhemos o terceiro método: uma leitura de ledger e uma leitura do corpus
por resultado de contexto, sem índice persistente e sem cache de evidências
que possa ficar desatualizado. O método pressupõe somente o mesmo snapshot
e preserva as regras de validação individual. Cada espécie conserva sua
própria lista, exclusões, limites e ordenação. Uma grafia histórica
compartilhada é investigada separadamente para cada espécie e não funde
identidades. Até oito IDs únicos exatos, limite 1–200 registros por ID;
qualquer ID, pin ou fato pertinente inválido bloqueia o lote inteiro.
A consulta de um alvo usa o mesmo caminho, com saída idêntica.
Mantém-se a abertura POSIX no-follow, a leitura regular limitada e a
proibição de fontes históricas/de rank/sem licença. Não há nova permissão
de mídia, rótulo ou treino; controle sem fatos continua desconhecido.

## Reprodução
Na raiz de checkout com acesso local à revisão histórica acima:
`PYTHONPATH=src:. python -m experiments.taxonomic_context_batch_dev`.
O script confere os hashes exatos dos dois módulos históricos antes de
carregá-los, e exige o digest do corpus e da resposta de referência.
Tempos são variáveis, a igualdade semântica/canônica não. Agregado:
[TAXONOMIC_CONTEXT_BATCH_DEV_AGGREGATE.json](TAXONOMIC_CONTEXT_BATCH_DEV_AGGREGATE.json).
