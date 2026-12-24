# Pré-verificação de metadados de microscopia

[English](MICROSCOPY_WELLS.md)

O Finder confere uma divisão declarada de poços de microscopia sem abrir
imagens nem exigir um modelo. A análise distingue poços, placas, lotes,
perturbações e alvos antes de uma auditoria de imagens.

Prepare um CSV local UTF-8 com exatamente estas colunas, nesta ordem
(valores ilustrativos):

```csv
plate_id,well_id,batch_id,batch_status,cell_line,modality,perturbation_id,target_id,timepoint,split
placa-1,A01,lote-1,known,linhagem-a,modalidade-a,pert-1,alvo-1,t1,train
placa-2,A01,,ambiguous,linhagem-a,modalidade-b,pert-2,alvo-1,t1,test
```

Cada linha representa um **poço único**. `plate_id` identifica uma
placa física no conjunto inteiro; se a numeração original for local,
crie identificadores explícitos a partir dos dados disponíveis.
`well_id` pertence à placa. Poços repetidos são rejeitados mesmo que
atribuídos a partições diferentes. O formato não representa campos de
visão, células individuais, capturas repetidas ou canais; não realiza
agregação automática.

Use `batch_status` = `known`, `unknown` ou `ambiguous`.
Somente `known` pode ter `batch_id` preenchido. Os poços da mesma
placa precisam concordar. Lotes desconhecidos ou ambíguos não são
transformados em um lote artificial compartilhado nem contam na
sobreposição de lotes conhecidos. Preserve a incerteza.
`target_id` pode ser vazio; o Finder não inventa alvos. Cada perturbação
é identificada dentro da modalidade, e cada contexto combina linhagem,
modalidade, perturbação e tempo. São rótulos declarados, não classes
biológicas verificadas.

`split` aceita train, validation ou test. Partições vazias são
informadas, sem preenchimento automático. Limites: 64 MiB, 500 mil
linhas e 256 caracteres por campo. IDs diferenciam maiúsculas de
minúsculas. Nenhuma URL ou caminho de imagem é acessado.

```sh
finder-audit microscopy-wells --metadata runs/poços-privados.csv --output runs/previa-pocos --report-locale pt-BR
finder-audit render-metadata-report --run runs/previa-pocos --output runs/previa-pocos-en --report-locale en
```

O JSON `microscopy_wells.json` e o relatório HTML bilíngue e offline
mostram contagens por partição, placas, lotes conhecidos, vínculos
incertos, alvos ausentes e sobreposição par a par em sete tipos de
identidade, além da quantidade de poços afetados. O relatório conta
perturbações e alvos declarados ausentes do treino. O hash do CSV é
registrado; nenhum ID, nome de perturbação ou alvo, ou tabela original
é exportado.

Sobreposição é um sinal para revisão e pode ser intencional. Um estudo
que avalia modalidades diferentes pode reutilizar alvos, e uma divisão
por tempo pode reutilizar perturbações. Partições sem placas
compartilhadas ainda podem dividir lotes. Lotes incertos impedem uma
conclusão de independência completa. O resultado não comprova acurácia,
validade de rótulos nem fornece orientação biomédica. Nenhuma caixa,
rótulo ou máscara é inventada.

[Resultado real com CPJUMP1](../experiments/CPJUMP1_WELLS_RESULTS.md).

Para conferir um inventário separado de campos de visão e canais declarados,
consulte a [pré-verificação de sítios e canais](MICROSCOPY_SITES.pt-BR.md).
