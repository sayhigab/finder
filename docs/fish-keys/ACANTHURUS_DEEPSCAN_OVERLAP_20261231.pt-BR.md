# DeepScan — compilação externa e risco de reutilização de fontes

31/12/2026 UTC. Comparação de três caminhos: ampliar o banco com uma
compilação de imagens já rotuladas, buscar fotos institucionais individualmente
licenciadas, ou preservar nossa coleta direta com controle de identidade e
exposição. A compilação [Tropical Reef Fish Dataset/DeepScan](https://huggingface.co/datasets/fish-gang/deepscan-dataset)
parece atraente por oferecer 7.794 imagens em 14 classes. Seus próprios
metadados indicam que não serve para avaliações científicas de biodiversidade;
a fonte principal é iNaturalist, não novas identificações independentes.
Verificamos as identidades de origem antes de considerar qualquer download,
em vez de importar o corpus inteiro ou inferir cobertura pela contagem.

Revisão congelada `c7c9d76259a9eabf17cdb8cbd6a993bb829bd07b`,
[dataset.json](https://huggingface.co/datasets/fish-gang/deepscan-dataset/blob/c7c9d76259a9eabf17cdb8cbd6a993bb829bd07b/dataset.json)
3.639.722 bytes, SHA-256 `3b24a96bc1d8c5a7894cff9ba4750a65f49ee296f3c42d8f09d047c1d5d522da`.
6.594 linhas derivadas de iNaturalist (6.594 IDs de foto, **4.356 IDs de
observação**), 1.200 negativas de Open Images. Nenhuma imagem, parquet ou
peso foi baixado; autores, datas individuais, IDs e URLs de fotos não são
publicados. Licenças abaixo são declarações da compilação, não auditoria
independente de cada arquivo nem garantia de reutilização.

| Classe declarada | Fotos | Observações | Comentário |
|---|---:|---:|---|
| *A. coeruleus* | 500 | 395 | 418 BY / 82 CC0 |
| *N. unicornis* | 500 | 348 | 447 BY / 53 CC0 |
| `unknown_fish`: *A. chirurgus* | 1 | 1 | BY |
| `unknown_fish`: *A. pyroferus* | 2 | 2 | BY |
| `unknown_fish`: *N. lituratus* | 4 | 3 | BY |
| *A. bahianus* | 0 | 0 | Não oferece a classe que limita o piloto |

IDs de URL reconhecidos coincidem com 484/500 e 487/500 respectivamente
nas duas classes fixas; formatos não reconhecidos ficam como pendência,
não prova de arquivo errado. Nenhum modelo foi identificado como tendo
usado exatamente essa revisão; o corpus não comprova exposição dos
checkpoints congelados DINOv2/BioCLIP de 2023.

## Cruzamento com candidatos brasileiros recentes

`PYTHONPATH=src:. python -m experiments.deepscan_overlap_preflight` verifica
o digest dos metadados externos e consulta duas ordens completas do iNat
(ascendente 100, descendente 50) pelo mesmo filtro de viabilidade anterior:
Brasil, 2024–2026, espécie aceita e comunidade exatamente iguais, pesquisa,
não cativo, sem desacordo, foto individual BY/CC0 e dimensões mínimas. As
ordens concordaram. Comparamos IDs declarados de observação e de mídia
contra **todas** as linhas iNat da compilação externa, inclusive classes
diferentes; confrontamos também a URL original reconhecida. Resultado
agregado e contrafactual, nenhum split efetivo foi criado.

| Espécie | Observações estritas | Fotos estritas | Observações compartilhadas | Fotos compartilhadas | Observações restantes se excluídas | Observadores restantes (proxy) |
|---|---:|---:|---:|---:|---:|---:|
| *A. bahianus* | 7 | 13 | 0 | 0 | 7 | 4 |
| *A. chirurgus* | 30 | 48 | 1 | 1 | 29 | 8 |
| *A. coeruleus* | 22 | 35 | 10 | 19 | 12 | 3 |

As 20 correspondências de mídia têm também URL reconhecida com o mesmo ID.
Compartilhar ID é uma evidência de reaproveitamento da **origem**, não
identidade byte a byte do eventual derivado. A exclusão contrafactual
rejeita a observação inteira se qualquer foto da observação for encontrada
na compilação, não apenas a vista repetida. A espécie *coeruleus* perderia
10/22 observações e 4/7 observadores-proxy, restando 7 observador-dias.
Esse filtro não comprova independência dos restantes, não detecta todos
os espelhos/near-duplicates e não identifica outros membros do mesmo evento.
Acesso somente aos metadados: os candidatos recentes não foram abertos,
selecionados nem consumidos em treinamento ou desenvolvimento visual.

**Decisão:** não usar DeepScan como fonte supostamente independente ou como
atalho para treino de *Acanthurus*; não cobre *bahianus*, mistura modalidades
não verificadas e coincide substancialmente com candidatos brasileiros
recentes. Se futuramente compararmos um modelo treinado nesse corpus,
excluir previamente todas as identidades compartilhadas e verificar grupos
realmente independentes; não retirar essas observações automaticamente de
um teste de modelos que não usaram esse corpus. O controle permanece
específico da exposição e não substitui a meta de ≥80% top-1 independente.

[Resultado agregado](ACANTHURUS_DEEPSCAN_OVERLAP_AGGREGATE.json).
