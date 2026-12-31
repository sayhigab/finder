# Consulta regional sem misturar desafio à galeria

31/12/2026 UTC. A hipótese de comparar características localizadas em vez
de apenas silhueta é biologicamente relevante: a revisão
[Bernal & Rocha 2011](https://mapress.com/zt/article/view/zootaxa.2905.1.5)
usa aspectos de margens das nadadeiras na distinção de *A. bahianus* e
*A. tractus*. Entretanto foto focal utilizável não significa que todas as
estruturas sejam observáveis ou espacialmente anotáveis de modo consistente.

## Comparação com exigência das duas regiões

Experimento retrospectivo adicional, inicialmente os três originais do
[lote quality-first](ACANTHURUS_BR_QUALITY_FIRST_DEV_20261231.pt-BR.md),
mais uma referência D15 recém-incorporada à galeria anterior e ainda sem
revisão de regiões. Após congelar as leituras desse primeiro lote, avaliamos
separadamente os dois focais já aceitos do [desafio anterior](ACANTHURUS_BR_POSTRELEASE_CHALLENGE_DEV_20261231.pt-BR.md),
sem substituir as três consultas ou selecionar pelo resultado do modelo.
Todos os cinco quadros de consulta já haviam sido usados para desenvolvimento
inteiro/focal; nunca entram na galeria, treino, calibração ou teste formal.
O estudo é retrospectivo, caixas regionais fixadas antes de novos scores.

Leitores independentes em cada sublote receberam apenas recortes focais
anônimos oriundos das caixas congeladas de duas leituras. Sem nome, fonte,
pontuação ou taxonomia; delimitar margem caudal distal e dorsal, podendo
marcar indeterminação. Região de união IoU ≥0,70, área ≥2% do focal,
recorte ≥50×30 pixels, ambas aprovadas pela regra fixa.

| Consulta nominal (papel) | IoU caudal | IoU dorsal | Ambas aprovadas? |
|---|---:|---:|---|
| Nova B 1 | 0,649 | indeterminada | não |
| Nova B 2 | 0,866 | 0,393 | não |
| Nova B 3 | indeterminada | 0,396 | não |
| B anterior | 0,953 | 0,391 | não |
| C anterior | 0,828 | 0,513 | não |
| Referência adicional D | desacordo de visibilidade | desacordo de visibilidade | não |

IoUs aproximadas em pixels antes da normalização para grade 0–1000;
a regra executável usa as caixas normalizadas, sem mudança de status.
Não ajustar caixas para obter concordância. Em B 1, B 2 e B anterior
os dois leitores viram tom aparentemente quente amarelado na caudal,
mas somente B 2/B anterior tiveram caixa caudal concordante. C anterior
teve caudal de outra cor aparente (violeta/azul escuro), não branco/azul
claro. B 3 permaneceu indeterminada. Esses estados são **cores aparentes**
na iluminação do quadro, sem confirmação de estado biológico, espécie ou
ausência de caráter. Não foram usados como rótulos de treinamento.

Na galeria anterior, revalidamos regiões sem alterar as caixas originais:
removemos B01 preventivamente bloqueada por direitos e acrescentamos a
nova leitura D15 (não aprovada). O subconjunto regional aprovado contém
seis ativos (1 B, 3 C, 1 D, 1 T). O restante da galeria operacional de 14
não foi modificado. Uma consulta nova exclui a única referência B por
mesmo crédito: não há candidato B nesse subconjunto para esse caso. Os
outros quatro mantêm as seis referências. Nenhuma consulta é seu próprio
vizinho nem pertence à galeria.

O [novo CLI externo](SOURCE_PHOTO_REGION_QUERY_DEV.pt-BR.md) executou o
pré-filtro real das cinco consultas: **cinco `query_region_unusable`**,
comparações vazias e abstenção. Não houve execução de encoder para esses
casos; não se confunde isso com cinco erros ou cinco acertos de espécie.
O bloqueio de observabilidade funciona, mas a exigência conjunta reduz
muito a cobertura operacional nesta amostra. Não ampliar a caixa dorsal
nem baixar o piso de IoU retroativamente para forçar scores.

## Alternativa explícita, margem caudal somente

Como hipótese exploratória separada fixada antes de quaisquer novas
pontuações regionais, comparamos a margem caudal isolada com o recorte
focal e combinação igual corpo/cauda (mesmo vizinho), usando os **mesmos
seis** candidatos elegíveis por ambas as regiões na galeria. As cinco
consultas continuam no denominador de cobertura; as duas com cauda
indeterminada ou discordante não produzem ranking. O modo conjunto
permanece padrão; não há fallback automático. Motivo biológico e operacional:
caracteres caudais são relevantes para B/T e foram mais reprodutíveis
nesta leitura; isso não confirma vantagem de identificação. A comparação
é adicional e retrospectiva, não protocolo científico validado.

Executamos a política `caudal_only` explicitamente em todas as cinco
consultas (plano separado congelado antes do cálculo). Três consultas
passaram o filtro caudal; duas não produziram ranking. O conjunto candidato
nas três aproveitáveis é idêntico entre métodos (seis referências, sem
vínculo de crédito declarado) e não mudou em relação à opção conjunta.

| Consulta com caudal utilizável | Corpo focal | Caudal isolada | Corpo/caudal |
|---|---|---|---|
| Nova B 2 | *A. bahianus* | *A. coeruleus* | *A. bahianus* |
| B anterior | *A. tractus* | *A. tractus* | *A. tractus* |
| C anterior | *A. tractus* | *A. tractus* | *A. tractus* |

Concordância nominal corpo 1/3, caudal 0/3, híbrido 1/3. A primeira foto já
havia confundido os dois encoders em recuperação fechada da galeria maior;
aqui a galeria é menor e diferente, portanto não atribuímos a mudança à
cauda. Dentro do mesmo conjunto, caudal isolada piorou a pista nominal e
não melhorou nenhum caso. Não promover nenhum desses métodos a predição
final nem escolher peso, limiar ou caixas a partir desses três exemplos.
As cinco respostas em ambas as políticas foram abstenção, identificação e
confiança nulas. Comparação técnica em rótulos de fonte, não acurácia.

**Decisão:** a informação anatômica é importante, porém utilizar a caixa de
uma região como único descritor não resolveu a distinção B/T. Manter o
modo regional como comparador de desenvolvimento e requerer evidência
observável independente. O próximo avanço deve aumentar a consistência
de uma definição anatômica de margem em imagens novas, e examinar a
viabilidade de localizadores/contornos em vez de caixas vagas. Não reduzir
a regra de IoU nem reinterpretar essas cinco fotos como validação. Nenhum
novo treino, grupo independente ou alteração de galeria.
