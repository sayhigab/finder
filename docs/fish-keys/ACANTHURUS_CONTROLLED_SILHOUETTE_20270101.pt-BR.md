# Acanthurus: medição de silhueta controlada versus transferência para campo

1/1/2027 UTC. Após a [reprodução de medidas publicadas de Mugil](MUGIL_PUBLISHED_MORPHOMETRY_20270101.pt-BR.md),
o próximo passo foi avaliar a obtenção **real** de contornos para o
piloto Acanthurus, antes de interpretar proporções ou escolher um
descritor. Medidas anteriores como caixa focal não representavam
a área da silhueta. O experimento não busca a espécie pelo contorno.

## Seleção e três alternativas comparadas

Fixamos todos os dois únicos registros controlados frescos elegíveis
do banco 16, figuras 183 e 184 de
[Williams et al. 2010, Saba Bank](https://doi.org/10.1371/journal.pone.0010676).
São fotos disponíveis do mesmo estudo/campanha, não brasileiras ou
independentes; crédito e direitos declarados no banco original, sem
voucher ou data individual confirmados. Não adquirimos novos ativos.
Restauramos os três ZIPs exatos, checamos SHA e tamanho dos originais,
sem decodificar o ativo sob suspensão. A prévia padronizada é uma
redução para 960 px de largura, RGB e orientação EXIF, preservando
proporções com arredondamento a pixels inteiros. Resultados referem-se
à prévia, não ao comprimento biológico.

Comparamos: (1) segmentação simples por diferença do branco,
(2) diferença da cor mediana observada numa faixa de 5% da borda,
(3) dois traçados manuais independentes e cegos quanto a nome
e fonte. As duas operações automáticas usam distância máxima de
canal, maior componente de conectividade 8 e preenchimento de buracos.
Fixamos limiares 20/35/50, sendo 35 o principal, antes de calcular
máscaras; sem ajuste por resultado. A opção manual é mais cara e
serve de referência de concordância técnica, não verdade anatômica.

Protocolo congelado antes de abrir prévias: dois leitores,
30–70 vértices por contorno, indicação de silhueta completa e
ausência de marcador sobre ou próximo (10 px, declaração visual,
não medida independente de distância); IoU entre leitores ≥85% e
diferença relativa de aspecto ≤5%. Cada máscara automática deve
satisfazer os mesmos limites em relação a **cada** leitor. Ambos
terminaram as declarações antes dos resultados automáticos; listas
iniciais longas foram devolvidas aos próprios leitores para adequação
ao limite, sem mostrar a outra leitura ou qualquer métrica. Não
imputamos pontos ocluídos. Ninguém nomeou as espécies durante as
leituras. O código verifica a geometria declarada, não autentica
os leitores nem avalia a identidade ou condição biológica.

## Resultado real em duas imagens controladas

| Prévia anônima | IoU entre leitores | Discrepância relativa de aspecto | IoU automática branca a 35, contra ambos |
|---|---:|---:|---:|
| 1 | 98,46% | 0,00% | 98,51% / 98,40% |
| 2 | 97,88% | 0,46% | 97,82% / 98,12% |

As duas rotas automáticas geraram as mesmas métricas nestes dois
fundos brancos; 2/2 passaram em cada rota, com os três limiares
pré-fixados. Nenhuma evidência de superioridade da opção mediana
mais complexa neste recorte. A 35, os preenchimentos das caixas
das máscaras brancas foram 0,660037 e 0,602948; os aspectos
horizontais 1,734807 e 1,677936. Isto inclui nadadeiras visíveis,
depende de sua extensão e de edição do fundo. **Não deduzir que as
espécies diferem nesses valores**, nem transformar medidas em norma
diagnóstica. Um mesmo contexto/editor pode explicar a facilidade
de segmentar.

## Controle de transferência em fotografias naturais

Antes de examinar saídas dos algoritmos no campo, congelamos a
comparação separada: todas as 14 imagens focais naturais do banco,
caixas de dois leitores já pinadas, limiar principal 35 sem mudar
o método, redução sem ampliar (largura máxima 960). Como não
existe máscara de campo validada, medimos somente a fração da
componente segmentada fora da união da caixa declarada. Esta é
uma verificação de contenção, não IoU com peixe, taxa de erro de
segmentação ou classificação. Ficar dentro da caixa tampouco prova
que o contorno interno seja o peixe.

| Rota | Máscaras com >5% fora da caixa | >10% fora | Mediana da fração fora |
|---|---:|---:|---:|
| Diferença do branco | 14/14 | 14/14 | 70,52% |
| Diferença da borda mediana | 12/14 | 12/14 | 37,38% |

Nenhuma máscara vazia. A menor fração branca fora foi 40,91%,
a maior 94,46%; a mediana de borda melhorou a contenção mas não
resolveu a seleção do peixe. Duas entradas da segunda rota não
ultrapassaram os limites; sem máscara de referência, não são
sucessos. Nenhum descritor de forma de campo foi emitido.

**Decisão:** a forma pode ser medida com um método simples em
espécimes controlados com fundo apropriado e contorno revisado;
não reutilizar esse método como segmentador de campo. Investir em
segmentação com referências revisadas e controles de pose,
oclusão, contraste, múltiplos peixes e fundo antes de integrar ao
fluxo visual. A abordagem automática não é um classificador.
Preservamos Acanthurus como piloto, sem treino, split ou teste
independente, e Naso separado. Não tocar na galeria ou na main.

## Reprodução

- Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0 e SciPy 1.17.0
  (dependência opcional de experimento, não nova dependência do produto).
- [Resultado controlado](ACANTHURUS_CONTROLLED_SILHOUETTE_DEV_AGGREGATE.json)
  e [controle de campo](ACANTHURUS_FIELD_SILHOUETTE_CONTAINMENT_DEV_AGGREGATE.json).
- Os protocolos e anotações privadas preservam coordenadas, pins e
  versões. Reexecuções produziram JSONs byte-idênticos. Nenhum pixel,
  identidade de observador ou localizador privado foi publicado.

```bash
PYTHONPATH=src:. python -m experiments.acanthurus_controlled_silhouette_replay \
  --private-folder /absolute/private/folder \
  --selection-sha256 "$SELECTION_PIN" --readings-sha256 "$READINGS_PIN"
PYTHONPATH=src:. python -m experiments.acanthurus_field_silhouette_containment_replay \
  --private-folder /absolute/private/folder
PYTHONPATH=src:. python -m unittest discover -s tests -p test_acanthurus_controlled_silhouette_replay.py -v
```

A saída permanece `abstain`, nome/confiança/rank nulos.

**Continuação:** a [comparação de máscaras de campo orientadas por
caixa](ACANTHURUS_FIELD_MASK_COMPARISON_20270101.pt-BR.md) testou
GrabCut e MobileSAM localmente em duas vistas com contornos
legíveis; duas outras permaneceram sem contorno de referência.
Sem identificação de espécie.
