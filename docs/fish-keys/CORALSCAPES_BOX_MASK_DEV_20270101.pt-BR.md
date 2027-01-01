# Controle externo de segmentação de peixes: CoralscapesV2

1/1/2027 UTC. Ensaio técnico prospectivo **genérico**, fora do
piloto taxonômico brasileiro. O [ensaio anterior](ACANTHURUS_FIELD_MASK_REMAINDER_20270101.pt-BR.md)
usou contornos de dois leitores em apenas quatro vistas grandes
e previamente expostas. A pergunta agora é se os mesmos parâmetros
funcionam em imagens externas de recife com referências de
instância anotadas pelos autores, incluindo peixes pequenos.
Não há teste independente de identificação de espécies.

## Fonte, licença e população

[CoralscapesV2, Sauder et al. ECCV Workshop 2026](https://arxiv.org/abs/2609.12826);
[página dos autores](https://josauder.github.io/coralscapesv2/) e
[card de dados na revisão exata](https://huggingface.co/datasets/josauder/coralscapesV2/tree/7adf51d7a4e9e62c0f8913977f17d5fc3a0e38a4)
(10/12/2026). Dupla leitura da documentação: dataset publicado
sob Apache 2.0, sem exceção de imagem declarada no card; licença
do artigo é distinta. Os autores definem 2.433 quadros âncora,
65.738 máscaras de instância de peixe, anotadas com auxílio de
vídeo de quatro segundos, e divisão por locais de mergulho.
A classe de peixe é genérica (25), não gênero ou espécie;
a codificação de instância é 25 × 2.000 + índice, em uint16;
classes semânticas não instanciadas usam valores 0–95. Os autores
reconhecem cenas com peixes pequenos, camuflagem/oclusão e
casos identificáveis em vídeo, mas não em quadro estático;
56,1% dos peixes naquele contraste V1 não foram encontrados
sem contexto de vídeo. Anotações de instâncias em cardumes
densos perto do limite de visibilidade ainda são estimativas.
Não são 65.738 indivíduos independentes; o dataset tem
discrepância de totais de locais entre card, projeto e tabela
de splits, não resolvida. Verificamos localmente apenas os
cinco rótulos de local no split publicado de teste, não
independência biológica, geográfica ou de pré-treino da rede.

Alternativas: seguir com o DeepFish já estudado (poucas máscaras
e domínio diferente), continuar os contornos manuais do banco
Acanthurus (escassos e previamente expostos), ou avaliar máscaras
novas dos autores em cenas naturais variadas. Escolhemos a
terceira para testar a **etapa de contorno**, sem transferir
resultados a reconhecimento taxonômico. O conjunto não é do
Brasil; a prioridade de Acanthurus permanece intacta.

## Seleção congelada sem ver resultados de modelo

A API oficial de metadados do Hugging Face confirmou 473 linhas
de `instances/test` e revision ID em cada caminho de ativo.
Obtivemos todas as 473 linhas em páginas de 20, sem abrir a
mídia. Cinco rótulos de local têm 41, 186, 151, 53 e 42 linhas;
selecionamos menor e maior índice dentro de cada grupo (dez
quadros), antes de qualquer pixel ou score. Nenhuma substituição
posterior, inclusive se não houvesse peixe. Não baixar toda a
coleção (a configuração temporal exige muito mais armazenamento).
A API de visualização retorna JPEG da imagem e PNG uint16 da
instância; verificamos tamanho 2048 × 1024, revision ID no caminho,
formato, profundidade e SHA local de cada objeto recebido.
São as **rendições públicas do visualizador**, não afirmamos
igualdade byte por byte com os originais Parquet.

Resolução de análise de 960 × 480 (mesma largura máxima dos
ensaios anteriores), interpolação Lanczos para RGB e nearest
neighbor para IDs discretos. As duas vistas sem instância
retida permaneceram no denominador de cobertura; uma não tinha
nenhum ID de peixe e a outra tinha instâncias abaixo do limite
após redução. O validador de ingestão reconhece números de
classes semânticas (0–95) e valores de instâncias de peixe
50.000–51.999; não confunde máscara sem peixe com formato
truncado. Sem alterar seleção por esse ajuste de checagem de
formato.

Por vista selecionamos a maior e a menor instância que
retivessem ≥64 pixels de área na resolução de análise
(uma só se ambas coincidissem), empate por menor ID.
Escopo fixado antes de qualquer execução de máscara, sem
selecionar sucesso ou aparência. Restrição de tamanho é
limite explicitamente experimental, não taxa de cobertura
no ecossistema.

## Comparadores e critérios

Mesma caixa de delimitação horizontal/vertical obtida da
referência de instância (**oráculo**, não detector). Cinco
rotas: preenchimento retangular como baseline, GrabCut
(cinco iterações, RNG 1701, uma thread) na caixa original
e na mesma expansão de 5% anterior, MobileSAM box-only
com pesos ONNX pinados da mesma [conversão](ACANTHURUS_FIELD_MASK_COMPARISON_20270101.pt-BR.md)
Apache 2.0, caixa original e expandida, máscara zero,
logit >0 e maior componente preenchida. CPUExecutionProvider,
sem acesso à rede durante inferência, nenhuma alteração de
limiar ou escolha de máscara por score. Mesmos critérios:
IoU ≥0,85 e diferença relativa de aspecto do retângulo do
contorno ≤0,05, agora em relação à **máscara visível de
instância dos autores**, não à anatomia completa. Máscara
vazia conta como falha e IoU zero. Não são métricas de detecção,
identidade ou AP da literatura, nem caixas obtidas do modelo.

## Resultado

Dez quadros de cinco grupos de local, 108 IDs de peixe nas
instâncias nativas, 70 instâncias atingem o piso de 64 pixels
após redução. Oito vistas com instância retida, 16 máscaras
avaliadas (oito maiores, oito menores), área mínima–máxima
64–2.181 pixels². Não contamos duas caixas como dois peixes e
não contamos as outras 54 instâncias elegíveis que não foram
selecionadas como avaliadas.

| Método | Máscaras vazias | IoU mediana (todas 16) | IoU mediana maiores | IoU mediana menores | Passes no critério |
|---|---:|---:|---:|---:|---:|
| Caixa preenchida | 0/16 | 0,551373 | 0,533579 | 0,551373 | 0/16 |
| GrabCut original | 16/16 | 0 | 0 | 0 | 0/16 |
| GrabCut expandido | 16/16 | 0 | 0 | 0 | 0/16 |
| MobileSAM original | 0/16 | 0,660942 | 0,744583 | 0,564569 | 0/16 |
| MobileSAM expandido | 0/16 | 0,585425 | 0,716133 | 0,485601 | 0/16 |

**Resultado negativo material:** a conclusão positiva preliminar
da galeria anterior não se mantém sob este protocolo externo,
mesmo com caixa de referência. GrabCut devolve máscaras vazias;
MobileSAM melhora a mediana em relação à caixa original, mais
para as maiores instâncias, mas **não** satisfaz conjuntamente
IoU/aspecto em nenhuma das 16. A expansão também não fornece
ganho global nesta seleção. A caixa foi gerada por máscara
de referência, logo supor um detector real só adicionaria
incerteza, não justifica usar uma máscara como evidência
morfológica. A área máxima representa menos de 0,5% do quadro
de análise; a diferença de escala e o contexto temporal do
gabarito são fatores possíveis, não causa isolada demonstrada.
Nenhum método recebe aprovação para identificar caracteres
biológicos ou para integração automática. Os dois replays completos
foram byte-idênticos (38,407 s e 38,075 s, inclusive leitura,
integridade e todas as rotas em CPU cloud; não latência de um único
modelo ou do computador do Gabriel).

## Decisão

Manter recusa e pré-condições de visibilidade. Não ajustar
limiares a essas 16 máscaras nem escolher modelo pelo melhor
score isolado. Se for investigar normalização de escala ou
modelos específicos de recifes, congelar um novo protocolo e
novas vistas antes de pontuar; avaliar as três rotas mantendo
separada localização da segmentação. Este resultado técnico ajuda
a evitar falsos contornos, não resolve a falta de fotos de
espécies brasileiras com identificação e independência verificadas.
Não há treino, classificação de espécie, confiança calibrada,
nem validação independente da meta top-1 80%.

[Agregado verificável](CORALSCAPES_BOX_MASK_DEV_AGGREGATE.json).
Reprodução com os ativos e manifestos privados pinados e os
mesmos dois pesos ONNX usados nos ensaios anteriores:

```sh
PYTHONPATH=src:. python -m experiments.coralscapes_box_mask_dev \
  --private-folder /absolute/private/folder \
  --acquisition-sha256 "$ACQUISITION_PIN" --weights-folder /absolute/weights
```

Não redistribuímos imagens, máscaras, nomes de locais, stems,
coordenadas ou pesos no repositório.
