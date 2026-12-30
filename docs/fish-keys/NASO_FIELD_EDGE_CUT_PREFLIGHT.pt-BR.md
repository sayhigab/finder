# Finder — Naso: alternativa de corte de arestas sem compartilhar observadores ou células
30/12/2026. Complemento da [auditoria sem corte](NASO_FIELD_GROUP_DISJOINT_PREFLIGHT.pt-BR.md). Neste segundo desenho, descartar ligações entre grupos em vez de conservar integralmente os componentes originais. O resultado negativo do grafo sem corte permanece válido. Este desenho usa exclusivamente metadados, sem resultados de modelo, sem aquisição/inspeção de imagens, sem seleção final de classes ou divisão definitiva. Nenhum ID de observador, observação, foto, coordenada ou atribuição pessoal foi salvo.

## Repetição e base
Uma única nova consulta oficial, páginas 1–10, intervalo 1,25 s entre páginas:
https://api.inaturalist.org/v1/observations?taxon_id=52453&quality_grade=research&photo_license=cc-by,cc0&captive=false&per_page=200&order_by=id&order=asc&page=1
Mesma filtragem do relatório precedente, WoRMS https://www.marinespecies.org/rest/AphiaChildrenByAphiaID/205230?marine_only=true&offset=1 , exclusivamente geojson público não obscurecido, acurácia conhecida ≤5 km, células 0,25°. Reprodução exata: 1.814 registros, 1.490 observações geográficas elegíveis, 1.192 proxies espécie × observador × dia × célula, 493 vértices (259 observadores + 234 células), 781 arestas ponderadas observador × célula × categoria (pesos = proxies). Categoria outros Naso é apenas controle agregado descritivo, não rótulo final. Célula angular não representa local de mergulho comprovado. Não são indivíduos confirmados.

## Alternativa 1: MILP de corte básico
Atribuir cada vértice observador ou célula a exatamente uma das três partições. Retém-se uma aresta se e somente se seus dois extremos pertencem à mesma partição; ligações cruzadas excluídas, sem compartilhar observador nem célula. Variáveis binárias x[v,s], y[e,s] = AND(x[u,s],x[c,s]); auxiliares r[categoria,v,s] ≤ soma de y incidentes dessa categoria, para exigir observadores e células distintos. Para cada uma das seis categorias e cada partição, exigir 30/15/20 proxies (treino/validação/teste), ≥5 observadores e ≥2 células. Maximizar soma de pesos das arestas retidas.

SciPy 1.17.0 / HiGHS, 6.672 variáveis, 10.426 linhas, limite 30 s e gap relativo tolerado 3%. Retornou status 0/solução com gap 0,02405 (não prova ótimo exato); limite superior 1.192 e testemunha 1.164 proxies retidos, 28 cortados. A solução cumpre as restrições básicas nas seis categorias. Entretanto, recálculo do grafo residual mostrou menos de cinco componentes independentes em várias células categoria × partição (por exemplo, teste de brevirostris, lituratus e unicornis com um componente). Portanto, essa solução NÃO atende protocolo ampliado e não pode ser adotada.

## Alternativa 2: 15 bancos, garantia conservadora de componentes
Cinco bancos distintos dentro de cada partição (15 no total). Cada observador e célula é atribuído a somente um banco, consequentemente a somente uma partição. Retém-se unicamente arestas com ambos extremos no mesmo banco; isto corta também algumas arestas dentro de uma partição, o que é uma exigência mais forte, não um enfraquecimento. Exigir pelo menos um proxy de cada categoria em cada banco: isso garante cinco componentes distintos por categoria × partição e pelo menos cinco observadores e cinco células distintos, pois bancos nunca compartilham vértices. Exigir também mínimos totais de proxies por categoria × partição 30/15/20.

Heurística determinística limitada, semente 20261230; vértices e arestas ordenados deterministamente por chaves canônicas somente em memória. Inicializar bancos aleatórios, propor mudança de banco de um vértice (60% banco de vizinho aleatório quando existente; 40% banco aleatório), atualizar incrementalmente as arestas internas desse vértice e totais por categoria/banco/partição. Objetivo de busca = número de proxies retidos - penalidades; 100 por categoria ausente num banco; 18 por proxy abaixo de mínimo da categoria/partição. Aceitar melhoria ou, caso contrário, com probabilidade exp(delta/temperatura). Temperatura 12*(1-it/100000)+0,10. Planejadas até três reinicializações de 100.000 iterações para cada escopo, começando seis categorias; parar após segunda reinicialização caso penalidade zero. Primeira encontrou penalidade zero e 1.081 retidos; segunda penalidade zero e 1.085 retidos. Não foram necessários escopos reduzidos. Esta é testemunha viável heurística, não prova de ótimo global; atribuições brutas não foram conservadas. As colunas de treino dos congêneres controles representam somente a distribuição hipotética do grafo; o protocolo F1 proíbe controles no treino e essas linhas devem ficar excluídas antes de qualquer modelo. Outros peixes e não peixes ainda não estão presentes.

Recalcular grafo residual incluindo todas as categorias, com componentes conectados pelos observadores e células. Avaliar independentemente cada categoria × partição. A alocação satisfez todos os critérios, incluindo ≥5 componentes em cada célula categoria × partição.

## Resultado agregado da testemunha de 15 bancos

1.085/1.192 proxies retidos (91,02%), 107 removidos (8,98%). Valores em cada coluna: proxies / observadores distintos / células distintas / componentes conectados distintos.

| Categoria | Treino | Validação | Teste | Total retido / antes | Cortados |
|---|---|---|---|---:|---:|
| N. brevirostris | 42 / 22 / 23 / 10 | 30 / 19 / 15 / 12 | 39 / 19 / 25 / 8 | 111 / 119 | 8 |
| N. lituratus | 72 / 36 / 25 / 10 | 91 / 44 / 25 / 10 | 116 / 57 / 43 / 10 | 279 / 315 | 36 |
| N. unicornis | 168 / 37 / 28 / 13 | 69 / 38 / 25 / 17 | 107 / 51 / 41 / 14 | 344 / 371 | 27 |
| N. vlamingii | 39 / 21 / 21 / 10 | 25 / 13 / 16 / 10 | 32 / 9 / 16 / 6 | 96 / 104 | 8 |
| N. elegans (controle explícito) | 53 / 21 / 22 / 7 | 20 / 15 / 15 / 13 | 42 / 21 / 16 / 7 | 115 / 129 | 14 |
| Outros Naso (controle agregado) | 50 / 20 / 23 / 7 | 29 / 10 / 12 / 6 | 61 / 21 / 39 / 8 | 140 / 154 | 14 |

Perdas relativas de proxies por categoria: brevirostris 6,7%; lituratus 11,4%; unicornis 7,3%; vlamingii 7,7%; elegans 10,9%; outros 9,1%. As perdas não são aleatórias: privilegia-se compatibilidade da rede observador/célula e cobertura por categoria. Essa seleção pode alterar distribuição geográfica, composição de observadores, período, qualidade e prevalência. Não extrapolar para desempenho em populações naturais. A divisão está desbalanceada (p. ex. lituratus testa mais do que treina); o objetivo da testemunha foi retenção e mínimos, não balanceamento final. Precisará de pré-registro, amostragem e auditoria completas antes de qualquer treinamento.

## Conclusão e portas que continuam fechadas
Existe testemunha de viabilidade de metadados para os mínimos pretendidos de etapa de campo usando corte de arestas e bancos independentes, ao contrário do desenho sem corte. Não é uma coorte final: nenhuma foto foi inspecionada e nenhum indivíduo real, local de mergulho, fotógrafo distinto, duplicata visual, data de sessão, coorte independente ou descrição anatômica foi certificado. A célula grosseira tem bordas artificiais e não prova que células vizinhas são locais independentes. Uma validação real deve agregar por observador, autor/licenciador se diferente, sessão, local/expedição, duplicatas visuais e qualquer outra ligação verificável, reaplicar cortes e confirmar direitos/fotografias/labels. É possível que a elegibilidade real caia abaixo dos mínimos. Também não se sabe se os outros congêneres têm suporte suficiente individualmente; pool não pode ocultar esse problema. Não utilizar esta testemunha como métrica, classe definitiva, promessa de desempenho ou autorização de treinamento. Nenhum pixel e nenhum dado bruto pessoal ou espacial foram persistidos.

## Reprodução local versionada da testemunha (sem imagens)

`finder-audit naso-field-witness` reimplementa a consulta/ordenação, colapso de proxies e busca histórica (seed 20261230, 100.000 iterações/restart, até três restarts por escopo 6→5→4, mesma ordem de chamadas RNG, temperatura/penalidades e parada após o segundo restart quando penalidade zero). O grafo residual e o objetivo são recalculados independentemente da busca. Não reproduz o MILP de três splits. Não declara ótimo global, classes, divisão final ou autorização de treino.

Entrada local explícita JSON v1: `{"schema_version":1,"worms":[...],"pages":[...]}`, com registros WoRMS e páginas completas iNat (`results,total_results`) nas ordens e filtros acima. Dados brutos de metadados são privados, inclusive coordenadas e IDs. Não versionar o snapshot. Uso padrão **sem rede**:

```bash
finder-audit naso-field-witness --metadata /private/snapshot.json --output runs/naso-witness-01
```

Alternativamente, e apenas por escolha explícita, o comando consulta as duas APIs de metadados oficiais em memória, até 10 páginas iNat (intervalo 1,25 s), sem baixar fotos ou persistir resposta bruta:

```bash
finder-audit naso-field-witness --fetch-public-metadata --output runs/naso-witness-live-01
```

O relatório agregado compara totais conhecidos (incluindo 1.192 proxies, 493 vértices, 781 arestas, contagens por categoria e tamanho do componente gigante) e valida paginação, ordem, unicidade de IDs e snapshot taxonômico. Se houver drift agregado, por padrão não roda a heurística; `--allow-snapshot-drift` permite nova análise explicitamente, sem afirmar reprodução histórica. Paginação inválida ou taxonomia divergente permanece bloqueada mesmo com essa opção. A correspondência de agregados, dos dois restarts esperados e de todas as células testemunha reprodução desses invariantes, não identidade byte-a-byte do snapshot antigo: não existe hash original. O hash da entrada atual é para integridade, não prova histórica.

A testemunha original contém controles no treino porque reproduz a busca anterior de seis categorias, não porque F1 aceita negativos no treino. O relatório adicional pós-exclusão de controles em treino recalcula componentes, suporte e cruzamentos; qualquer exportação candidata exclui esses controles (split proposto vazio), além dos cortes de bancos. Também apresenta suporte de proxies no teste por categoria com `observed_on` a partir de 2024-01-01, data de corte prospectiva conservadora para investigar pré-treino visual. É metadado de observação, não data garantida de captura nem ausência comprovada do pré-treino. Não altera a alocação histórica e pode motivar nova auditoria prospectiva antes de F1. Relatar sítios agregados compartilhados *lituratus/elegans*, sem coordenadas e sem prova de coocorrência.

### Exportação candidata estritamente privada, opcional

Somente quando a testemunha recalculada tem suporte de proxies e reprodução dos invariantes (ou nova análise explicitamente autorizada via drift), pode-se solicitar uma fila privada JSONL de candidatos e exclusões. Escolher caminhos absolutos fora de qualquer repositório, separados do diretório agregado e sob diretório POSIX owner-only já existente (modo 0700); ambos os argumentos são obrigatórios. O arquivo de manifesto deve ser novo. Chave HMAC-SHA256 aleatória de 32 bytes é gerada localmente em caminho separado se não existir; chave existente deve ser arquivo regular owner-only de 32 bytes. Arquivos 0600, sem permitir sobrescrita, não armazenar chave em repositório ou saída agregada.

```bash
finder-audit naso-field-witness --metadata /private/snapshot.json --output runs/naso-witness-private-01 --private-manifest /private/naso-candidates.jsonl --hmac-key /private/naso-key.bin
```

A fila privada usa tokens HMAC distintos por namespace para foto, observação, observador proxy, célula proxy, evento e captura; nenhuma coordenada, data individual ou ID bruto de observador/observação emitida. Por proxy retém metadados da primeira observação elegível (foto individual permissiva de menor ID nela), ID/URL literal/código de licença/atribuição da foto apenas no JSONL privado, link de página candidato para verificar direitos, papel provisório, banco, exclusão ou split proposto. Atribuição pode conter dados pessoais, não compartilhar o arquivo. Toda linha mantém revisão de coorte/fotógrafo/modalidade/rótulo/direitos/identidade/duplicatas pendente e `model_eligible=false`; **não é o manifesto F1**. Cortes, inclusive dentro de um split por bancos diferentes, ficam `group_bridge_conflict`; controles no treino ficam `control_assigned_train`. Não reclassificar silenciosamente nem mover ao teste. O relatório público sempre contém apenas agregados, parâmetros e hashes de integridade, sem caminhos, atribuição, coordenadas, IDs individuais ou dados brutos. Em caso de drift/inviabilidade sem novo testemunho suportado, nenhum manifesto ou chave é criado.

A revisão por pixels de uma amostra preliminar já mostrou variabilidade de modalidade/visibilidade; a testemunha documental não garante as mesmas classes ou grupos depois de revisão de direitos e imagens. Aplicar os gates [F1](NASO_FIELD_ONLY_PROTOCOL.pt-BR.md) e controles negativos ausentes (outros peixes e não peixe) separadamente. Nenhuma inferência, treino, precisão ou capacidade de identificação é produzida por este comando.
