# Um detector que sempre propõe caixas não confirma presença

31/12/2026 UTC. Seguimento ao [ensaio focal anterior](ACANTHURUS_BR_FOCAL_PROPOSAL_DEV_20261231.pt-BR.md).
Fixamos duas verificações antes de medir: (a) espelhar horizontalmente
todas as 14 fotos da galeria já conhecida, sem alterar pixels originais;
(b) quatro imagens sintéticas sem peixe, cinza escuro, cinza médio,
gradiente azulado e quadriculado. A proposta de maior escore, prompt
`fish`, continua sem limiar de aceitação ou segunda caixa. Após reflexão,
convertemos a caixa de volta à geometria original e confrontamos tanto
a caixa inicial do detector quanto a referência humana congelada.

## Medidas

A reexecução reproduziu exatamente os agregados geométricos iniciais
dos três métodos. Modelo, versão, SHA dos originais, direitos e
referências permanecem fixos.

| Vista de desenvolvimento | IoU média com referência | IoU ≥ 0,5 | Cobertura ≥ 90% |
|---|---:|---:|---:|
| Original OWLv2 | 0,589 | 9/14 | 6/14 |
| Espelhada, caixa refletida de volta | 0,554 | 8/14 | 6/14 |

Comparando as duas propostas automáticas entre si, IoU mediana 0,853,
média 0,657, 10/14 pares com IoU ≥ 0,5. Portanto quatro pares ficam
abaixo de 0,5 sob alteração horizontal; a consistência da caixa, mesmo
quando alta, não certifica que ela coincide com o peixe focal.

| Entradas | Caixa não vazia | Escore bruto mínimo | Máximo |
|---|---:|---:|---:|
| Originais com caixa revisada | 14/14 | 0,3582 | 0,6192 |
| Espelhadas | 14/14 | 0,3487 | 0,6502 |
| Sintéticas, sem peixe | 4/4 | 0,000155 | 0,004819 |

As quatro sintéticas geraram caixas não vazias apesar de não conterem
peixes. Os escores brutos de controle sintético são muito menores,
mas **não** são probabilidades calibradas; nenhum limiar foi escolhido.
Não extrapolar a ausência de sobreposição a fundos de recife,
reflexos, outros animais, peixes muito pequenos ou condições reais.
Os controles não medem a taxa de falsos positivos em fotografias e
não constituem validação independente. O espelhamento não cria novos
indivíduos nem dados de treinamento.

**Decisão:** não aceitar automaticamente a proposta, mesmo se não
vazia e mesmo que apareça repetida sob espelhamento. Não substituir a
foto integral nem a caixa revisada. Investigar controles reais com
a [triagem de DeepFish](ACANTHURUS_BR_DETECTOR_CONTROL_SOURCE_20261231.pt-BR.md)
e, para uma eventual aceitação, separar dados de escolha do limiar e
teste por grupo de captura, incluídos os controles sem peixe e com
vários peixes. Nada disso altera ou valida o classificador de
espécie.

A opção `--stress-controls` no comando de reprodução do ensaio anterior
gera o agregado `ACANTHURUS_BR_FOCAL_STRESS_DEV_AGGREGATE.json`, sem
publicar originais, coordenadas ou vetores. A mediana de tempo de
8,34 s e total de 116,66 s referem-se às 14 propostas **originais**,
não às 32 inferências totais. Não medimos latência isolada de flip ou
dos quatro negativos.
