# Bloqueio documental de direitos, sem alterar o histórico

Uma contradição de licença ou outra dúvida de direitos pode surgir após uma
foto ter entrado em um registro privado. Este filtro offline remove as linhas
explicitamente bloqueadas de **uma nova versão** do manifesto de caixas. O
registro, manifesto anterior, originais e evidências permanecem intactos;
nenhum arquivo existente é sobrescrito. O filtro não resolve a dúvida jurídica,
não certifica a autoridade das declarações, não acessa as URLs, não executa
modelos nem adquire imagens.

O registro completo é revalidado, inclusive bytes e auditoria das fotos que
não chegaram à galeria. O manifesto de caixas previamente revisadas deve estar
vinculado ao mesmo pin do registro. O manifesto de bloqueios é JSON UTF-8
limitado a 16 MiB, esquema estrito, chaves exatas; por exemplo, estrutura
ilustrativa (não representa uma foto ou direitos reais):

```json
{
  "schema": "finder-source-photo-rights-hold-v1",
  "usage": "development_only_not_independent",
  "registry_sha256": "REPLACE_WITH_REGISTRY_SHA256",
  "holds": [{
    "record_id": "private-record",
    "original_sha256": "REPLACE_WITH_ORIGINAL_SHA256",
    "reason": "conflicting_license",
    "evidence_urls": ["https://example.invalid/evidence"],
    "note": "Documentar a contradição e a data de verificação."
  }]
}
```

Até 512 declarações; IDs únicos presentes no registro, SHA individual exato,
razões permitidas `conflicting_license`, `withdrawn_or_uncertain` ou
`other_rights_hold`; 1–8 URLs HTTPS distintas, nota imprimível não vazia até
1000 caracteres. Bloqueios sobre linhas não pertencentes à galeria também são
aceitos e contabilizados separadamente. Se o registro vincular transitivamente
um bloqueio a um representante na galeria por SHA exato, localizador exato
ou grupo de duplicata declarado, esse representante deve estar explicitamente
bloqueado também; caso contrário, a execução falha por segurança. Não se
propaga automaticamente a outros eventos, fotógrafos, capturas ou espécies.
Não se presume que o registro tenha identificado todas as cópias possíveis.

Todos os arquivos são privados (raiz POSIX absoluta fora Git e 0700,
arquivos regulares 0600 sem links), distintos e pinados. A saída de caixas
é uma nova basename privada, criada exclusivamente e atomicamente; campos e
ordem de todas as linhas não bloqueadas são preservados semanticamente.
A única mudança é na lista `rows`. Mesmo bloqueios de uma galeria inteira
podem gerar uma lista vazia válida.

```bash
PYTHONPATH=src python -m finder_audit.source_photo_rights_hold \
  --private-root /absolute/private-dev \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes reviewed-boxes.json --boxes-sha256 "$BOXES_SHA256" \
  --holds rights-hold.json --holds-sha256 "$HOLD_SHA256" \
  --output filtered-boxes.json --usage development_only_not_independent
```

O stdout fornece somente agregados, motivos enumerados, pins da entrada e da
nova saída (incluindo `filtered_boxes_sha256`), flags de desenvolvimento e
`rights_authority_certified: false`. Sem IDs, URLs, notas ou caminhos.

**Obrigatório para uso futuro:** pin e arquivo de caixas filtrados mais
recentes devem ser usados em recuperação, consulta, leitura das regiões e
novas construções de cache. Recriar caches/manifestos dependentes que se
vinculem ao pin anterior; não reaproveitá-los como se o bloqueio já estivesse
aplicado. Não voltar ao snapshot anterior sem aprovação documental
independente; uma nova decisão de direitos pode permitir um snapshot
posterior aprovado. O comando preserva o histórico auditável, não invalida
retroativamente resultados históricos nem consegue impor o uso do pin mais
recente por outros programas. Conservar os pins e as evidências dos bloqueios
na custódia privada. Não usar resultados como corpus validado.

```bash
PYTHONPATH=src python -m unittest discover -s tests \
  -p test_source_photo_rights_hold.py -v
```

## Aplicação real: galeria costeira Acanthurus, 31/12/2026 (UTC)

Uma imagem juvenil de *A. bahianus* anteriormente admitida foi colocada
preventivamente em bloqueio. O [registro original FishBase](https://www.fishbase.se/photos/ThumbnailsSummary.php?ID=68792)
exibe `CC-BY` na linha da [foto individual](https://fishbase.se/photos/UploadedBy.php?autoctr=12043&win=uploaded),
mas o destino do link dessa linha é CC BY-NC 4.0; a página individual contém
uma declaração de reutilização com atribuição, sem identificar uma versão
de licença. A [revisão histórica no Commons](https://commons.wikimedia.org/w/index.php?oldid=116859396&title=File:A._bahianus_juvenil.png)
indica CC BY 3.0. Duas verificações documentais concordaram sobre a contradição;
não se conclui que a licença seja inválida, nem se presume que um erro de
interface seja uma autorização. A dúvida permanece aberta sem contato externo.

- Registro privado preservado: 82 imagens/painéis; galeria anterior: 15.
- Snapshot filtrado: 14 referências (3 *A. bahianus*, 5 *A. coeruleus*,
  4 *A. chirurgus*, 2 *A. tractus* de controle). Conferência independente
  confirmou que só a linha bloqueada foi removida. Nenhuma alteração às
  14 referências remanescentes; cache recriado e comparado linha por linha.
- Consulta real de desenvolvimento com os dois encoders congelados e o novo
  cache: 14 referências consideradas, três espécies-alvo e dois controles;
  `status=abstain`, `confidence=null`, `scientific_validation=false`.
  Isso demonstra a execução do novo snapshot, não qualidade taxonômica.
- Usar somente a versão filtrada nas próximas experiências. Os resultados
  históricos com 15 referências continuam identificados como históricos.
  Nenhum treino, benchmark científico ou alegação de acurácia foi produzido.

## Verificação na operação atual (31/12/2026)

O filtro anteriormente produzia caixas sem ativos em hold, porém o
leitor da galeria não exigia o manifesto atual e podia reabrir o arquivo
para verificar o formato histórico. O novo fluxo integrado requer os
pares `--holds` e `--holds-sha256`. O SHA dos bytes em custódia continua
verificado; para holds e aliases vinculados, a auditoria usa exclusivamente
a inspeção de formato registrada no snapshot pinado, sem abrir os bytes
como imagem. Demais ativos são verificados novamente. Atribuições,
registro e metadados históricos não são apagados. A relação digital
conservadora inclui SHA, localizador exato, HMAC declarado e o mesmo ID
explícito de foto iNaturalist em URLs reconhecidas (inclusive tamanhos
CDN); não se estende ao mesmo observador, evento, voucher ou observação
com fotos distintas. O filtro offline pode ler a declaração de caixa
antiga para removê-la; qualquer consulta operacional bloqueia se ainda
houver um ativo em hold ou alias escolhido. Esse bloqueio não confirma
violação de direitos ou duplicação digital. A restauração de arquivos
privados também evita a nova inspeção visual da mídia em hold.

O hold continua sendo uma declaração conservadora do curador, não
verificação jurídica independente. Não distribuir pixels, não promover
ativos nem interpretar ausência de hold como prova de direitos.
