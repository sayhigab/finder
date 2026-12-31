# Proposta automática de recorte focal: um detector não é um identificador

31/12/2026 UTC. O fluxo de uma foto enviada pelo usuário precisa descobrir
qual peixe examinar, sem confundir um cardume, outro peixe, o fundo ou uma
parte diagnóstica cortada. O recorte atual da galeria depende de duas
leituras humanas. Este experimento compara propostas de recorte, não
espécies, e não substitui a revisão.

## Alternativas antes de executar

- **Imagem inteira:** sem custo de detecção adicional, preserva todos os
  caracteres visíveis, mas não separa o fundo e outros animais.
- **Recorte central fixo:** 80% da largura e 80% da altura, sem modelo,
  sem ajuste às fotos; reduz as bordas, mas assume composição central.
- **Detector genérico aberto:** OWLv2 base patch16, pergunta única
  `fish`, caixa com maior logit da única classe, sem escolher limiar
  conforme o resultado. [Modelo oficial](https://huggingface.co/google/owlv2-base-patch16/tree/2a1560802f8cf3c408fec9b809d705f56a2f7146)
  declara Apache-2.0, tem pesos safetensors de 619.918.824 bytes e não
  necessita API paga. O [Grounding DINO oficial](https://github.com/IDEA-Research/GroundingDINO)
  suporta CPU e código Apache-2.0, mas seu checkpoint original Swin-T
  é oferecido em PTH; não presumimos licença/formato seguro de outro
  artefato convertido. O [YOLO-Fish](https://github.com/tamim662/Yolo-Fish)
  é especializado em peixes subaquáticos, mas o repositório declara
  GPL-3.0 e usa Darknet; não selecionamos seus pesos para este piloto
  MIT sem auditoria separada de licença e proveniência.

Selecionamos OWLv2 para confrontar os dois baselines: os pesos oficiais
têm formato não executável e hash verificável, não requerem treinamento,
e a documentação descreve detecção condicionada por texto. Isso não
prova adequação a imagens de Acanthurus, nem ausência de fotos do banco
na pré-exposição web declarada pelo modelo.

## Protocolo e resultado

O código e as regras foram definidos antes das métricas deste ensaio:
originais da galeria já revisada (14), SHA-256 da foto, registro, caixa e
hold, sem abrir pixels do hold ou aliases digitais. Mesma imagem RGB
orientada, sem alterações da regra histórica. Referência = união das duas
caixas congeladas; não é uma segmentação nem comprovação biológica.
Usamos pós-processamento oficial OWLv2 4.51.3, que escala pela maior
dimensão devido ao padding no lado direito/inferior, e cortamos a
proposta na geometria real. Uma caixa degenerada é ausência, não o
segundo candidato. Apenas agregados, nenhuma coordenada ou imagem
publicada. Não escolhemos espécie, limiar nem margem.

| Método | IoU média | IoU mediana | IoU ≥ 0,5 | Cobertura média da referência | Cobertura ≥ 90% | Área média |
|---|---:|---:|---:|---:|---:|---:|
| Inteira | 0,295 | 0,293 | 1/14 | 100% | 14/14 | 100% |
| Centro fixo | 0,419 | 0,423 | 6/14 | 96,3% | 13/14 | 64% |
| OWLv2 top-1 | 0,589 | 0,831 | 9/14 | 60,4% | 6/14 | 22,1% |

OWLv2 produziu caixa em 14/14, mas não preservou pelo menos 90% da
referência em oito casos. A maior IoU não compensa, por si só, o risco de
omitir a cauda ou outras estruturas taxonômicas. Não sabemos quais
estruturas foram omitidas, e a existência da proposta não prova que haja
um peixe. Top-1 sem limiar tenta produzir uma proposta até em imagens negativas;
não testamos falsos positivos aqui. Sem teste de cenas novas com múltiplos
peixes, negativos e anotação independente, sem aceitar ou rejeitar o
peixe automaticamente. Os 14 exemplos foram vistos antes e não são
um conjunto de teste independente; estes resultados **não são** a
acurácia de identificação.

Tempo medido no cloud CPU AMD EPYC 9V74, 4 threads, FP32,
PyTorch 2.6.0+cpu e Transformers 4.51.3: carregamento 3,73 s,
mediana por proposta (pré-processamento, inferência e pós-processamento)
7,68 s e 109,87 s nas 14 imagens. Houve execução paralela da suíte de
testes durante parte da medição; não é benchmark isolado nem medida do
computador do Gabriel. Pico de RAM não medido.

**Escolha para o Finder:** preservar a imagem integral como entrada;
não substituir a caixa de duas revisões ou usar OWLv2 para classificação.
A proposta pode ser uma ajuda opcional de interface (revisão/ajuste pelo
usuário), ainda não integrada. Próximo teste de desenvolvimento: propostas
alternativas e possibilidade de incluir a silhueta inteira em cenas com
múltiplos indivíduos, controle sem peixe e diferença de escala, com
política congelada antes de medir. Uma margem ou união de caixas não
deve ser otimizada com as 14 fotos nem apresentada como acerto científico.

## Reprodução

Instale PyTorch CPU 2.6.0, Transformers 4.51.3 e safetensors 0.5.3
em ambiente isolado. Baixe **somente** os oito arquivos listados e
pinados por SHA-256 em `experiments/source_photo_focal_proposal.py`
do commit oficial de modelo acima. O CLI exige exatamente esses arquivos,
confere todos os hashes e carrega localmente apenas safetensors, sem
executar código remoto. Não distribui pesos ou dados.

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src \
python -m experiments.source_photo_focal_proposal \
  --private-root /caminho/privado --model-dir /caminho/owlv2 \
  --usage development_only_not_independent --threads 4 \
  --registry registry16.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes boxes-rights-hold-registry16.json --boxes-sha256 "$BOXES_SHA256" \
  --holds rights-hold-registry16.json --holds-sha256 "$HOLDS_SHA256"
```

Agregados em `ACANTHURUS_BR_FOCAL_PROPOSAL_DEV_AGGREGATE.json`.
Testes sintéticos cobrem clipping horizontal/vertical, IoU vs cobertura,
alias de hold não lido e bloqueio por pin inválido.
