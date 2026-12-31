# Novas fotos e desafio após a publicação do BioCLIP

31/12/2026 UTC. A escolha de dois encoders complementares exige
testá-los em fotos que ainda não foram usadas nas comparações
anteriores. Entretanto, não se confunde uma foto nova para a
galeria, ou uma data declarada posterior ao checkpoint, com teste
científico independente.

## Mais referências de controle

Em uma página ainda não consultada (página 2 de 100 registros,
observações desde 2025) da API oficial iNaturalist, *A. tractus*
teve 198 observações mundiais no total, das quais 98 na segunda página,
97 com rótulo comunitário exato e zero desacordo. Selecionamos cinco
ativos individualmente CC BY, de contribuidores novos à base, por
concordâncias, resolução e data antes de qualquer score. As cinco
fotos originais foram adquiridas e examinadas por dois leitores cegos
quanto ao rótulo. Duas não tinham focal inequívoco, uma dessas com
timestamp embutido; duas tinham qualidade insuficiente (uma com
discordância de caixa); apenas uma passou o perfil focal completo,
apesar de contraste limitado. O novo controle equivale a uma referência
documental de desenvolvimento, não confirmação de indivíduo nem
independência. A caixa e o registro foram congelados em
SHA-256 2816f353f8d5dce3da8ad8b9f4c713c7df801911f42b594212f9ec4d3adde007 e
9ece3abbdd0a73c1a0d7b149cfc66e5addb61b43432d9541b69b9d08b1ee8e78.
A galeria ampliada tem 14 referências (4 B/5 C/3 D/2 T).

O novo controle teve ambas regiões anatômicas geometricamente
delimitadas pelas duas leituras; a cor permanece incerta pelo baixo
contraste. Mantivemos as caixas anteriores e acrescentamos apenas a nova,
sem alterar o protocolo regional. O subconjunto comparável agora contém
seis fotos-alvo e um distrator. Dos cinco alvos apoiados por vizinhança
nominal e contraste, as contagens ficaram em 3/5 para DINO focal, 5/5
para regiões de cauda/dorsal, 2/5 para híbrido. O controle participou como
contraste, não como consulta. O conjunto continua diminuto, com rótulos
de consultáveis de apenas dois táxons; não valida a separação B/T,
rejeição de desconhecidos ou a escolha de um encoder. O
[agregado](ACANTHURUS_BR_ADDITIONAL_CONTROL_REGION_DEV_AGGREGATE.json)
não contém fotos ou IDs individuais.

## Desafio de desenvolvimento após a data do modelo

A [publicação dos pesos BioCLIP originais](https://huggingface.co/imageomics/bioclip/commit/a14378a4117a27bb592ce902ee9158361654ac2d)
data de 28/11/2023, com hash oficial já conferido. Selecionar registros
com datas de observação após essa publicação reduz risco de exposição
a esse checkpoint; não prova a data real da tomada nem ausência de
imagens reutilizadas. O protocolo científico prospectivo e os pisos
de captura, autor e coorte não mudaram.

Consulta aos registros mundiais *bahianus* CC BY/CC0 declarados,
não cativos, após 28/11/2023: dez observações, nove research grade com
rótulo comunitário exato, uma needs_id com comunidade não confirmada.
Os nove research grade correspondem a quatro contribuidores já conhecidos,
não a novos autores independentes. Para C/D exigimos Brasil e a mesma
janela de datas (24/32 observações nominais respectivamente). A regra
predefinida procurou nominal exato com licença CC BY da foto,
sem conflito, novo ID de foto/observação, data conhecida, excluiu
contribuidores da galeria e eventos contribuidor-dia já declarados.
Priorizou contribuidores novos, concordâncias e resolução, e reservou
um B, dois C e dois D se disponível; nenhuma escolha por performance.

A seleção resultou em quatro novas fotografias originais, todas de
contribuidores já conhecidos na base mas não integrantes da galeria:
um B (2025), um C (2026) e dois D (2024 e 2026). Não houve segundo C
de autor distinto elegível na regra. O plano de seleção foi congelado
antes de adquirir as fotos ou executar os encoders (SHA-256
fbbdbf0c63af7d7ac44a61cd087b30c3a018ba2e8dbe385bd10dbb7fddec66e3).
As quatro ficam segregadas da galeria, incluindo as excluídas.
Após conferir hashes, examinamos 54/56 imagens pré-existentes
(JPEG/PNG RGB suportado) e as quatro novas via dHash/pHash limiar ≤6,
bruto e as transformações fixas anteriores, 216 pares nova-base
e seis entre novas imagens, sem candidato. Isso não certifica
a identidade de captura ou ausência de duplicação.

Duas leituras cegas aceitaram somente uma B e uma C como perfil inteiro
subaquático real sem texto. Um D tinha oclusão significativa; no outro
não era possível confirmar a modalidade subaquática natural. Foram
excluídos da consulta antes de qualquer score, sem substituição.
A amostra não contém todas as classes; continua **desafio técnico
nominal exposto ao desenvolvimento**, não holdout científico. A data
pós-lançamento, exclusões e direitos ainda declarados são preservados.

O comando de consulta dupla recebeu as duas fotos novas aceitas, com
o mesmo manifesto de 14 referências (apenas novo pin do registro,
sem entrada de fotos de desafio):

| Identificação nominal da fonte | DINOv2 primeira pista | BioCLIP primeira pista |
|---|---|---|
| *A. bahianus* | *A. bahianus* | *A. tractus* |
| *A. coeruleus* | *A. chirurgus* | *A. coeruleus* |

As duas consultas discordaram; a pista que coincide com a fonte é
de encoders diferentes, sem confiança, sem fusão e ambas com abstenção.
Não há acurácia ou independência certificada. Os 60 arquivos no
registro cumulativo incluem os quatro originais de desafio, inclusive
os dois excluídos, e os cinco novos controles; não são 60 exemplares
elegíveis. A galeria continua de 14, sem novas classes e sem
treinamento. A [saída agregada](ACANTHURUS_BR_POSTRELEASE_CHALLENGE_DEV_AGGREGATE.json)
preserva a descrição, critérios, contagens e limitações sem imagens ou
identificadores de pessoas.

## Ablação de vista focal, desenvolvimento retrospectivo

As duas consultas aceitas acima já tinham duas caixas focais declaradas por
leitores cegos antes das primeiras pontuações. Depois da consulta whole-only,
congelou-se uma comparação adicional sem escolher nova foto ou ajustar recorte:
exata união das duas caixas pela regra existente (IoU ≥ 0,70, área ≥ 5%, piso
160×90 pixels), média igual de vista inteira e recorte do mesmo vizinho.
O registro, as 14 referências, todos os pins e pesos permaneceram inalterados.
O novo plano foi fixado antes da segunda execução; não se trata de teste novo
ou independente, pois a primeira execução e os rótulos já eram conhecidos.

| Encoder | Whole-only | Whole + recorte | Alterações do primeiro rótulo nominal |
|---|---:|---:|---:|
| DINOv2 | 1/2 | 0/2 | 2/2 |
| BioCLIP | 1/2 | 2/2 | 1/2 |

Ambos discordam nas duas consultas em ambas as configurações; todas as saídas
permanecem `abstain`, sem confiança. No primeiro caso, a sugestão correta pelo
rótulo nominal trocou de encoder; no segundo, BioCLIP conservou o rótulo e
DINOv2 mudou para o controle. Recorte pode ajudar um encoder e prejudicar outro;
não escolher por imagem a configuração que coincide com o rótulo já conhecido.
O resultado não justifica promoção de uma configuração nem limiar de certeza.
Usar estudo prospectivo maior, com qualidade e vistas pré-declaradas, para
medir estabilidade; não incorporar consultas à galeria.

[Agregado da ablação](ACANTHURUS_BR_CHALLENGE_CROP_ABLATION_DEV_AGGREGATE.json).
