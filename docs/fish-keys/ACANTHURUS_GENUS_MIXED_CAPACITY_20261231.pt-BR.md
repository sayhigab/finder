# Desenho misto por gênero — maior cobertura de procedência conhecida

31/12/2026 UTC. Após os [sete desenhos regionais reprovados](ACANTHURUS_GENUS_KNOWN_EXPOSURE_20261231.pt-BR.md),
comparamos uma pergunta diferente: teste e calibração em regiões mistas,
com observadores integralmente disjuntos e representação mínima de cada
região em cada papel. Isso **não mede transferência entre regiões** nem
reduz os mínimos de 10 vagas de calibração e 20 de teste por gênero; o
piloto de espécies brasileiras permanece prioritário. É uma hipótese
estrutural para testar identificação parcial de gênero entre Acanthurus,
Naso e Zebrasoma, sem considerar qualquer saída de modelo.

## Exposição anterior — mais do que o lote Naso técnico

`PYTHONPATH=src:. python -m experiments.rank_mixed_capacity_preflight --archives <diretório-privado>`
verifica arquivos privados fixados e consulta somente metadados públicos.
Os 53 registros já vistos de Naso foram combinados com 97 origens do banco
Acanthurus (85 operacionais declaradas, 12 satélites históricos). Esses
registros incluem fontes que não foram habilitadas para modelo. Nenhum
pixel foi aberto; a retenção por licença de uma foto do banco permanece.

- 39 linhas Acanthurus trazem link direto de observação iNaturalist e ID de
  foto; 19 linhas GBIF têm a mesma mídia individual da origem iNaturalist.
  Para estas últimas, o vínculo exige dataset iNaturalist, registro GBIF
  exato, um único ID de observação explícito e a mídia de mesmo ID.
- Seis outras origens Commons trazem link de foto iNaturalist corroborado
  em metadados fixados. Não deduzimos o observador pela autoria aparente;
  buscamos a correspondência de mídia no novo universo e, se encontrado,
  excluímos o grupo inteiro. O restante (33 linhas de outras fontes) não
  foi resolvido como observadores iNaturalist.
- As duas ordens da consulta a observações concordaram: 111 identidades de
  observação resolvidas (53 Naso + 58 pares Acanthurus), 95 observadores
  distintos, nenhuma divergência nos IDs antigos disponíveis; 117 IDs de
  foto conhecidos incluindo os espelhos Commons. Os IDs individuais,
  grupos, nomes de atribuição e localizações não são emitidos.

No universo recente das 12 células Havaí/GBR/Polinésia/Indonésia, excluímos
41 grupos de observador conhecidos da exposição prévia, inclusive quando
outro gênero ou foto compartilha o observador. Excluímos ainda as três
mídias com associações a duas observações. Restaram 94 proxies distintos.
Uma segunda camada exige pelo menos um identificador atual, distinto do
observador, com o mesmo táxon exato que a comunidade. O número de proxies
não mudou (94); isso é corroboração comunitária, não expertise verificada.
A consulta de cada célula em ordens ascendente/descendente concordou.

A exclusão continua **incompleta**: além das 33 fontes sem vínculo de
observador resolvido, existe a [revisão exploratória anterior de 18 fotos
de campo Naso](NASO_STAGE2_BLIND_VISIBILITY.pt-BR.md), que não está contida
nos três ZIPs de desenvolvimento técnico restaurados. A identidade exata
dos 18 registros precisa ser recuperada ou tratada conservadoramente como
exposição desconhecida, sem confundir uma nova consulta com o manifesto
congelado original. Nenhuma divisão científica foi liberada.

## Desenhos mistos, três alternativas fixadas antes de abrir pixels

A rede de fluxo dá uma vaga por observador no universo inteiro. Por gênero
há 10 vagas de calibração e 20 de teste; exigimos zero, uma ou duas vagas
por região em cada papel, deixando as restantes no pool de regiões daquele
gênero. Por exemplo, o desenho mínimo um exige quatro vagas de calibração
regionais + seis flexíveis e quatro vagas de teste regionais + 16 flexíveis.
O máximo fluxo informa o número de vagas possíveis. Cortes mínimos com
cada grupo obrigado ao lado da origem calculam a menor folga de Hall para
subconjuntos não vazios, sem enumerar ou publicar uma atribuição de pessoas.
A implementação foi comparada ao algoritmo exaustivo anterior em 35
instâncias sintéticas fixadas. Folga não negativa comprova apenas a
existência matemática de uma atribuição, não identidade/evento verificado.

| Mínimo de vagas por região, gênero e papel | Máximo após exclusão / 90 | Folga após exclusão | Com corroborador atual distinto |
|---|---:|---:|---:|
| 0 (pool sem garantia de representação) | 90 | 4 | 90, folga 4 |
| 1 (cada região em ambos papéis) | 90 | 2 | 90, folga 2 |
| 2 | 89 | -1 | 89, folga -1 |

**Decisão condicionada:** o desenho mínimo um é a melhor alternativa para
avaliar os gêneros sem tornar o contexto geográfico uma classe. O pool
mínimo zero é apenas limite superior e tem maior folga, mas não garante
representação nas duas partições. Mínimo dois é inviável. O mínimo um
continua frágil: perder três observadores pode inviabilizar a atribuição.
Ainda não certifica independência de captura, evento, local, licença,
modalidade ou exposição no pré-treino; faltam recuperar exposições antigas,
qualidade/focalidade e separar reservas de espécies. Não substituir esses
requisitos por correção numérica nem abrir amostras do teste antes da
qualificação e congelamento prospectivos. Não inferir gênero pela região,
treinar ou alegar sucesso científico. A meta ≥80% top-1 independente por
espécie brasileira não foi demonstrada.

[Resultado agregado](ACANTHURUS_GENUS_MIXED_CAPACITY_AGGREGATE.json).

**Atualização:** a [revisão da exposição e resolução de 800 px](ACANTHURUS_GENUS_QUALITY_EXPOSURE_20261231.pt-BR.md) tornou os três desenhos inviáveis (89/90); nenhuma partição foi liberada.
