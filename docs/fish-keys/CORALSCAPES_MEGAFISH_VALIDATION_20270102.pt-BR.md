# Detecção genérica no recife: MegaFish em novos clipes CoralscapesV2

2/1/2027 UTC. A questão é se a localização observada em fotos de
Acanthurus relativamente próximas também funciona em cenas naturais
com muitos peixes pequenos. Este é um controle técnico, **não** uma
validação de espécie, nem um teste brasileiro.

## Comparação de fontes antes da aquisição

- [SFISHTRACK, Sánchez et al. 2026](https://doi.org/10.1038/s41597-026-07786-z): 54 vídeos naturais do Mediterrâneo, metadados de data por gravação e máscaras de todos os peixes visíveis. [Versão específica 1.0](https://zenodo.org/records/20617668), CC BY 4.0, oferece um único ZIP de 27,5 GB (MD5 9ec025a052104729b9d83df18db9e58b), cujo preview indica arquivos demais. A listagem não permite obter pequenas parcelas separadas, e a requisição direta retornou HTTP 403. Não baixar o arquivo inteiro nem inferir datas por publicação. É uma opção futura se houver acesso seletivo e sem sobreposição demonstrável.
- [MARK III, Diplodus](https://zenodo.org/records/21107206): 2.165 cenas anotadas para duas espécies, potencialmente úteis a outro estudo. A cobertura das demais espécies e dos negativos não está estabelecida; ausência de caixa para Diplodus não significa ausência de peixe. Não usar como controle genérico negativo.
- [CoralscapesV2](https://arxiv.org/html/2609.12826v1): 2.433 vistas de recifes, cinco países, coleta de agosto de 2021 a outubro de 2025, instâncias anotadas de maneira exaustiva com contexto de vídeo. O [pinned card](https://huggingface.co/datasets/josauder/coralscapesV2/tree/7adf51d7a4e9e62c0f8913977f17d5fc3a0e38a4) estabelece Apache 2.0 e o [metadado de codificação](https://huggingface.co/datasets/josauder/coralscapesV2/blob/7adf51d7a4e9e62c0f8913977f17d5fc3a0e38a4/extended_metadata.json) confirma classe 25, divisor 2.000. A API permite download seletivo. O split de validação (170 linhas) não é o split de teste utilizado anteriormente para contornos. Escolhido para uma comparação genérica, mantendo os requisitos CC0/CC BY/domínio público do banco de espécies.

Não há ligação documentada de cada data de coleta a cada stem anônimo;
por isso, embora não seja uma das fontes de treino explicitamente
listadas pelo MegaFish, **não alegamos independência do pré-treino**.
Os três rótulos de local são proxies, não certificação geográfica.

## Método congelado

[Protocolo e fingerprint](CORALSCAPES_MEGAFISH_VALIDATION_PLAN_20270102.txt):
20 prefixos de clipe distintos do split `instances/validation`, três
grupos com 4, 8 e 8 vistas; seleção por ordem de stem antes de baixar
qualquer pixel. Não houve substituição nem alteração de limiar.
20 JPEGs e 20 PNGs uint16 de rendição exata do visualizador (não são
os bytes Parquet originais), total 6.281.679 bytes; SHA do manifesto
1ec5783cbc1df6cd5dcc53318397aff34e309f69863373d9ea9ca235f3217ffd.

Usamos o [MegaFish ONNX verificado anteriormente](AFSC_MEGAFISH_RETROSPECTIVE_20270102.pt-BR.md),
CPU, score 0,20, NMS 0,45. Comparamos quadro nativo inteiro e quatro
recortes sobrepostos de 60%, com supressão conjunta das caixas; não
concedemos caixa oracular. Contabilizamos todas as instâncias de peixe
nos mapas nativos, em caixas de extensão mínima dos pixels anotados,
com correspondência um a um em ordem de score, IoU >= 0,5. Empates
por menor ID da referência. Zero instâncias e zero pixels semânticos
de peixe significam **zero peixes anotados**, não confirmação de
ausência ecológica. Nenhuma vista apresentou peixe semântico sem ID.
Caixa não casada não prova falso positivo biológico, especialmente
quando o gabarito foi anotado com auxílio de vídeo. As máscaras podem
incluir peixes difíceis de reconhecer no quadro estático.

## Resultado

20 vistas, 18 com peixes anotados, 2 sem peixe anotado. Dos 516 IDs de
instância, 510 têm área de caixa projetada abaixo de 32² pixels na
escala de entrada do quadro completo, 6 entre 32² e 96², nenhum maior.
Não são 516 indivíduos biologicamente independentes.

| Métrica | Quadro completo | Quatro recortes |
|---|---:|---:|
| Vistas positivas com alguma caixa | 5/18 | 8/18 |
| Vistas positivas com ao menos uma correspondência IoU >= 0,5 | 0/18 | 1/18 |
| Vistas sem peixe anotado com caixa | 2/2 | 1/2 |
| Instâncias anotadas casadas | 0/516 | 2/516 |
| Instâncias pequenas casadas | 0/510 | 2/510 |
| Instâncias médias casadas | 0/6 | 0/6 |
| Caixas emitidas / não casadas | 7 / 7 | 13 / 11 |
| BA de presença ante anotação, meramente descritiva | 13,89% | 47,22% |
| Tempo mediano CPU por vista | 0,112858 s | 0,471949 s |

A segunda execução reproduziu exatamente todas as contagens e métricas
não temporais, sem ajustar parâmetros. [Agregado JSON](CORALSCAPES_MEGAFISH_DEV_AGGREGATE.json).
A BA tem só dois negativos e não é inferência populacional. A cerca de
4,2 vezes mais tempo, os recortes recuperaram somente dois objetos
pequenos em uma vista. O resultado não apoia usar qualquer destas
rotas para contagem automática de peixes distantes ou como gate
universal de identificação: a presença de uma caixa não comprova
que a espécie focal foi localizada. O ensaio anterior de fotos próximas
indicou 11/14 focos com IoU >= 0,5; aquele conjunto também não era
independente nem incluía negativos. Os domínios são distintos.

## Decisão de engenharia

Não promover MegaFish a filtro obrigatório. Evitar gastar novos ciclos
ajustando o limiar sobre estas 20 vistas ou os 14 casos anteriores.
Para Finder, distinguir entrada com peixe focal próximo e vista de
recife sem foco; em cena difícil, facilitar o recorte explícito do
peixe observado e admitir que pode não haver detalhe suficiente.
Um detector automático futuro deverá demonstrar melhoria real em
outras cenas naturais agrupadas e ter rejeição explicitamente testada;
manter a classificação por espécie e o teste costeiro brasileiro
separados. Nenhuma nova imagem de Acanthurus foi validada aqui.
