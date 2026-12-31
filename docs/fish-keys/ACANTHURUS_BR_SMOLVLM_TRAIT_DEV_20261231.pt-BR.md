# Um VLM pequeno consegue distinguir cor aparente sem inventar observação?

31/12/2026 UTC. O obstáculo não é apenas distinguir rótulos de espécies.
Nos ensaios anteriores, BioCLIP e BioCAP sempre ordenaram duas alternativas
mesmo nas regiões em que as duas leituras de aparência não confirmavam
uma delas. Comparamos três rotas sem adquirir novos rótulos:

- [BioCLIP](ACANTHURUS_BR_BIOCLIP_TRAIT_DEV_20261231.pt-BR.md):
  duas afinidades de imagem-texto por região; eficiente, mas o primeiro
  estado nominal não equivale a observação.
- [BioCAP](ACANTHURUS_BR_BIOCAP_TRAIT_COMPARE_DEV_20261231.pt-BR.md):
  supervisão de legendas de atributos; mesmo problema de escolha forçada.
- [SmolVLM-256M-Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct):
  responde a instrumento de pergunta visual com possibilidade explícita de
  outra cor ou indeterminado. É uma hipótese adicional de observabilidade,
  não um validador de táxon nem uma substituição por popularidade.

Escolhemos testar a última rota como comparação de desenvolvimento. A
alternativa de um VLM maior e hierárquico tem custo computacional maior:
[Jose e Thomas, 2026](https://doi.org/10.1016/j.compag.2025.111288)
reportam classificação em múltiplos estágios sem treino específico,
mas seu resultado de 87,20% não pertence a este piloto nem demonstra
independência de dados do Finder. Não chamar API nem alterar o motor.

## Protocolo e execução

Mesmo plano congelado anteriormente (SHA-256
`d176c797b6a9ed3f93a7da17cc5dbacdcb083a74440b62bf7ff17b559f60c142`),
mesmos originais e regiões; verificamos novamente os pins dos dois
arquivos privados de revisão, a geometria anterior e a geometria atual.
O hold de direitos exclui um dos sete originais, deixando seis e 12
regiões (caudal posterior e dorsal). Nenhuma escolha após o resultado,
nenhuma foto do hold vista ou pontuada. As duas leituras de cor aparente
AI-assisted foram congeladas antes desta comparação; não são rótulos de
identidade científica ou estados biológicos confirmados.

Em cada recorte, duas perguntas em inglês sem nome científico, com
quatro respostas (duas cores candidatas, outra cor, indeterminado),
permutando apenas a ordem das duas cores. Aceitar somente uma letra
maiúscula e concordância do significado nas duas ordens. Saídas livres,
incompatíveis ou de formato incorreto ficam indisponíveis. A pergunta
inclui dúvida por visibilidade e iluminação, e não autoriza uma conclusão
sobre pigmentação real. As quatro perguntas fixas têm SHA-256
`41b65553e7737c65a4dc8c0bf6015e97617fd4a4a8cef6e20dbc6e1a10aadc9d`.

O [script](../../experiments/acanthurus_smolvlm_trait_compare.py) foi fixado
antes dos scores (SHA-256 de execução
`e75e3a43103e0eaba44296bf73b11f976c33d7338c11fbbc6f20cfff20d85abe`;
posteriormente apenas movemos o import de `resource` para dentro da
execução Linux, permitindo importar funções puras em Windows). Rodamos
24 inferências reais offline, PyTorch 2.6.0+cpu, Transformers 4.51.3,
FP32, duas threads, sem amostragem. Checkpoint Apache-2.0, revisão
`d039ab0d4b9311b617e8ffec1d06c8464364aeb3`, safetensors de 513.028.808
bytes, SHA-256 `74dea5904032e5ae99a2e0eef5179e6ac0f1dedc3ab0c7c2a5d4d387c843203e`.
Os arquivos de configuração e tokenizer também são verificados antes do
carregamento local, sem código remoto ou pickle. O processador Idefics3
ignorou o argumento opcional `do_image_splitting=False`; operou com sua
configuração original de divisão de imagem e lado máximo 2048, não com
uma configuração simplificada. Não alteramos a configuração após os
scores. A primeira tentativa foi bloqueada antes do carregamento por
permissões locais dos arquivos privados; a execução acima corrigiu
somente essas permissões.

## Resultado nominal de desenvolvimento

| Região | Com estado concordante aplicável | BioCLIP coincide | BioCAP coincide | SmolVLM coincide | SmolVLM indeterminado / inválido |
|---|---:|---:|---:|---:|---:|
| Caudal posterior | 1 | 0/1 | 1/1 | 0/1 | 5 / 1 |
| Dorsal | 3 | 3/3 | 3/3 | 0/3 | 4 / 2 |
| Total | 4 | 3/4 | 4/4 | 0/4 | 9 / 3 |

O SmolVLM não produziu uma única escolha de cor concordante nas duas
ordens em 12 regiões, incluindo as quatro com concordância nominal dos
leitores. Houve nove respostas duplamente indeterminadas e três casos de
formato inválido; nenhum estado "outra cor" consolidado. Nas cinco regiões
em que ambas as leituras apontavam desconhecido, apenas três também
ficaram explicitamente indeterminadas pelo VLM. Das oito regiões sem estado aplicável, cinco eram esse desconhecido;
uma era outra cor e duas tinham discordância entre leitores. O zero de escolhas
arriscadas com estado inconclusivo não é calibração: o modelo também
não respondeu quando a cor aparente tinha concordância. Não contar
indeterminado como acerto de espécie.

Mediana de **21,884 s por inferência**, pico RSS 2.404.244 KiB (aprox.
2,29 GiB) no cloud Linux, não em um computador do Gabriel. Duas ordens
por região acrescentam tempo, e a configuração visual de resolução
original foi mantida. A [saída agregada](ACANTHURUS_BR_SMOLVLM_TRAIT_DEV_AGGREGATE.json)
não inclui imagens, rótulos individuais, respostas brutas nem coordenadas.

**Decisão:** não adotar esse VLM como leitor de atributos. Ele evitou a
escolha forçada, porém não forneceu evidência utilizável, mesmo nas poucas
regiões de referência, e acrescentou custo. Manter BioCLIP/DINO como
recuperadores de candidatos, BioCAP apenas comparador e abstenção explícita
sem alegar que cor está confirmada. Não ajustar perguntas e limiares nessa
amostra conhecida para simular melhoria. A prioridade continua material
novo documentado, grupos realmente independentes e validação prospectiva.
Nenhum treino, identificação de espécie, confiança calibrada ou medida
independente de 80% foi produzida.

Regressão: três novos testes de parsing, ordem e agregação; suíte completa
766 testes, 757 aprovados e nove opcionais ignorados (52,140 s). Uma
primeira execução da suíte com `umask 077` tornou uma pasta de teste que
deveria ser pública privada e causou uma falha de expectativa; repetimos
com a máscara normal em raiz privada, OpenCV 4.14.0 e OpenCLIP 2.32.0,
sem alterar esse teste nem a lógica de proteção.
