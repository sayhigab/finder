# Validação e reconciliação documental de dois rascunhos cegos F1

**Ferramenta privada, não classificação nem adjudicação biológica.** Complementa o [gerador de revisão humana cega](NASO_F1_PRIVATE_REVIEW.pt-BR.md); não substitui o reconciliador anterior `naso_reconcile`, que usa outro contrato. Nenhuma imagem ou revisão humana real foi usada nos testes deste módulo. O programa não abre PNGs, rótulos, manifesto, fonte, URLs, metadados ou modelos, não envia nada, não altera rótulo e atribui **zero elegibilidade**. Duas respostas iguais não estabelecem verdade, competência, independência dos revisores ou identificação.

## Entradas e custódia

- Índice cego original JSONL com somente `id` (16 hex minúsculos) e `sha256` (64 hex minúsculos) por imagem, 1–500 IDs e hashes únicos. O custodiante fixa independentemente o hash SHA-256 dos **bytes do índice** antes da comparação. O índice é uma lista de transporte, não evidência científica; o validador confere o pin e a estrutura antes de abrir rascunhos, não os hashes dos PNGs (não abre imagens).
- Dois arquivos de rascunho exportados separadamente, do mesmo índice cego, com os mesmos campos exatos e valores string do gerador `tools/naso_blind_review.py`. Não misturar formulário antigo, imagem, índice de fonte, nome/ID do observador, campos extras, dados de taxonomia ou resultados do modelo. Nenhum ID é completado automaticamente. Duplicatas, omissões e extras bloqueiam comparação. Documentos malformados, campos estranhos, chave JSON duplicada, valores não string, índice inválido ou pin divergente bloqueiam execução sem saída.
- Raiz absoluta existente em POSIX, do usuário e owner-only (0700), fora de Git/repositórios e de sincronizadores, sem symlink em componentes; somente basenames distintos sob essa raiz. Entradas owner-only, regulares, sem hardlinks/symlinks; índice ≤1 MB, rascunhos ≤80 MiB cada e ≤500 linhas. Textos livres ≤4.000 unidades UTF-16 (limite da interface) sem controles indevidos/Unicode inválido. Nenhum texto é interpretado como rótulo nem copiado para saídas. Verifique as permissões reais dos downloads antes de executar; Windows não tem verificação de ACL implementada, portanto falha fechado.

## Consistência estrutural, sem inferir biologia

Os sete campos de visibilidade devem conter O, N ou I. Os campos de contexto `domain`, `focal_subject`, `focal_sufficient`, `any_fish_in_frame`, `organism_type`, `any_naso_in_frame` e `identifying_text_apparent` devem usar valores da interface; preencher `note` com justificativa. O contador da interface é apenas ajuda parcial: o validador exige todos esses contextos. `review_status` permanece `draft`. `best_support` e `alternatives` são opcionais; o primeiro só aceita a hipótese categórica provisória do formulário ou vazio, sem nome de espécie ou autoridade taxonômica promovida.

Se cabeça/cauda observável (O), respectivo estado categórico deve ser explicitado, inclusive indeterminate se não houver categoria defensável. Se N/I, estado deve ser vazio ou indeterminate. A categoria `none_visible` para rostrum com cabeça O descreve aparência, não prova ausência anatômica. Os quatro campos de descrição literal (flanco, pedúnculo, pigmentos dorsal e anal) requerem texto explícito sob O; sob N/I, vazio ou declaração explícita indeterminate (também indeterminado/indeterminada). Ambiguidade e motivos devem ficar em `note`, não virar valores inventados. Não se imputam estados vazios; vazio e indeterminate permanecem distintos no confronto literal.

Peixe focal reconhecido requer peixe presente no quadro; possível Naso requer peixe presente; ausência visual aparente ou organismo focal não peixe/indeterminado exige todos os sete I, evitando atribuir caracteres de peixes secundários ao focal. Suficiência de peixe focal exige um peixe claro, reconhecido e presente. Hipótese opcional Naso_possible exige possibilidade Naso e peixe focal; other_fish exige peixe focal, non_fish exige organismo focal não peixe. Hipótese indeterminate e vazio são permitidos. Não interpretar ausência aparente como ausência ecológica ou taxon negativo, nem forçar certeza em um quadro ambíguo. Estas verificações delimitam coerência das **declarações**, não reconhecem o peixe ou sugerem qual rótulo deve ser mudado. Se a situação real não cabe no contrato, mantenha a revisão bloqueada e submeta a ambiguidade ao responsável humano.

## Execução privada

Da raiz do repositório, com dependências locais já disponíveis e área de arquivos privada fora de Git:

```sh
umask 077
PYTHONPATH=src python -m tools.naso_blind_drafts \
  --private-root /PRIVATE/OWNER_ONLY \
  --index BLIND_INDEX.jsonl --index-sha256 PIN_INDEPENDENTE_DO_INDICE \
  --draft-a FIRST_DRAFT.jsonl --draft-b SECOND_DRAFT.jsonl \
  --private-output NEW_PRIVATE_RECONCILIATION
```

O destino é uma pasta privada nova, 0700, com somente `summary.json` e `discordance-queue.jsonl`, ambos 0600 e exclusivos. Nunca sobrescreve arquivos; falha de gravação pode deixar pasta privada parcial sem resultado completo. Não envia nem publica. Saída padrão apenas estado, contagens e zero elegibilidade/alteração de rótulos.

Com campos incompletos/inconsistentes, cobertura faltante/extra ou duplicatas, retorna exit 2 e grava `draft_validation_blocked`, com contagens e fila de correção privada de IDs **indexados**; não computa comparação parcial de linhas válidas. IDs extras não indexados são somente contados, não replicados. Documentos estruturalmente inválidos/pin incorreto retornam exit 2 sem gerar resultado. Com cobertura e declarações válidas, retorna exit 0 e estado `pending_human_reconciliation`, não aprovado.

## Interpretação das duas saídas

O resumo contém agregados únicos, células de visibilidade O/N/I e contagens de concordância exata apenas descritivas. Para rostrum/cauda, distinguir ambas O, ambas determinadas e pares determinados; indeterminado não é acordo substantivo. Divergências de contexto/hipótese são contagens, não distribuição de rótulos; texto livre compara somente igualdade literal, não semântica, e não sai em nenhum arquivo. Notas iguais ou diferentes não confirmam morfologia. Nenhum caminho, ID cego ou de pessoa, hash de entrada, texto livre, imagem ou rótulo bruto aparece no resumo.

A fila privada contém exclusivamente IDs cegos indexados e códigos/campos fixos de problema ou diferença, inclusive sinal de possível comprometimento do cegamento. Diferenças de texto são explicitamente marcadas como não semânticas. Rascunhos de bytes idênticos ou respostas idênticas em ordem diferente são sinalizados para custódia/revisão de independência, nunca aceitos como prova. Os revisores devem consultar os próprios rascunhos sob autorização, sem reconstruir fonte, propor rótulo novo automaticamente ou resolver consenso à força. Todos os ativos, inclusive os que não aparecem na fila, continuam com revisão pendente e elegibilidade zero. Não converter hipótese de consenso em verdade ou label de treino, benchmark ou publicação. Revisões de direitos, identidade, independência, método e demais gates F1 permanecem externas e obrigatórias.
