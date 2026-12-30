# Interface offline experimental F1 — DINOv2 congelado e cabeça própria Finder

**Pré-requisito de engenharia, não treinamento nem resultado científico.** A interface inspeciona a ordem bruta de alvos F1 usando uma cabeça numérica local e um encoder de visão genérico congelado. Retorna sempre abstenção, inclusive com scores elevados. Não implementa gate de aceitação de espécie, validação de modalidade, treino, calibração, detecção de desconhecidos, localizador ou identificação por rank. Não altera os pisos do [F1](NASO_FIELD_ONLY_PROTOCOL.pt-BR.md) e não libera transferência quantitativa controlado→campo do [protocolo original](NASO_PILOT_PROTOCOL.pt-BR.md). O plano permanece prospectivo e nenhuma classe real está fechada aqui.

## Encoder fixado, direitos e execução

- Modelo genérico sem registers [facebook/dinov2-small, revisão ed25f3a31f01632728cabb09d1542f84ab7b0056](https://huggingface.co/facebook/dinov2-small/tree/ed25f3a31f01632728cabb09d1542f84ab7b0056), **model.safetensors**, 88.249.960 bytes, 22.056.576 parâmetros FP32, SHA-256 LFS oficial `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1` ([metadados da API](https://huggingface.co/api/models/facebook/dinov2-small?blobs=true)). O arquivo não está no repositório, nem é adquirido pelo programa. O hash publicado foi consultado documentalmente, não recalculado em um download nesta etapa; a interface exige tamanho e hash exatos no momento do uso local.
- [Config oficial fixado](https://huggingface.co/facebook/dinov2-small/blob/ed25f3a31f01632728cabb09d1542f84ab7b0056/config.json): a interface exige o objeto JSON exato (arquitetura Dinov2Model, 384 dimensões, patch 14, 12 blocos, 6 heads, QKV bias, GELU, não SwiGLU, image_size 518 para a grade posicional aprendida). A entrada de inferência é 224; a implementação interpola as posições como no DINOv2. Não aceitar chaves extras, versões diferentes, `auto_map`, arquitetura escolhida pelo arquivo ou código remoto. Usar construtor embutido Dinov2Config/Dinov2Model com constantes fixas e carregar somente bytes locais safetensors após verificação. Exigir tensor CPU FP32 finito, contagem de parâmetros, state dict estrito, eval e gradientes desligados; extrair CLS de 257 tokens por imagem (1 + 16×16) como vetor de 384. Não usar from_pretrained, torch.load, pickle, URL loader ou sincronização de cache.
- [Meta README, licença](https://github.com/facebookresearch/dinov2/blob/main/README.md#license) declara Apache-2.0 para código e pesos DINOv2; não confundir este modelo genérico com XRay/Cell-DINO. [Escolha documental](NASO_F1_BACKBONE_DECISION.pt-BR.md) registra a licença, hash, pré-treino LVD-142M e risco de exposição de fotos públicas. Não redistribuir automaticamente pesos, modelo ONNX que os incorpora ou imagens. O código Finder mantém a própria licença; cumprir termos e avisos dos artefatos de terceiros se publicação futura for autorizada.
- Extra opcional `naso-field` no projeto: PyTorch CPU, Transformers e safetensors. Não há dependência automática nova para os comandos base nem tentativa de instalação durante execução. A CPU FP32 é a única rota desta interface; não assumir aceleração RX550/Iris Xe. As versões efetivas e desempenho precisam de teste na máquina autorizada; não há benchmark de RAM, latência ou acurácia.
- Preprocessamento `finder-naso-letterbox-rgb-224-v1`: arquivo local JPEG/PNG RGB opaco de quadro único, até 32 MiB e 40 milhões de pixels, integridade de abertura, orientação EXIF válida 1–8, RGB, resize bicúbico proporcional ao maior lado 224, padding central com RGB (124,116,104); normalização mean (0,485;0,456;0,406), std (0,229;0,224;0,225), tensor NCHW CPU FP32. Nenhum recorte de cauda/nadadeiras, metadado EXIF ou localização como entrada. Padding não prova que os caracteres ficaram observáveis. Não suporta outros formatos, animações ou modos não RGB. Transparência RGBA/LA/tRNS é bloqueada, não descartada para revelar RGB oculto. Metadados/avisos inválidos falham sem expor conteúdo privado. Esta restrição preserva o preprocessamento geométrico e o identificador PREPROCESS dos RGB opacos já aceitos; entradas não opacas anteriormente convertidas não são compatíveis e não devem ser reutilizadas como features. Não certifica domínio subaquático.

## Contrato da cabeça numérica não validada

A cabeça é um arquivo JSON local ≤512.000 bytes. Exigir digest SHA-256 externo da versão esperada antes de parse; a assinatura não é digital, apenas integridade de conteúdo. Rejeitar chaves duplicadas, valores não finitos ou campos adicionais. Usar chaves exatas:

| Campo | Valor/shape |
|---|---|
| `schema` | `finder-naso-field-head-v1` |
| `protocol` | `naso_field_v1` |
| `taxonomy_snapshot` | `2026-12-29` |
| `plan_sha256`, `rationale_sha256` | hashes das versões exatas de plano/justificativa privados do F1, com schema original verificado; não aceitar outro plano |
| `backbone`, `backbone_revision`, `backbone_sha256` | valores oficiais fixados acima |
| `feature_dimension` | inteiro 384 |
| `preprocess` | `finder-naso-letterbox-rgb-224-v1` |
| `labels` | 3–4 objetos com exatamente `aphia_id` (inteiro) e `accepted_name` (nome WoRMS), em ordem crescente de AphiaID, conjunto exato do plano F1 |
| `status` | somente `unvalidated_training_only` |
| `threshold` | somente `null` |
| `mean`, `scale` | arrays de 384 números cada |
| `coef`, `intercept` | matriz C×384 e vetor C respectivamente, ordem dos labels |

Candidatos originais (não classe fechada): *Naso lituratus* (219665), *N. unicornis* (219668), *N. brevirostris* (219671), *N. vlamingii* (219672). Qualquer outra espécie, nome, quantidade, ordem ou omissão não conforme o plano/justificativa é rejeitada. Vetores aceitam somente números JSON reais finitos (não strings/bools); módulo máximo 1e12 e escala ≥1e-12. O cálculo é `coef @ ((feature - mean) / scale) + intercept` em float64 para a pequena cabeça numérica, depois de encoder FP32. Retorna ranking estável restrito às classes, com `raw_logit`; não normaliza em softmax e não define probabilidade calibrada. A saída tem status abstain e campos scientific_name, aphia_id, identification_rank e threshold nulos; flags de validação científica, modalidade, anatomia e transferência são falsas. Não há campo que aceite “validated”, limiar ou declaração de acurácia; um mecanismo independente e futuramente validado seria necessário para aceitar qualquer identificação.

## CLI local (quando houver artefatos autorizados)

```bash
finder-audit naso-field-head --plan private/field-plan.json --rationale private/field-rationale.json --head private/field-head.json --head-sha256 SHA256_EXATO_DA_CABECA --backbone private/model.safetensors --backbone-config private/config.json --image private/foto.jpg --top-k 3
```

A variante `python -m finder_audit.naso_field_head` oferece os mesmos argumentos. Saída JSON local no stdout; nenhum arquivo de mídia, caminho privado, identidade, localização ou justificativa é impresso. O digest da cabeça e os hashes de plano/justificativa identificam bytes, não certificam verdade científica ou autoria. Dados, pesos ou artefatos reais não foram criados nesta etapa. Se faltar configuração, pesos fixados, digest/registro coerente ou dependência opcional instalada, falha explícita antes de inferir; não baixa ou instala nada. A chamada depende do usuário/operador preparar as entradas legitimamente. Não execute sobre material não auditado.

## Verificação e condições de avanço

Testes unitários sintéticos verificam contrato numérico (inclusive status/limiar, rótulos e integridade), entrada de imagem artificial e preprocessamento, falhas de arquivo/config/peso antes de runtime, ausência de dependência opcional e CLI. Não são teste de classificação de peixes e não reportam acurácia. A carga de pesos reais e a execução do encoder não foram testadas neste ambiente sem PyTorch/Transformers/safetensors e sem aquisição de pesos. A checagem futura do estado real e paridade de implementação CPU permanece obrigatória.

Somente depois de gate F1 independente, revisão de direitos, grupos, rótulos, pixels e quase duplicatas, congelar splits e classe, ajustar a cabeça usando treino apenas; calibração e teste ficam separados. Separar desconhecidos, avaliar pares de quadro/peixe/fundo, priorizar teste com captura posterior a 2024 (não upload recente) para reduzir contaminação de pré-treino. Nenhum teste qualitativo existente ou hash autoriza gerar resultado científico. **Neste contrato o Finder não identifica espécies.**
