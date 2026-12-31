# Prospecção escalável por gênero costeiro: disponibilidade antes de escolher modelos

31/12/2026 UTC. A prioridade aprovada continua **Acanthurus** brasileiro; não
selecionamos novos alvos para treino. A busca individual de gêneros com
fotos acadêmicas nem sempre escala. Para reduzir buscas repetitivas,
comparamos três caminhos antes de decidir a fila:

1. Consulta por espécie em literatura e acervos: útil para confirmar
   identidade e direitos do original, porém não garante cobertura suficiente.
2. Triagem ampla por contagem pública e, somente para gêneros candidatos,
   auditoria de grupos de observação: estabelece um limite superior de
   disponibilidade de campo sem depender de desempenho de modelos. Não
   transforma maioria de observações comunitárias em identidade científica.
3. Prospecção de mídia vinculada a ocorrência em OBIS, distinta do filtro
   GBIF `StillImage`: poderia encontrar mídias não indexadas como fotos.

A escolha é usar a segunda para priorizar **investigação**, a primeira
para adquirir material real com direitos e a terceira quando surgirem
novos registros pertinentes. Nenhuma delas reduz os pisos predefinidos
para treino, calibração e teste. Não escolher gênero pelo resultado do
classificador, pela quantidade de fotos da mesma pessoa ou pela facilidade
aparente de um padrão de cor.

## 1. Limite de disponibilidade nominal em toda Actinopterygii

[API iNaturalist v1](https://api.inaturalist.org/v1/docs/), endpoint
`observations/species_counts`, parâmetros `taxon_id=47178` (Actinopterygii),
`place_id=6878` (Brasil), `quality_grade=research`, `captive=false`,
`photo_license=cc-by,cc0`, `d1=2024-01-01`. Mantemos o corte recente e
20 observações nominais como **limite superior de triagem** para o piso
prévio de 20 grupos por classe no teste externo. Uma observação pode conter
muitas fotografias e até vários peixes; a unidade conservadora de intake
permanece grupo de captura, não fotos ou contagem de indivíduos. O filtro
não garante direitos por foto, identificação exata, natureza subaquática,
origem independente, unicidade digital ou revisão científica.

O [script reproduzível](../../experiments/inat_genus_upper_bound.py)
verifica que os resultados são descendentes por contagem, sem IDs repetidos
ou mudança do total, e só conclui quando o prefixo cruza o piso ou esgota
os resultados. As consultas independentes de 200 e 50 entradas obtiveram
368 táxons reportados e o mesmo conjunto de 23 espécies com pelo menos 20
observações nominais; as últimas contagens desses prefixos eram 2 e 11.
Não é inventário completo dos peixes brasileiros, pois só conta táxons
observados e filtrados na plataforma em data específica. Nenhuma foto ou
observador foi acessado neste passo agregado; [JSON](BR_COASTAL_GENUS_FEASIBILITY_AGGREGATE.json).

Somente três nomes nominais de gênero têm pelo menos duas espécies acima
ou iguais ao limite:

| Gênero nominal | Espécies e observações nominais desde 2024 |
|---|---|
| *Acanthurus* | *chirurgus* 32, *coeruleus* 24 |
| *Stegastes* | *fuscus* 39, *rocasensis* 24, *variabilis* 22 |
| *Poecilia* | *vivipara* 47, *reticulata* 31 |

Neste filtro, não aparece *A. bahianus* no conjunto com pelo menos 20;
isto concorda com a triagem anterior de nove observações recentes, que
não atingiram 20 grupos. *Poecilia* foi incluído pelo recorte de classe
amplo, mas não substitui o piloto recifal marinho: *P. vivipara* é euryalino
continental (água doce a hipersalina), com história insular discutida em
[ZooKeys 746](https://doi.org/10.3897/zookeys.746.20960); *P. reticulata*
também ocorre em água doce e salobra, inclusive introduzido em bacias
brasileiras. Não inferir ausência em estuários ou excluir o gênero para
sempre. Sua modalidade e escopo biológico exigem plano próprio.

## 2. Triagem estrita do candidato recifal *Stegastes*

Os três táxons nominais foram recuperados pela triagem de suporte, não
por resultados de classificação. Consultamos separadamente o endpoint
`observations` com as mesmas condições, exigindo identificação de espécie
e táxon comunitário exatamente iguais, zero desacordo declarado, dia e
observador disponíveis e foto individual marcada CC BY/CC0. Os números
abaixo são apenas agregados; os componentes de observador, sítio, evento,
quase duplicatas e identificação especializada ainda não foram certificados.
Uma segunda consulta inversa (50 por página em vez de 100, ordem de ID
oposta) reconfirmou as contagens de observações, fotos, grupos e autores.

| Espécie | Estritas | IDs foto permissivos declarados | Proxy observador-dia | Observadores | ≥2 IDs atuais externos ao observador |
|---|---:|---:|---:|---:|---:|
| *S. fuscus* | 38 | 89 | 20 | 11 | 3 |
| *S. rocasensis* | 24 | 28 | 9 | 3 | 3 |
| *S. variabilis* | 22 | 51 | 18 | 14 | 4 |

O aparente suporte de 20 de *fuscus* não compensa os déficits das outras
espécies, e nem prova 20 grupos realmente independentes de campo. A
[reavaliação taxonômica do Atlântico Sul de 2016](https://doi.org/10.1186/s10152-016-0471-x)
combina morfologia e genética, sustenta sinonímias insulares e alerta
sobre uma espécie críptica caribenha historicamente confundida com
*variabilis*. A [ficha WoRMS do gênero](https://www.marinespecies.org/aphia.php?p=taxlist&tName=Stegastes)
subordina *trindadensis* a *fuscus* e *santipauli* a *rocasensis*;
não contar esses nomes como espécies adicionais automaticamente.
O [estudo morfológico de Tamandaré](https://periodicos.ufc.br/arquivosdecienciadomar/article/view/6489)
examinou 34 *fuscus* e 28 *variabilis* e ressalta variação ontogenética
da cor, dificuldades das chaves e perda de cor na preservação. As
contagens de espécimes não demonstram originais fotográficos ou direitos.
A unidade insular de *rocasensis* não é prova de diagnóstico nem
justifica exclusão territorial rígida.

Comparação complementar, delimitada antes das consultas pelo inventário
[de Costa dos Corais](https://doi.org/10.1590/1982-0224-2021-0071):
*Pomacanthus paru* 23 observações estritas/15 proxies, *P. arcuatus* 2/1;
*Holacanthus ciliaris* e *H. tricolor* zero nos filtros. Isso não significa
zero ocorrências ou imagens em qualquer outra fonte. Para *P. paru*, uma
triagem GBIF de espécimes preservados brasileiros com `StillImage`
retornou três registros, cinco mídias (três raios-X com Usage Conditions
Apply e duas páginas de registro CC BY), nenhuma foto corporal confirmada.
As consultas restantes de espécimes tiveram timeout; não assumimos zero.
Nenhum desses dois gêneros é melhor pelo suporte verificado de campo.

## 3. Outra fonte: OBIS e vínculos com mídias

O [manual OBIS](https://manual.obis.org/other_data_types.html) orienta a
usar o campo Darwin Core `associatedMedia`. Como alternativa aos filtros
de mídia de GBIF, consultamos esse campo por ID Aphia e polígono amplo
sudeste-oeste atlântico (60°W–25°W, 35°S–6°N); coordenadas individuais
não foram solicitadas nem armazenadas. O retângulo é apenas região
aproximada de procura, sem assumir país ou ocorrência confirmada pela
geometria. A consulta `fields` recuperou apenas identificador de registro,
dataset, nome, mídia associada, tipo de registro, país, licença e estado
verificação taxonômica quando fornecidos. Um `offset` acima de 10 mil
repetiu a página; interrompemos sem somar e usamos o cursor `after`
conforme [cliente OBIS oficial](https://github.com/iobis/robis/blob/master/R/occurrence.R).
Os totais e IDs únicos coincidiram na execução completada.

| Alvo | Registros no polígono | País BR informado | `associatedMedia` presente |
|---|---:|---:|---:|
| *A. bahianus* | 8.735 | 8.504 | 0 |
| *A. chirurgus* | 11.772 | 11.322 | 0 |
| *A. coeruleus* | 7.317 | 7.035 | 0 |
| Total | 27.824 | 26.861 | 0 |

32 datasets distintos, nenhuma mídia fornecida pelo campo no recorte.
Também triamos apenas as três espécies relevantes às lacunas do ensaio
técnico Naso de campo, global, a partir de 2024: *N. vlamingii* 503,
*N. elegans* 484 e *N. lituratus* 1.197 registros, nenhum campo de mídia.
Todos pertencem a um único conjunto, [iNaturalist Research-grade
Observations Marine Subset](https://doi.org/10.17031/0bbcjx), o que não
constitui uma coorte adicional ou independente da API iNaturalist.
Zero vínculos expostos em `associatedMedia` não prova que o acervo de
cada publicação/registro não tenha material; apenas que esta rota
específica não entregou nenhum novo original. [Agregado das verificações](BR_COASTAL_GENUS_SOURCE_SCREEN_AGGREGATE.json).

**Decisão:** a busca ampla é preferível a repetir testes de gêneros
arbitrariamente, e identifica *Stegastes* como possibilidade futura de
investigação, não substituição. Nenhum gênero recifal multi-espécie
adicional demonstrou o piso de campo por classe via iNaturalist no
recorte recente; a fonte OBIS não solucionou a lacuna de mídia. Manter
Acanthurus como prioridade, seguir fontes de espécimes/fotos com direitos
individuais e procurar coortes independentes em vez de multiplicar
imagens de uma única observação. Nenhum novo ativo elegível, troca de
escopo, treinamento ou avaliação de acurácia independente.
