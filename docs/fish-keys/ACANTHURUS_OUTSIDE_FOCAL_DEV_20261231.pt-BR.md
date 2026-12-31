# Controles fora do focal: há pistas nominais sem o peixe-alvo?

31/12/2026 UTC. Ensaio técnico retrospectivo no banco conhecido,
**sem medição de acurácia científica**. O
[ensaio de máscara](ACANTHURUS_BR_MASK_COMPARISON_DEV_20261231.pt-BR.md)
mostrou perdas anatômicas e nenhum ganho consistente ao remover o fundo.
Isso ainda não responde à pergunta inversa: o motor pode sugerir o mesmo
nome quando recebe apenas uma região que fica fora da caixa focal?

## Alternativas e decisão

- Procurar novos exemplos históricos em Ascensão e Santa Helena. É uma
  alternativa geograficamente coerente para B, mas a consulta GBIF
  `country=SH, mediaType=StillImage, year=1900,2023` por
  `taxonKey=5209181/5209174/5209188` retornou uma observação B (iNat,
  CC BY-NC), zero C e zero D. A consulta iNat histórica, pesquisa comunitária
  research grade, não cativa, lugares 6685 e 6686, retornou quatro B,
  sete mídias (seis sem licença declarada e uma CC BY-NC), zero C e D.
  Nenhuma elegível; não inferir ausência nas ilhas. Nenhum pixel adquirido.
- Repetir o comparador com máscara mais pesada. Já foi verificada perda
  material de estruturas e não há evidência para exigir nova dependência.
- Usar apenas recortes externos à caixa revisada, mantendo as referências
  e seu cache fixos. É um controle contrastivo para investigar a influência
  do contexto e evitar que uma lista nominal seja confundida com presença
  do peixe-alvo. Escolhido por testar uma questão distinta, não por acertos.

## Protocolo congelado antes de pontuar

Do banco16 com 85 registros, usar somente as 14 referências com caixas
congeladas e direitos filtrados, sem abrir a foto em hold. Para cada
foto, considerar as quatro faixas (superior, inferior, esquerda, direita)
que não se sobrepõem à caixa focal, com margem adicional de 5% da dimensão
correspondente. Escolher apenas a de maior área; em empate, ordem acima.
Exigir 10% da área da imagem, pelo menos 160×90 pixels, sem redimensionar
para passar o piso. Descartar do ensaio pareado quem não satisfizer os
critérios. Não alterar áreas, orientação ou limites em função de scores.

Os 13 recortes admissíveis foram inspecionados em folha anônima, sem
nome de espécie ou resultados. Uma leitura assistida por IA constatou
quatro faixas com outros peixes ou partes visíveis, duas ambíguas e sete
sem peixe óbvio na prévia. **Estar fora da caixa focal não garante fundo
sem peixe.** A categorização não é autenticação, revisão dupla nem rótulo
de ausência; o subgrupo de sete foi separado para comparação adicional
antes da execução. Não promover nenhum recorte a negativo de treinamento
ou de teste.

DINOv2-S CPU fixado, mesmos vetores integrais e focais do cache previamente
reproduzido, e vetores externos novos. Comparar quatro métodos do mesmo
1NN cosseno e desempate por SHA: inteira→inteira, focal→focal,
externa→externa e externa→inteira. O conjunto candidato é idêntico entre
métodos para cada consulta, deixando fora a componente de procedência v2
calculada sobre o registro completo (incluindo hold e registros fora do
ensaio). Rótulo nominal de *tractus* é apenas contraste; só consultas dos
alvos contam. Contar coincidência com nome de origem e coincidência com
o primeiro nome inteira→inteira. Nenhum limiar ou modelo escolhido por
essas contagens. No subgrupo sem peixe óbvio na prévia, usar somente os
mesmos sete ativos como consultas e referências, com a mesma regra.

## Resultado

13/14 fotos permitiram faixa externa. Com 11 consultas nominais suportadas
e 13 referências candidatas antes da exclusão por consulta:

| Entrada → referência | Coincidências nominais | Mesmo primeiro nome que inteira→inteira |
|---|---:|---:|
| Inteira → inteira | 8/11 | 11/11 |
| Focal → focal | 9/11 | 8/11 |
| Externa → externa | 2/11 | 3/11 |
| Externa → inteira | 3/11 | 2/11 |

No subgrupo de sete faixas sem peixe óbvio, quatro consultas-alvo suportadas
(uma sem outra referência da sua classe), as coincidências nominais foram
3/4, 2/4, 1/4 e 2/4 respectivamente. Até a faixa externa sem peixe óbvio
pode coincidir nominalmente com o rótulo da foto: contexto, acaso, conteúdo
residual e classe não são separáveis nesta pequena amostra. Não estimar
taxa de falso positivo, tamanho de efeito ou causalidade; não escolher a
vista focal exclusivamente por 9/11. Nenhuma identificação é retornada.

**Decisão prática:** conservar vista integral e focal revisado, mas a
presença de uma lista nominal (inclusive quando ela coincide com a espécie
anotada) não comprova que o peixe-alvo está visível. Uma consulta futura
precisa primeiro de evidência focal e controles reais de ausência e
múltiplos peixes por grupos independentes; não usar uma caixa proposta
ou afinidade como evidência de identificação. Nenhuma imagem nova,
rótulo de treino, promoção de galeria ou teste prospectivo foi produzido.

Execução: `experiments/source_photo_outside_focal_dev.py` com os três
ZIPs fixados do banco16, pesos/config pinados e runtime idêntico ao cache
(DINOv2, torch2.6.0+cpu, transformers4.48.3). SHA-256 do script congelado
`ec77224eede0cd9856c3da8409a96f220fef9a42dadeb66131a04e14d414bcfc`.
[Agregado de reprodução](ACANTHURUS_OUTSIDE_FOCAL_DEV_AGGREGATE.json).
As saídas não incluem fotos, IDs, vetores ou escores individuais.
