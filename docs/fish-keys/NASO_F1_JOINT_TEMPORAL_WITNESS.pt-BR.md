# Naso F1 — reprodução da testemunha conjunta temporal (30/12/2026)

**Viabilidade de metadados, não uma divisão final de dados.** A primeira amostra histórica de controles não continha proxies posteriores ao corte em 01/01/2024. Foram então predefinidas cinco consultas específicas de observações recentes, sem recuperar pixels: *Acanthurus*, *Ctenochaetus*, *Zebrasoma*, *Tridacna* e *Linckia laevigata*. Rótulo comunitário ativo e espécie aceita, status research-grade, licença CC BY/CC0, não cativo declarado, zero desacordos registrados e georreferência pública apropriada foram filtros de metadados, não constatações de verdade por especialista. Consulta oficial `https://api.inaturalist.org/v1/observations` com taxon_id, d1=2024-01-01, quality_grade=research, photo_license=cc-by,cc0, captive=false, per_page=200, order_by=id, order=asc, page=1. Nomenclatura conferida em WoRMS REST.

A reprodução independente recuperou os mesmos agregados: 611 novos proxies (406 outro peixe, 205 potencial não peixe), mais 1.192 previamente selecionados de *Naso*, total 1.803; 649 vértices, 1.113 arestas ponderadas, 78 observadores proxy e 103 células proxy compartilhados entre os conjuntos. O algoritmo de 15 bancos, cinco por partição, reteve 1.492 e cortou 311 com penalidade zero. Os valores abaixo são proxies agrupados, não fotos rotuladas ou capturas confirmadas.

| Categoria | Treino | Validação | Teste |
|---|---:|---:|---:|
| *N. brevirostris* | 30 | 53 | 21 |
| *N. lituratus* | 57 | 152 | 53 |
| *N. unicornis* | 135 | 157 | 42 |
| *N. vlamingii* | 31 | 38 | 21 |
| *N. elegans* | 0 | 62 | 17 |
| Outros *Naso* | 0 | 80 | 26 |
| Outros peixes | 0 | 238 | 103 |
| Potenciais não peixes | 0 | 108 | 68 |

Cada categoria e partição aplicável cumpriu os mínimos de quantidade, observador, célula e componente na representação proxy, inclusive mínimo cinco componentes. Os controles não entram no treino. A regra de teste posterior ao corte e a testemunha por componentes não resolvem confundimento ambiental: **apenas uma célula proxy compartilhada no teste para *N. lituratus* e *N. elegans*, com 2/1 proxies**, insuficiente para o desafio de robustez de local compartilhado. A estrutura é candidata, revisões podem reduzir suporte. Nenhuma coordenada, ID de observador, nome pessoal ou mapa de partição foi publicado.

## Proveniência das 40 fotografias recentes

Na [onda de visibilidade](NASO_F1_WAVE1_VISIBILITY.pt-BR.md), o acesso direto a uma página de foto retornou HTTP 403 e foi interrompido. A API oficial de observações, usada originalmente para os metadados, forneceu independentemente o vínculo exato entre as 40 observações e seus IDs de foto mediante conferência privada de tokens HMAC e correspondência literal de ID. Sete consultas de espécie (páginas delimitadas) e uma consulta em lote de cinco observações exatas completaram a recuperação. Resultados:

- 40/40 rótulos comunitários e nomes de táxon correspondem aos metadados anteriores; 40/40 discordâncias registradas iguais a zero.
- 32 registros com uma concordância comunitária, sete com duas e um com três. **Concordância comunitária não é diagnóstico especialista**; nenhum rótulo confirmado como verdade de referência.
- 32 fotos CC BY, oito CC0, com código da licença, atribuição e URL da foto coincidentes. Absoluta distinção entre licença de foto, metadados e direitos do modelo.
- Os 40 originais, hashes e atribuições foram verificados e permanecem privados. A proveniência recuperada não confirma agrupamento/captura, modalidade, oclusão, controle negativo ou identidade do fotógrafo.

O conjunto de proxies e as evidências individuais permanecem em área privada, todos `model_eligible=false`, sem divisões finais, treino real, pesos especializados ou métricas de identificação. O protocolo F1 não pode ser promovido enquanto os portões de revisão e desafio de co-localização não forem resolvidos. [Protocolo](NASO_FIELD_ONLY_PROTOCOL.pt-BR.md).
