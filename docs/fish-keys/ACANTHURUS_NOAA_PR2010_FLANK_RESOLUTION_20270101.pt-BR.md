# Acanthurus — perda de resolução na leitura de barras do flanco

01/01/2027 UTC. [Fotografia documental Y do memorando NOAA 107](ACANTHURUS_NOAA_PR2010_SOURCE_20270101.pt-BR.md),
de domínio público, nominalmente *A. chirurgus*. Esta foto é nova no
banco documental e não participou do ajuste ou das comparações do
[experimento anterior de padrões de flanco](ACANTHURUS_FLANK_PATTERN_20270101.pt-BR.md).
Não é teste independente de espécie: captura precisa e identidade do
indivíduo não foram certificadas.

## Protocolo congelado e decisão

Selecionamos Y antes de medir porque os dois leitores do estudo anterior
descreveram focal isolado e barras visíveis. Não incluímos X ou Z, devido
a sobreposição/rótulo antigo ou contraste/incerteza de contorno.
Comparar só o tamanho nativo teria menor custo, mas não revelaria
sensibilidade à perda de resolução. A alternativa de ampliar uma
foto pequena ou transferir o rótulo após redução não cria evidência
e poderia representar uma presença falsa. A terceira rota, escolhida,
é reduzir para 75% e 50% de cada dimensão com LANCZOS, sem modificar
orientação ou contraste, verificar novamente a aparência e preservar
a recusa abaixo do mínimo nativo de 64 × 32.

Dois leitores cegos nomearam retângulos no interior do tronco, sem
cabeça, nadadeiras, pedúnculo ou fundo. Os dois estados eram repetição
visível; a interseção de 117 × 77 pixels cobre mais da metade de cada
retângulo. Antes de qualquer pontuação, os mesmos leitores inspecionaram
separadamente o recorte exato e o reduzido elegível de 87 × 57 pixels:
ambos confirmaram ao menos três barras aparentes em ambos os recortes.
Nenhuma versão de 50% foi criada ou medida, porque sua dimensão
de 58 × 38 falha no mínimo de largura. Nenhum dos parâmetros das três
rotas previamente congeladas (vales no perfil, coerência por faixas,
periodicidade espectral) foi alterado.

## Resultado

| Escala do recorte | Pixels | Observação dupla | Vales | Coerência | Espectral |
|---|---:|---|---|---|---|
| 100% | 117×77 | Repetição visível | Pista presente | Sem pista | Sem pista |
| 75% | 87×57 | Repetição visível | Sem pista | Sem pista | Sem pista |
| 50% | 58×38 | Não avaliada | Recusa | Recusa | Recusa |

A rota simples encontrou pista apenas no tamanho nativo; com 25% de
redução em cada dimensão, deixou de apontá-la apesar da concordância
visual independente. A coerência e a periodicidade não trouxeram
vantagem nesta foto. São duas versões da mesma imagem, não dois peixes
nem duas capturas. Não extrapolar o resultado para acurácia, estimar
um tamanho universal mínimo ou interpretar ausência de pista como
ausência anatômica. A regra de geometria evita a extrapolação abaixo
do piso, mas não garante que o processamento acima dele preserve
a evidência visível. Não otimizar limiares com este exemplo; o perfil
segue candidato ao motor de evidência com abstensão, não regra de
exclusão de espécie.

Dois replays byte-idênticos; [agregado](ACANTHURUS_NOAA_PR2010_FLANK_RESOLUTION_DEV_AGGREGATE.json)
SHA-256 `c17d332a172f89717640a7e89aa83f4410dfa7caaa6bde0b8171c7ca37aeba45`.

```sh
PYTHONPATH=src:. python -m experiments.acanthurus_noaa_pr2010_flank_resolution_replay \
    /privado/noaa-pr-2010
```

A seleção, os recortes e as duas leituras/confirmacões estão no arquivo
privado de replay com seus pins. Nenhuma foto, máscara, coordenada de
leitor ou peso foi publicada em Git. Sem treino, identificação ou
validação independente.
