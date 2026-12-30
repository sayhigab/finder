# Naso — contraste metodológico em espécimes controlados

30/12/2026 UTC. Este ensaio é um complemento metodológico do gênero
Naso anteriormente aprovado: **não substitui o piloto Acanthurus da
costa brasileira** e não modifica a avaliação F1 ou qualquer split
prospectivo. Em particular, não leva imagens de espécimes para o
protocolo subaquático, não treina modelo e não cria novo teste.

## Comparação antes dos resultados

Na [aquisição inicial FDA/RSSL](NASO_STAGE1_METADATA_PREFLIGHT.pt-BR.md)
foram documentados direitos individuais, 32 vouchers distintos de uma
única colaboração, imagens laterais e rótulos nominais de 13 espécies.
Estes mesmos arquivos já tinham sido examinados e usados na bancada
[FISH_DEV_RETRIEVAL](FISH_DEV_RETRIEVAL.pt-BR.md). Restauramos as 32 fotos
originais a partir das mesmas URLs oficiais verificadas na aquisição
anterior, conferindo byte a byte os tamanhos e hashes SHA-256
(939.012 bytes no total, 32/32 correspondentes; crédito Jeff Williams/FDA).
Nenhuma nova foto foi escolhida por resultado.

O manifesto é exclusivamente de desenvolvimento exposto, uma imagem por
voucher. O recorte fixo anterior (`y=ceil(0.17*h)` até `floor(0.85*h)`,
largura integral) mantém a regra de excluir retângulos de texto
declarados. A mesma conversão de extremos inclusivos afetou cinco
retângulos (sete coordenadas de borda), sem alterar o recorte. Todos os
32 crops passaram o verificador existente antes dos scores. Manifesto
privado SHA-256 9de87e627294f1889a4ffb92709259a5a4d617ca48c55ec250b0b3e13157c789.

Comparamos no mesmo recorte predefinido DINOv2-small genérico
(revisão ed25f3a31f01632728cabb09d1542f84ab7b0056) e BioCLIP ViT-B/16
especializado em organismos (revisão ce901ab3c6a913f9e9ef94ce6d27761069f4f01c,
peso oficial SHA-256 e380384f0c30d425d8c6c40f24471f9dd497fbdfa734a89c461a94aee95f0ef4).
Os pesos/configs e o carregamento local restrito são os mesmos do
[comparador brasileiro](ACANTHURUS_BR_BIOCLIP_COMPARATOR_20261230.pt-BR.md).
Não houve prompt textual, ajuste ou treino. Usamos descritores visuais
normalizados, vizinho por cosseno e desempate pelo hash original; cada
consulta exclui o próprio voucher. Das 32 fotos, 28 de nove rótulos
tinham pelo menos outro voucher nominal na galeria de 31; os quatro
singletons permanecem como distratores, não consultas.

| Encoder congelado | Correspondências nominais internas |
|---|---:|
| DINOv2-small | 18/28 |
| BioCLIP | 14/28 |

O DINO reproduziu a contagem anterior. A execução dos dois encoders
localmente levou 20,248 s e pico de RSS 2.288.908 KiB neste cloud CPU.
O agregado completo está em `NASO_STAGE1_BIOCLIP_DEV_AGGREGATE.json`.
Estas não são taxas de identificação em campo ou acurácia independente.

## Decisão técnica

BioCLIP tinha maior contagem em foto inteira no [ensaio Acanthurus
subaquático](ACANTHURUS_BR_BIOCLIP_COMPARATOR_20261230.pt-BR.md) (11/12
versus 7/12, recorte 8/12 para ambos), mas teve menor contagem aqui
no recorte controlado de Naso. As populações, modalidades, fundos,
número de rótulos e fontes são diferentes. A comparação não isola
o efeito de gênero, modalidade ou sobreposição de pré-treino. O
resultado impede concluir que um encoder seja superior universalmente.
Manter ambos como baselines reproduzíveis; escolher o método final
somente com dados adequados, separados por autor/evento/captura e
modalidade, e avaliação independente congelada. Nenhum parent rank,
controle desconhecido, probabilidade ou acurácia científica foi validado.
