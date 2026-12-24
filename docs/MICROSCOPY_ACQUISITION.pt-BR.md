# Pré-verificação da ordem e das sessões de aquisição

Um classificador pode aprender diferenças entre sessões de aquisição ou
entre momentos da coleta, em vez das características do material observado.
Mesmo a separação por placa não elimina essa possibilidade. Esta análise
opcional, restrita a metadados, atende a experimentos em que cada placa
física tem um único rótulo explicitamente declarado.

Crie um CSV UTF-8 com estas colunas exatas:

```csv
session_id,acquisition_id,plate_id,acquisition_order,split,label
sessao-um,a1,p1,0,train,classe-a
sessao-um,a2,p2,1,test,classe-a
sessao-um,a3,p3,2,train,classe-b
sessao-um,a4,p4,3,test,classe-b
```

Use a ordem de aquisição registrada por uma fonte confiável, não a ordem
das linhas do CSV, nomes de arquivos ou códigos de placas. As sessões podem
ser grupos de comparação declarados; documente o significado, pois uma
coorte não é necessariamente uma sessão ininterrupta do equipamento.
A ordem só é comparável dentro de uma sessão, e são permitidos intervalos
na numeração. Todos os campos são obrigatórios. Cada ID de aquisição deve
ser único, e a ordem dentro de cada sessão é um inteiro decimal canônico
não negativo até 2^63−1. Use as partições train, validation e test.
Uma placa repetida deve manter o mesmo rótulo; placas com vários rótulos
não são contempladas. Aquisições repetidas continuam contadas separadamente
e o relatório sinaliza placas compartilhadas entre partições. Limites:
64 MiB e 500 mil registros.

```sh
finder-audit microscopy-acquisition --metadata acquisitions.csv --output runs/acquisition --report-locale pt-BR
finder-audit render-metadata-report --run runs/acquisition --output runs/acquisition-en --report-locale en
```

Confira as contagens e o diagnóstico de ordem. Dentro de uma sessão, o
intervalo de um rótulo vai da primeira à última ordem selecionada.
Dois intervalos são separados quando a última ordem de um rótulo é
estritamente anterior à primeira ordem do outro. O exemplo contém um
grupo com dois rótulos e um par de intervalos separados, embora nenhuma
placa física seja compartilhada entre treino e teste. O cálculo é repetido
para todos os registros e para cada partição. Sessões com um único rótulo
não têm pares de rótulos comparáveis. As transições consecutivas se referem
aos registros fornecidos, não ao tempo decorrido ou às aquisições omitidas.
Não há teste de significância nem conclusão causal. Se a ordem não estiver
disponível, não invente valores.

O JSON e o HTML locais exportam agregados e a impressão digital SHA-256
da entrada. Não exportam IDs de sessões, aquisições ou placas, rótulos ou
valores individuais de ordem. Revise os agregados antes de compartilhá-los.

[Validação com metadados reais CPJUMP1](../experiments/CPJUMP1_ACQUISITION_RESULTS.md)
e [piloto anterior com modelo treinado](../experiments/CPJUMP1_CELLLINE_RESULTS.md)
(resultados em inglês).
