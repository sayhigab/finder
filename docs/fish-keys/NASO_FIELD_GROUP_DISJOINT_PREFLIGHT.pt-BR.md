# Finder — Naso: viabilidade de partição independente na etapa de campo
30/12/2026. Auditoria apenas de metadados públicos; nenhuma imagem baixada/inspecionada, nenhum treinamento ou pontuação de modelos, nenhuma classe final selecionada. A unidade de localização abaixo é célula angular pública aproximada, não local de mergulho real. Não foram salvos identificadores de observadores, IDs de fotos/observações, coordenadas ou atribuições pessoais.

## Fonte e filtros
API oficial iNaturalist, gênero 52453:
https://api.inaturalist.org/v1/observations?taxon_id=52453&quality_grade=research&photo_license=cc-by,cc0&captive=false&per_page=200&order_by=id&order=asc&page=1
Páginas 1–10 (200 observações nas primeiras nove, 14 na última), consultadas sequencialmente com intervalo de 1,25 s entre solicitações. Total informado 1.814 e 1.814 IDs distintos, sem alteração de total entre páginas. WoRMS: https://www.marinespecies.org/rest/AphiaChildrenByAphiaID/205230?marine_only=true&offset=1 , 21 espécies aceitas.

Elegibilidade: taxon.name exato aceito e rank species; taxon.id igual a community_taxon_id; research grade, captive=false; num_identification_disagreements=0 e identification_disagreements_count ausente ou zero; foto individual com licença cc-by ou cc0, ID, atribuição não vazia, não oculta; observador e dia ISO presentes. Primeiro mapa de IDs de mídia para rótulos exatos em todas as observações; qualquer ID com mais de um rótulo exclui todas as observações afetadas. Reuso de mesma foto entre observações do mesmo rótulo: manter primeira elegível por ID crescente. Não contar imagens adicionais da mesma observação.

Resultados: 14 excluídas por discordância; uma foto compartilhada entre rótulos afetou duas observações, ambas excluídas. Nenhum outro filtro nessa ordem excluiu observações. 1.798 observações de metadados elegíveis antes de restrição geográfica. Contagens por espécie: lituratus 505, brevirostris 176, unicornis 527, tonganus 14, brachycentron 78, vlamingii 173, elegans 194, hexacanthus 62, annulatus 24, fageni 5, caesius 3, mcdadei 3, caeruleacauda 9, lopezi 6, thynnoides 5, minor 14. Licença do metadado não substitui a foto; toda observação ainda requer auditoria visual e direitos individuais antes de uso efetivo.

## Agrupamento conservador (algoritmo)

Usar exclusivamente geojson público Point quando obscured=false, geoprivacy e taxon_geoprivacy ausentes/open, coordenadas válidas dentro dos limites. Não solicitar coordenadas privadas. Acurácia preferencial public_positional_accuracy; quando ausente, positional_accuracy apenas para registros públicos não obscurecidos. Excluir acurácia ausente/negativa ou >5 km; repetir sensibilidade com limite 1 km. Célula determinística: floor((lon+180)/largura), floor((lat+90)/largura), largura 0,25° ou 0,5°. A célula é proxy grosseiro com fronteiras artificiais e não comprova locais ou indivíduos distintos. Excluir local desconhecido. Células vizinhas poderiam representar o mesmo local biológico; este teste não é suficiente para certificar independência real.

Deduplicar conservadoramente por tupla espécie, observador, dia, célula: denominador denominado proxy de captura, não indivíduo verificado. Cada observador e cada célula são vértices de grafo bipartido; cada proxy cria aresta. Construir componentes conectados sobre todos os táxons, inclusive N. elegans e demais congêneres. Não separar um vértice entre partições: atribuição é de componente inteiro. Alternativas previamente definidas para remover observadores-ponte: excluir todas as observações de quem visita mais de 3, 2 ou 1 células distintas, sem olhar rótulo/desempenho, e recalcular o grafo; não subdividir observador ou célula.

Viabilidade exata de atribuição: MILP binário (SciPy 1.17.0, HiGHS); x[g,s] pertence a {0,1}, soma_s x[g,s]=1 para cada componente g e partição s. Para cada categoria avaliada e partição, soma de proxies ≥30 treino, ≥15 validação, ≥20 teste; pelo menos 5 observadores distintos e 2 células distintas por categoria em cada partição. Como componentes disjuntos não compartilham observadores/células, estes números somam sem duplicar entre componentes. Sem objetivo de desempenho (objetivo zero). Executado para quatro candidatos brevirostris/lituratus/unicornis/vlamingii, para candidatos + elegans explícito, e para candidatos + elegans + pool descritivo de demais Naso (o pool não é definição final de classe). Todos os 30 problemas retornaram status 2/infeasible, sem solução primal. Não foi produzido split definitivo.

## Resultados agregados do grafo

| Célula | Acurácia máx. | Máx. células por observador | Obs. geográficas antes de poda | Obs. removidas pela poda | Observadores removidos | Proxies restantes | Observadores | Células | Componentes | Maior componente (proxies) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,25° | 5 km | sem poda | 1490 | 0 | 0 | 1192 | 259 | 234 | 43 | 994 |
| 0,25° | 5 km | 3 | 1490 | 683 | 29 | 644 | 230 | 148 | 67 | 290 |
| 0,25° | 5 km | 2 | 1490 | 829 | 47 | 540 | 212 | 134 | 81 | 161 |
| 0,25° | 5 km | 1 | 1490 | 1089 | 105 | 328 | 154 | 90 | 90 | 98 |
| 0,5° | 5 km | sem poda | 1490 | 0 | 0 | 1187 | 259 | 183 | 38 | 996 |
| 0,5° | 5 km | 3 | 1490 | 613 | 24 | 701 | 235 | 122 | 58 | 407 |
| 0,5° | 5 km | 2 | 1490 | 764 | 40 | 583 | 219 | 115 | 68 | 226 |
| 0,5° | 5 km | 1 | 1490 | 1036 | 96 | 362 | 163 | 81 | 81 | 98 |
| 0,25° | 1 km | sem poda | 1380 | 0 | 0 | 1097 | 241 | 217 | 42 | 836 |
| 0,25° | 1 km | 2 | 1380 | 742 | 41 | 516 | 200 | 124 | 77 | 155 |

Os 10 maiores componentes, sem poda, a 0,25°/5 km: 994, 98, 17, 5, 5, 5, 5, 4, 4, 4. Maior componente contém 83,4% dos proxies; a 0,5° contém 83,9%. Observadores multissítio conectam localidades; retirar todos por limiar reduz o componente gigante, mas destrói a quantidade de capturas das espécies menos sustentadas.

### Proxies por categoria antes e depois das podas

| Célula / acurácia / poda | brevirostris | lituratus | unicornis | vlamingii | elegans | outros Naso |
|---|---:|---:|---:|---:|---:|---:|
| 0,25° / 5 km / nenhuma | 119 | 315 | 371 | 104 | 129 | 154 |
| 0,25° / 5 km / >3 | 57 | 182 | 256 | 37 | 66 | 46 |
| 0,25° / 5 km / >2 | 49 | 150 | 228 | 33 | 46 | 34 |
| 0,25° / 5 km / >1 | 24 | 81 | 161 | 18 | 27 | 17 |
| 0,5° / 5 km / nenhuma | 119 | 315 | 370 | 102 | 127 | 154 |
| 0,5° / 5 km / >3 | 64 | 203 | 270 | 37 | 66 | 61 |
| 0,5° / 5 km / >2 | 50 | 164 | 242 | 33 | 56 | 38 |
| 0,5° / 5 km / >1 | 26 | 91 | 175 | 20 | 33 | 17 |
| 0,25° / 1 km / nenhuma | 100 | 290 | 357 | 88 | 118 | 144 |
| 0,25° / 1 km / >2 | 45 | 141 | 226 | 23 | 44 | 37 |

Contagem de proxies, observadores, células por categoria em 0,25°/5 km sem poda:
- N. brevirostris: 119 / 64 / 69; no maior componente: 105 / 52 / 59.
- N. lituratus: 315 / 144 / 96; maior: 295 / 128 / 83.
- N. unicornis: 371 / 134 / 99; maior: 235 / 105 / 77.
- N. vlamingii: 104 / 46 / 53; maior: 94 / 36 / 43.
- N. elegans: 129 / 60 / 54; maior: 114 / 48 / 40.
- Outros Naso: 154 / 55 / 76; maior: 151 / 52 / 73.

Por exemplo, vlamingii tem 94/104 proxies no maior componente, deixando 10 para as duas outras partições; a soma mínima das duas partições menores já é 35. Isso prova inviabilidade sem depender de solver. Com poda >3 em 0,25°, brevirostris 57 <65 e vlamingii 37 <65; em 0,5° os respectivos 64 e 37 também insuficientes. Nenhuma configuração declarou classe ou split final. Reduzir a exigência de independência para obter resultado positivo não é recomendado.

## Limites e próximo passo

A amostra tem indicação de licenças e identificações por metadados públicos apenas, não fotos inspecionadas. Mesmo um split viável exigiria checagem de identidade taxonômica, duplicatas visuais, qualidade e condição subaquática, domínio, indivíduo/captura, agrupamento por autor/licenciador se distinto do observador, local/expedição e equilíbrio. Esta auditoria não testa nenhum destes por pixels. Não demonstra insuficiência universal de todas as possíveis fontes ou algoritmos; demonstra especificamente que o corpus e os critérios simultâneos auditados não sustentam a divisão proposta. Buscar coortes independentes adicionais, particularmente novos observadores e regiões não conectadas ao grafo existente, com licença e rótulo verificáveis; manter a abstenção e a separação de domínios. Não treinar nem publicar métrica com base apenas nesta contagem.
