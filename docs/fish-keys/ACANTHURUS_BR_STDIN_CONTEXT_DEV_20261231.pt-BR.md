# Foto → pistas visuais → contexto taxonômico local (31/12/2026)

**Ensaio funcional de desenvolvimento, não benchmark de espécie.** O Finder
já tinha duas consultas de fotos e recuperação de fatos das fontes.
Restavam dois obstáculos concretos: o fluxo exigia copiar uma foto para a
raiz privada e calcular manualmente seu pin; e o leitor documental estrito
não reconhecia o novo bloco `copy_screen` da consulta dual. A proteção
recém-publicada estava correta no produtor, mas a saída seria rejeitada
no consumidor. Ambos foram corrigidos.

## Escolha de engenharia

Comparamos (1) manter a cópia em arquivo privado com pin anterior, que é
útil à reprodutibilidade mas adiciona etapas à consulta; (2) entrada
binária local em memória, preservando as verificações e dispensando cópia;
(3) um serviço web de upload, que neste estágio acrescentaria gestão de
processo, autenticação, dependências e retenção de arquivos sem resolver
a falta de validação independente. Escolhemos (2) como avanço reversível
e sem redirecionar o projeto para uma interface prematura.

`--query-stdin` está disponível nos dois CLIs; recebe apenas um JPEG/PNG
RGB opaco de até 32 MiB, sem persistência de foto. Os manifestos e pesos
permanecem pinados. O modo de cópia combinado é o padrão em stdin;
a entrada antiga por basename exige pin e preserva o comportamento
histórico. Não fazer fallback automático se a geometria faltar.
O contexto agora verifica estritamente a extensão de esquema opcional,
contagens de união, modo, status, motivos e flags. Aceita o v1 anterior,
mas não trata guarda desligada/ausente ou sem candidato como prova de
independência. Se a foto acionar revisão de cópia, nem pistas nem
fatos candidatos são emitidos.

## Execução real em CPU

Restauramos os 85 originais dos dois arquivos pinados, 14 referências
focais da galeria filtrada com bloqueio de direitos aplicado, sem ampliar
a coleção. Os dois casos foram escolhidos antes de avaliar saídas
pela ordem lexical do SHA: primeiro original natural revisto fora da
galeria que mantém suporte, e espelho em memória do primeiro original
na galeria. Nenhuma escolha por desempenho. Usamos os pesos oficiais
pinados de DINOv2 e BioCLIP, CPU Torch 2.6.0+cpu, Transformers 4.51.3,
safetensors 0.5.3, torchvision 0.21.0+cpu, OpenCLIP 2.32.0 e
OpenCV 4.14.0. O processo de consulta foi chamado via CLI real com
bytes pelo stdin. O contexto leu o recibo JSON privado exato e pinado,
usando ledger WoRMS e corpus já fixados; o recibo temporário foi
removido. Os dois casos preservaram o inventário de arquivos privados:
nenhuma cópia de foto foi escrita.

| Caso | Consulta DINOv2 individual | Consulta dual | Contexto documental da dual |
|---|---|---|---|
| Foto conhecida fora da galeria | 3 pistas nominais | 4 nomes nominais na união, inclusive controle | 48 campos de caráter, 22 declarações de fonte |
| Espelho de foto da galeria | bloqueio de cópia, zero pistas | bloqueio de cópia, zero pistas | zero candidatos, zero fatos |

A primeira consulta mantém 14 referências após exclusões declaradas e
não encontrou candidatos de cópia; isso não certifica independência.
A segunda gera uma correspondência por hash e geometria ao comparar
as 14 referências e por isso não carrega os encoders. O contexto
preservou o motivo nos dois casos. Nenhum dos campos de caráter declara
que o Finder observou esse caráter na imagem: são fatos de literatura,
não observações visuais. As duas respostas permanecem em `abstain`,
sem táxon identificado nem grau de confiança.

Tempos da chamada CLI de consulta (sem o leitor documental), em uma
máquina cloud CPU: individual 23,257 s (foto) e 5,380 s (espelho);
dual 31,511 s (foto) e 6,423 s (espelho). Não são benchmark do
hardware do Gabriel.
Os dois originais são de desenvolvimento previamente vistos e o espelho
é a mesma foto, portanto **não** há amostra de validação, novo treino,
acurácia de espécie, rejeição de desconhecidos validada ou meta de 80%
demonstrada. O ganho é o caminho local completo e sua proteção, não
uma melhoria presumida da classificação.

[Agregado individual](ACANTHURUS_BR_STDIN_SINGLE_DEV_AGGREGATE.json) e
[agregado dual/documental](ACANTHURUS_BR_STDIN_DUAL_CONTEXT_DEV_AGGREGATE.json).
Não contêm fotos, IDs de indivíduos, créditos, paths, nomes de arquivos
da consulta, scores nem o pin da foto.

## Reproduzir

A partir da raiz privada do banco restaurado, com os artefatos oficiais
já pinados e o ambiente CPU correspondente:

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src \
python experiments/source_photo_stdin_smoke.py \
  --private-root /caminho/privado \
  --registry registry16.json --registry-sha256 "$REGISTRY_SHA" \
  --boxes boxes-rights-hold-registry16.json --boxes-sha256 "$BOXES_SHA" \
  --holds rights-hold-registry16.json --holds-sha256 "$HOLDS_SHA" \
  --backbone dino.safetensors --backbone-config dino-config.json \
  --bioclip-weights bioclip.bin --bioclip-config bioclip-config.json \
  --knowledge docs/fish-keys/knowledge \
  --species-ledger docs/fish-keys/knowledge/taxonomy-identities.json \
  --ledger-sha256 "$LEDGER_SHA" --corpus-sha256 "$CORPUS_SHA"
```

Omitir as seis opções de BioCLIP e contexto para reproduzir somente a
consulta individual. Use pins independentes já verificados; verificar
os hashes dos pesos antes de carregar. Consulte os guias
[SOURCE_PHOTO_QUERY_DEV.pt-BR.md](SOURCE_PHOTO_QUERY_DEV.pt-BR.md),
[SOURCE_PHOTO_DUAL_QUERY_DEV.pt-BR.md](SOURCE_PHOTO_DUAL_QUERY_DEV.pt-BR.md)
e [SOURCE_PHOTO_CANDIDATE_CONTEXT.pt-BR.md](SOURCE_PHOTO_CANDIDATE_CONTEXT.pt-BR.md).
