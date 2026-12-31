# Entrada integrada real com dois encoders e bloqueio documental de direitos

31/12/2026 UTC. **Ensaio funcional de desenvolvimento**, não classificação
validada. Complementa o [intake](SOURCE_PHOTO_UPLOAD_DEV.pt-BR.md) e o
[ensaio anterior de consulta e contexto em duas etapas](ACANTHURUS_BR_STDIN_CONTEXT_DEV_20261231.pt-BR.md).

## Problema observado e decisão

A lista de 14 referências já excluía a foto em hold, mas o leitor histórico
da galeria revalidava o formato dos 85 originais e não exigia o manifesto
de direitos na própria consulta. Inspecionar formato e integridade não é
inferência de espécie; contudo, não convém reabrir como imagem um ativo
com contradição documental de licença, e caixas históricas poderiam
reintroduzi-lo se escolhidas por engano.

Alternativas: (1) continuar confiando na versão filtrada das caixas, com
esse risco de usar um snapshot antigo; (2) remover a linha e seus vínculos
do registro, perdendo a trilha histórica e possíveis pontes de procedência;
(3) vincular o hold atual ao pin do registro no comando operacional,
verificar bytes e preservar a inspeção histórica dos ativos bloqueados,
sem reabrir seus formatos ou pixels. Escolhemos (3). A relação de exclusão
digital abrange SHA, localizador exato, grupo de duplicata declarado e
ID explícito de foto iNaturalist (tamanhos CDN reconhecidos), não todo
evento, fotógrafo ou espécie. Um alias ainda encaixotado bloqueia, não
é silenciosamente promovido. A restauração e o filtro documental também
consultam o hold antes de abrir imagens. O registro histórico mantém
os originais e fatos; a consulta que reconhece bytes exatos em hold
é recusada antes de inferência. A autoridade jurídica das declarações
não é certificada.

## Protocolo operacional fixado antes dos scores

- Restaurar os 85 originais já autorizados em duas ZIPs pinadas; registro,
  caixas e hold exatamente os do banco16. Os 14 ativos com caixas
  previamente revisadas são as únicas referências visuais. Nenhum novo
  download de fotografia. O arquivo em hold fica exclusivamente em
  custódia histórica e verificação de SHA.
- Na galeria filtrada, ordenar por SHA e identificador privado. Selecionar
  a primeira foto com origem conhecida e exclusão declarada de procedência
  que ainda deixe ao menos dois rótulos-alvo com suporte e um contraste
  *A. tractus*. A seleção não usa escores, rótulo correto, resultados de
  duplicação ou conveniência. Reaproveitar a declaração focal individual
  já existente e a caixa união dos dois leitores.
- Um segundo caso é o espelho horizontal da **mesma** foto em memória,
  ajustando a caixa para a transformação, pin novo. É controle de cópia,
  não indivíduo adicional, amostra nova ou negativo de espécie.
- Executar o CLI `source_photo_upload` com bytes por stdin, hold e demais
  pins exatos, guarda `hash_geometry` e contexto documental no mesmo
  processo. Nenhum cache de vetores; pesos congelados oficiais. Instrumentar
  as chamadas de abertura/formato e decodificação de fonte por SHA; abortar
  se qualquer identidade em hold alcançar uma dessas funções.
  Bloquear sockets durante o ensaio, verificar que nenhuma consulta ou
  recibo intermediário é gravado e publicar apenas contagens agregadas.

Script congelado antes da primeira execução:
`experiments/source_photo_upload_real_smoke.py`, SHA-256
`20150708342c0f8ae78e1614b4fa6d5cb6fc404d89f480bfb0547e6aa401926f`.
O segundo replay verificou a alteração conservadora de alias por ID de
foto, sem mudar seleção, modelo, parâmetros ou script do ensaio.

## Runtime e artefatos verificados

Cloud CPU, Python 3.12.16, PyTorch 2.6.0+cpu, torchvision 0.21.0+cpu,
OpenCLIP 2.32.0, Transformers 4.51.3, safetensors 0.5.3, NumPy 2.3.5,
Pillow 13.0.0, OpenCV 4.14.0 (wheel 4.14.0.94); CUDA ausente.
Revisões, tamanho e SHA-256 dos pesos conferidos antes de carregar:

| Encoder | Revisão | Bytes | Licença declarada |
|---|---|---:|---|
| [DINOv2-small](https://huggingface.co/facebook/dinov2-small/tree/ed25f3a31f01632728cabb09d1542f84ab7b0056) | `ed25f3a31f01632728cabb09d1542f84ab7b0056` | 88.249.960 | Apache-2.0 |
| [BioCLIP](https://huggingface.co/imageomics/bioclip/tree/ce901ab3c6a913f9e9ef94ce6d27761069f4f01c) | `ce901ab3c6a913f9e9ef94ce6d27761069f4f01c` | 598.599.013 | MIT |

Também conferidos ambos os arquivos de configuração pinados.
Sem instalação no dispositivo do usuário, sem pagamento, sem rede dentro
da inferência, sem distribuir pesos ou fotografias.

## Resultado real, repetido integralmente

| Caso | Referências após filtros | Pistas nominais distintas | Campos documentais | Decisão |
|---|---:|---:|---:|---|
| Foto focal previamente revisada | 13 | 4 (união das duas listas, inclusive controle) | 48 campos, 22 declarações de fonte | Abstenção; rejeição aberta não validada |
| Espelho da mesma foto | 0 (14 examinadas pela guarda de cópia) | 0 | 0 | Abstenção, candidato a cópia |

Na primeira consulta a guarda não sinalizou cópia entre as 13 referências
remanescentes, o que não prova independência. Na segunda identificou um
candidato por hash e geometria (união de um, não duas fotos); não é
confirmação de duplicata. Não houve listas nominais nem recuperação de
fatos candidatos nesse caso. Todos os campos documentais da primeira
consulta indicam observação visual desconhecida: o Finder não afirmou
ter visto nenhum caráter na foto.

No segundo replay, 252 verificações de formato e 58 decodificações de
ativos não bloqueados foram instrumentadas (incluem repetições das mesmas
fotos e a seleção). **Zero tentativas de verificação de formato e zero
decodificações** da única identidade digital em hold. Nenhum arquivo de
consulta ou recibo foi criado. O resultado foi exatamente igual nas duas
execuções, exceto tempo: 43,692/43,590 s para a foto e 6,196/6,207 s para
o espelho. São tempos de chamada inteira nesta máquina cloud, não
benchmark de latência dos computadores do Gabriel.

[Agregado real da segunda execução](ACANTHURUS_UPLOAD_REAL_DEV_AGGREGATE.json).
Os originais já eram conhecidos, o segundo caso é uma transformação da
primeira foto e as declarações de foco foram reaproveitadas. Não há
indicação de acurácia top-1, sensibilidade de detecção, rejeição aberta
validada, calibração de confiança, treino, teste independente ou meta
de 80% demonstrada. A implementação não promove galeria ou dados de teste.

## Reproduzir

Depois da [restauração privada](SOURCE_PHOTO_ARCHIVE_RESTORE_DEV.pt-BR.md),
instalar os artefatos oficiais no diretório privado isolado somente pelo
fluxo autorizado, com nomes `dino.safetensors`, `dino-config.json`,
`bioclip.bin`, `bioclip-config.json` e permissões 0600. Usar os pesos
e configurações exatamente pinados, extras opcionais CPU/geometry, sem
fallback. A chamada:

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src:. \
python -m experiments.source_photo_upload_real_smoke /privado/banco16 \
  docs/fish-keys/knowledge docs/fish-keys/knowledge/taxonomy-identities.json
```

A execução guarda somente o agregado; não use uma foto em hold como
consulta para reproduzir a proteção.
