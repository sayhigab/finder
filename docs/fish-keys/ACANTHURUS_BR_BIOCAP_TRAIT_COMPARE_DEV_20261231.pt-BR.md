# O BioCAP lê melhor caracteres visuais do que o BioCLIP?

31/12/2026 UTC. Depois da [comparação de três encoders](ACANTHURUS_BR_BIOCAP_COMPARE_DEV_20261231.pt-BR.md),
testamos a hipótese mais específica do [BioCAP](https://huggingface.co/imageomics/biocap):
sua supervisão por legendas de características poderia melhorar a
correspondência entre imagem e uma descrição morfológica sem depender
do nome científico. O [estudo anterior com BioCLIP](ACANTHURUS_BR_BIOCLIP_TRAIT_DEV_20261231.pt-BR.md)
continha sete pares de regiões, quatro prompts já fixados e duas
leituras cegas de aspecto visual, antes dos scores. Não criamos novos
rótulos nem ajustamos a redação. Também não usamos a espécie declarada
para responder a uma pergunta de cor.

## Comparação efetivamente executada

Os arquivos de leituras e resultados anteriores foram restaurados a
partir das duas cópias privadas autorizadas e autenticados:
SHA-256 do plano original
`d176c797b6a9ed3f93a7da17cc5dbacdcb083a74440b62bf7ff17b559f60c142`,
mesmos prompts
`347edf09298a64dd5a77ee88a47681eb343f6ca656ffe6ddf3e3fedde980df56`.
Conferência de **cada original por hash** e igualdade das caixas
focais unidas e das caixas de regiões contra a cópia arquivada
anterior. A interseção com o banco atual excluiu um original em
hold de direitos, restando seis pares, ou 12 regiões. Não recortamos nem pontuamos
esse ativo e não permitimos substituir o original excluído. O
comparador arquivado BioCLIP contém rankings, não rótulos de
verdade biológica. As duas leituras são declarações independentes
de aparência (AI-assisted), não uma identificação de espécie
por pesquisadores nem gabarito científico.

O novo plano de execução, anterior a qualquer score BioCAP,
SHA-256 `4da0d9dcaab1da2815b6702c259d34e6cdcd7a6646e1ca58cfb99123aa7c4619`;
a primeira tentativa parou antes do modelo porque o leitor JSON
esperava objetos, enquanto as leituras arquivadas são listas.
Corrigimos apenas a compatibilidade desse leitor, preservando pins,
checagem de duplicidade de chaves, limite de lista e amostra:
plano com registro da correção
`1536f7af0e48836b7a432bebd4f677be01e6fe89999d93c6cf84872e4349606e`.
[Script executado](../../experiments/acanthurus_biocap_trait_compare.py)
SHA-256 `09e686f42531335a9b2fecf4d50cfe7e04db13f26fd8d4fac693e226146543ed`.
Pesos e configuração BioCAP exatos do ensaio anterior, sem
rede, sem alteração do modelo, sem treino. A regra de decisão
permanece: só comparar a primeira alternativa nominal quando as duas
leituras anteriores concordam exatamente em um estado aplicável;
registrar desconhecido, outra cor e desacordo separadamente.

| Região | Total | Concordância aplicável | BioCLIP coincide | BioCAP coincide | Não aplicável/incerto |
|---|---:|---:|---:|---:|---:|
| Margem caudal posterior | 6 | 1 (quente) | 0/1 | 1/1 | 5 |
| Margem dorsal | 6 | 3 | 3/3 | 3/3 | 3 |
| Total | 12 | 4 | 3/4 | 4/4 | 8 |

Dois leitores concordaram em cinco desconhecidos, um estado de outra
cor e discordaram em duas regiões. **Ambos os modelos ainda
ordenaram as alternativas em todas as 12 regiões**, inclusive as oito
sem estado aplicável concordante. Nenhum dos modelos verificou
observabilidade ou descartou automaticamente uma cor fora das
alternativas. A única diferença nominal entre os encoders apareceu
numa consulta caudal; não existe caso caudal concordante na classe
branca/azul-clara. Não se pode interpretar 4/4 como acurácia, ganho
generalizável ou confirmação de cor.

## Decisão

BioCAP continua uma alternativa para futura comparação de descrições
de caracteres. A pequena diferença observada **não** justifica
substituir BioCLIP, aprovar um decodificador de caracteres ou emitir
identificação de espécie. O principal desafio permanece saber quando
o caráter realmente está visível e se ele corresponde a uma opção
diagnóstica. Adotar um modelo treinado com legendas sintéticas não
resolve sozinho essa questão. Não ajustar o prompt ou o limiar nesses
casos conhecidos. Buscar amostras novas, com identidade biológica
e condições visuais verificáveis antes de alegar um resultado
independente.

A [saída agregada](ACANTHURUS_BR_BIOCAP_TRAIT_COMPARE_DEV_AGGREGATE.json)
contém somente contagens, pins e abstenção. Nenhum estado biológico
confirmado, nenhum identificador de foto/observador, nenhum dado bruto,
score, confiança ou táxon publicado. A meta independente de 80% segue
não avaliada.
