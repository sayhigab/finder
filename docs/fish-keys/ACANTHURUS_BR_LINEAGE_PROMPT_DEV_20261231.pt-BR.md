# Contraste de linhagem: nomes isolados não são o único modo de usar BioCLIP

31/12/2026 UTC. Ensaio exploratório subsequente ao contraste ampliado de
127 gêneros e 69 famílias. Os mesmos dados de desenvolvimento já vistos são
reutilizados; não é teste independente nem lugar para selecionar limiar.

No artigo [BioCLIP, CVPR 2024, seção 3.2 e tabela 3](https://openaccess.thecvf.com/content/CVPR2024/papers/Stevens_BioCLIP_A_Vision_Foundation_Model_for_the_Tree_of_Life_CVPR_2024_paper.pdf)
os autores explicitam o uso de texto hierárquico e de nomes científicos,
entre outros formatos, como sinais de treino. Portanto, o contraste por
nome isolado de família que fracassou no ensaio anterior não é a única
alternativa de texto disponível. Testamos também dois formatos fixos antes
de obter as novas pontuações:

- Prefixo `a photo of` e os campos taxonômicos declarados de WoRMS em ordem
  reino, filo, classe, campo ordem, família e gênero (sem gênero para a
  lista de famílias), separados por espaço. Dez gêneros na lista têm
  `incertae sedis` no campo de ordem; conservamos o texto literal da fonte,
  não afirmamos que esses nomes representam ordens aceitas.
- Mesmo formato, omitindo o campo de ordem para todos os candidatos, como
  comparação ao potencial desalinhamento de classificação contemporânea
  com as fontes do pré-treino. Não substituímos ordem ou classe por nomes
  históricos por dedução ou segundo o desempenho.

Comparação de referência: formato `a photo of {nome}` da experiência
ampliada anterior. Mesmo conjunto 127 gêneros/69 famílias, mesma coleção de
15 referências antes vistas, quatro contextos brasileiros sem focal
inequívoco e um focal NOAA fora do Brasil. Mesmos recortes, mesmos dois
vetores por referência (usamos os BioCLIP), 36 vistas. BioCLIP pinado,
tokenizer local, lote 16, CPU offline; codificação dos 392 novos prompts
em 30,355 s, sem garantia de desempenho no computador do usuário. Sem
probabilidades, limiar, fusão de pontuações, treino ou saída de identificação.

## Comparação nominal (inteira / focal separadas)

Contagens de topo que coincide com gênero/família declarados pela fonte,
não acurácia científica. A família mapeada é apenas a linhagem documental
do topo de gênero, diferente da família nominal direta no contraste.

| Grupo e vista | n | Gênero nome isolado / caminho / sem ordem | Família direta nome isolado / caminho / sem ordem | Família mapeada nome isolado / caminho / sem ordem |
|---|---:|---:|---:|---:|
| Referências *Acanthurus*, inteira | 15 | 14 / 14 / 14 | 1 / 13 / 9 | 15 / 15 / 15 |
| Referências *Acanthurus*, focal | 15 | 6 / 7 / 7 | 0 / 5 / 4 | 7 / 9 / 9 |
| Contextos externos BR, inteira | 4 | 3 / 3 / 3 | 1 / 1 / 1 | 3 / 3 / 3 |
| Focal NOAA externo, inteira | 1 | 1 / 1 / 1 | 0 / 0 / 0 | 1 / 1 / 1 |
| Focal NOAA externo, recorte | 1 | 1 / 1 / 1 | 0 / 0 / 0 | 1 / 1 / 1 |

Nenhum dos cinco quadros externos teve *Acanthurus* no topo de gênero
em qualquer variante. O caminho completo elevou a concordância nominal
família direta/mapeada de 1/15 para 13/15 nas referências inteiras; sem
ordem, 9/15. Contudo, a família direta NÃO identificou corretamente o
focal externo da NOAA em nenhuma vista/variante, e coincidiu com a fonte
em só um dos quatro contextos brasileiros. A melhora da família entre
referências de um único gênero é compatível com um sinal de contexto, não
confirmação independente da família, nem validação contra outros gêneros.

**Decisão:** preservar o motor de nomes de gênero com família documental
e registrar texto hierárquico como comparador promissor para avaliação
prospectiva; não adicionar reconhecimento direto de família ao resultado
identificado. Não ajustar outros formatos repetidamente sobre essas 20
imagens. A próxima pergunta importante é como obter novas fotos focais,
homólogas de gênero conhecido com fonte confiável e origem/evento separado,
para avaliar gênero, família e espécie em conjunto independente e para casos
que não pertencem ao catálogo. A meta de 80% no nível de espécie não foi
medida aqui. Todos os resultados permaneceram em abstenção.
