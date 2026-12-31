# Acanthurus — vouchers com DNA e fotografias controladas (BOLD/GBIF)

31/12/2026 UTC. Investigação de desenvolvimento, não benchmark. As três
espécies costeiras brasileiras do piloto permanecem *A. bahianus*,
*A. chirurgus* e *A. coeruleus*. *A. tractus* aparece somente como contraste
taxonômico documental, não como nova classe autorizada.

## Por que esta rota

Comparamos (1) continuar a busca de fotos abertas de observações históricas
no iNaturalist, (2) pesquisar artigos e catálogos institucionais, e (3)
vincular vouchers com barcodes e fotografias individuais por meio do BOLD e
GBIF. A primeira via já ofereceu fotos brasileiras de desenvolvimento, mas
poucos grupos independentes e problemas de modalidade; a segunda oferece
caracteres e referências relevantes, nem sempre direitos individuais ou
ligação foto–espécime. A terceira foi escolhida nesta rodada porque permite
investigar a procedência do espécime e confrontar a **mesma mídia** em dois
registros, ao invés de contar imagens genéricas. Não é a melhor fonte de
adultos fotografados debaixo d'água; esta limitação foi confirmada com pixels.

Fontes primárias: [documentação pública da API BOLD](https://www.boldsystems.org/data/api/),
[Data Portal](https://portal.boldsystems.org/), [dataset iBOL no GBIF](https://www.gbif.org/dataset/040c5662-da76-4782-a48e-cdea1892d14c),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). A consulta não
pretende cobrir todos os registros das instituições participantes.

## Método reproduzível

`python experiments/bold_voucher_preflight.py` consulta somente metadados das
quatro espécies, globalmente e com `geo:country/ocean:Brazil`. O endpoint
BOLD `summary` é confrontado com os processos únicos de `documents` (JSONL),
ao invés de confundir cada marcador com um espécime novo. `images` fornece
objetos de mídia, orientação e declaração de direitos; zero objetos nessa
consulta não significa que nenhuma imagem exista em outras fontes. Os dados
transientes não são gravados: nenhuma sequência, email, localização precisa,
nome pessoal, ID de processo, token, URL de mídia ou pixel é publicado.
Os BINs, nomes taxonômicos e contagens agregadas são registrados.

O cruzamento GBIF usa o dataset acima, `mediaType=StillImage`, chaves de
espécie explícitas e país BR quando aplicável. A correspondência exige
identificador de mídia exatamente igual, ID de ocorrência igual ao processo
BOLD, título do objeto correspondente, nome de espécie nominal igual e
licença individual BY 4.0. Não se herdam direitos pela licença do dataset.
Atribuição não versionada na fonte sozinha não basta; exigimos também
fotógrafo, titular e instituição declarados e ausência de contradição de
crédito na mídia espelhada. Os três peixes adquiridos foram checados
individualmente, não por inferência sobre a coleção inteira.

O programa emite JSON agregado ou falha sem publicar resultado parcial. A
consulta de *A. tractus* não usa uma chave GBIF neste roteiro, de modo que
seus campos GBIF aparecem como `null`, não zero. API dinâmica: o resultado
é uma fotografia temporal. Duas execuções completas, a segunda pelo CLI final às 21:18:47 UTC, coincidiram exatamente em todos os campos agregados salvo horário; discrepâncias futuras exigem revisão, não ajuste
silencioso do denominador. Nenhuma foto é obtida pelo comando.

## Resultados de fonte e taxonomia

| Nome nominal | Processos BR | Mídias BR | Processos globais | Mídias globais | Correspondência BOLD↔GBIF BY 4.0 |
|---|---:|---:|---:|---:|---:|
| *A. bahianus* | 6 | 0 | 34 | 11 | 0 |
| *A. chirurgus* | 11 | 0 | 69 | 36 | 1 |
| *A. coeruleus* | 6 | 0 | 49 | 22 | 6 |
| *A. tractus* | 0 | 0 | 48 | 21 | não avaliado |

As seis ocorrências brasileiras nominais de *A. bahianus* têm COI-5P e BIN
BOLD:AAA9314; o mesmo BIN aparece em todos os 34 processos nominais globais
*bahianus* e 46 dos 48 processos nominais *tractus* (dois sem BIN). No
conjunto *tractus*, 58 documentos representam 48 processos, não 58
indivíduos. Os 70 documentos de *chirurgus* representam 69 processos.
Esse cruzamento é uma **advertência de identidade**, não prova sinonímia,
nem prova que nenhuma sequência COI contenha sinal discriminante. A
atribuição nominal, o agrupamento de barcode e a identificação especialista
são coisas distintas; não relabelamos os vouchers nem inferimos ocorrência
pela distribuição. Os dados de BOLD não resolveram a lacuna de mídias
brasileiras de *bahianus*.

## Três fotos realmente obtidas, sem promoção para o modelo

Foram congeladas três seleções históricas de desenvolvimento: duas de
*coeruleus* nominal (Cuba e México; uma mídia por grupo de procedência
declarado) e a única correspondência de *chirurgus* nominal (Cuba). As duas
cubanas pertencem à mesma colaboração de origem, portanto não aumentam para
três os grupos documentais. A escolha foi feita antes de abrir pixels, sem
resultado de modelo. Todos os arquivos são derivados JPEG de 1024 pixels de
largura disponibilizados pelo portal (não alegamos resolução original).
Os três foram verificados por assinatura de formato, integridade e SHA-256;
os registros completos, imagens e atribuição são mantidos em dois arquivos
privados de recuperação, ambos restaurados byte a byte. Não há novo direito
sobre outros arquivos da coleção.

A primeira leitura e a segunda leitura visual separada, cega aos relatórios
iniciais (AI-assisted, não taxonomista humano), convergem:

- *coeruleus* nominal, Cuba: pequeno espécime lateral, fundo uniforme,
  escala e alvo de cor, identificação impressa, nadadeiras parcialmente
  fechadas e olho opaco. Não é uma vista natural de campo.
- *coeruleus* nominal, México: pequeno espécime lateral translúcido, olho
  relativamente grande, barra de escala de 2 mm, fundo escuro. O tamanho
  aparente sugere cautela quanto a caracteres do adulto, não determina estágio.
- *chirurgus* nominal, Cuba: silhueta lateral, bandas visíveis no flanco,
  nadadeiras parcialmente dobradas, fundo uniforme, régua, alvo de cor e
  identificador. Não é uma vista merística com nadadeiras totalmente abertas.

A escala permite apenas estimativa de dimensão projetada, não comprimento
padrão/total medido. Método de preservação, condição de vida, estágio
ontogenético, identidade taxonômica independente e data de fotografia não
foram estabelecidos. Idade do espécime coletado não equivale a data de
captura da fotografia. As três mídias ficam em documentação **controlada,
preservação indeterminada**, fora da galeria de exemplares vivos em campo,
do treino, da calibração e do teste. Não usamos a vista lateral como prova
de que caracteres diagnósticos específicos foram observados com rigor.

## Triagem digital antes de qualquer uso

Contra 97 originais declarados anteriormente (85 operacionais e 12
satélites históricos), nenhuma nova mídia coincide exatamente em digest
ou URL. Apenas digests foram examinados para a mídia sob retenção de direitos;
nenhum pixel retido foi aberto. O replay offline com arquivos privados congelados (`PYTHONPATH=src:. python -m experiments.bold_controlled_crossbank --archives <diretório-privado>`) reproduziu exatamente a triagem inicial. Para as 96 origens não retidas, foram
executados 288 pares novo–anterior e três pares entre novos, com pHash e
dHash em inteiro/espelho (limiar conservador de 8 bits), além do guard de
transformações fixas (inteiro, espelho, rotações, recorte; limiar 6 bits).
Zero candidatos nessas duas triagens; menores distâncias no primeiro
método: dHash 15 e pHash 16. Não houve triagem geométrica neste ciclo;
zero candidatos não prova ausência de cópias transformadas, exposição
prévia ou independência biológica. Os três registros permanecem separados
por modalidade, com abstenção e sem promoção automática.

A base operacional continua com 85 originais (um sob retenção de direitos),
14 referências existentes de galeria e 12 satélites históricos separados.
Não se somam as novas fotos controladas aos exemplos de campo elegíveis.
Nenhum resultado de treinamento, teste, calibração ou acerto independente
foi calculado; a meta de ≥80% top-1 em espécie permanece não demonstrada.

[Resultado agregado de metadados](ACANTHURUS_BOLD_METADATA_AGGREGATE.json) e [replay agregado da triagem digital](ACANTHURUS_BOLD_CONTROLLED_DEV_AGGREGATE.json).
