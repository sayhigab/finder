# Contraste nominal ampliado: 127 gêneros e 69 famílias

31/12/2026 UTC. Continuação do desafio de desenvolvimento de *Acanthurus*.
Um contraste de dez gêneros pode funcionar por ser pequeno demais.
Ampliamos a lista antes de pontuar novamente, por fontes públicas e critérios
nomenclaturais, não pelas respostas do modelo. Sem novo treino, sem teste
independente e sem afirmar o desempenho no litoral brasileiro.

## Catálogo com procedência explícita

Duas ocorrências CC0 1.0 publicadas pela OBIS, ambas versão 2.0 em 2023:

- Soto, J. M. R.; Earl, C. (2023), *Peixes do arquipélago Fernando de
  Noronha: Fishes Checklist*, [DOI 10.25607/bwuflp](https://doi.org/10.25607/bwuflp),
  [arquivo IPT](https://ipt.obis.org/secretariat/resource?r=noronha-soto-2001).
  Fonte bibliográfica Soto (2001); arquivo real 165 registros.
- Schmid, K.; da Silva, F. R. M.; dos Santos, B. J. V.; Bezerra, N. P. A.;
  Garla, R. C.; Giarrizzo, T.; Earl, C. (2023), inventário BRUVS,
  [DOI 10.25607/wcxq31](https://doi.org/10.25607/wcxq31),
  [arquivo IPT](https://ipt.obis.org/secretariat/resource?r=noronha-schmid-2020).
  Fonte de 2020, arquivo real 64 registros; não baixamos vídeos/fotos.

Todos os 229 registros do arquivo têm `occurrenceStatus=present`. Isso
indica o estado declarado pela fonte, não verificação de espécie nem
presença atual. Extraímos apenas os primeiros tokens de `scientificName`
como candidatos de gênero: 129 nomes nominais, 44 em ambos os conjuntos.
Adicionamos os dez contrastes do ensaio anterior, que incluem três ausentes
na união nominal (*Mugil*, *Naso*, *Scarus*), sem sugerir ocorrência dos
últimos no arquipélago. *Naso* é contraste não costeiro brasileiro.
Esta é uma lista finita para experimento de contraste, não inventário de
todos os gêneros do litoral do Brasil, mapa de distribuição ou filtro
geográfico rígido.

Para os 132 nomes consultamos o [serviço WoRMS](https://www.marinespecies.org/rest/)
`AphiaRecordsByNames`, `like=false`, `marine_only=true`, gênero aceito
único, `isMarine=1`, aceitação e IDs coerentes. Cinco mudanças explícitas:
*Clepticus* → *Bodianus*, *Equetus* → *Eques*, *Manta* → *Mobula*,
*Opisthognathus* → *Opistognathus* via IDs aceitos; *Hemirhamphus* →
*Hemiramphus* pela grafia publicada e ID explícito da espécie de origem
1333735 → 159279, gênero aceito 125695. Isso não reidentifica espécimes
nem transfere diagnósticos históricos. *Colossoma*, *Oreochromis* e
*Poecilia* foram separados por `isMarine=0` na fonte atual; não alegamos
que não existam no arquipélago. 129 associações → 127 gêneros aceitos;
124 têm rótulo declarado em pelo menos um checklist, três apenas contraste
adicionado. 111 gêneros em Teleostei e 16 em Elasmobranchii segundo WoRMS.

69 famílias distintas consultadas e verificadas como aceitas na mesma
fonte. Os campos reino, filo, classe e ordem concordam entre o registro
de gênero e família; em 86 gêneros o ID do pai imediato é a família, nos
outros 41 há níveis intermediários. Família aqui é ancestral declarado,
não inferência de que a família é sempre pai imediato.

Arquivos reutilizáveis: [catálogo de candidatos](knowledge/finder-finite-genus-catalog-noronha-v1.json)
e [procedência de cada nome](knowledge/finder-finite-genus-catalog-noronha-v1.provenance.json).
O catálogo inclui a licença dos nomes/IDs e os IDs Aphia; sem coordenadas,
locadores de fotografias ou rótulos gerados pelo modelo. Dados das listas
CC0; correspondência nomenclatural da WoRMS/FishBase CC BY 4.0, atribuição:
WoRMS Editorial Board (2026), World Register of Marine Species, VLIZ,
[DOI 10.14284/170](https://doi.org/10.14284/170), [dataset CC BY 4.0](https://www.marinespecies.org/imis.php?dasid=1447),
e Froese & Pauly (eds.), FishBase conforme as citações retornadas pelo
serviço. Consulta em 31/12/2026 UTC. As licenças das fontes continuam
aplicáveis ao arquivo, não são transferidas para MIT. IDs e relações são
contexto documental, nunca autorização para confirmação de espécie.
