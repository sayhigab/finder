# Naso — contraste de recuperação visual SAIAB → FDA

1/1/2027 UTC. Ensaio **interacervos de desenvolvimento**, sem acurácia
independente, treino, calibração ou decisão de espécie. O piloto
brasileiro Acanthurus permanece separado. Não confundir a galeria
controlada de exemplares com a etapa subaquática.

## Pergunta e alternativas

A [comparação anterior de 32 exemplares FDA](NASO_STAGE1_BIOCLIP_COMPARATOR.pt-BR.md)
só mediu correspondência nominal dentro de uma colaboração. Nesse
domínio DINOv2-small ficou à frente de BioCLIP, mas não foi demonstrada
generalização entre fontes. Agora perguntamos se duas fotos de um
segundo acervo, aprovadas apenas pela triagem de geometria, recuperam
vizinhos com o mesmo nome declarado quando muda o fundo e a origem.

Comparar três abordagens: (1) descritor de contorno/orientações fixado
no protótipo; (2) histogramas de cor isolados e a combinação fixa com
contorno; (3) encoder DINOv2-small oficial congelado. O descritor
simples é barato e transparente, mas pode capturar o fundo; DINOv2 tem
representações mais gerais e custos maiores. Escolhemos executar as
três no mesmo conjunto, sem treinar ou escolher o resultado mais
favorável. Não repetimos a aquisição massiva de pesos BioCLIP aqui:
ele já foi comparado na bancada interna e a presente amostra de duas
consultas não serviria para selecionar definitivamente um modelo.

## Protocolo pré-fixado

- Galeria exata anteriormente vista: 32 JPEGs FDA, 13 nomes nominais.
  Recuperação de arquivo privado de entrega (945736 bytes, SHA-256
  `741db1b252ae68abf82e49195ee747379dda1776f3fb9d909d824493dcf52711`),
  manifesto interno pinado
  `9de87e627294f1889a4ffb92709259a5a4d617ca48c55ec250b0b3e13157c789`
  e cada JPEG conferido pelo detector de tamanho/digest do código
  existente. Galeria com o mesmo recorte fixo anterior de faixa
  vertical; ele evita as regiões de texto declaradas, mas pode cortar
  parte da anatomia. Não mudar a galeria ou escolher por resultado.
- Q1: N. hexacanthus **nominal**, [registro SAIAB 1230366707](https://www.gbif.org/occurrence/1230366707),
  sem campo de identificador do táxon, campanha 1986; Q2: N. unicornis
  **nominal**, [registro SAIAB 1230403465](https://www.gbif.org/occurrence/1230403465),
  atribuição do táxon e foto a P.C. Heemstra, 2001. Ambas são fotos
  de desenvolvimento já vistas, de um só fotógrafo declarado, datas
  e lotes distintos, sem comprovação de independência individual
  ou condição fresca. Q1 tem menos suporte de identidade. A foto
  histórica N. lituratus retida nunca entra neste ensaio. Não substituir
  consultas se houver erro; as únicas duas vieram da seleção geométrica
  [onda 1](NASO_SAIAB_CONTROLLED_PREVIEWS_20270101.pt-BR.md) e
  [onda 2](NASO_SAIAB_WAVE2_CONTROLLED_20270101.pt-BR.md).
- Consulta inteira e foco pela união das caixas dos dois leitores.
  Os dois JPEGs foram verificados byte a byte e a matriz RGB decodificada
  coincide precisamente com a de cada PNG revisado (600 pixels de
  largura). A galeria usa o recorte fixo em ambas as comparações,
  portanto a comparação inteiro/foco é sensibilidade à representação
  e não isola causalmente o fundo.
- Antes dos scores, comparar as 2 consultas com todos os 32 originais
  e entre si: igualdade SHA, família fixa de dHash/pHash com limiar 6
  e guard SIFT existente (inclui espelho). Qualquer candidato bloqueia
  todos os scores; não modificar thresholds. Ausência de candidatos
  não prova independência material ou de pré-treino.
- Distância por cosseno e desempate pelo SHA original. Relatamos a
  posição da primeira referência com o **mesmo rótulo de fonte**,
  não uma probabilidade da espécie. Descritores históricos de forma,
  cor e combinação fixa, DINOv2-small oficial
  `ed25f3a31f01632728cabb09d1542f84ab7b0056`,
  SHA-256 `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`,
  configuração SHA-256 `1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d`.
  Loader local de bytes, sem código remoto, sem rede dentro da
  inferência. Sobreposição de pré-treino desconhecida.

Plano privado, congelado antes dos scores,
SHA-256 `e0d9db845e08bb4798081e3b11e3e3f51ab9db22de42526f21129ab992af86fd`;
script da execução SHA-256
`a6180ee1174401a9e6c99c747dff66fb5a2496de788e9d0db9f9f94bbb53d251`.
Conservados com as declarações de fonte e demais originais em arquivo
privado de reprodução, sem redistribuir a galeria ou pesos no repo.

## Resultado de execução e replay

65 comparações de cópias: zero igualdade de SHA, zero candidatos por
guard de hash transformado, zero por geometria, zero pares sem
descritores. Isso não certifica identidade ou independência.
CPU local cloud: PyTorch 2.6.0+cpu, Transformers 4.51.3, safetensors
0.5.3, OpenCV 4.14.0, pesos e configuração exatos antes de carregar.
Repetição integral reproduziu o mesmo agregado exceto tempo de
encoder (9,869 s e 10,280 s).

**Posição da primeira referência com o nome nominal da fonte**
(1 = primeira referência; menor é melhor somente para esta consulta).

| Método | Q1 inteira | Q1 focal | Q2 inteira | Q2 focal |
|---|---:|---:|---:|---:|
| Forma | 1 | 6 | 11 | 12 |
| Cor | 3 | 1 | 14 | 15 |
| Forma + cor | 1 | 1 | 12 | 14 |
| DINOv2 congelado | 2 | 3 | 1 | 1 |

O encoder DINO retornou o primeiro vizinho com o nome nominal da
consulta atribuída a um identificador (Q2) e conservou o primeiro nome
nominal entre inteiro e focal nas duas consultas. O descritor simples
combinado recuperou o nome nominal de Q1 primeiro, mas ficou bem atrás
na Q2. O melhor método varia por exemplar; não há base para escolher
apenas a cor ou declarar DINO superior universalmente, e Q1 carece de
determinação taxonômica moderna registrada. Não estimar 50% ou 100% de
acurácia com esses dois exemplos de um único fotógrafo. O Finder
permaneceu em **abstenção**: zero identificações de espécie aceitas.
Nada aqui calibra confiança, rejeição aberta ou o rank taxonômico.

[Agregado da execução real](NASO_SAIAB_FDA_CROSS_SOURCE_DEV_AGGREGATE.json).
O resultado torna o motor comparável entre origens no domínio
controlado, mas não resolve o gap de rótulos, independência e suporte
de amostras. A prioridade continua aquisição de acervos distintos
com fotografias e identidade verificáveis; não elevar uma coleção de
desenvolvimento a benchmark nem substituir Acanthurus.
