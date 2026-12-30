# Comparação anatômica localizada, desenvolvimento — 2026-12-30

A revisão [Bernal & Rocha 2011](https://mapress.com/zt/article/view/zootaxa.2905.1.5)
motiva estudar margens caudal e dorsal em vez de depender apenas do
descritor da silhueta geral. Este ensaio compara três alternativas prévias
ao cálculo de qualquer pontuação regional: descritor DINOv2 do recorte
focal inteiro, cossenos das regiões caudal/dorsal com pesos iguais, e
híbrido com 0,5 corpo + 0,25 cauda + 0,25 dorsal. Não é um método de
segmentação automática nem uma nova identificação taxonômica.

Duas leituras visuais independentes examinaram as mesmas 13 imagens,
já recortadas e fixadas na galeria de desenvolvimento. As imagens foram
renomeadas aleatoriamente e os leitores não tiveram acesso aos rótulos,
mapa de origem ou resultado um do outro. Cada leitor delimitou as regiões
quando observáveis; se a margem estava cortada, ocluída ou indistinta,
ela permaneceu sem caixa. A regra de concordância foi fixada antes do
cálculo (IoU ≥ 0,70, área ≥ 2% do recorte focal, ≥ 50×30 pixels).
Nenhuma caixa foi reajustada por desempenho.

| Cobertura | Leitor A | Leitor B |
|---|---:|---:|
| Caudal observável | 7/13 | 8/13 |
| Dorsal observável | 9/13 | 9/13 |

Somente seis fotos passaram a dupla revisão e a geometria nas duas
regiões; sete não passaram. Dos seis alvos, dois *A. bahianus*, três
*A. coeruleus* e um *A. chirurgus*. O único controle focal *A. tractus*
não teve caixa caudal concordante e não entrou no subconjunto regional.
Com exclusões de crédito/evento, cinco consultas de dois rótulos
nominais tiveram referência de mesmo rótulo e contraste. A consulta
sem par nominal ficou de fora. Todos os métodos comparados têm o mesmo
denominador; não misturar os números com a galeria anterior de 12 consultas.

| Método | Contagens nominais internas |
|---|---:|
| DINO focal | 3/5 |
| DINO regiões, média igual | 5/5 |
| DINO híbrido | 2/5 |

A abordagem localizada é uma hipótese promissora **para continuar
investigando**, não evidência de identificação correta em condições reais.
O conjunto é diminuto, previamente visto, nominal, e só tem duas
espécies com consultas suportadas. Em particular, não testou a confusão
entre B/T que motivou a experiência. O resultado não demonstra vantagem
geral da região, não permite declarar acurácia, não justifica alterar
pesos, nem resolve a aquisição de imagens. Nenhum treinamento foi feito.

O CLI [SOURCE_PHOTO_PARTS_DEV.pt-BR.md](SOURCE_PHOTO_PARTS_DEV.pt-BR.md)
foi implementado com guardas de arquivos/pins, exclusão de regiões
incertas e agregação sem pontuação individual. O manifesto privado das
13 leituras foi congelado com SHA-256
838dcbd34f3e383d3a3c0fab5facab80c98977d2d877bdb161ee50fd0a95d085.
A galeria e o encoder são os mesmos do ensaio expandido. O resultado
agregado, sem imagens, IDs pessoais ou referências individuais, está em
ACANTHURUS_BR_REGION_PROBE_DEV_AGGREGATE.json.

Prioridade: obter referências que resolvam as margens caudal e dorsal
de *A. tractus*, além de *A. bahianus* moderno, documentar fontes e
repetir a comparação sem modificar o protocolo ou testar em dados de
avaliação independentes até que um desenho de validação seja fechado.
