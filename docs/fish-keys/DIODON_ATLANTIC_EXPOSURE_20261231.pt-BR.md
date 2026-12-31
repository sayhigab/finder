# Diodon: exposição anterior, contraste geográfico e limites taxonômicos

31/12/2026 22h37 UTC. O [par de espécies costeiras](BR_COASTAL_SPECIES_PAIR_PREFLIGHT_20261231.pt-BR.md) mostrou margem global, mas não representa um teste brasileiro. Antes de acessar pixels, comparamos o mesmo universo global de 2024–2026 em duas ordens com as exposições já conhecidas, e um subconjunto atlântico explícito (não todo o oceano).

O preflight reutiliza os registros privados fixados de Acanthurus e Naso, inclusive os 18 indícios reconstruídos, e resolve a procedência atual em duas ordens. Exclusões são por observador em qualquer espécie ou mídia conhecida, sem publicar identidades. As duas consultas de fonte concordaram. Foram excluídos 42 observadores distintos que apareciam no universo global Diodon; nenhum ID de mídia ou observação duplicado no par. Exposição desconhecida permanece possível.

A busca oficial de lugares do iNaturalist forneceu Florida 21, Bahamas 7313, Bermuda 8638, Puerto Rico 6848, Aruba 8359, Curaçao 10408, Bonaire/St Eustatius/Saba 8360, Brasil 6878. São oito IDs agrupados em seis estratos; observações que pertencem a mais de um grupo não entram na comparação regional. Os lugares foram fixados antes da consulta e nenhum resultado de modelo ou pixel foi usado.

| Região | holocanthus | hystrix |
|---|---:|---:|
| Florida | 5 | 1 |
| Bahamas | 0 | 1 |
| Bermuda | 0 | 0 |
| Puerto Rico | 1 | 1 |
| Aruba/Curaçao/Bonaire | 4 | 7 |
| Brasil | 0 | 0 |

Contagens de proxies de observador após as exclusões e o filtro original de 800 px, não fotografias nem capturas independentes. Uma pessoa pode aparecer em mais de uma região ou espécie; usar uma única vaga em todo o desenho.

| Desenho (60 vagas, 10 calibração + 20 teste por espécie) | Máximo | Folga |
|---|---:|---:|
| Global antes da exclusão | 60 | +94 |
| Global após exclusão conhecida | 60 | +77 |
| Lugares atlânticos selecionados | 15 | −45 |
| Lugares selecionados sem Brasil | 15 | −45 |
| Pelo menos 3 por espécie/papel em norte e sul (Florida/Bahamas/Bermuda vs Puerto Rico/ABC) | 15 | −45 |

O global continua estruturalmente possível, mas a amostra atlântica selecionada não sustenta a divisão, nem representa o Atlântico completo. Não ignorar diferenças geográficas e ontogenéticas ou a exposição de outras fontes. Uma próxima comparação pode usar regiões globais de coocorrência, estratificadas dentro de cada classe/papel e com controles taxonômicos, sem tornar geografia uma característica diagnóstica. A chave Acanthurus original continua prioritária. Nenhuma partição criada, nenhum pixel baixado, nenhuma acurácia independente.

## Conflito taxonômico documentado

WoRMS: o gênero [126231](https://www.marinespecies.org/aphia.php?p=taxdetails&id=126231), consulta oficial de filhos, retornou 48 registros e cinco espécies aceitas: eydouxii, holocanthus, hystrix, liturosus, nicthemerus. A busca exata de Diodon bocagei não retornou registro; [Atopomycterus bocagei 316494](https://www.marinespecies.org/aphia.php?p=taxdetails&id=316494) está subordinado a holocanthus. Já o [Catalog of Fishes](https://researcharchive.calacademy.org/research/ichthyology/catalog/fishcatget.asp?genus=Diodon&tbl=species), consulta atual, declara Diodon bocagei válido com base em Randall & Johnson 2019 e localização NSW/sudoeste do Pacífico. Não resolver divergência pela simples maioria do catálogo nem transformar o nome histórico em positiva de holocanthus; controlar essa região e reservar a incerteza na taxonomia. A lacuna atlântica não autoriza apagar esse conflito.

Reprodução: `PYTHONPATH=src:. python -m experiments.diodon_atlantic_exposure_preflight --archives <diretório-privado>`. [Resultado agregado](DIODON_ATLANTIC_EXPOSURE_AGGREGATE.json).

## Conflitos de BIN nos candidatos de referência BOLD

Uma nova consulta [BOLD summary](https://portal.boldsystems.org/api/) para os cinco táxons aceitos WoRMS e as duas combinações de bocagei, sem fotos, verificou a correspondência do nome nominal e contagem de processos. Os dois BINs não compartilhados entre as espécies do par **são compartilhados com outros congêneres**:

- ACK7928: holocanthus 125 e liturosus 3 (dos 18 processos liturosus, outros 15 AAD9999).
- AAB0446: hystrix 42 (de 45 processos) e eydouxii 1.
- Nicthemerus: seis processos, cinco AAL1018, um sem BIN declarado. As duas combinações bocagei não retornaram processos na consulta exata.

Um BIN não é confirmação taxonômica de um indivíduo. Esses conflitos tornam automática a quarentena de qualquer inferência de identidade baseada apenas no BIN, inclusive os pares potenciais de mídia com licenças e créditos. Não atribuir os sete pares de direitos a positivos de desenvolvimento sem avaliação independente da identidade e conceito taxonômico. A foto documentária pode ainda ser útil para estudar ambiguidades se validada sua procedência, mas isso não valida a classe. Não foram obtidos pixels.

Reprodução: `PYTHONPATH=src:. python -m experiments.diodon_congener_bin_preflight`. [Agregado](DIODON_CONGENER_BIN_PREFLIGHT_AGGREGATE.json).

[Comparação de lugares globais e balanceamento exato](DIODON_COOCCURRENCE_PREFLIGHT_20261231.pt-BR.md): global continua com 60/60 vagas após nova retenção; localidades escolhidas e balanceamento não sustentam 60/60.
