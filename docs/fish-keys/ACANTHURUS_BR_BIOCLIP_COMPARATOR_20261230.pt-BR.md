# Comparação de encoder especializado em biodiversidade — 2026-12-30

A alternativa ao encoder genérico é usar uma rede já pré-treinada
em organismos. O [BioCLIP](https://huggingface.co/imageomics/bioclip)
usa imagens e taxonomia do TreeOfLife-10M, com arquitetura ViT-B/16.
É um candidato por mérito técnico (não uma garantia de separar espécies).
O modelo original completo tem 598.599.013 bytes, maior que os
88.249.960 bytes do DINOv2-small usado anteriormente. O [BioCLIP 2](https://huggingface.co/imageomics/bioclip-2)
oferece pesos safetensors oficiais, mas o arquivo tem 1.710.517.724 bytes,
mais pesado; não foi executado aqui. A licença publicada dos modelos é MIT.

## Comparação controlada de desenvolvimento

Usamos exatamente a galeria já congelada de 13 fotos (12 alvos
nominais, um controle), o mesmo manifesto e as mesmas exclusões de
evento/crédito. Sem ajuste dos pesos, sem prompt textual, sem treinamento:
comparamos somente vetores visuais normalizados e o vizinho de maior
cosseno, para foto inteira e recorte focal, usando o pré-processamento
oficial de cada modelo.

O artefato original BioCLIP [revisão ce901ab](https://huggingface.co/imageomics/bioclip/tree/ce901ab3c6a913f9e9ef94ce6d27761069f4f01c)
foi baixado e verificado com o SHA-256 do LFS oficial:
e380384f0c30d425d8c6c40f24471f9dd497fbdfa734a89c461a94aee95f0ef4.
Configuração SHA-256 86d418d7046fa9212ab70eb7cb3deeef02be46f39d7948bad5dc7649f8277208.
O checkpoint oficial está em formato PyTorch bin (não safetensors).
Executamos a inspeção estática de globais não permitidos (lista vazia)
e o carregamento restrito `torch.load(weights_only=True, mmap=True)`
em PyTorch 2.6.0 CPU, sem fallback permissivo; 302 entradas tensoriais
e carregamento estrito do state dict no OpenCLIP 2.32.0. O modelo foi
construído com a configuração oficial, sem downloads durante a
inferência. A rede e os dados são locais durante a execução experimental.
Não sugerimos baixar/passar checkpoints arbitrários a esse utilitário.

| Encoder congelado | Foto inteira | Recorte focal |
|---|---:|---:|
| DINOv2-small | 7/12 | 8/12 |
| BioCLIP ViT-B/16 | 11/12 | 8/12 |

As tabelas são **contagens nominais internas de desenvolvimento**, e não
acurácia, desempenho em peixes reais desconhecidos ou evidência
científica independente. O BioCLIP foi pré-treinado com grandes
repositórios públicos de biodiversidade (incluindo iNaturalist).
Não sabemos a sobreposição de seus dados de treino com as fotos
históricas já vistas. A vantagem na foto inteira pode refletir dados,
arquitetura, pré-processamento ou exposição prévia; a comparação não
isola esses efeitos. A igualdade nos recortes tampouco demonstra
qualquer conclusão sobre todos os peixes.

Em uma execução de desenvolvimento em CPU de nuvem, uma thread:
mediana 0,426 s por imagem, carregamento 1,083 s e pico de RSS
1.618.420 KiB (inclui runtime e modelo textual carregado, embora sem
inferência textual). Não são números medidos no computador de Gabriel.
O artefato do modelo ocupa cerca de 6,8× os bytes de DINOv2-small.
A decisão razoável é manter DINO como baseline leve e testar BioCLIP
como comparador de interesse, com fotos de aquisição posterior à
publicação do checkpoint e separação de autores/eventos, dados
prospectivos nunca usados para escolher métodos, controles semelhantes
e sem ajuste de critérios após pontuar. Não adotamos automaticamente
o encoder só porque superou a contagem neste experimento.

Resultado agregado: ACANTHURUS_BR_BIOCLIP_DEV_AGGREGATE.json. Nenhum
dado privado, foto, score por foto, pesos de modelo ou código de
carregamento não auditado é publicado neste commit.

### Reprodução pelo CLI integrado

O comando reutilizável `finder_audit.source_photo_bioclip`, descrito em
[SOURCE_PHOTO_BIOCLIP_DEV.pt-BR.md](SOURCE_PHOTO_BIOCLIP_DEV.pt-BR.md), foi
executado pelo responsável sobre exatamente os mesmos originais, manifesto e
pesos fixados, com ambos os modelos em sequência no mesmo processo offline.
O resultado reproduziu as quatro contagens anteriores (11/12, 8/12 para
BioCLIP; 7/12, 8/12 para DINOv2), incluindo 12 consultas suportadas e um
controle na galeria. Duração total de 33,396 s no cloud CPU; não é desempenho
medido no hardware do usuário. O JSON de replay agregado está em
ACANTHURUS_BR_BIOCLIP_REPLAY_DEV_AGGREGATE.json. Não se trata de nova
amostra, independência, calibração ou validação; comprova apenas a
reprodutibilidade operacional da comparação pelo CLI.
