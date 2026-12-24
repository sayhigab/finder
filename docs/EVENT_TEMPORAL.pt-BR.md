# Audite a proximidade temporal de eventos entre partições

Uma câmera pode registrar várias sequências durante a mesma visita.
Separar sequências inteiras mantém os quadros juntos, mas eventos
distintos do mesmo local ainda podem estar próximos no tempo. Esta
auditoria opcional usa somente metadados e conta proximidade temporal,
não duplicatas confirmadas nem encontros biologicamente independentes.

Crie um CSV UTF-8 local com estas colunas exatas:

```csv
event_id,group,split,clock_id,start_seconds,end_seconds
e1,camera-a,train,relogio-a,100,110
e2,camera-a,test,relogio-a,170,175
e3,camera-a,test,outro-relogio,105,108
e4,camera-b,test,relogio-b,105,108
e5,camera-a,test,,,
```

Cada evento precisa de ID globalmente único, grupo e partição
(train, validation ou test). Informe a base de relógio declarada e os
dois limites do evento em segundos inteiros decimais não negativos
(0 a 2^63−1). A origem dos segundos pode ser qualquer origem registrada
adequada, desde que comparável dentro do mesmo par grupo/relógio.
Nenhum fuso, identidade de câmera, data ou ajuste de relógio é inferido.
Quando a base ou os horários não estiverem disponíveis, deixe as três
colunas de relógio e horários vazias. Declarações parciais, IDs repetidos
e limites invertidos são rejeitados. Limites: 64 MiB e 500 mil linhas.

```sh
finder-audit event-temporal --metadata events.csv --output runs/temporal --report-locale pt-BR
finder-audit render-metadata-report --run runs/temporal --output runs/temporal-en --report-locale en
```

Para cada par de partições, o relatório conta pares no mesmo grupo,
pares com relógios comparáveis e pares não comparáveis. Entre pares
comparáveis, o intervalo entre dois eventos fechados é zero quando
se sobrepõem ou se encostam; caso contrário, é o tempo entre o final
do evento anterior e o início do posterior. Os limiares são cumulativos
e inclusivos: 0, 60, 600, 3.600 e 86.400 segundos. São contados também
eventos distintos em cada lado e grupos afetados, pois pares não
equivalem a encontros. O exemplo tem três pares treino/teste no
mesmo grupo, apenas um comparável e um par com intervalo de até 60
segundos (exatamente no limite). Relógio diferente, relógio ausente
e grupo diferente não são tratados como observações distantes.

O cálculo exato usa limites de intervalo ordenados e busca binária,
sem enumerar cada par. Zero pares com ausência de suporte comparável
não comprova separação temporal. Mesmo uma proximidade registrada
dentro do grupo é um sinal para revisão: alterações e desvio de relógio,
visitas relacionadas ou eventos incompletos podem afetar o significado.
Não há corte temporal universal, comprovação de independência,
confirmação de vazamento ou medida de acurácia. O relatório local
numérico não exporta IDs ou horários; revise agregados antes de compartilhar.

[Verificação real Snapshot Karoo](../experiments/KAROO_TEMPORAL_RESULTS.md)
(resultados em inglês).
