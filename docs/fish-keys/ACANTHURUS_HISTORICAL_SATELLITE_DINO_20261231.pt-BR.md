# Comparação visual executável dos satélites históricos de Acanthurus

31/12/2026 UTC. Depois das ondas de cinco fotos históricas de *A. bahianus*
e sete de *A. chirurgus/coeruleus*, o próximo objetivo é investigar se
melhor visibilidade do indivíduo corresponde a sugestões nominais menos
frágeis no motor. Não é avaliação independente: todas as imagens já tinham
sido vistas e os rótulos são comunitários, não identificações autenticadas.

Comparamos três caminhos: novas fontes científicas externas, outro ensaio
só de cor/forma, ou recuperar o DINOv2 já pinado e testar as fotos existentes
com a galeria inalterada. A primeira tem potencial mas não forneceu uma
nova fonte permissiva nesta rodada: [Morais et al. 2017](https://doi.org/10.1017/S0025315416001041)
traz cenas de alimentação em grupo de *bahianus* e *coeruleus* em Ascensão,
com copyright explícito da Marine Biological Association 2016; a figura 2
de [Triay-Portella et al. 2015](https://doi.org/10.26028/cybium/2015-393-001)
reúne espécimes das Canárias (nomes nominais, não costa brasileira), sem
confirmação de grant de direitos individuais. Não extraímos imagens nem
assumimos autorização de espelhos. O descritor barato já teve limitações
no banco anterior. Escolhemos a terceira alternativa, comparando também
com o descritor simples no **mesmo conjunto**.

## Protocolo fixado antes de consultar scores

Recuperamos o DINOv2-small da [revisão pinada Apache 2.0](https://huggingface.co/facebook/dinov2-small/tree/ed25f3a31f01632728cabb09d1542f84ab7b0056)
(88.249.960 bytes safetensors; SHA-256 e configuração idênticos aos usados
anteriormente). Cloud Linux x86_64 isolada, Python 3.12.16, Torch 2.6.0+CPU,
Transformers 4.48.3, safetensors 0.5.3, NumPy 2.3.5 e Pillow 13.0.0. Instalamos
apenas no ambiente temporário cloud, não no computador do usuário. Inferência
sem rede, modelo local carregado estritamente com tensores pinados, uma thread.
Fotografias privadas dos cinco ZIPs verificados; não publicar pesos ou
imagens. As 14 referências congeladas foram reencodadas inteiras; o registro
com hold de direitos permaneceu fora da decodificação. Tolerância fixada antes
dos resultados: máximo absoluto 1e-4 e cosseno mínimo 0,99999 frente ao cache
DINO íntegro. Obtivemos diferença máxima 0,0 e cosseno mínimo 0,99999988,
reproduzindo os 14 vetores inteiros. Não foi necessário recalcular BioCLIP.

[Script reproduzível](../../experiments/acanthurus_historical_satellite_compare.py),
SHA-256 anterior aos scores `cd59fc95519a64a690955665a1284699bec73f6b7f7144c9be908073f4829e41`.
O script final adiciona somente proteções de método/galeria/escore inválido
(SHA-256 `63f016fe0b47af1e0878a9b6107533cbd08b0e45fe2439ae8fb75d82cf144870`)
e três testes sintéticos; a reexecução final reproduziu todos os resultados
não temporais, sem mudar amostras, modalidades ou regras de comparação.

Antes dos scores, as 12 consultas históricas foram estratificadas conforme
as revisões visuais anteriores: duas focais principalmente laterais
(uma C e uma D), cinco focais oblíquas/parciais ou frontal/oculta e cinco
sem identidade focal suficiente (cena com múltiplos peixes ou visibilidade
e orientação incertas). Nas cinco últimas, não decodificamos os pixels
para a inferência e não emitimos sugestões. Não refizemos caixas nem
transformamos um único revisor em dois. Imagem inteira para consultas e
referências; vizinho por cosseno de descritor fixo de cor+forma, vizinho por
cosseno DINO, centroide DINO normalizado por rótulo. Desempates determinísticos.
Excluímos componentes transitivos declarados de origem em todos os registros
banco16+satélites, incluindo metadados sob hold, exigir contraparte nominal,
pelo menos dois alvos e contraste *A. tractus*. As sete consultas avaliáveis
mantiveram 14 referências após esse filtro. Não prova origem independente:
crédito textual pode variar entre plataformas e não há captura/espécime
comprovado. O servidor não retornou espécie identificada ou confiança.

## Resultado nominal de desenvolvimento (não acurácia)

| Visibilidade | Cor + forma, 1NN | DINOv2, 1NN | DINOv2, centroide |
|---|---:|---:|---:|
| Focal principalmente lateral | 1/2 | 2/2 | 2/2 |
| Focal parcial/oblíqua/frontal | 2/5 | 1/5 | 1/5 |
| Sem focal confiável (não consultadas) | 0 consultas | 0 consultas | 0 consultas |
| Total consultado | 3/7 | 3/7 | 3/7 |

As contagens são coincidências com nomes nominais informados pela fonte,
não provas de identidade. O DINOv2 coincide com as duas fotos laterais mas
não supera o descritor barato nesse pequeno conjunto total; as fotos
parciais são especialmente frágeis. Os três métodos concordaram na primeira
sugestão em três consultas parciais, e o DINO acertou nominalmente só uma
das cinco. Logo **pelo menos duas concordâncias foram divergentes do nome
nominal** nessa condição (limite inferior pós-hoc, não validação). Concordância
não resolve visibilidade e não justifica aceitar a espécie. Três execuções
consecutivas produziram os mesmos agregados excluindo tempo, 23,905 s,
23,726 s e 23,619 s para o processo completo do ensaio cloud. Não é latência
do upload isolado nem benchmark no PC do Gabriel.

**Decisão:** priorizar novas referências laterais com marcas visíveis e
revisão de indivíduo focal, em especial *bahianus/tractus*; não substituir
encoder pela contagem desta pequena rodada, baixar fotos parciais repetidas
ou declarar que C/D estão resolvidas. Manter abstenção, banco operacional
85 originais / 14 referências, satélites separados e teste brasileiro
prospectivo reservado. Nenhuma imagem nova, nenhum treino, nenhuma nova
amostra independente e nenhuma alegação da meta 80%. [Agregado de
reprodução](ACANTHURUS_HISTORICAL_SATELLITE_DINO_DEV_AGGREGATE.json).
