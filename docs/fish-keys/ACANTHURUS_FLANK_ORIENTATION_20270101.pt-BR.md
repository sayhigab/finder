# Estabilidade do caráter aparente de flanco sob inclinação

A [leitura anterior](ACANTHURUS_FLANK_PATTERN_20270101.pt-BR.md) perdeu
uma vista com bandas inclinadas. O [documento NOAA de Porto Rico](ACANTHURUS_NOAA_PR2010_FLANK_RESOLUTION_20270101.pt-BR.md)
também mostrou perda de pistas em resolução menor. Investigamos se uma
mudança geométrica simples, sem treinar pesos, preserva indícios, antes
de incorporar qualquer observação automática ao identificador.

Três abordagens materialmente diferentes, pré-fixadas: perfil/coerência
sem compensação (simples, mas dependentes de orientação); suporte
independente de quatro partições horizontais (menos dependente do
alinhamento, mas mais vulnerável a textura); busca de cisalhamento
discreta com coerência (mais operações e risco de múltiplas tentativas).
Nenhuma aprende nomes nem usa resultados de classificação.

[Plano fixado](ACANTHURUS_FLANK_ORIENTATION_PLAN.txt), SHA-256
`862ae1b9dd61d96ace3bd84b56ac2462e22d80252be4f5da4bcfd7ab365d1e7c`.
Os sete recortes originais do banco 16 passaram novamente pelo gate de
duas leituras, mais o recorte documental M (NOAA 2010), já confirmado
por dois leitores e exposto antes deste estudo. Assim são oito
recortes originais, quatro com repetição visível e quatro sem repetição
visível em região resolvida. Modalidades e origem NOAA não misturadas no
JSON. Nenhum recorte incerto foi usado no novo ensaio. A pequena amostra
não é independente, nem nova avaliação humana de aparência.

Cinco cisalhamentos artificiais (-24, -12, 0, +12, +24 pixels de
diferença horizontal entre primeira e última linha) sobre luminância
192×64; cada método recebe a faixa central [30,162) interpolada
para 192×64, sem preenchimento de borda. O detector usa exatamente os
mesmos parâmetros de vale anteriores, mesmo após transformação. A
rota independente exige três vales em três de quatro partições; o
scan escolhe qualquer evidência de coerência dentre cinco
cisalhamentos fixos. Não ajustamos limiar nem faixa depois do resultado.
A transformação é deliberadamente simplificada; não reproduz uma
mudança 3D de pose, oclusão, desfoque nem todos os padrões reais.
Foram obtidas 20/20 respostas esperadas nos controles artificiais
(verifica-se o scan nos cinco casos verticais e todas as rotas nos
15 negativos), antes de abrir os recortes de peixe.

## Resultado

Os números abaixo contam variantes técnicas com pista positiva, não
indivíduos ou acertos de espécie. O estado de aparência pertence ao
recorte original; não houve nova leitura da faixa central nem de cada
variante. Incluímos o nível zero para observar o custo de restringir
a faixa central.

| Rota | Originais, faixa toda (4 com repetição) | Cinco variantes (20, origem com repetição) | Cinco variantes (20, origem sem repetição) |
|---|---:|---:|---:|
| Perfil fixo | 3/4 | 8/20 | 0/20 |
| Coerência fixa | 2/4 | 2/20 | 0/20 |
| Partições independentes | não avaliado | 14/20 | 0/20 |
| Scan de cisalhamento | não avaliado | 10/20 | 0/20 |

Na faixa central com inclinação zero, o perfil perde o contraste no
controlado e no documental: resta 1/4, contra 3/4 no recorte original.
Já a rota independente responde em três dos quatro casos (1/2
naturais, 1/1 controlado, 1/1 documental). No NOAA a rota independente
responde em quatro das cinco variantes, o scan em duas. No natural
ambas respondem em cinco de dez variantes. [Agregado](ACANTHURUS_FLANK_ORIENTATION_DEV_AGGREGATE.json)
mantém as desagregações completas, duas execuções byte-idênticas SHA-256
`9a918244edb2eb08a53da376a11b7105863ce614758b7df8615bc70106d7be8b`.

**Decisão:** a partição independente é melhor candidata técnica a
investigação futura do que o scan, que exige até cinco alinhamentos.
Mas o ganho não resolve a perda de pista em campo nem demonstra
reconhecimento de bandas reais. O corte central pode excluir bandas e
a ausência de pista não indica ausência biológica. Preservamos a
rota original para as reproduções históricas. Não promover nenhum
método ao motor nem ajustar os parâmetros com base neste banco; obter
novos recortes reais com poses e origens diversas e dupla leitura
direta antes de um confronto. Nenhuma espécie identificada, nenhum
modelo treinado, nenhum teste independente nem meta de 80% validada.

## Reprodução

Com os arquivos privados exatos da leitura de flanco banco 16 e
da resolução NOAA PR2010 já pinados:

```bash
PYTHONPATH=src:. python -m experiments.acanthurus_flank_orientation_replay \
  --plan docs/fish-keys/ACANTHURUS_FLANK_ORIENTATION_PLAN.txt \
  --bank /privado/bank16 \
  --documentary /privado/noaa-pr2010
```

Sem novos originais, máscaras, coordenadas de peixes ou pesos publicados.
