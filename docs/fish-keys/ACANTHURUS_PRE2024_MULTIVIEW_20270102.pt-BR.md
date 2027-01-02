# Acanthurus: a segunda foto ajuda quando a primeira não mostra um detalhe?

2/1/2027 UTC. O banco histórico brasileiro já selecionava uma foto grande
por observação/observador e conservava as recentes para validação futura.
Comparamos três escolhas: manter apenas a maior foto, incluir a segunda
maior, ou examinar todas as fotos antigas elegíveis da mesma observação.
A terceira permite medir o teto de visibilidade incremental sem selecionar
por acurácia ou depender de pesquisa por novas miniaturas. Não presumimos
que fotografias de uma observação mostrem o mesmo indivíduo. Este é um
estudo de entrada/visibilidade, não de classificação de espécie.

## Fonte e coleta

[Protocolo congelado](ACANTHURUS_PRE2024_MULTIVIEW_PLAN_20270102.txt),
SHA `9923b9f6692826e34b902cf41c53bc7908c068280810c3aa44eef0ee1d9efa21`,
antes de visualizar qualquer foto do novo lote. As consultas iNaturalist
([*bahianus*](https://api.inaturalist.org/v1/observations?taxon_id=1032318&place_id=6878&quality_grade=research&captive=false&photo_license=cc0%2Ccc-by&per_page=100&d2=2023-12-31),
[*chirurgus*](https://api.inaturalist.org/v1/observations?taxon_id=121195&place_id=6878&quality_grade=research&captive=false&photo_license=cc0%2Ccc-by&per_page=100&d2=2023-12-31),
[*coeruleus*](https://api.inaturalist.org/v1/observations?taxon_id=121196&place_id=6878&quality_grade=research&captive=false&photo_license=cc0%2Ccc-by&per_page=100&d2=2023-12-31))
retornaram 10, 14 e 15 observações, em duas ordens com IDs concordantes.
Com filtros exatos e mínimo de dois arquivos atribuídos, licenciados e
>=400 px por eixo, 11 observações ficaram elegíveis: 6/1/4, com 17/2/12
fotos respectivamente, seis observadores e sete observador-dias no total.
Os proxies não certificam grupos biológicos distintos.

Cada uma das 11 ocorrências exatas no [espelho GBIF](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7)
confirmou país BR, nome nominal, ID da observação e 31 objetos de mídia
individuais com criador e CC BY 4.0. O espelho não é uma identificação
independente. Dez JPEGs originais recuperados dos arquivos privados
pinados e 21 obtidos da URL original, todos verificados por dimensão/hash.
Nenhuma substituição ou consulta recente. A guarda de direitos do bank16
ficou intacta: nenhum ID ou digest retido foi aberto como imagem.

31 arquivos de SHA distintos; 11 correspondem exatamente a bytes dos
bancos anteriores (incluindo um alias encontrado pelo digest); 20 novos
bytes no acervo **de desenvolvimento**, não 20 indivíduos independentes.
Não entraram na galeria, treino, calibração ou teste. A triagem pHash/dHash
com espelho, limiar <=8 em ambos, sinalizou zero candidatos adicionais em
32 pares dentro de observação e 433 pares entre observações. O filtro não
prova ausência de cópias transformadas ou de sobreposição entre bancos.

## Visibilidade sem rótulos

O mapa opaco foi congelado; um leitor AI-assisted sequencial viu as 31
vistas individualmente em apresentação com máximo de 768 px no lado longo,
sem rótulo nominal, autoria, identidade de grupo ou ordem de resolução.
Algumas cenas já foram vistas em desenvolvimento e podem ser reconhecíveis;
não se trata de cegamento ao conteúdo nem segunda revisão independente.
A declaração foi congelada antes de juntar o mapa à ordem/grupo.

Apenas uma vista claramente subaquática com focal inequívoco e lado
lateral/oblíquo entra na contagem de caracteres. Marcar região não visível
ou indeterminada como zero **não** afirma ausência de caráter. Região do
pedúnculo e aparência de espinho/fenda são distintas. A revisão não
atribui uma espécie, não confere identidade de captura e não certifica
condição ambiental. Não combinamos estados anatômicos.

| Cobertura em 11 observações (unidades de grupo de metadado) | Maior | Duas maiores | Todas 31 |
|---|---:|---:|---:|
| Alguma vista utilizável | 4 | 4 | 4 |
| Declarações de vista utilizável | 4/11 | 7/22 | 8/31 |
| Contorno lateral completo | 1 | 1 | 1 |
| Cabeça/olho | 3 | 3 | 3 |
| Padrão de flanco | 2 | 3 | 3 |
| Margem dorsal | 2 | 3 | 3 |
| Margem anal | 3 | 3 | 3 |
| Margem caudal | 2 | 2 | 2 |
| Região peduncular | 3 | 4 | 4 |
| Aparência de espinho/fenda estreita | 0 | 0 | 0 |
| Soma de flags de observação (8 possíveis por grupo) | 16 | 19 | 19 |

A segunda vista acrescentou três flags em duas das 11 observações; ambas
são nominalmente *bahianus*. Em duas observações a união de flags supera
qualquer vista tomada isoladamente, mas sem demonstrar que os peixes são
os mesmos. As nove vistas posteriores às duas maiores não acrescentaram
flags, apesar de incluírem uma vista classificada utilizável. Total: 19
vistas com superfície/refração incerta, uma de ambiente incerto e 11
claramente subaquáticas, das quais três sem focal inequívoco.

[Agregado reproduzido byte a byte em duas execuções](ACANTHURUS_PRE2024_MULTIVIEW_DEV_AGGREGATE.json)
([código](../../experiments/acanthurus_pre2024_multiview.py)). Não é amostra
aleatória de toda a população nem teste prospectivo do encoder.

## Decisão

Pedir simplesmente mais fotos não resolveu os sete grupos sem vista
utilizável nem tornou o espinho legível. Em vez de somar vistas, oferecer
orientação para uma foto subaquática clara de um indivíduo lateral e,
quando possível sem perturbar o animal, uma segunda vista da **mesma**
região faltante do mesmo peixe. Se não for possível, preservar abstenção.
O dado tem valor de orientação de captura e expansão documental, mas não
permite atualizar a alegação de desempenho brasileiro.
