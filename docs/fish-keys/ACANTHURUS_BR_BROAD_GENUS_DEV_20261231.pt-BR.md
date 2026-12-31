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

## Comparação real antes de escolher componente

Usamos exatamente as 20 fotos do desafio anterior: 15 referências de
*Acanthurus* antes vistas, 4 contextos brasileiros fora do gênero e um
focal institucional NOAA caribenho fora do gênero. Os rótulos são de fonte,
não especialistas independentes; as quatro fotos contextuais não têm focal
inequívoco. Mesmas vistas, mesmos vetores de referência verificados, mesmo
BioCLIP original pinado, execução local CPU e tokenizer BPE 77. Nada de
seleção por acerto: duas listas (127 gêneros e 69 famílias) fixas antes de
pontuar. Dois formatos: `nome` e `a photo of {nome}`, texto em lotes fixos
de 16, cosseno L2 normalizado, sem softmax ou limiar. Cada vista separada.
Textos dos 392 prompts (2 × (127+69)) gerados em 29,476 s neste computador
cloud; não é latência garantida no computador do usuário. Foram 36 vistas
(15 inteiras + 15 recortes + 4 contextos + focal NOAA em duas vistas), com
dois formatos: 72 listas restringidas aos dez candidatos antigos; todas
reproduziram a ordem nominal anterior
sem ajustar nada. A família por gênero é mapeamento documental de seu
ancestral, distinto de contraste de texto direto no nível família.

| Desenvolvimento, vista | N | Gênero nominal coincidente com fonte, bare / photo | Família direta, bare / photo | Família documental do gênero topo, bare / photo |
|---|---:|---:|---:|---:|
| Referências *Acanthurus*, inteira | 15 | 4 / 14 | 0 / 1 | 5 / 15 |
| Referências *Acanthurus*, focal | 15 | 0 / 6 | 0 / 0 | 0 / 7 |
| Contextos externos BR, inteira | 4 | 2 / 3 | 0 / 1 | 2 / 3 |
| Focal NOAA externo, inteira | 1 | 1 / 1 | 0 / 0 | 1 / 1 |
| Focal NOAA externo, recorte | 1 | 1 / 1 | 0 / 0 | 1 / 1 |

Em todos os cinco quadros externos, nenhum dos formatos colocou *Acanthurus*
no topo também na lista ampliada. Nas 15 referências, a primeira posição do
formato `a photo of` permaneceu 14/15 ao ampliar de 10 para 127 gêneros,
mas a vista focal caiu de 8 para 6. O gênero alternativo *Naso* tem família
Acanthuridae na mesma autoridade: por isso o mapeamento nominal da família
pode coincidir mesmo com erro nominal de gênero. O contraste direto da
família falhou nas referências quase sempre: só 1/15 com a vista inteira e
formato `a photo of`; a concordância direta/mapeada foi só 1/15 nesse caso.
Não interpretar o 15/15 nominal mapeado como acurácia independente de
família ou identificação correta: as referências são preexpostas, todos os
rótulos pertencem ao mesmo gênero de referência e candidatos ausentes da
lista podem alterar a saída.

**Escolha de engenharia:** testar contraste ampliável por gênero e anexar
família documental versionada a cada candidato, sem um classificador direto
de famílias por nome (não mostrou vantagem). Não promover família ou gênero
como `supported_rank`; uma lista finita sempre produz algum topo e a
coincidência de família não é confirmação. Comparar em desenvolvimento mais
adiante texto taxonômico de linhagem e protótipos de espécie agregados para
avaliar o encadeamento, com plano antes de resultados. Para qualquer
identificação final: amostras independentes, calibração de rejeição por rank,
cobertura de gêneros e espécies, controle de grupos e revisão biológica. Os
resultados e nomes nominalmente coincidentes são diagnóstico da arquitetura,
não a meta de 80% de acerto de espécie.

### Verificação executável

O [comando de catálogo pinado](SOURCE_PHOTO_CATALOG_GENUS_CONTRAST_DEV.pt-BR.md)
aceita a entrada JSON factual acima, com SHA-256 independente, sem transformar
as relações do catálogo em identificação. A entrada foi validada e instalada
na raiz privada para duas consultas reais (focal NOAA externo e uma
referência *Acanthurus* previamente vista; quadro inteiro e recorte).
Os dois formatos de texto reproduziram as oito listas completas de 127
posições do ensaio congelado (1.016 posições), com as famílias documentais
correspondentes ao catálogo. Todas as saídas mantiveram abstenção e rank
sustentado, identificação e confiança nulos. Um teste adicional vincula a
procedência publicada ao SHA do catálogo e verifica IDs, fontes e linhagem
consistentes. A reprodução comprova execução, não desempenho científico.
