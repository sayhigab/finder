# BioCLIP 2: comparação de escala do encoder no banco Acanthurus

31/12/2026 UTC. A questão é se o encoder especializado maior
justifica a despesa de RAM e CPU, inclusive na confusão entre
*A. bahianus* e *A. tractus*. Não é teste científico de identificação.

## Alternativas consideradas antes de pontuar

- DINOv2-small e BioCLIP original já pinados, com comparação
  [de três encoders](ACANTHURUS_BR_BIOCAP_COMPARE_DEV_20261231.pt-BR.md).
  DINO é leve, BioCAP foi testado anteriormente, nenhum resolve o
  gargalo de validação.
- [DINOv2-base](https://huggingface.co/facebook/dinov2-base):
  pesos safetensors oficiais 346.345.912 bytes, Apache-2.0,
  processamento visual genérico. Alternativa de custo intermediário,
  mas sem supervisão explícita de nomes taxonômicos.
- [BioCLIP 2](https://huggingface.co/imageomics/bioclip-2): ViT-L/14,
  TreeOfLife-200M e hierarquia taxonômica, MIT segundo cartão oficial.
  [Ecossistema](https://imageomics.org/bioclip-ecosystem/pages/models.html)
  declara cerca de 428M parâmetros, 1,7 GB FP32 e 155 GFLOPs/imagem.
  BioCLIP 2.5 Huge requer ~3,94 GB de pesos FP32 e 325 GFLOPs/imagem,
  menos interessante para CPU. Não o baixamos.

Escolha: medir BioCLIP 2, como candidato especializado de escala
intermediária. O [cartão](https://huggingface.co/imageomics/bioclip-2)
relata ganhos gerais do autor sobre BioCLIP; FishNet mede tarefas
de atributos/habitat e não identificação dessas espécies. Não assumir
que o ganho publicado seja transferível. A exposição de fotos do
banco a TreeOfLife-200M e LAION não pode ser excluída.

## Protocolo congelado

- Mesmas 14 caixas anteriormente revisadas em 85 originais,
  reserva digital excluída **antes de ler pixels**, confirmação dos
  hashes e crop real, mesmas 12 consultas suportadas e 156 pares
  quando verificados. Exclusão do componente transitivo de origem
  por consulta, sem ajustar seleção em função de scores.
- Comparar DINOv2/BioCLIP original do cache anteriormente pinado
  (não reexecutados), com BioCLIP 2 efetivamente executado, CPU
  FP32 uma thread; foto inteira e recorte revisado separados.
  Vizinhança por cosseno e centroide médio de classe normalizado,
  com desempates fixos. Contar coincidências nominais agregadas por
  nome da fonte e erros nominais B→T explícitos. Não escolher
  pesos, limiar, treinamento ou conjunto por desempenho.
- [Revisão fixa BioCLIP 2](https://huggingface.co/imageomics/bioclip-2/tree/2957b322090f9cb17ae72c71981c7218a28d81e0):
  pesos safetensors 1.710.517.724 bytes, SHA-256
  b7b2bf6fbc95799e42630e394cf95803892ab447c1a8ab629dbc82fbeaf7dfef;
  config SHA-256 1bf947e96e943fe50efd5c3e26c37f843a2fa3c358967719a68c8a6d17ce68c8.
  Usar apenas bytes pinados, OpenCLIP 2.32.0, CPU torch 2.6.0,
  safetensors 0.5.3; construção local do modelo, state dict estrito,
  sem código remoto, pickle ou acesso à rede durante inferência.
  Hash em streaming e mmap safetensors do mesmo descritor de arquivo
  validado; 446 tensores FP32 / 427.616.513 elementos conforme
  cabeçalho pinado. Sem alocação de uma segunda cópia integral em bytes.
- Preprocess conforme configuração oficial: 224, bicubic,
  resize shortest e crop central do OpenCLIP; importante não
  confundir com letterbox do DINO nem com o recorte humano anterior.
  Vetor normalizado 768 dimensões. Registrar memória RSS máxima
  do processo cloud Linux, carregamento incluindo verificação e
  tempos por vista (transformação e inferência). Não comparar
  literalmente o tempo atual com baselines recuperados do cache,
  que não foram medidos neste ciclo.

Esta é uma comparação de desenvolvimento pequena e previamente
vista, sem identidade de espécie confirmada independentemente.
Não há classificador treinado, identificação ou confiança emitida.
Nenhum dado individual, vetor ou peso publicado.

Resultados somente após execução real.

## Resultado real

[Agregado](ACANTHURUS_BR_BIOCLIP2_COMPARE_DEV_AGGREGATE.json).
Foram 28 vistas de 14 originais revisados, 12 consultas suportadas
com 156 pares permitidos, um registro reservado excluído. O state
dict completo continha 446 tensores FP32 finitos (427.616.513 elementos)
e carregou estritamente. As contagens das referências DINO/BioCLIP
recuperadas do cache reproduziram o ensaio anterior. Incluímos BioCAP
na tabela somente como resultado previamente publicado sob a mesma
regra de componentes.

| Método/vista (12 consultas) | DINOv2-small | BioCLIP | BioCAP anterior | BioCLIP 2 |
|---|---:|---:|---:|---:|
| 1NN inteira | 10 | 10 | 9 | 10 |
| 1NN recorte | 9 | 7 | 8 | 9 |
| Centroide inteira | 8 | 9 | 9 | 9 |
| Centroide recorte | 9 | 8 | 8 | 9 |

BioCLIP 2 coincidiu com os quatro rótulos nominais C e os cinco D em
ambas as vistas/métodos. Entretanto:

| Comparação específica B (3 consultas) | DINOv2 | BioCLIP original | BioCLIP 2 |
|---|---:|---:|---:|
| 1NN inteira: coincidências B | 2 | 2 | 1 |
| 1NN inteira: vizinho nominal T | 1 | 0 | 2 |
| 1NN recorte: coincidências B | 0 | 1 | 0 |
| 1NN recorte: vizinho nominal T | 2 | 0 | 2 |
| Centroide inteira: coincidências B | 0 | 0 | 0 |
| Centroide recorte: coincidências B | 0 | 1 | 0 |

Não contar os demais erros como T por suposição. Em BioCLIP 2,
os centroides deram vizinho nominal T em 3/3 consultas B nas
duas vistas. A distância nominal não determina identidade e a
amostra não foi separada do desenvolvimento.

### Custo medido

- Carregamento completo com hash streaming: 9,04 s.
- 28 vistas CPU FP32, uma thread: 53,32 s, mediana 1,887 s
  por vista incluindo transformação e inferência, não leitura do
  arquivo original.
- Pico RSS de todo o processo Linux 3.802.040 KiB (~3,63 GiB).
  Não é VRAM, nem RAM incremental de um único encoder isolado.
  Os dois computadores do usuário ainda não foram medidos.
- Os 1,71 GB de pesos são cerca de 19,4 vezes o tamanho dos pesos
  DINOv2-small e 2,86 vezes os do BioCLIP original. Não comparar
  velocidade diretamente com os baselines mantidos em cache.

**Decisão:** não substituir o baseline leve por BioCLIP 2.
Na amostra, o ganho nominal total não superou DINOv2 e a confusão
importante B/T permaneceu. Isso não demonstra que o encoder maior
seja inferior em geral; mostra que maior escala, sem dados próprios
suficientes e diagnóstico observável, não resolveu o nosso
gargalo particular. Não baixar automaticamente BioCLIP 2.5 Huge
como próximo passo, nem combinar scores retrospectivamente.
Priorizar dados de B com identidade/procedência, inspeção da
margem caudal/dorsal com condição de captura e validação
prospectiva separada. O fluxo continua em abstenção, nenhuma
confiança ou identificação emitida.
