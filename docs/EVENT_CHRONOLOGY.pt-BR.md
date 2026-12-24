# Cronologia de teste fixo

Testar um modelo no futuro, na mesma câmera, responde a uma pergunta
diferente de testá-lo em câmeras inéditas. O `event-chronology` confere
o conjunto de treino declarado em relação a um **teste fixo**. Não atribui
partições, remove registros, treina modelos nem mede acurácia.

Use o CSV de intervalos de eventos do [event-temporal](EVENT_TEMPORAL.pt-BR.md).
Declare ID único do evento, câmera/grupo, partição, domínio de relógio e
ambos os limites. Para horários desconhecidos, deixe os três campos
temporais vazios. São segundos inteiros em domínios explicitamente
declarados, sem inferir datas. A validação é contada, mas não usada.

```csv
event_id,group,split,clock_id,start_seconds,end_seconds
a,camera-a,train,clock-a,0,20
b,camera-a,train,clock-a,70,90
c,camera-a,test,clock-a,100,105
d,camera-b,test,,,
```

```sh
finder-audit event-chronology --metadata events.csv --gap-seconds 0 --gap-seconds 60 --gap-seconds 3600 --report-locale pt-BR --output runs/chronology
```

Repita `--gap-seconds` para até 32 limites inteiros não negativos
distintos (sem valor padrão, máximo 2^63−1). Em cada grupo e relógio
declarado com teste, o primeiro **início** de teste delimita o treino.
Eventos de treino que começam a partir do limite ou o atravessam/tocam
são contabilizados separadamente, sem serem mantidos. Para o treino
estritamente anterior, a condição hipotética é
`first_test_start - train_end > gap_seconds`. A igualdade é excluída.
O conjunto de teste permanece igual em todos os intervalos. Treino sem
teste comparável ou sem relógio não é considerado elegível pela auditoria.
O resultado conta os eventos de treino mantidos, as perdas em relação ao
treino estritamente anterior, os eventos de teste com algum treino mantido
no mesmo domínio e os domínios/grupos ainda cobertos. Isso não garante
cobertura de classes, volume suficiente nem indivíduos independentes.

Saídas: `event_chronology.json`, relatório offline `report.html`
(EN/PT-BR) e `run.json`. Sem IDs, nomes de arquivos, horários individuais
ou coordenadas. Limites de entrada: 64 MiB e 500.000 eventos. Sem treino
ou teste declarado, o comando recusa a execução. Relógios desconhecidos
não recebem uma ordem inventada.

```sh
finder-audit render-metadata-report --run runs/chronology --report-locale en --output runs/chronology-en
```

Veja a [pré-verificação negativa Camdeboo e o teste em metadados reais Kgalagadi](../experiments/KGALAGADI_CHRONOLOGY_RESULTS.md).
A abordagem de teste fixo tem inspiração no [TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html),
mas aqui o intervalo usa segundos decorridos e eventos inteiros, não linhas.

## Cobertura opcional de classes

Acrescente `--labels labels.csv` para auditar o suporte das classes
declaradas sem alterar o plano fixo. Forneça exatamente uma linha por
evento (inclusive validação), nas colunas `event_id,label`. Deixe a classe
em branco quando indisponível ou excluída da tarefa; isso não significa
que a fonte não contém anotação. IDs ausentes, duplicados ou adicionais
são rejeitados. O limite é 64 MiB / 500 mil linhas. As classes são textos
exatos, sem inferência de espécie, e não aparecem no relatório.

```csv
event_id,label
a,raposa
b,veado
c,raposa
d,
```

O relatório separa eventos de teste com classe conhecida ou desconhecida,
treino mantido com classe conhecida ou desconhecida, classes ausentes
globalmente e eventos conhecidos sem suporte da mesma classe no treino
global ou no mesmo grupo/relógio. Suporte global não garante suporte
local; relógios desconhecidos não têm suporte no mesmo domínio. As perdas
são relativas ao intervalo zero, mesmo se não solicitado. Essas contagens
não medem acurácia, equilíbrio de classes ou tamanho adequado de amostra.
Veja o [estudo de Kgalagadi](../experiments/KGALAGADI_LABEL_SUPPORT_RESULTS.md).

A replicação independente em [Mountain Zebra](../experiments/MOUNTAIN_ZEBRA_LABEL_RESULTS.md)
mostra a importância de distinguir cobertura global e no mesmo domínio:
os 19 domínios mantiveram treino, mas 104 eventos de teste rotulados
adicionais perderam suporte da classe no próprio domínio após 24 horas.

O [piloto pareado com modelos](../experiments/MOUNTAIN_ZEBRA_PILOT_RESULTS.md)
mantém o teste futuro e a mesma quantidade de treino por classe/domínio.
Foram substituídos apenas cinco eventos de treino; a acurácia global
do ResNet50 congelado mudou em um evento correto, o que não comprova
um efeito geral de vazamento temporal.
