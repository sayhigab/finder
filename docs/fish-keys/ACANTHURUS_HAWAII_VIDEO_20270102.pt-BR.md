# Vídeo científico de congener externo: MP4 recuperado e abstenção preservada

02/01/2027 UTC. **Desenvolvimento documental, não validação científica.** A busca por suplemento de artigo procurou um caso de peixe visualmente próximo, porém de espécie não incluída na galeria brasileira; não substitui as três espécies do piloto. O novo arquivo revelou uma falha concreta no leitor de MP4 antes da comparação visual. Corrigimos a leitura, preservando as restrições de procedência, antes de rodar o encoder.

## Escolha da fonte e direitos

1. [Luenenborg et al. 2026, DOI 10.1093/iob/obag056](https://doi.org/10.1093/iob/obag056), experimento com 192 mordidas, inclui vídeos reaproveitados de um trabalho de 2025; *A. coeruleus* um indivíduo (10 sequências), *A. chirurgus* dois (média 6,5), ausência de evidência de *bahianus*. Aquário, não campo brasileiro, e as sequências não são novos indivíduos. APIs dos projetos Figshare [275940](https://figshare.com/projects/Functional_distinctions_in_feeding_behavior_of_two_herbivorous_reef_fish_lineages/275940) e 241640 retornaram 403; nenhuma tentativa de contornar. Páginas PMC encontradas apresentaram desafio de acesso. Sem pixels ou arquivos desses projetos.
2. [Fisher et al. 2018, DOI 10.1371/journal.pone.0209234](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0209234), clipes de *A. dussumieri* e agregação de *A. lineatus* com outro peixe predador; CC BY 4.0. Os tamanhos declarados dos dois MP4 são 59.944.078 e 52.095.020 bytes; ambos excedem o limite de triagem e não foram armazenados nem decodificados. Legendas de interação, não rótulo de cada indivíduo.
3. **Escolhido:** [Peyton, Valentino e Maruska 2014, DOI 10.1371/journal.pone.0109007](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0109007), vídeo de herbivoria experimental em recife no Havaí e figura com os dois peixes explicitamente marcados. O artigo declara [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) e disponibiliza seus dados nos suplementos; a seção de contribuições atribui experimento e execução aos autores, sem crédito externo específico na figura ou clipe. Figura e vídeo foram obtidos das opções oficiais do editor, não de espelho. Não há ficha de espécime, genética ou vínculo BR, nem afirmação de que todos os peixes no quadro pertençam à espécie da legenda.

| Material de Peyton et al. | Bytes verificados | SHA-256 |
|---|---:|---|
| [Figura 3, TIFF original](https://doi.org/10.1371/journal.pone.0109007.g003) | 1.364.982 | `35b66718024b33c1ca4bb0f717d88825adb9beefa9e21e9a75e11a848156a926` |
| [Movie S1, MP4 original](https://doi.org/10.1371/journal.pone.0109007.s001) | 9.738.594 | `5cf9eae66b7efc4d77fb00324f4829de4385c2dadb9a19771d53705301d8106e` |

A figura 764×1714 tem painel A com *A. nigrofuscus* parcialmente oculto, texto do nome abreviado, outro peixe identificado como *Stegastes marginatus* e seta da corda usada no ensaio; painel B tem dois exemplares rotulados *S. marginatus* e painel C é gráfico. Não usar o recorte rotulado como imagem de peixe para identificação. A legenda do vídeo relaciona o cirurgião à esquerda e o peixe donzela à direita; esse contexto é melhor que um nome genérico de arquivo, mas não confirma cada peixe em todos os instantes. Mantemos figura e vídeo conservadoramente vinculados ao mesmo estudo, sem afirmar que sejam a mesma captura ou duas capturas independentes. Créditos aos autores; todas as prévias, quadros, recortes e hashes de galeria permaneceram privados. Áudio e streams de dados não foram usados.

## Conserto do leitor

O MP4 é 640×480, MPEG-4, 597 quadros, 19,919900 s, 30000/1001 fps; a estrutura de topo é `ftyp` (24 bytes), `mdat` (9.722.691 bytes) e `moov` final (15.879 bytes). A política anterior `pipe:0` não tem acesso aleatório: com FFmpeg 7.1.6, a execução falha (`partial file`, saída 183, sem quadros válidos). A alternativa de entregar o caminho original ao decodificador lê os 597 quadros, mas reabre uma fonte alterável e oferece protocolos mais amplos. Escolhemos passar **uma cópia temporária privada dos bytes já verificados**, por descritor seekable `fd:`, sem caminho original, com protocolos `fd,pipe` e `-xerror`. O mesmo descritor é reposicionado a zero antes dos dois decodes. Nenhum áudio. O arquivo temporário é fechado/removido mesmo em erro. Requer FFmpeg com suporte ao protocolo `fd`; não medimos em Windows. Falhar fechado, não cair silenciosamente no caminho externo.

A leitura direta (comparação apenas neste arquivo público pinado) e a leitura por `fd:` produziram as mesmas 597 linhas de hashes de quadros (arquivo completo SHA `2a4a6c07ec15596112cabb79c7eb588e6cb8b404d4bab2055bb633358321a5b2`) e os mesmos bytes RGB reduzidos, SHA `65fd77fc32481be7126e56f181e01c631f96d4c233f0026d43e75dfe68f565ef`. As duas modalidades de um MP4 sintético com mídia idêntica e `moov` antes/depois dela deram o mesmo resultado agregado (10/10 quadros). Teste separado altera o caminho original após o primeiro decode e comprova que o segundo ainda usa os bytes originais pinados, sem acesso ao caminho ou protocolo remoto. Um WebM sintético de 10 quadros também produziu hashes de quadros e bytes RGB idênticos entre pipe anterior e descritor novo. A semântica do agregado não muda.

| Amostragem | Quadros únicos em bytes decodificados | Pares candidatos (pHash OU dHash) / pares possíveis | Grupos de clipe |
|---|---:|---:|---:|
| Todos | 597 | 161.098 / 177.906 | 1 |
| 1 Hz | 20 | 177 / 190 | 1 |
| Instantes fixos disponíveis 2, 7, 12, 17 s | 4 | 6 / 6 | 1 |

Todos os 596 pares adjacentes dispararam ambos os hashes. Isso mede redundância de cenário, não identidade individual. O resultado agregado é [este JSON](ACANTHURUS_HAWAII_VIDEO_REDUNDANCY_DEV_AGGREGATE.json), SHA `32b2015a326cadae31af5bbc4315373ec3727b1419afb249214bd69bb835224d`.

## Comparação de representações antes de qualquer promoção

[Plano congelado](ACANTHURUS_HAWAII_VIDEO_DEV_PLAN.txt) antes dos scores: um único leitor sequencial (não revisão independente) inspecionou os quatro instantes previstos pelo método existente. Em 2 s, o peixe claro está quase oculto; em 7 s e 12 s, é frontal/oblíquo forte e parcialmente oculto; em 17 s aparece lateral, contorno de cabeça e cauda mais discernível, outro peixe separado à direita e corda experimental próxima à borda ventral. Não há marca de texto no quadro, mas o contexto experimental permanece. Escolheu-se apenas este instante, antes de inferência, com caixa 216×115 obtida de coordenadas normalizadas previamente fixadas. Não é autorização para galeria; uma segunda leitura independente não foi realizada. A identidade nominal de *A. nigrofuscus* é da legenda publicada, não reidentificação pelo Finder.

O replay reutilizou bank16 (85 registros, 14 referências existentes, 8 naturais estritas, um hold excluído sem abrir pixels). Não encontrou correspondência de SHA, DOI ou autor no registro, nem candidato pelo hash/geométrico em três telas limitadas à galeria (14 pares cada). A ausência de candidatos não certifica independência, origem individual ou não exposição no pré-treino. A triagem não é o gate completo de upload. DINOv2-S/14 Apache-2.0, revisão `ed25f3a31f01632728cabb09d1542f84ab7b0056`, peso SHA `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`; mesma representação 224 e cosine do motor. CPU cloud, torch 2.6.0+cpu, torchvision 0.21.0+cpu, transformers 4.48.3, safetensors 0.5.3, OpenCV 4.13.0. Sem BioCLIP nesta experiência. As seis combinações de representação/galeria retornaram o mesmo nominal em primeiro lugar: **A. tractus**, outra espécie também fora do trio brasileiro, diferente da identidade nominal publicada. O ordenamento inferior variou.

| Galeria | Imagem inteira | Recorte | Fusão 50/50 |
|---|---|---|---|
| Mista (14) | *tractus* | *tractus* | *tractus* |
| Natural estrita (8) | *tractus* | *tractus* | *tractus* |

O resultado não autoriza chamar esse peixe de *A. tractus* nem aceitar o controle como identificação final. O motor do replay declara `abstain`, sem espécie, confiança ou limiar; a aceitação de desconhecidos ainda não foi calibrada. O caso fornece evidência operacional de que consenso de enquadramento e de galeria não basta, mesmo com o foco mais claro. A figura marcada não foi ranqueada; nenhum treinamento ou seleção por score, nenhum novo grupo brasileiro elegível, nenhuma métrica de 80%.

[Agregado](ACANTHURUS_HAWAII_CONGENER_DEV_AGGREGATE.json), SHA `2f5ea3edf2fcd678afa13e49fd9b21ae5fa93ac311075508cb53282334fb50d9`. Duas execuções completas produziram JSON byte-idêntico de preflight e replay DINOv2, com os hashes indicados. Os resultados são reproduzíveis a partir do MP4 oficial e arquivos privados pinados; nenhuma imagem ou vetor novo foi publicado.

```sh
PYTHONPATH=src python -m finder_audit.video_frame_preflight \
  --video /privado/hawaii-s1.mp4 \
  --sha256 5cf9eae66b7efc4d77fb00324f4829de4385c2dadb9a19771d53705301d8106e
PYTHONPATH=src:. HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  python -m experiments.acanthurus_hawaii_video_dev \
  /privado/hawaii-s1.mp4 /privado/bank16 \
  docs/fish-keys/ACANTHURUS_HAWAII_VIDEO_DEV_PLAN.txt /privado/dino-runtime
```
