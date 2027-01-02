# NOAA: aquisição completa, primeira barreira verificável (02/01/2027)

**O piloto genérico bloqueou o treinamento conforme o plano.** O
resultado não é desempenho de identificação de espécie, nem evidência
de que o modelo não funciona. A amostragem congelada ficou insuficiente
depois de uma exclusão conservadora de candidatos a duplicata.

## Aquisição

Todos os 341 originais escolhidos antes de inspecionar imagens foram
adquiridos pela fonte pinada: 32.979.513 bytes de imagem, em onze lotes
privados, sem baixar o ZIP integral de 7,7 GB. Cada imagem foi verificada
por geração, faixa HTTP, cabeçalho local ZIP, CRC32, formato/dimensões e
SHA. Quatro lotes anteriores foram restaurados após reset com os mesmos
bytes; o armazenamento privado mantém os demais. Nenhum original,
identificador ou localização foi incluído no Git.

O [controle de transporte](NOAA_PRESENCE_ACQUISITION_20270102.pt-BR.md)
comparou faixas de metadados idênticas e adotou opt-in persistente
quando efetivamente mais rápido, sem alterar o desenho da amostra.

## Resultado executado do gate

O [plano](NOAA_PRESENCE_MODEL_PLAN.txt) exige pelo menos oito pares
peixe/vazio completos por cada uma das oito localizações anonimizadas.
O filtro definido antes da extração de características retira qualquer
grupo associado a um candidato a cópia por SHA ou hash perceptual
transformado entre localizações; não distingue automaticamente
candidato de cópia confirmada.

- 50.869 pares comparados entre localizações; 36.206 entre splits.
- Zero pares SHA idênticos, 1.394 pares candidatos por hash,
  940 candidatos atravessando splits.
- 101 grupos e 212 imagens retirados por precaução; sobraram 129 imagens.
  Isso não implica 212 duplicatas reais.

| Conjunto | Pares peixe/vazio previstos | Pares retidos | Caranguejos retidos |
|---|---:|---:|---:|
| Desenvolvimento (4 locais) | 80 | 28 | 3 |
| Calibração (2 locais) | 40 | 15 | 2 |
| Retido (2 locais) | 40 | 18 | 2 |
| Total | 160 | 61 | 7 |

Pelo menos uma localização de desenvolvimento e uma de calibração
ficaram abaixo do mínimo de oito pares. O comando real do probe
retornou `insufficient_group_support` e `training_performed:false`,
antes de extrair embeddings ou ajustar classificador. O limiar, as
localizações, os rótulos e as exclusões não foram alterados.

[Agregado executado](NOAA_PRESENCE_GATE_DEV_AGGREGATE.json).
Não se atribui desempenho à espécie ou presença de peixe, nem se
usa o resultado para decidir o limiar retrospectivamente.

## Caminhos para resolver a barreira

1. Selecionar outra amostra NOAA de grupos ainda não usados, conservando
   o gate: os metadados mostram 349 grupos mistos no total, 160
   selecionados originalmente. Sem entender a grande exclusão, há risco
   de adquirir dados repetitivos novamente.
2. Outro dataset público: [DeepFish](https://doi.org/10.25903/5f617fb6d6e0e),
   20 habitats australianos, CC BY 4.0. Seu split original cruzava
   prefixos de gravação no pré-teste anterior; seria preciso novo
   agrupamento antes de usar. [Brackish](https://vap.aau.dk/the-brackish-dataset/)
   tem câmeras fixas no mesmo pilar de uma ponte, não uma coleção
   comprovada de locais independentes. Não trocar de fonte às cegas.
3. Fazer primeiro uma **triagem geométrica técnica** nos originais já
   expostos: distinguir candidatos de hash com e sem correspondência
   espacial e testar transformações sintéticas conhecidas. Isso mede
   limitações do próprio filtro, sem converter ausência de correspondência
   em independência e sem liberar os grupos do plano anterior.

A terceira hipótese é a próxima ação, pois usa material já licenciado,
preserva o gate, não gasta nem depende de novos terceiros e informa um
novo desenho prospectivo. [Plano separado](NOAA_PRESENCE_DUPLICATE_TRIAGE_PLAN.txt)
congelado antes da triagem. Mesmo se a geometria não confirmar a maioria
dos candidatos, os 212 descartes permanecem neste experimento.
