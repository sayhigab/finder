# SAM2 Tiny: separar instâncias é promissor, mas ainda não é validar espécies

02/01/2027 UTC. O [teste nativo anterior](AUTOFISH_PIXEL_SEGMENTATION_20270102.pt-BR.md) comparou caixas, veto de caixas concorrentes e GrabCut, e mostrou que métodos geométricos e de cor não resolvem peixes em contato. Escolhemos SAM2.1 Hiera Tiny em vez de retocar parâmetros de GrabCut ou integrar a versão PyTorch de MobileSAM: checkpoint oficial verificável em safetensors, código de biblioteca estabelecida e vários prompts por imagem. Não escolhemos o método pela resposta esperada no conjunto; o resultado é um ensaio técnico de desenvolvimento, não um teste prospectivo independente do algoritmo escolhido.

## Artefato local e procedimento

[Meta, SAM 2](https://github.com/facebookresearch/sam2), [checkpoint SAM2.1 Tiny oficial](https://huggingface.co/facebook/sam2.1-hiera-tiny/tree/da4f09582a0488fcc80d5ec7c828062f6abc0d52), Apache 2.0. Obtidos 155.908.064 bytes de pesos safetensors (SHA256 `48c14467e5cf9e51870511feb72c89688e82dd74523142c0538b663e193ac2a7`, coincide com o publicado), configurações e cartão da revisão fixa. Nenhum arquivo pickle, execução de código remoto, API de inferência, GPU ou treinamento. [Recibo completo](AUTOFISH_SAM2_MODEL_RECEIPT.json) e [plano congelado](AUTOFISH_SAM2_SCREEN_PLAN.json). A implementação oficial do cartão usa Sam2Model para imagens, apesar de a configuração compartilhada declarar sam2_video. A execução local emitiu esse aviso, mas carregou 31.440.721 parâmetros, sem chaves ausentes, inesperadas, incompatíveis ou erros de mapeamento no relatório da biblioteca. Isso não é garantia de qualidade visual.

Usamos as mesmas oito imagens AutoFish CC BY 4.0 e 114 aparições já demonstradas, estratificadas em 37/77, 77 indivíduos nominais diferentes, quatro grupos. Uma caixa autoral por peixe, todas as caixas enviadas em uma única chamada por imagem, uma máscara por caixa (`multimask_output=False`), float32 e uma thread CPU. Máscara pós-processada pela biblioteca no tamanho original com threshold de logit padrão 0, sem recortar pelo retângulo fornecido nem selecionar pela qualidade prevista. Os polígonos de referência e a identidade não participam da geração da máscara. Sem treinar, ajustar limiar ou introduzir ponto seletivo.

**Limitação central:** os próprios autores de AutoFish utilizaram SAM e revisão manual para suas máscaras visíveis. Um modelo da família SAM pode concordar com tais fronteiras justamente por compartilhar estrutura e vieses; esses números NÃO constituem validação independente de segmentação. Também NÃO são testes de detecção automática: todas as caixas provêm dos autores. São peixes mortos em esteira, não espécies costeiras brasileiras em campo. Um mesmo peixe reaparece nos dois estratos; não tratamos os 114 como independentes.

## Comparação no mesmo conjunto

Métricas e qualificação ilustrativa idênticas ao estudo anterior: retenção >=80%, concorrência exclusiva e compartilhamento <=5%, alvo não vazio. Qualificação aqui é uma condição **geométrica medida contra máscara conhecida**, não confiança operacional ou acerto de espécie. As médias dão peso igual ao indivíduo em cada estrato.

| Estrato/método | Retenção | Concorrência exclusiva | Fundo | IoU | Qualificação |
|---|---:|---:|---:|---:|---:|
| Separado caixa | 99,98% | 6,17% | 58,09% | 39,72% | 24/37 |
| Separado veto caixas | 90,45% | 0,00% | 57,27% | 40,56% | 29/37 |
| Separado GrabCut sementes | 88,61% | 0,26% | 15,03% | 76,36% | 31/37 |
| Separado SAM2 Tiny | 97,44% | 0,00% | 2,24% | 95,30% | 37/37 |
| Contato caixa | 99,98% | 39,88% | 37,68% | 36,39% | 3/77 |
| Contato veto caixas | 40,55% | 0,02% | 50,70% | 23,81% | 10/77 |
| Contato GrabCut retângulo | 49,47% | 25,52% | 20,15% | 36,68% | 12/77 |
| Contato GrabCut sementes | 43,10% | 5,89% | 9,39% | 33,59% | 12/77 |
| Contato SAM2 Tiny | 94,36% | 4,22% | 1,82% | 90,02% | 66/77 |

SAM2 não gerou máscaras vazias ou sem pixel focal, mas **11/77 não qualificaram em contato**; ele ainda pode misturar peixes. O compartilhamento médio do alvo retido foi 0,079% em contato. O resultado não contabiliza abstenção inferencial: a entrada já traz caixas e o algoritmo produz uma máscara para cada uma, sem saber quais 11 falharão no uso. Tampouco certifica visibilidade de cauda, olho, espinho, finlets ou detalhes de cor. Não promover para identificação de espécie.

CPU cloud, sem GPU. O tempo de decodificar, preprocessar, inferir e redimensionar **por cena com 8–23 caixas** foi de 6,29 a 9,96 s, mediana 7,70 s; mediana de cenas separadas 6,75 s, contato 8,88 s. Pico RSS Linux 2.013.024 KiB (~1,92 GiB), inclui o processo todo. Não é latência por peixe, nem medida no PC de Gabriel; não extrapolamos uma única caixa a partir da divisão pelo número de prompts. GrabCut anterior teve custo mediano de 2,56–3,28 s por chamada em separadas, executado parcialmente junto a testes locais; comparações de tempo não são rigorosamente equivalentes.

## Próximo passo

Preservar SAM2 Tiny como candidato **de pesquisa** para reduzir contaminação de contexto. Comparar com um conjunto de máscaras anotadas manualmente de modo independente de SAM em modalidade subaquática, de preferência peixes com identificação explícita do indivíduo. Alternativas que não obrigam a propor detector: (1) outra fonte pública com máscaras e método de anotação independente confirmado, licença permissiva; (2) benchmark próprio de máscaras manuais com imagens autorizadas, congeladas antes do ensaio, duas leituras e visibilidade anatômica, não pseudo-rótulos gerados pelo mesmo segmentador; (3) manter caixa mais abstenção como baseline pragmático. Escolher por identidade, disponibilidade, custo e independência, não por otimizar para AutoFish. Só depois avaliar caixa prevista, máscara e associação de caracteres em uma imagem do Finder, com desconhecidos e abstenção prospectiva.

O piloto Acanthurus brasileiro continua pendente de dados suficientes e avaliação independente no nível da espécie. A melhora de máscaras aqui não resolve esse requisito. 

## Reprodução

[Agregado](AUTOFISH_SAM2_SCREEN_AGGREGATE.json), [tempos primeira execução](AUTOFISH_SAM2_CPU_TIMING.json) e [tempos replay](AUTOFISH_SAM2_CPU_TIMING_REPLAY.json). Duas execuções independentes do processo local produziram agregado byte-identical (SHA256 `d32b71c1681bc7e929a06a1bf191e3da95ac03d15a108d8cc4e2bc1926748c95`). No replay, mediana de 7,31 s por cena, intervalo 6,18–9,59 s; pico 1.956.988 KiB. Confirma reprodutibilidade computacional nesta máquina, não independência biológica. PyTorch 2.6.0+cpu, torchvision 0.21.0+cpu, Transformers 4.57.3, safetensors 0.5.3, OpenCV 4.13.0. Os recibos verificam bytes e a execução opera somente offline.

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=src:. \
  python -m experiments.autofish_sam2_screen /privado/annotations.json \
  docs/fish-keys/AUTOFISH_PIXEL_SEGMENTATION_PLAN.json \
  docs/fish-keys/AUTOFISH_PIXEL_SEGMENTATION_RECEIPT.json /privado/pixels \
  docs/fish-keys/AUTOFISH_SAM2_SCREEN_PLAN.json \
  docs/fish-keys/AUTOFISH_SAM2_MODEL_RECEIPT.json /privado/sam2/model \
  /privado/timing.json > /privado/aggregate.json
```

O código valida todos os pinos antes de carregar pesos; os quatro testes novos simulam contaminação fora da caixa, formato incorreto, adulteração de recibo e média por indivíduo. Nenhum peso, foto ou máscara real foi incluído no GitHub.
