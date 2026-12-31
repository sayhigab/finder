# Pré-triagem de fotos via GBIF e iNaturalist (desenvolvimento)

O adaptador `finder_audit.api_photo_intake` cruza **metadados** de duas
exposições do mesmo registro comunitário. Não baixa fotos, não chama APIs, não
faz classificação nem mede acurácia. GBIF e iNat não são duas identificações
independentes. A triagem também não certifica a autoria, a licença no futuro,
a espécie, o indivíduo focal, o contexto de coleta nem um conjunto independente.

## Uso offline reproduzível

Prepare uma pasta POSIX privada (modo 0700), fora de Git, e arquivos JSON
originais de resposta pública modo 0600. Conserve o URL de consulta, horário
UTC e filtros usados para cada snapshot no registro privado de coleta. Use
paginação normal dos serviços, sem contornar limites. Confira previamente os
identificadores de espécie nos dois catálogos; não derive um do outro por
nome comum. O plano declara os pares exatos, inclusive nome binomial.

Exemplo de plano (identificadores de táxon e digests marcados abaixo são
placeholders, não um mapeamento pronto):

```json
{
  "schema": "finder-api-photo-intake-plan-v1",
  "usage": "development_only_not_independent",
  "country_code": "BR",
  "inat_country_place_id": 6878,
  "as_of": "2026-12-30",
  "taxa": [{"name": "Examplea testus", "gbif_species_key": 12, "inat_taxon_id": 345}],
  "gbif_pages": [{"file": "gbif-page1.json", "sha256": "<64-hex>"}],
  "inat_pages": [{"file": "inat-page1.json", "sha256": "<64-hex>"}],
  "prior": {"photo_ids": [], "observation_ids": [], "observer_counts": {}},
  "limit": 50
}
```

- `gbif_pages` e `inat_pages`: respostas JSON de occurrence search e
  observation search (cada uma com lista `results`), sem transformar campos.
  Até 128 páginas de cada fonte, 100 mil linhas por fonte, 16 MiB por arquivo.
  O adaptador não atesta completude da paginação. Um subconjunto explícito é
  utilizável, mas não representa a população inteira.
- `prior`: IDs de todas fotos e observações iNat previamente selecionadas ou
  expostas que o coletor conhece; `observer_counts`: objeto com ID decimal
  do observador como chave e número positivo de candidatos anteriores. Não
  use listas vazias para ocultar exposições anteriores: elas significam
  que o coletor declarou nenhum registro anterior conhecido. Arquivos de
  registro de terceiros não são lidos automaticamente.
- `country_code` é ISO alpha-2, BR corresponde obrigatoriamente ao place 6878.
  Para outro país, o coletor deve confirmar e fixar o ID da entidade nacional
  oficial do iNat no plano. `as_of` limita data futura; o comando não usa
  relógio para seleção. O limite de saída é 4096.

Com o plano e blobs privados já presentes:

```sh
sha256sum /caminho/privado/plan.json
PYTHONPATH=src python -m finder_audit.api_photo_intake   --private-root /caminho/privado   --plan plan.json --plan-sha256 DIGEST_DO_PLANO   --output candidates.json
```

O plano, páginas e saída são basenames distintos. SHA-256 de cada blob e do
plano é verificado antes de qualquer saída; caminhos Git, links, arquivos
públicos e substituição de saída existente são bloqueados. O manifesto é
gravado com permissão 0600 e leitura de volta. O stdout contém somente
contagens por motivo (unidades de registro/foto variam por estágio, não
somáveis como denominador), número de observadores e hash. Nenhum ID, nome
ou coordenada aparece no stdout. O manifesto privado traz `photo_id`,
`observation_id`, `observer_id`, chave GBIF, fonte, identificadores de
espécie, país, dia informado, URLs, crédito literal e evidência de licença,
além dos pins de entrada. Identificadores e atribuições ficam **fora de Git**.

## Regras de aceitação

1. Somente dataset GBIF iNaturalist Research-grade Observations com chave
   `50c9509d-22c7-4a22-a47d-8c48425ef4a7`, `HUMAN_OBSERVATION`,
   ocorrência positiva (somente `DETECTED` atual ou `PRESENT` legado) e
   URL de observação iNat reconhecida. O vocabulário oficial GBIF mudou em
   novembro de 2026; outras categorias, ausência ou valor desconhecido
   continuam recusados. Assim
   imagens de registro de coleção (inclusive NHMUK) não entram.
2. Espécie exata nos campos `speciesKey`, `taxonKey`, `species`,
   `taxonRank` de GBIF e `taxon.id`, `taxon.name`, `taxon.rank`,
   `community_taxon_id` de iNat; qualidade research, explicitamente
   `captive:false`, zero divergências de identificação. Nenhuma
   modernização automática de sinônimos ou promoção de gênero.
3. País GBIF concordante com o place nacional iNat e sem conflito de país
   indicado em `issues`. Datas concordantes no dia publicado, sem deduzir
   fuso, dia parcial ou intervalo; se dados adicionais contradizem o dia,
   rejeita. Ausência ou divergência recebe motivo agregado, não é corrigida
   por texto livre, coordenadas privadas ou suposição.
4. Foto individual GBIF `media[].identifier` HTTPS, namespace explícito
   `inaturalist-open-data.s3.amazonaws.com/photos/ID/original.jpg|jpeg`,
   `StillImage`, mesmo ID e extensão na variante iNat `photos[].url` e
   `photos[].id`. Sem trocar host, remover query, inferir caminho original
   ou aceitar uma foto que só aparece em uma fonte. Segundo a especificação
   oficial Swagger iNat, o domínio `static.inaturalist.org` indica mídia
   sem licença aberta e pode mudar caso a licença mude; por isso é
   recusado mesmo quando o ID coincide. `original` é o nome
   da versão publicada iNat (até 2048 px na documentação), não promessa de
   negativos/RAW nem de bytes originais da câmera.
5. Licença **individual do arquivo** GBIF CC BY 4.0 ou CC0 1.0, concordante
   com código iNat `cc-by` ou `cc0`; se iNat tiver URL individual explícita,
   também deve concordar. Os códigos iNat são abreviações e o URI GBIF
   explicita a versão; outros códigos/versões são recusados. As licenças
   do registro de ocorrência (`license` e `license_code` na raiz) não
   autorizam fotografias e não são usadas no gate. Crédito textual iNat
   é preservado sem inferir autoria pelo observador; criador GBIF, quando
   presente, é preservado separadamente. Confirme a atribuição específica
   na revisão futura.
6. Cópias exatas de páginas repetidas são deduplicadas, snapshots
   conflitantes para a mesma observação e foto compartilhada por IDs de
   observação diferentes não são aproveitados. Exclui-se toda observação
   previamente conhecida, inclusive quando apenas uma de suas fotos tem
   ID previamente exposto num dos espelhos (mesmo que outra foto passe
   todos os gates). Não tratar outra vista como nova exposição. No plano v1,
   para cada observação inédita, retém no máximo a
   menor foto por ID que passa os gates. Seleciona primeiro observadores
   com menor contagem histórica+selecionada, depois ID de observação e
   foto como desempate estável. Não força classe, região fina ou número
   de observações por observador; não chama observador de captura.
   Foto e observação são proxies, não garantia de um indivíduo, evento
   ou grupo independente. Grupos de captura/duplicata permanecem null.

O resultado permanece candidato de desenvolvimento, `visual_review:pending`,
`modality:unknown`, `model_eligible:false`. Mesmo com todos os checks,
é necessário confirmar grant por imagem, baixar apenas os candidatos que
continuam autorizados, fixar bytes SHA-256 e verificar visualmente indivíduo
focal, texto/arte editorial, pose, contexto, qualidade, possíveis duplicatas
e atributos observáveis antes de usar o registro de fotos já existente.
Não transfira a saída diretamente para treino, calibração ou teste.

## Política opcional v2: dimensões declaradas e diversidade de observadores

Para aquisição limitada de desenvolvimento, declare `schema` como
`finder-api-photo-intake-plan-v2` no mesmo plano. O v1 preserva o critério
original de menor ID e fila por observador. O v2 não muda a exigência de
identidade/país/data/direitos nem abre imagens. Acrescenta:

- dimensões originais declaradas: ambos os lados pelo menos 400 px,
  inteiros positivos, até 40 milhões de pixels por imagem;
- `hidden:false`, `flags:[]` explícitos e criador GBIF não vazio;
- por observação inédita, maior área declarada entre mídias que passam
  todos os gates; desempate pelo menor ID de foto;
- por par observador/espécie, no máximo uma observação nesta onda,
  escolhendo a maior área declarada com mesmos desempates (em seguida,
  menor ID de observação). Aplica-se a fila histórica de diversidade e
  limite global aos candidatos restantes, sem forçar distribuição por classe.

A saída privada usa `finder-api-photo-candidates-v2`, inclui
`declared_original_dimensions`, e o agregado informa a regra,
`dimensions_verified:false`, cap por par e número de proxies observador-dia.
Nenhuma dimensão de pixels, focal, espécie ou independência foi verificada
por esse critério; não é possível presumir que uma foto maior seja melhor.
Use o v2 como prioridade de **download de desenvolvimento**, não para
selecionar ou consumir teste independente, nem para autorizar treino. O
limite por observador/espécie vale apenas dentro de uma onda. Para coortes
sucessivas, manter exposição, observações e contagens históricas reais.
O [replay histórico](ACANTHURUS_HISTORICAL_INTAKE_POLICY_REPLAY_20261231.pt-BR.md)
compara as duas políticas em metadados já consultados, sem abrir novos pixels.

## Documentação das fontes

- [Dataset GBIF iNaturalist](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7)
- [API GBIF ocorrência](https://techdocs.gbif.org/en/openapi/v1/occurrence)
- [Enum oficial OccurrenceStatus, normalização dos termos legados](https://gbif.github.io/gbif-api/apidocs/src-html/org/gbif/api/vocabulary/OccurrenceStatus.html) e [nota técnica GBIF sobre a mudança de vocabulário em novembro de 2026](https://data-blog.gbif.org/post/sql-downloads-col-xr/)
- [API pública iNaturalist v1 e filtros](https://api.inaturalist.org/v1/docs/)
  ([especificação Swagger oficial](https://github.com/inaturalist/iNaturalistAPI/blob/main/lib/views/swagger_v1.yml.ejs))
- [iNaturalist Brazil, entidade 6878](https://www.inaturalist.org/places/6878)
- [Open Data iNat: versões e licenças das fotos, revisão fixada](https://github.com/inaturalist/inaturalist-open-data/blob/dcb73862746c5ee1958121450febd41a89a1398a/README.md)

Os testes usam exclusivamente JSON sintético, sem dados pessoais reais,
arquivos de imagem, pesos ou chamadas à rede. A compatibilidade com snapshots
reais depende de suas versões de esquema e é verificada separadamente.
