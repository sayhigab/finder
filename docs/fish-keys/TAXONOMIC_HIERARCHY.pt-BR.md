# Identificação hierárquica e abstenção — Finder

Requisito de Gabriel em 26/12/2026: o sistema deve informar a identificação mais específica defensável, e não obrigatoriamente uma espécie. Exemplo conceitual: se uma imagem de peixe sustenta uma família, mas não distingue espécies, retornar essa família e justificar o limite. A tainha é apenas um exemplo de comportamento, não o grupo escolhido para treino.

## 1. Representação de taxonomia

Espécie ⊂ gênero ⊂ família ⊂ ordem ⊂ classe ⊂ filo ⊂ reino (com subfamílias, subordens, clados intermediários quando a fonte os declara). Essa cadeia é uma hierarquia parcial; não assume número fixo de níveis. Um nome popular pode referir-se a várias espécies ou até famílias, portanto não serve de identificador taxonômico. Usar identificadores de táxon estáveis da fonte escolhida, nome aceito, autor, rank, ancestral e referência versionada/data; manter nome/combinação original da publicação, sinonímia e mudança de classificação separados. A mesma espécie não deve tornar-se duas classes devido a um sinônimo ou grafia. Conferir fontes contemporâneas como [Catalog of Fishes](https://researcharchive.calacademy.org/research/ichthyology/catalog/fishcatmain.asp) e [WoRMS](https://www.marinespecies.org/about.php), respeitando licença e sem espelhar base restrita. Registrar divergência entre autoridades, nunca decidir pela contagem de fontes. Não presumir Perciformes histórico como ordem atual. Para o piloto Roa, a fonte de 2022 identifica gênero Roa e família Chaetodontidae; o Catalog of Fishes consultado em 26/12/2026 situa Chaetodontidae em Acanthuriformes. O [mapeamento factual versionado de famílias/ranks](knowledge/taxonomy-family-lineage.json) registra a fonte e data, incluindo Trachinotidae/Carangiformes e Opistognathidae/Blenniiformes; IDs individuais e sinônimos ainda devem ser resolvidos antes da execução.

### 1.1. Identidades nominais ainda pendentes

A [fila de correspondências pendentes](knowledge/taxonomy-pending.json) é uma lista explícita dos rótulos no corpus principal que ainda não têm correspondência de espécie central verificável. Para cada rótulo preserva-se o nome tal como usado nos registros, os códigos dos relatórios, motivo, ID aceito nulo e `inference_eligible: false`. A fila deve corresponder exatamente aos rótulos do corpus não contidos no crosswalk de espécies. Não equivale a espécies inválidas, nem a ausência do animal. Um mapa nominal bem-sucedido remove o rótulo da fila apenas quando nome, rank, ID aceito e cadeia de ancestralidade têm verificação; não muda automaticamente o conceito ou a identificação dos indivíduos estudados.

Uma leitura integral da versão publicada também pode revelar uma remissão sem destino, uma terminação composta ou grafia divergente. Esses casos são preservados no relatório, sem inventar o ramo faltante ou fundir nomes; podem sustentar perfis contextuais independentes, não uma árvore executável. Uma sinonímia ou mudança de combinação entre autoridades não autoriza transferir um caráter para um descendente, nem um nome histórico para material novo.

### 1.2. Subfamílias atuais dos ciprinídeos

O [crosswalk independente de gêneros CAS](knowledge/taxonomy-cas-genus-ranks.json) documenta nomes aceitos e identificadores de gênero (genid), subfamília, família, subordem, ordem e classe conforme o Catalog of Fishes. A classificação histórica Barbinae nas chaves chinesas de 2000 abrange gêneros hoje distribuídos entre subfamílias distintas; o vínculo nomenclatural atual não permite transferir o diagnóstico histórico à circunscrição moderna. Os nomes e ranks de pais são registrados como a autoridade os declara, sem inventar identificadores quando não disponíveis. WoRMS continua uma cadeia separada. Todas as relações são documentais, sem inferência de caráter.

Os [nomes de subespécies históricas](knowledge/taxonomy-historical-subspecies.json) preservam o trinômio e o rank tal como lidos nas chaves digitais, com identificação explícita das correspondências nominais WoRMS a espécies atualmente aceitas, quando recuperadas, e a Cadeia CAS separada. Por exemplo, a mudança da circunscrição de Spinibarbus denticulatus polylepis e Percocypris pingi retrodorsalis recebe resultados diferentes nas duas autoridades. Os casos sem registro exato WoRMS não ganham ID por truncamento do trinômio; a informação de outra autoridade mantém seu próprio status, inclusive incerto. Nenhuma correspondência reidentifica amostras históricas ou autoriza fundir perfis.

## 2. Inferência do nível mais específico

1. O componente visual localiza o indivíduo, classifica ou estima caracteres observáveis com incerteza; qualidade e visibilidade são entradas. A ausência de observação NÃO significa ausência da estrutura.
2. A identificação baseada em conhecimento compara cada candidato com evidência compatível/incompatível e não disponível. Intervalos amostrais de literatura não são restrições absolutas. Estágio, sexo, condição e método de observação são preservados. Incorporar desconhecidos fora do catálogo; não escolher automaticamente um dos taxa estudados.
3. Agregar evidências de candidatos por ancestrais usando uma classificação versionada. Exemplo: se as espécies candidatas A e B forem do mesmo gênero, e houver suporte independente para esse gênero, retornar gênero; se forem gêneros diferentes com evidência para uma família comum, retornar família. Se há candidatos plausíveis de famílias diferentes de uma ordem, só informar ordem se sustentada. Encontrar o ancestral comum mais específico é uma heurística de reconciliação, não prova taxonômica nem confiança por si só; classes omitidas do catálogo podem invalidar a conclusão.
4. Calibrar separadamente confiança em espécie, gênero, família, ordem e rejeição do desconhecido em dados independentes. Predições devem ser consistentes com a hierarquia. Evitar somar escores não probabilísticos e chamá-los de probabilidades. Fallback não é um erro oculto: registrar rank final, candidatos, razões, observações faltantes, fonte e se uma imagem adicional ajudaria. Se não houver evidência suficiente nem para ordem, abster-se explicitamente.

## 3. Contrato de saída proposto (subconjunto documental implementado)

O [reconciliador offline](TAXONOMIC_RECONCILE_OFFLINE.pt-BR.md) implementa somente tentative_rank/abstain, sem classificador, confiança ou promoção a supported_rank. O restante do contrato continua prospectivo.

| Campo | Descrição |
| --- | --- |
| taxon | Nome aceito, ID da autoridade, rank, linhagem, versão/data da referência ou null. |
| identification_status | supported_rank, tentative_rank ou abstain; nível e status são separados. |
| alternatives | Candidatos plausíveis e respectivos ranks e evidências, sem probabilidades não calibradas. |
| supporting_observations / conflicting_observations | Caráter, valor observado, modalidade, referência do perfil; não confundir com valores esperados. |
| missing_observations | Caracteres não visíveis/indeterminados ou foto necessária; motivo. |
| calibrated_confidence | null até calibração; quando disponível, confiança no rank específico, não em todos os ancestrais indistintamente. |
| limitations | Escopo das chaves e cobertura dos dados; tratamento de desconhecidos. |

**Exemplo hipotético de resposta, sem foto analisada:** “Os caracteres visíveis são compatíveis com a família Mugilidae. A espécie ainda não pode ser determinada com segurança pela imagem. A identificação precisaria de caracteres adicionais.” Só apresentar nome comum se fonte e contexto o sustentarem. Explicar características que realmente foram observadas, não apenas copiar o diagnóstico da família.

## 4. Plano de validação

Separar treino/calibração/teste por indivíduos e origem, registrar taxonomia usada nos rótulos, reservar espécies e gêneros não vistos na formação e grupos visualmente parecidos. Avaliar top-1 por rank, macro-F1 por rank, profundidade média da identificação, taxa de abstenção correta, resposta incompatível com ancestral verdadeiro, falsa aceitação de desconhecidos e curva risco–cobertura. Medir também desempenho quando oculta região discriminante ou quando a fonte descreve divergência real. Acerto de família não conta como acerto de espécie. A meta de ≥80% top-1 de espécie em avaliação independente continua distinta de qualquer sucesso de identificação parcial. Comparar classificador visual direto com modelo de caracteres + motor hierárquico; sem treinar ou alegar métricas até delimitação e dados adequados.

Este documento complementa [esquema de conhecimento](KNOWLEDGE_SCHEMA.pt-BR.md). A necessidade é científica e funcional, não apenas uma frase diferente na interface.

## Autoridades e classes dos peixes cartilaginosos

Na classificação atual do [Catalog of Fishes](https://www.calacademy.org/scientists/catalog-of-fishes-classification/), as famílias teleósteas aqui estudadas estão em Actinopteri (classe; corrigindo o rótulo anterior Actinopterygii), enquanto tubarões e raias estão em Elasmobranchii. Os mapeamentos explícitos da fonte são separados em [Actinopteri](knowledge/taxonomy-family-lineage.json) e [Elasmobranchii](knowledge/taxonomy-family-lineage-elasmobranchii.json). WoRMS usa Teleostei como classe, Actinopteri como superclasse, Actinopterygii como gigaclasse; Elasmobranchii como classe com subclasses e infraclasses próprias. Não achatar/mesclar as hierarquias. CAS reconhece Carchariidae para Carcharias, enquanto WoRMS o coloca em Odontaspididae; registrar ambos e nunca promover certeza de família por uma combinação arbitrária de autoridades. O mesmo vale para Holocentridae (CAS Beryciformes, WoRMS Holocentriformes) e Lutjanidae (CAS Acanthuriformes, WoRMS Eupercaria incertae sedis1).

Quimeras são tratadas no mapa separado de [Holocephali](knowledge/taxonomy-family-lineage-holocephali.json), classe na classificação CAS, e nas cadeias próprias WoRMS. Fatos do rank família em [KEY-894](rank-evidence/KEY-894-FAMILIES.jsonl) não se convertem em atributos de cada espécie descendente.

## Crosswalk de nomenclatura para evidências supraespecíficas

O arquivo [taxonomy-rank-identities.json](knowledge/taxonomy-rank-identities.json) resolve separadamente os rótulos de rank da pasta [rank-evidence](rank-evidence/README.pt-BR.md) a identificadores estáveis WoRMS. É uma seleção de consultas de 26/12/2026, não um espelho do catálogo. Cada associação contém rank original, nome/ID de origem, nome/ID/rank aceito, status de nomenclatura, relatórios de procedência e consultas de nome e linhagem; cada nó traz seu ancestral imediato naquela autoridade. Homônimos foram discriminados por escopo taxonômico e autoridade expressos no relatório (p. ex. Gonostoma em Gonostomatidae, não Dorosomatidae; Chromis em Pomacentridae, não Cichlidae; Antennarius Daudin, não o taxon inquirendum de Cuvier). Nome alternativo e sinônimo não provam equivalência de circunscrição; não reatribuir amostras de conceitos antigos. Dados históricos permanecem segregados.

O crosswalk é exclusivamente documental e tem flag `inference_eligible: false`. Não transforma caráter genérico em atributo de espécies, nem autoriza transferir caracteres de gênero histórico para o conceito moderno ou de uma família a gêneros. A lista de pendências retém nomes sem resolução inequívoca, a serem revisados, não completados por aproximação. Os nós em comum com o [ledger de espécies](knowledge/taxonomy-identities.json) devem concordar na mesma autoridade/versionamento; as relações do Catalog of Fishes continuam separadas. A cadeia de cada rank fornece os candidatos hierárquicos pertinentes, não a confiança ou a prova de identificação.

Nomenclatura: WoRMS Editorial Board (2026), World Register of Marine Species, VLIZ, https://doi.org/10.14284/170, [dataset CC BY 4.0](https://www.marinespecies.org/imis.php?dasid=1447); [serviço REST oficial](https://www.marinespecies.org/rest/). Consulta pontual, sem conteúdo de imagens.
