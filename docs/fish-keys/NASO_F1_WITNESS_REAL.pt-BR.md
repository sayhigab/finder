# Naso F1 — reprodução real da testemunha documental

30/12/2026 UTC. A execução do novo CLI `naso-field-witness` consultou uma vez os endpoints públicos documentados, sem arquivos de imagem, treino ou inferência. As contagens agregadas do [estudo do grafo](NASO_FIELD_GROUP_DISJOINT_PREFLIGHT.pt-BR.md) e da [alternativa de corte](NASO_FIELD_EDGE_CUT_PREFLIGHT.pt-BR.md) foram reproduzidas integralmente, inclusive os dois reinícios determinísticos (1.081 e 1.085 proxies retidos). Não havia hash do snapshot bruto original, logo igualdade de agregados não é prova de byte-identidade. [JSON real agregado](NASO_F1_WITNESS_REAL_AGGREGATE.json) sem conteúdo individual; manifesto, hash do snapshot bruto, chave local HMAC, fotos/IDs e atribuições não são publicados.

- 1.814 observações de origem, 1.490 observações geográficas filtradas, 1.192 proxies de captura, 493 vértices e 781 arestas ponderadas. Um ID de foto conflitante entre espécies foi excluído em ambas as associações.
- 1.085 proxies retidos pelo corte, 107 excluídos por ligação entre bancos. Mais 103 proxies de congêneres atribuídos ao banco de treino são excluídos do uso, respeitando controles apenas na calibração/teste: 982 proxies candidatos restantes. Após exclusão, contagens de sobreposição de observadores, células espaciais e componentes entre splits iguais a zero; 76 componentes retidos. Não equivale a independência biológica certificada, grupos reais de fotógrafo/expedição ou elegibilidade de fotos.
- Cada linha do manifesto privado ainda tem revisão de direitos, modalidade, rótulo, identidade de captura, fotógrafo, coorte e duplicata pendentes, `model_eligible=false`. A data observada do iNaturalist não comprova captura original.

## Sensibilidade prospectiva para reduzir sobreposição de pré-treino

O backbone genérico DINOv2 foi lançado em 2023; limitar teste a capturas efetivamente posteriores a 31/12/2023 é uma precaução antes de resultados, não prova de ausência de pré-treino. A data de upload não serve. A seguinte triagem usa apenas `observed_on` pós-corte dentro da testemunha hipotética, sem fixar split:

| Categoria | Proxies pós-corte teste | Observadores | Células | Componentes |
|---|---:|---:|---:|---:|
| *N. brevirostris* | 22 | 10 | 13 | 7 |
| *N. lituratus* | 53 | 26 | 29 | 12 |
| *N. unicornis* | 53 | 25 | 27 | 14 |
| *N. vlamingii* | 20 | 4 | 11 | 4 |
| *N. elegans* (controle) | 13 | 8 | 9 | 5 |
| Outros *Naso* (controle agrupado) | 42 | 13 | 27 | 8 |

*Vlamingii* falha no piso de cinco observadores/componentes nesta subamostra, apesar de 20 proxies. Não reduzir o mínimo para encaixar a testemunha. Além disso, o desafio *lituratus/elegans* não tem células compartilhadas no teste desta alocação. No inventário global de 1.192 proxies (antes dos cortes), há somente três células comuns, com 15 proxies *lituratus* e quatro *elegans*; no subconjunto pós-2024, duas células comuns, sete e três proxies respectivamente. Esses números são proxies geográficos, não prova de simpatria ou indivíduos. Mesmo o inventário global não atende dez por táxon em células compartilhadas; a robustez anatômica contra este contraste permanece **não demonstrada**.

## Continuação

Revisar pixels, identificação, direitos, sessão e autoria verdadeira, além de outras fontes/controles negativos. Recomputar o grafo e a seleção prospectiva com data de captura pós-lançamento e novos controles no mesmo grafo. Não reutilizar esta testemunha como divisão congelada ou como selo de qualidade. Se uma classe provisória não alcançar suporte adequado, registrar justificativa biológica/documental de omissão antes de qualquer score; nunca escolher por desempenho. Nenhum treino, modelo, inferência, acurácia ou promessa de 80% nesta execução.
