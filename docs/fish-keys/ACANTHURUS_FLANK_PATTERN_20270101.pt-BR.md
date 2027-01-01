# Leitura de um caráter aparente do flanco em Acanthurus

1/1/2027 UTC. Experimento de desenvolvimento com característica visual
**local**, diferente de identificar uma espécie ou estimar a forma da
silhueta inteira. O [ensaio de máscaras](ACANTHURUS_FIELD_MASK_REMAINDER_20270101.pt-BR.md)
mostrou que quatro de oito vistas de campo não tinham contorno inteiro
inequívoco. Isso não implica que todas as regiões nessas fotos sejam
inutilizáveis. O próximo passo é testar uma propriedade diagnóstica
observável, com recusa por região e não pela confiança do nome.

## Fundamento e três rotas

A [base de conhecimento revisada](reports/KEY-1091.pt-BR.md)
separa o padrão de flanco das contagens de elementos anatômicos.
Na revisão original de [Bernal & Rocha (2011)](https://doi.org/10.11646/zootaxa.2905.1.5),
as barras escuras e estreitas são contraste de *A. chirurgus* com
*A. tractus*. No [exemplar jovem de Evans et al. 2017](ACANTHURUS_EVANS2017_DOCUMENTARY_REPLAY_20270101.pt-BR.md),
foram relatadas oito barras, em vez de se assumir uma contagem
universal de dez. Não se pode estimar esse número no corpo inteiro
a partir de um retângulo parcial, nem transformar ausência de
evidência visual em ausência biológica.

Comparamos três rotas **sem pesos, treino ou nomes de peixes no
algoritmo**. As três usam o mesmo recorte de interior do tronco,
convertido a luminância e normalizado para 192 × 64 pixels:

1. Mediana das colunas: suavização gaussiana (sigma 1,2) menos tendência
   local (sigma 8); pelo menos três vales escuros, proeminência ≥5
   em 255 níveis, distância ≥6, largura entre 1–18 pixels, ignorados
   os seis pixels de cada extremo. Simples, inspecionável, mas sensível
   à orientação.
2. Coerência entre quatro faixas horizontais: aplicar o mesmo perfil
   separadamente a quatro grupos de 16 linhas e exigir pelo menos
   três vales globais apoiados por pelo menos três faixas, com
   tolerância de quatro pixels. Menos vulnerável a manchas isoladas;
   ainda depende de alinhamento.
3. Periodicidade espectral: FFT do resíduo do perfil com janela de
   Hann; RMS ≥3 e maior potência de frequência 3–18 ciclos no recorte
   ≥20% da potência não-DC. Tem pouca dependência de posição, mas
   supõe uma repetição quase periódica e não distingue por si bandas
   de qualquer textura periódica.

Código e limiares fixados antes de ver os resultados dos leitores
e dos algoritmos, verificando apenas cinco fixtures sintéticos
(fundo liso, rampa, bandas verticais repetidas, bandas horizontais
e uma única faixa escura). As três rotas reproduzem o comportamento
esperado nesses fixtures. Isso não representa a distribuição
biológica, nem calibração de `confidence`.

## Vistas e portão de avaliação

Oito vistas individuais laterais de campo e duas vistas controladas
frescas já expostas (banco 16, íntegro, sem o ativo em hold),
todas incluídas independentemente da pontuação ou de avaliação
anterior de máscara. Não houve novas imagens ou rótulos científicos.
Mantivemos modalidades separadas. Prévia e seleção pinadas antes
de pontuar qualquer foto. Dois leitores independentes, sem nomes
taxonômicos ou resultados automáticos, marcaram um interior amplo do
tronco, longe da cabeça, nadadeiras e fundo, com região ≥64 × 32
pixels nativos; não escolher um segmento só porque há bandas.
Estados permitidos: pelo menos três bandas escuras aparentes
discerníveis, nenhuma repetição visível em flanco adequadamente
resolvido, ou incerto. Só avaliamos com dois estados definitivos
idênticos, interseção dos retângulos cobrindo ao menos metade de
cada retângulo e área nativa ≥64 × 32 (mínimos por dimensão).

Antes dos algoritmos, os dois leitores fizeram segunda inspeção
independente dos **sete recortes exatos de interseção**; só entraram
quando ambos reconfirmaram os estados dentro daquele recorte.
Esse gate mais conservador evita transferir a anotação de uma
faixa excluída pela interseção. Nenhum algoritmo foi executado nas
três vistas restantes: uma discordância envolvendo incerteza,
duas leituras convergentes de incerteza por contraste/foco.
A interpretação é de aparência, não prova biológica e não é
gabarito de ictiólogo ou teste independente.

## Resultado real (dois replays exatos)

| Modalidade | Vistas | Avaliáveis | Bandas visíveis | Sem repetição visível |
|---|---:|---:|---:|---:|
| Natural em campo | 8 | 5 | 2 | 3 |
| Fresca controlada | 2 | 2 | 1 | 1 |

| Rota | Campo: pistas concordantes (positivas de 2; negativas de 3) | Controlada (positiva de 1; negativa de 1) |
|---|---:|---:|
| Vales no perfil | 1/2; 3/3 | 1/1; 1/1 |
| Coerência por faixas | 1/2; 3/3 | 1/1; 1/1 |
| Periodicidade espectral | 0/2; 3/3 | 0/1; 1/1 |

Os métodos de perfil coincidiram em todos os sete recortes; falharam
na mesma vista de campo em que os dois leitores descrevem bandas
inclinadas junto com o tronco. A concordância nominal com a observação
positiva foi apenas 2/3 no conjunto de desenvolvimento, com
modalidades diferentes; a rota espectral deixou de destacar todos
os três recortes positivos. Nenhum dos quatro recortes de referência
sem repetição visível gerou pista positiva. Isso é concordância com
aquela descrição aparente, não sensibilidade/especificidade
populacional. Na vista inclinada, a ausência de resposta do perfil
é **falha em reconhecer uma aparência visível**, e não evidência
contra o peixe ou contra o caráter. Não ajustamos os parâmetros
nem rotacionamos o recorte a posteriori.

Os JSONs das duas execuções foram byte-idênticos. Tempos de toda
a execução CPU cloud, incluindo leitura dos ZIPs, integridade de
originais e seleção, foram 5,72/5,55 s; não são latência de
classificação nem do PC do Gabriel.

## Decisão

Entre estas rotas, o perfil simples tem o mesmo resultado da
coerência de faixas, com menos operações; preservar os dois como
comparadores e não usar a periodicidade isolada. Nem perfil nem
coerência devem retornar ausência de bandas, mesmo com flanco
considerado visível; a orientação pode impedir a leitura. Um futuro
estudo de orientação deve ter casos novos e um protocolo congelado,
não otimizar nesta galeria. Detectar um caráter não basta para
separar espécies; mesmo a identificação parcial por rank necessita
validação. Nenhum caráter confirmado automaticamente, nenhum
treinamento, inferência ou identificação de espécie, e a meta de
80% top-1 independente permanece pendente.

[Agregado do experimento](ACANTHURUS_FLANK_PATTERN_DEV_AGGREGATE.json)
usa nomes convencionais de células de confusão apenas em relação
ao estado aparente dos leitores; não é uma matriz de espécie.
Reprodução com os três ZIPs privados do banco16, seleções anteriores,
flank-plan.json, flank-selection-private.json, os dois mapas de
leitura e os dois mapas de confirmação exatos:

```sh
PYTHONPATH=src:. python -m experiments.acanthurus_flank_band_replay \
  --private-folder /absolute/private/folder \
  --readings-sha256 "$READINGS_PIN" --confirmations-sha256 "$CONFIRMATIONS_PIN"
```

Nenhuma imagem, coordenada individual de recorte, leitura privada,
dado de observador ou peso foi publicado.
