# Desenho misto por gênero — exposição reconstruída e resolução mínima

31/12/2026, 22h26 UTC. O [desenho misto anterior](ACANTHURUS_GENUS_MIXED_CAPACITY_20261231.pt-BR.md) era apenas condicional. A investigação recuperou indícios adicionais da exposição exploratória de Naso e aplicou o requisito de dimensão menor original de pelo menos 800 pixels, já utilizado na seleção técnica Naso por qualidade, sem baixar o limiar para salvar a amostra.

## Reconstrução conservadora, não restauração do manifesto

O [relato histórico](NASO_STAGE2_BLIND_VISIBILITY.pt-BR.md) informa a seleção de até 80 observações iniciais em ordem crescente de seis espécies, alternando BY, CC0 e BY, com observador, observação e mídia distintos globalmente. O manifesto individual original não foi localizado nos quatro arquivos privados históricos examinados. Duas implementações independentes da regra atual concordaram nos 18 candidatos e na ordem. As 18 consultas HEAD a originais JPEG produziram o mesmo total histórico de 13.365.640 bytes, 12 BY e 6 CC0; três registros tinham um único acordo, também compatível com o relato antigo. As contagens globais atuais de algumas espécies mudaram. Sem o hash ou manifesto individual original, essa coincidência não comprova identidade histórica: os 18 são **indícios conservadores de exclusão**, nunca positivos científicos ou elegíveis a uma nova partição. O arquivo privado de reconstrução está fixado por SHA-256 no script; não se publicam IDs individuais.

As consultas de procedência em ordens opostas concordaram: os 95 observadores conhecidos passaram a 111 com os indícios. No universo prévio de quatro regiões, isso eliminou mais dois observadores, reduzindo os proxies distintos de 94 para 92. O requisito de pelo menos um identificador comunitário atual distinto do observador, concordante com o táxon exato, permanece; não comprova perícia profissional. Consultas ascendentes e descendentes das 12 células concordaram em metadados e dimensões. A dimensão menor original ≥800 px e ausência de ação moderadora na mídia reduziram o conjunto a 89 proxies. Colisões de IDs continuam excluídas inclusive quando uma mídia não passa no filtro de resolução.

## Comparação das alternativas

Cada desenho exige 10 calibrações + 20 testes por gênero, três gêneros, um observador por vaga no universo inteiro. Em cada célula abaixo, máximo / 90 e menor folga de Hall:

| Mínimo por região, gênero e papel | Exposição anterior | Com reconstrução | Com reconstrução e ≥800 px |
|---|---:|---:|---:|
| 0 | 90, +4 | 90, +2 | 89, -1 |
| 1 | 90, +2 | 90, +2 | 89, -1 |
| 2 | 89, -1 | 89, -1 | 89, -1 |

**Decisão:** nenhum desenho é estruturalmente completo sob todos os filtros. Não abrir partições, baixar o mínimo ou relaxar a dimensão para obter uma aprovação artificial. A resolução é um proxy preliminar, não verifica se o peixe está em foco, ocupa área útil, está vivo, nem garante licença, taxonomia ou independência da captura. A exposição conhecida continua incompleta, e nenhuma foto foi aberta, adquirida, treinada ou pontuada nesta rodada. A comparação mista não mede transferência geográfica. O objetivo de ≥80% top-1 independente para espécies costeiras brasileiras permanece não demonstrado. A próxima rota deve aumentar fontes independentes ou avaliar uma hipótese de espécies brasileiras em gêneros com suporte melhor, preservando o piloto Acanthurus sem reclassificar este negativo como sucesso.

Reprodução: `PYTHONPATH=src:. python -m experiments.rank_quality_exposure_preflight --archives <diretório-privado>`.

[Resultado agregado](ACANTHURUS_GENUS_QUALITY_EXPOSURE_AGGREGATE.json).
