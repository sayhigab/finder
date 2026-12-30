# BioCLIP: reconhecimento nominal por texto versus galeria visual

É possível testar se o modelo pré-treinado associa uma fotografia
diretamente a um nome científico, sem construir uma galeria de imagens.
O BioCLIP foi treinado com imagens e nomes taxonômicos de organismos
([artigo e código oficiais](https://github.com/Imageomics/bioclip)).
Essa abordagem zero-shot é diferente de recuperação por vizinhos
visuais, e não constitui treinamento de um classificador próprio.

## Protocolo predefinido de desenvolvimento

Os pesos verificados e o carregamento restrito são os do
[comparador BioCLIP anterior](ACANTHURUS_BR_BIOCLIP_COMPARATOR_20261230.pt-BR.md).
Antes de calcular scores textuais, congelamos exatamente duas
formulações: o binômio isolado e a frase inglesa `a photo of a {binômio}`.
Não escolhemos palavras, pesos ou prompts após observar resultados.
Ambas testam listas fechadas de nomes nominais: os três alvos
*Acanthurus* e o controle *A. tractus*; os 13 nomes nominais da galeria
controlada *Naso* (não uma lista de todos os peixes). O tokenizer local
OpenCLIP e os dois encoders congelados do BioCLIP foram usados sem
download, em CPU. Similaridade cosseno entre vetores normalizados de
texto/imagem; empate determinístico pela ordem alfabética fixa.
Nenhuma probabilidade, confiança ou classificação final é emitida.

Manter os mesmos originais e crops já vistos: 12 fotos-alvo e um
controle do Acanthurus subaquático; para Naso, os 32 vouchers já
documentados do mesmo acervo controlado. O manifesto do plano textual
foi congelado em SHA-256
248f474ce1e627564b0bb41898e54661c281241593fb43c4b821704ecd1f8e21.
As contagens nominais internas são:

| Modalidade | Vista | Binômio | Frase de foto |
|---|---|---:|---:|
| *Acanthurus* subaquático, alvos | Inteira | 8/12 | 8/12 |
| *Acanthurus* subaquático, alvos | Focal | 6/12 | 6/12 |
| *A. tractus* único controle | Inteira | 1/1 | 1/1 |
| *A. tractus* único controle | Focal | 1/1 | 1/1 |
| *Naso* controlado, total | Mesmo recorte | 3/32 | 9/32 |

O único controle foi explicitamente um dos nomes candidatos; escolher
esse nome não é medir rejeição de espécie desconhecida. A comparação
de Naso por texto inclui 32 consultas, enquanto a recuperação por
vouchers possui 28 consultas de rótulos não singleton; os denominadores
e a tarefa diferem, não comparar taxas como se fossem o mesmo teste.

## Implicação prática

Na galeria Acanthurus já vista, a recuperação BioCLIP por imagens
inteiras tinha 11/12 correspondências nominais, contra 8/12 das duas
formulações textuais. A informação dos exemplos visuais pode ser útil
mesmo quando o modelo já possui conhecimento textual de taxonomia.
Nos espécimes controlados Naso, a recuperação DINO anterior teve
18/28; não há base para substituir o banco próprio por uma chamada
direta de zero-shot. Tampouco há evidência para selecionar uma formulação
textual, treinar, usar scores como confiança, ou afirmar a meta de 80%.

Isto é comparação técnica de desenvolvimento, sem independência
do pré-treino ou dos dados, sem treino novo e sem prova de generalização.
Manter a recuperação visual e o conhecimento taxonômico explícito como
alternativas de engenharia; as pistas de texto podem ser um comparador
futuro, nunca a confirmação científica do rótulo. O agregado seguro é
`BIOCLIP_TEXT_PRIOR_DEV_AGGREGATE.json`.
