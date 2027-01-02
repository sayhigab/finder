# NOAA: pré-auditoria de presença genérica de peixe (02/01/2027)

Uma consulta a uma imagem não pisciforme retornou sugestões nominais
sem confiança. A ordenação de similaridades, portanto, não é evidência
de presença de peixe. O objetivo aqui é um controle genérico separado;
não substituir o piloto Acanthurus nem validar espécies brasileiras.

## Comparação de rotas

- DeepFish: o split original compartilhava todos os 96 prefixos de
  gravação entre conjuntos; no controle de desenvolvimento anterior,
  OWLv2 marcou regiões até em 19/19 imagens vazias e não houve limiar
  perfeito em 38 imagens.
- Community Fish Detector: AP publicado das três variantes .596/.606/.609,
  mas split não publicado e licenças de dados heterogêneas; a licença
  de código não estabelece direitos de pesos. Não integrado.
- [NOAA Puget Sound Nearshore Fish](https://lila.science/datasets/noaa-puget-sound-nearshore-fish),
  documentado no [artigo de Farrell et al.](https://doi.org/10.1038/s41597-023-02557-6),
  oferece rótulos de peixe/vazio e localizações anonimizadas com
  anotação humana e revisão de qualidade. A licença de dados
  [CDLA-Permissive-1.0](https://cdla.dev/permissive-1-0/) admite uso
  computacional. Escolhido para avaliar presença genérica, não
  taxonomia. Não reidentificar localizações nem redistribuir mídia.

## Metadados verificados

Snapshot oficial em 2023-08-19: 77.689 imagens e 115.295 anotações.
Rótulos por imagem: 47.305 vazio, 22.659 peixe, 4.907 caranguejo,
2.558 peixe ou caranguejo, 260 desconhecido. 145 caixas ultrapassam os
limites anotados; não usar geometria de caixas neste piloto.
Vazio é rótulo, não prova de ausência; caranguejos são controles
separados, não negativos confirmados.

Dez valores de localização anonimizados, sem assumir dez fazendas.
859 prefixos aproximam gravações; 349 grupos mistos pareados
por localização, prefixo, habitat, filtro e visibilidade.
Suporte pareado por localização: 0, 2, 23, 31, 35, 40, 42, 48, 52, 76.
O artigo relata nove locais. Prefixos e localizações são proxies,
não independência comprovada.

O ZIP de mídia tem 7.694.934.801 bytes; índice ZIP64 e cauda
recuperados por HTTP 206 na geração fixada 1661894553819126, sem
baixar o arquivo completo. 77.740 membros, incluindo um diretório:
77.689 imagens anotadas ligadas a entradas únicas, 50 não anotadas,
zero ligações ausentes/duplicadas. Não alegar verificação de SHA do
ZIP integral a partir de intervalos. Cada imagem selecionada exige
geração, intervalo, cabeçalho local, CRC, SHA, formato e dimensão.

## Seleção congelada e limites

[Plano](NOAA_PRESENCE_PLAN.txt) SHA
7e4ff5afd5b117f48ecbd88739d56d325e41c6015422dd25d71059af50a76791,
congelado antes de qualquer aquisição. Seleção reproduzida com
o mesmo SHA privado 5a9c24c1afd7176e852f09a67c2ae1dddb6f8ec88d1e3450995e18d236d326f6
após reset do ambiente: 341 imagens, 320 pareadas peixe/vazio,
21 controles caranguejo. Quatro localizações desenvolvimento,
duas calibração, duas retidas, 20 pares por localização. A
seleção dos grupos e imagens foi determinística e independente
de resultados do modelo.

A aquisição de um prefixo de 46 imagens foi observada no ciclo
anterior, mas o ambiente foi reiniciado antes de preservar os
arquivos. Não reutilizar esses arquivos imaginariamente nem
substituir exemplos: aquisição deverá retomar a seleção exata.
Nenhuma extração de características, ajuste ou resultado de
presença foi concluído. Antes de qualquer modelo, verificar
duplicatas entre localizações e retirar grupos candidatos sem
reposição. Nenhuma alegação de desempenho brasileiro.

Agregados: [metadados](NOAA_PRESENCE_METADATA_DEV_AGGREGATE.json)
e [seleção](NOAA_PRESENCE_SELECTION_DEV_AGGREGATE.json).
Código: experiments/noaa_presence_metadata.py e
experiments/noaa_presence_select.py. Originais, IDs de mídia,
localizações, recortes, pesos e vetores não incluídos.

Retomada: [aquisição seletiva e checkpoint privado](NOAA_PRESENCE_ACQUISITION_20270102.pt-BR.md)
concluíram a primeira restauração de 32 originais; os resultados de
presença seguem pendentes.
