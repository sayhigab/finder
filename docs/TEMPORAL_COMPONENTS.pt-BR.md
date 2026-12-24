# Agrupe candidatos à revisão temporal sem alterar as partições

A [auditoria temporal](EVENT_TEMPORAL.pt-BR.md) conta pares de eventos.
Este comando transforma um **intervalo inclusivo escolhido explicitamente**
em componentes conectados por cadeias de proximidade, preservando todas as
partições originais. Serve para revisar possível dependência entre visitas
registradas ou decidir se uma divisão futura deve manter um componente
temporal inteiro.

Use o mesmo CSV da auditoria temporal:

```csv
event_id,group,split,clock_id,start_seconds,end_seconds
a,camera-a,train,relogio-a,0,0
b,camera-a,train,relogio-a,60,60
c,camera-a,test,relogio-a,120,120
d,camera-a,test,,,
```

```sh
finder-audit event-temporal-components --metadata events.csv --gap-seconds 60 --output runs/temporal-components --report-locale pt-BR
finder-audit render-metadata-report --run runs/temporal-components --output runs/temporal-components-en --report-locale en
```

Não há valor padrão nem corte temporal universal. Só intervalos do mesmo
grupo e domínio de relógio declarado são conectados. Relógios ausentes
permanecem sem agrupamento, em vez de serem considerados independentes.
No exemplo, os três eventos com tempo formam um componente compartilhado,
embora a e c estejam a 120 segundos de distância. b e c têm vizinho direto
em outra partição; a está ligado ao teste apenas por meio de b. O quarto
evento tem tempo desconhecido, não é um componente isolado. O cálculo usa
limites ordenados e o maior final registrado na cadeia, sem construir
a lista de todas as ligações.

O relatório agregado conta componentes compartilhados, eventos dentro
deles, vizinhos diretos entre partições, eventos ligados apenas por cadeia
e componentes que incluem pares mais distantes que o limite. Também
informa um limite inferior aritmético: para cada componente conhecido,
tamanho menos a maior contagem em uma partição existente. É o número
mínimo de eventos que não ficariam na partição atual se o componente
inteiro fosse colocado em uma única partição existente, ignorando
restrições de classe/tempo e relógios ausentes. **Não é uma proposta de
reatribuição ou exclusão.**

Para identificar as linhas sinalizadas, solicite explicitamente a fila
**privada**:

```sh
finder-audit event-temporal-components --metadata events.csv --gap-seconds 60 --private-review --output runs/private-temporal-review --report-locale pt-BR
```

O CSV privado contém o ordinal da linha de dados original (a partir de 1,
sem cabeçalho), o número do componente na execução (vazio se não houver
relógio), a partição atual e o estado de revisão. É vinculável ao CSV de
metadados registrado pelo hash; não compartilhe com a fonte. Os estados
são `cross_partition_direct` (direto), `cross_partition_transitive`
(apenas por cadeia), `one_partition_component` (uma partição) e
`clock_unknown` (relógio desconhecido). Não há nova atribuição, os bytes
da entrada não mudam, e por padrão o relatório não contém a fila.
A renderização posterior usa só o JSON agregado concluído, não o CSV
original nem a fila privada.

[Validação de componentes Snapshot Karoo](../experiments/KAROO_TEMPORAL_COMPONENTS_RESULTS.md)
(resultados em inglês).
