# Comparação de três codificadores no banco real: BioCAP, BioCLIP, DINOv2

31/12/2026 UTC. O Finder precisa distinguir *A. bahianus* de
*A. tractus* sem aprender atalhos de fundo ou aparência genérica.
Antes de investir em mais pesos ou escolher um modelo por popularidade,
consideramos estes caminhos, sem alterar a galeria ou os alvos aprovados:

| Alternativa | Vantagem | Custo e restrição |
|---|---|---|
| DINOv2 + BioCLIP original já pinados | Resultado de desenvolvimento e cache já disponíveis | Não solucionaram a confusão próxima; não basta concordarem |
| [BioCAP](https://huggingface.co/imageomics/biocap), ViT-B/16 com supervisão por legendas sintéticas de características | Mesmo perfil geral de 150M parâmetros, hipótese de representação visual mais rica | Ainda compartilha distribuição TreeOfLife-10M; não é validador independente |
| BioCLIP 2 ou 2.5 Huge (ViT-L/H) | Melhor desempenho geral publicado pelo desenvolvedor | Pesos FP32 ~1,71/3,94 GB, aproximadamente 155/325 GFLOPs por imagem; custo maior, sem evidência nesses peixes |

Fonte das dimensões: [ecossistema oficial Imageomics](https://imageomics.org/bioclip-ecosystem/pages/models.html).
Escolhemos **comparar primeiro o BioCAP**, sem baixar as duas versões
maiores. Modelo, config e pesos MIT confirmados no catálogo de origem:
revisão `4e544d1d08781b6afee77bd7c1a85d04bd567d1b`, arquivo safetensors
598.516.980 bytes, SHA-256
`c3f1f605e7e7fa7dea72ea4bf1b487af8297edd59e2b802cb28e939ca0103d48`.
O [trabalho original](https://arxiv.org/abs/2510.20095) relata melhorias
gerais em classificação e recuperação de texto-imagem, não uma avaliação
das quatro espécies deste ensaio. Seus rótulos e legendas sintéticas não
são novas observações anatômicas verificadas.

## Protocolo congelado antes dos scores

Arquivo de plano SHA-256
`8b3703fd3194d81d84d18c8cfdba59bf1248e5c9bc1527c17bec96d2e1317bb1`
e script
[acanthurus_biocap_compare.py](../../experiments/acanthurus_biocap_compare.py)
SHA-256 `98102a31c8603497148485f4f0f0efab654bff5bb1865d066bdda4ca5d602ee5`.
O banco privado foi restaurado a partir de dois ZIPs já pinados,
85 originais íntegros e três metadados, com a mesma galeria filtrada
por direitos de 14 referências; um registro em hold continuou excluído.
Somente os 14 ativos já revisados, sem mudança de seleção, foram usados.
O cache DINOv2/BioCLIP é revalidado por hash, identidade, caixa, tamanho,
vetores float32 e versão anterior do ambiente; não foi reextraído nesta
rodada. BioCAP foi efetivamente executado, offline, em CPU, com pesos
safetensors (sem interpretação de pickle). Carregamento estrito das
camadas, mesmas imagens inteiras e recortes unidos de duas revisões
anteriores, 28 vistas. Nenhum download de novas fotos.

Dois métodos comparados nas mesmas vistas: vizinho por cosseno (1NN),
desempate determinístico por SHA, e centroide normalizado dos descritores
de cada rótulo, desempate alfabético. Para cada consulta, excluir próprio
original, mesmo crédito ou mesmo evento, como na regra anterior; exigir
pelo menos um vizinho com rótulo igual e outro distinto. Nenhum ajuste
de limiar, treinamento ou seleção por score. Os 12 alvos (3 *bahianus*,
4 *chirurgus*, 5 *coeruleus*) satisfizeram essa regra estrutural; dois
*tractus* apenas competem como contraste, não são consultas de validação.
Não há independência certificada nem ausência de contaminação de
pré-treino demonstrável.

## Resultado nominal de desenvolvimento

| Método/vista | DINOv2 | BioCLIP original | BioCAP |
|---|---:|---:|---:|
| 1NN, inteira | 10/12 | 10/12 | 9/12 |
| 1NN, recorte | 9/12 | 7/12 | 8/12 |
| Centroide, inteira | 8/12 | 9/12 | 9/12 |
| Centroide, recorte | 9/12 | 8/12 | 8/12 |

No centroide com imagem inteira, nenhum dos três modelos colocou
*bahianus* no topo nas três consultas com esse rótulo nominal.
Nos recortes, BioCAP e BioCLIP tiveram exatamente a mesma contagem
por rótulo (1/3 *bahianus*, 3/4 *chirurgus*, 4/5 *coeruleus*);
DINOv2 errou as três *bahianus* e coincidiu nas outras nove.
O desempenho por gênero/família não foi convertido em espécie.

BioCAP levou 15,935 s para carregar e extrair as 28 vistas nesta
execução Linux CPU cloud (Torch 2.6.0+cpu, OpenCLIP 2.32.0,
TorchVision 0.21.0+cpu, safetensors 0.5.3, uma thread declarada).
Não é uma comparação de velocidade com os baselines reutilizados
em cache, nem uma promessa de latência no PC do Gabriel.

**Decisão:** não substituir a dupla de encoders nem acrescentar
BioCAP à inferência do Finder por esses resultados de desenvolvimento.
O ganho médio publicado do BioCAP não se repetiu de forma consistente
nesta galeria; para a espécie mais difícil, nem a mudança de modelo,
nem os centroides resolveram a lacuna. Reservar o BioCAP como comparador
em experimentos de caracteres eventualmente sustentados por dados novos.
Investir primeiro em exemplos verificáveis de *bahianus/tractus*,
diversidade de origem e testes realmente prospectivos. Não escalar
para pesos maiores sem um motivo experimental novo.

Todos os resultados do script permanecem com identificação e confiança
nulas, `abstain`; não são acurácia de espécie estimada para fotos novas
nem atingimento da meta de 80%. O
[agregado](ACANTHURUS_BR_BIOCAP_COMPARE_DEV_AGGREGATE.json) contém somente
denominadores, contagens e pins de desenvolvimento, sem fotos, embeddings,
IDs de ativos ou observadores. Os modelos seguem sob suas respectivas
licenças; nenhum peso foi publicado.


**Revisão do filtro (31/12 UTC):** o vizinho e o centroide usam agora
a mesma seleção de componentes de proveniência transitivas, inclusive
registros fora da galeria, em vez de apenas crédito/evento direto.
No snapshot original, os conjuntos ordenados de vizinhos permaneceram
idênticos ([verificação](ACANTHURUS_BR_SOURCE_COMPONENTS_DEV_20261231.pt-BR.md)).
Nenhum novo score BioCAP foi calculado; os números acima continuam sendo
o ensaio previamente visto, não validação.
