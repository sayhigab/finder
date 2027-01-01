# Teste de recorte nativo em novos clipes de CoralscapesV2

1/1/2027 UTC. Continuação do [resultado externo negativo](CORALSCAPES_BOX_MASK_DEV_20270101.pt-BR.md)
em que nenhum dos 16 contornos passou e GrabCut entregou
máscaras vazias. Antes de concluir que o método nunca funciona,
testamos a hipótese de que a perda de resolução e a baixa
proporção focal podem prejudicar as máscaras. Nem contexto nem
resolução são causas isoladas aqui: o recorte altera ambos.

## Nova população, protocolo congelado

Usamos a mesma revisão Apache 2.0 e os metadados já verificados
de CoralscapesV2, não reutilizamos nenhuma das dez vistas
anteriores. Em cada um dos cinco rótulos de local, excluímos
todos os prefixos de clip usados previamente (stem sem sufixo
de frame) e selecionamos a linha mediana restante, antes da
aquisição de pixels. Cinco novas rendições públicas JPEG
e máscaras PNG uint16 vinculadas à revisão exata; SHA local,
dimensões e formato conferidos. Os locais são os mesmos
grupos de metadados do estudo anterior, portanto não há
alegação de independência por local, campanha ou pré-treino.

Mesmo critério de seleção de instâncias: imagem reduzida
para 960 × 480, IDs por vizinho mais próximo, maior e menor
instância com área retida ≥64 pixels, sem duplicar a mesma
instância. A população é técnica, não identificação de espécies.
As máscaras dos autores usam contexto de vídeo, e podem incluir
peixes que uma foto estática não mostra adequadamente.

Comparamos três abordagens, congeladas antes de abrir os novos
quadros:

1. Caixa preenchida de referência na resolução de análise.
2. Métodos originais no quadro inteiro 960 × 480, GrabCut
   e MobileSAM, caixa exata, configurações e pesos congelados.
3. Região de interesse derivada da caixa da máscara original
   nativa 2048 × 1024, com preenchimento de um comprimento
   de caixa por cada lado horizontal e uma altura por cada lado
   vertical, limitado à moldura. GrabCut recebe o recorte em
   pixels nativos; MobileSAM recebe esse recorte e usa seu
   pré-processamento fixo. Caixa exata remapeada ao recorte,
   sem ajuste de parâmetros. Máscara prevista reprojetada
   à imagem nativa e reduzida por vizinho mais próximo a
   960 × 480 para o **mesmo** gabarito visível.

Não ampliamos ou escolhemos caixas por saída do modelo; em
todas as rotas, a localização vem da máscara de referência
(oráculo). IoU ≥0,85 e diferença relativa de aspecto ≤0,05
continuam congelados. Máscaras vazias contam como falha e
IoU zero. Não confundir máscara com anatomia integral ou
capacidade de localizar peixes sem caixa.

## Resultado

Cinco vistas, cinco prefixos de clipe novos, 96 IDs de peixe
nativos (não 96 peixes independentes). Todas as cinco vistas
têm instância retida; nove máscaras foram selecionadas
(cinco maiores, quatro menores; em uma vista a mesma instância
ocupou ambos os papéis). Área de análise 67–3.630 pixels².

| Método | Vazias | IoU mediana geral | IoU mediana maiores | IoU mediana menores | Passes |
|---|---:|---:|---:|---:|---:|
| Caixa cheia | 0/9 | 0,563025 | 0,554752 | 0,611578 | 1/9 |
| GrabCut global | 8/9 | 0 | 0 | 0 | 0/9 |
| GrabCut recorte nativo | 5/9 | 0 | 0,821209 | 0 | 2/9 |
| MobileSAM global | 0/9 | 0,555556 | 0,781579 | 0,459927 | 1/9 |
| MobileSAM recorte nativo | 0/9 | 0,616822 | 0,597070 | 0,655633 | 1/9 |

O recorte nativo permitiu a GrabCut recuperar duas das cinco
máscaras maiores segundo o critério estrito, mas todas as
quatro menores ainda resultaram vazias. MobileSAM no recorte
teve melhoria de mediana geral e nas menores, perda na mediana
das maiores e **nenhum passe adicional**. A caixa preenchida
também passou em uma instância, enfatizando que a geometria
do gabarito influencia o teste. Não somamos passes entre rotas
nem combinamos os resultados escolhendo o melhor método por caso.

Dois replays completos, byte-idênticos, 36,112/34,833 s na CPU
cloud com integridade, I/O e todas as rotas; não latência
individual ou do computador do usuário.

## Decisão

Há ganho real, limitado, para GrabCut com contexto nativo em
instâncias maiores; não devemos recolocar a técnica como
gate universal do motor, pois 7/9 falharam e uma caixa
ideal foi concedida. MobileSAM não mostra ganho na taxa
de passes, apesar de IoU mediana maior para instâncias
menores. O menor recorte não cria detalhe ausente. Nenhum
método atendeu suficientemente a um protocolo de uso
automático e não é lícito escolher um caso pelo método que
produziu melhor resultado. **Encerrar a comparação nessas
15 vistas**; investigação adicional deve usar novos dados,
uma justificativa biológica ou um componente realmente
diferente, não pequenas mudanças de recorte/limiar.

Este ensaio não identifica espécies, não gera caracteres
automaticamente confirmados, não envolve treino, e não altera
o piloto Acanthurus ou a exigência de teste independente
brasileiro de 80% top-1.

[Agregado reproduzível](CORALSCAPES_NATIVE_ROI_DEV_AGGREGATE.json).
Use os dois diretórios privados dos ensaios (metadados e seleção
anteriores, e aquisição nova) e pesos MobileSAM ONNX pinados:

```sh
PYTHONPATH=src:. python -m experiments.coralscapes_roi_mask_dev \
  --private-folder /private/new-rows --prior-folder /private/prior-rows \
  --acquisition-sha256 "$ROI_ACQUISITION_PIN" --weights-folder /private/weights
```

Nenhum pixel, máscara, dado de local ou peso foi publicado.
