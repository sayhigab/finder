# Banco incremental de fotos de desenvolvimento

A CLI offline `finder_audit.source_photo_registry` registra fotos já obtidas
legitimamente de artigo, coleção, página de fonte ou imagem descoberta por
busca. Não pesquisa URLs, não baixa fotos, não faz identificação automática,
não cria conjuntos de treino/teste e não altera os gates de Acanthurus,
Naso, Stegastes ou os pilotos de mamíferos.

O gate de Acanthurus continua prospectivo e exclui exposição prévia; este
banco faz o contrário de tentar transformar fotos já vistas em teste:
registra desenvolvimento explicitamente, com observações visuais e
incertezas. `model_eligible:false`, sem confiança, validação ou acurácia.

## Arquivos privados

Use POSIX, pasta absoluta fora de Git, proprietário atual, modo 0700,
arquivos regulares 0600, sem links simbólicos ou hardlinks. Não misture
dados reservados nessa pasta. Somente basenames. Dados originais, licenças,
créditos e manifestos permanecem privados. Os arquivos de imagem já precisam
estar presentes; o programa confere SHA-256 e tamanho, inspeciona integridade
e dimensões JPEG/PNG/TIFF de quadro único, sem converter ou regravar a imagem.
Limite por imagem 32 MiB/40 megapixels (guard existente); até 4096 registros
e 16 MiB de JSON por banco. Nenhuma declaração de qualidade visual ou
individualidade decorre da verificação de formato.

Cada lote JSON contém exatamente:

```json
{
  "schema": "finder-source-photo-batch-v1",
  "usage": "development_only_not_independent",
  "rows": []
}
```

A lista precisa ser não vazia. Cada registro possui todos os campos abaixo,
inclusive campos desconhecidos como null, sem criar grupos ou identidades
para preencher lacunas. Os valores de exemplo abaixo são descrições, não
dados reais nem autorização.

- `record_id` identificador privado estável e `file` basename local; `sha256`
  e `bytes` do arquivo exato obtido/extraído da fonte.
- `source_page` HTTPS da página que sustenta origem/rótulo. Foto de coleção
  ou mídia direta: `asset_url` HTTPS exata, `document_url`,
  `document_sha256`, `document_page`, `panel` todos null.
  Foto em artigo: `asset_url` null, `document_url` HTTPS, SHA-256 do
  contêiner documental exato, número da página (base 1) e `panel` localizador
  textual exato; SHA do arquivo extraído JPEG, PNG ou TIFF permanece separado
  do SHA do contêiner. A CLI não baixa o contêiner nem autentica sua
  correspondência; o responsável documenta a extração.

  O contêiner pode ser o PDF do artigo **ou uma placa JPEG/PNG oficial
  publicada pelo próprio artigo**, quando a URL da placa e a autorização de
  cada painel foram verificadas. No segundo caso, `document_url` é a URL
  exata da placa, `document_sha256` é o hash dos bytes dessa placa (não o
  hash do PDF), `document_page:1` é a única página lógica do contêiner.
  Declare explicitamente o formato, número/letra da figura, retângulo de
  recorte em pixels na placa original e transformação em `panel`, por
  exemplo `JPEG Fig 4D xyxy=(0,0,120,80) half-open; crop RGB to PNG, no resize`.
  O exemplo é fictício. Mantenha a descrição canônica idêntica para o mesmo
  painel/recorte; não invente URL própria para o recorte, nem use um hash
  JPEG/PNG com URL do PDF como se fossem os mesmos bytes. Preserve a placa
  original, dimensões e registro de extração em armazenamento privado.
  Identificação editorial existente no painel deve ser conservada, não
  apagada para simulá-lo como material cego. Se um painel tiver diferentes
  extrações ou descrições, conserve a relação de duplicata conhecida, não
  as conte como novos focais. Dois painéis da mesma placa podem ser dois
  ativos documentais, mas a placa compartilhada não demonstra duas capturas
  independentes; declare `source_event` compartilhado quando pertinente e
  `capture_group:null` quando a identidade focal é desconhecida.
- `photo_credit` atribuição exata ou null se desconhecida (quarentena).
  `license` identificador, `license_url` canônica e `license_evidence`
  descrição privada da prova de direitos da imagem individual,
  `rights_evidence_url` HTTPS da prova (ou null se desconhecida).
  `rights_state` = `verified_declared`, `unknown` ou `conflict`.
  Somente os identificadores explicitamente reconhecidos e URL canônica
  passam a triagem: CC-BY-2.0/2.5/3.0/4.0, CC0-1.0, PDM-1.0, PD
  (URL de licença null para PD, mas prova HTTPS obrigatória). CC BY-NC/ND/SA,
  licença vaga ou conflitante ficam em quarentena. PDM é marca de domínio
  público, não concessão de licença; a prova individual de domínio público
  continua responsabilidade humana. Não confundir licença do artigo,
  compilação, plataforma ou ocorrência com direito de imagem de terceiro.
- `taxon`: objeto com `name` conforme a fonte (binômio para species;
  null para unknown), `rank` species/genus/family/unknown, `reference`
  identificador taxonômico ou referência privada (ou null), `basis`
  article_label/museum_label/community_label/source_label_only/unknown.
  Não é uma identificação nova, não há resolução taxonômica online.
- `modality`: natural_underwater, natural_underwater_school_context,
  controlled_preserved, controlled_fresh,
  controlled_live, landed ou unknown. Não inferir estágio, preservação,
  localização ou condição pela espécie ou por uma fotografia ambígua.
- `source_event`, `voucher` (texto privado exato incluindo coleção,
  se conhecido; senão null); `capture_group` HMAC privado de focal/captura,
  `duplicate_group` HMAC privado de mídia duplicada conhecida, ou null.
  Mesmo voucher exato com grupos focais ou rótulos conflitantes é
  quarentena; captura representa a identidade focal, não uma campanha
  multi-espécies. Não se inventa um singleton para uma identidade desconhecida.
- `reviews`: lista, vazia se candidato ainda não revisto. Cada item contém
  `reviewer` código privado, `method` human/ai_assisted,
  `observations` descrição do que de fato se vê e `unknowns` lista explícita
  de características/identidades que não se resolvem. Uma observação visual
  não equivale a identificação taxonômica experta, ausência de caráter ou
  independência entre pessoas. A CLI não autentica a revisão nem inventa
  flags, lê somente a declaração externa. Quando a reconciliação aponta
  conflito concreto entre rótulo literal da fonte e evidência visual ou
  taxonômica, a revisão pode acrescentar o campo opcional
  `source_taxon_conflict: true`, descrevendo a evidência e a incerteza.
  O campo é uma retenção explícita, não uma reidentificação; não existe
  valor false/clearance. Ausência da marca em registros anteriores não
  certifica concordância. Uma revisão posterior sem marca não remove a
  anterior. A triagem mantém o nome literal e põe em quarentena o registro
  e o fechamento transitivo das identidades digitais/focais declaradas
  (SHA, localizador, ID exato de foto reconhecido nos metadados existentes,
  grupo duplicata, grupo de captura e voucher).
  Fotógrafo ou campanha compartilhados não bastam para marcar outro peixe.
  Os motivos são `review_source_taxon_conflict` e
  `linked_source_taxon_conflict`; o ativo não pode entrar na galeria nominal,
  e consultas com SHA conhecido de registro/alias retido ou com recorte
  nativo vinculado a ele são bloqueadas antes de decodificar a consulta.
  Consultas contra registro com conflito declarado exigem o manifesto
  corrente de direitos e `hash_geometry` (inclusive consultas diretas e
  cache). O rastreio separado `context_copy_screen` considera também
  referências em quarentena apenas por conflito taxonômico, sem as incluir
  em galeria ou encoder. Retenções de direitos, seus aliases digitais e
  outros conflitos não são elegíveis; um candidato gera abstinência,
  nunca confirmação de duplicata. A identificação de outras transformações
  não vinculadas continua incompleta. Não confundir retenção taxonômica
  com conflito de licença.
  O caso real e o replay estão em
  [USFWS — conflito de rótulo](ACANTHURUS_FWS_PACIFIC_LABEL_CONFLICT_20270101.pt-BR.md).

## Registro e atualização

```sh
python -m finder_audit.source_photo_registry \
 --private-root /abs/private-photo-bank \
 --batch batch1.json --batch-sha256 PIN_BATCH1 \
 --output registry1.json

python -m finder_audit.source_photo_registry \
 --private-root /abs/private-photo-bank \
 --batch batch2.json --batch-sha256 PIN_BATCH2 \
 --previous registry1.json --previous-sha256 PIN_REGISTRY1 \
 --output registry2.json
```

Pins SHA-256 fixados externamente antes de rodar. O snapshot anterior é
revalidado contra os originais locais, sem pular conflitos. Reapresentar um
mesmo record_id com dados idênticos é idempotente. Permite-se apenas anexar
novas observações ao final da lista de reviews mantendo as anteriores
idênticas. Metadados de origem não podem ser silenciosamente editados.
Se uma nova declaração sobre a mesma foto divergir, ela entra com outro
record_id vinculado à mesma mídia, preservando o conflito para quarentena
e revisão. A saída é um snapshot privado novo sem sobrescrever; os bytes
completos são publicados por link exclusivo e rechecados por SHA/readback.
Conservar originais, snapshots anteriores e evidências de origem em
armazenamento autorizado durável; um snapshot sem originais não é acervo
validado.

Agrupamento transitivo por SHA exato, URL de mídia exata ou documento
idêntico+page+panel (PDF ou placa oficial JPEG/PNG), e HMAC de duplicata declarado; não afirma igualdade de
pixels, resolução de aliases, near-duplicates ou indivíduos distintos.
Mesma mídia com bytes divergentes, metadados de rótulo/licença/crédito
discordantes (inclusive modalidade), identidades focais incompatíveis
ou uma ponte de direitos/qualidade não esclarecidos
quarentena o grupo inteiro. Entre duplicatas compatíveis, o menor
record_id é representante determinístico. Fotos diferentes de uma
mesma captura podem permanecer como dois ativos, não como duas capturas.
Mesma descrição exata de série em source_event (por exemplo, mesmo estudo,
autor e sítio) é contada como um rótulo de evento compartilhado, sem
implicar que dois focais distintos sejam capturas independentes.
Grupos HMAC de captura conhecidos são contados separadamente; ausência
de grupo não prova independência.

Estados derivados: candidate, dev_visual_reviewed, contextual_candidate,
contextual_visual_reviewed, duplicate, quarantined. Um cardume/contexto
multi-peixe é conservado no banco mas contado separadamente, fora do
suporte de focais. TIFF é aceito somente como original de acervo, sem
conversão para uma entrada de encoder.
O stdout fornece somente contagens, motivos agregados e SHA do snapshot;
nenhum ID, URL, observador, coordenada, anotação ou imagem. Não publica
manifesto/arquivo nem converte registro em ativo de modelo. Este é um
banco de desenvolvimento para observação de caracteres, não um benchmark.

Testes sintéticos de ingresso, foto de artigo, revisão incremental,
duplicata, conflito de licença/bytes/captura/voucher, direito desconhecido,
pin, escopo, symlink e não sobrescrita. Teste de integração privado com
arquivos de desenvolvimento já autorizados pode confirmar ligação de
bytes e metadados; nunca usa score ou afere acurácia.
