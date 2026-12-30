# Consulta documental taxonômica offline

Consulta **somente leitura**, não motor de identificação, treinamento ou
inferência. A entrada é uma identidade nominal aceita, exata, de espécie no
ledger WoRMS fixado por SHA-256. Sem busca textual aproximada, sem sinonímias
automáticas e sem expandir para descendentes.

Na raiz do checkout, para consultar a espécie de AphiaID 219672:

```bash
LEDGER=docs/fish-keys/knowledge/taxonomy-identities.json
# Fixe a identidade dos bytes contra uma revisão do ledger auditada.
PIN='sha256_hexadecimal_do_ledger_auditado'
python -m finder_audit.taxonomic_context \
  --knowledge docs/fish-keys/knowledge --species-ledger "$LEDGER" \
  --ledger-sha256 "$PIN" --accepted-aphia-id 219672 \
  --limit 20 --offset 0
```

O comando equivalente no CLI instalado é `finder-audit taxonomic-context`.
Use `--character-id rostral_projection` e/ou `--modality lateral` para filtros
exatos, ou omita ambos. Modalidades aceitas são as seis do esquema v1.0.
Limite 1–200, offset até 200.000. Paginação por nome de arquivo (ordem
lexicográfica) e linha original; `next_offset` indica a próxima página.
Compare o hash agregado ordenado do corpus entre páginas; se os bytes
mudaram, reinicie a consulta. Nenhum resultado é ordenado por força de evidência.

A saída contém o snapshot, citação e hash do ledger, a identidade nominal,
contagens, registros originais intactos e a referência do arquivo/linha/hash.
Mapeamento aceito deve constar no relatório correspondente: arquivo
`KEY-123-...` pode usar o ID de relatório `KEY-123`; arquivos `SUP-...`
exigem mapeamento de relatório literal. Mapeamentos concorrentes ou aliases
ficam bloqueados, inclusive se há uma correspondência nominal em outro
relatório. A ausência de uma correspondência não reidentifica vouchers.

Somente arquivos JSONL diretos, regulares, na pasta explícita `knowledge`;
sem recursão, links (abertura POSIX no-follow), leitura de pastas `historical`, `rank-evidence`
ou `knowledge-cc-by-sa`. O ledger explícito é o único JSON de autoridade
lido. Autoridade, citação e data devem corresponder exatamente ao ledger
WoRMS; cada mapeamento deve ter a proveniência REST WoRMS de nome e
classificação correspondente. O hash sozinho não certifica a autoridade. Registros com `inference_eligible:false`, afirmações taxonômicas
provisórias/de rank diferente, mapeamento não exato ou declaração de licença
não reconhecida são excluídos e contados uma única vez, nessa ordem, após os
filtros da consulta. Contagens de exclusão incluem nomes nominais associados
ao alvo no ledger (incluindo aliases bloqueados). Não há modo de promoção.
A verificação de licença rejeita variantes restritivas NC, ND e SA mesmo em
declarações mistas; é conservadora, da declaração factual existente,
e não uma nova auditoria jurídica; registros não reconhecidos podem exigir
revisão humana.

Um campo de elegibilidade ausente não recebe `true`. Não transformar faixas
amostrais em limites de espécie, mesclar intervalos, converter unidades,
atribuir confiança ou transformar resultado vazio em ausência do caráter.
A consulta não usa fotos, rede, revisão privada ou novos rótulos.

## Reexecução integrada (30/12/2026)

Ledger WoRMS 2026-12-27, SHA-256 `d7da1c47df8441a1d2bfa32c9b74db440af3a4d9070d797f8a73f930694c92a4`.
O hash agregado dos nomes ordenados e bytes do corpus consultado foi
`b5195fc9c2746bc91e90b402e9f595780647c12b36b89b94ee42f5d5a652c3fe`.
Foram varridos 930 JSONL/45.557 registros em cinco consultas independentes
ao mesmo snapshot, sem pixels ou saídas de modelo. Contagens de correspondência
documental nominal (não observações de indivíduos):

| AphiaID | Registros retornáveis | Explicitamente inelegíveis |
|---|---:|---:|
| 219671 (*N. brevirostris*) | 20 | 0 |
| 219665 (*N. lituratus*) | 7 | 1 |
| 219668 (*N. unicornis*) | 12 | 0 |
| 219672 (*N. vlamingii*) | 10 | 1 |
| 278005 (*N. elegans*) | 11 | 0 |

Os dois registros bloqueados são a contagem lateral não sustentada de
*lituratus* e a divergência textual da cor labial de *vlamingii*.
Os 60 retornáveis continuam literatura de escopo explicitado, não suporte
de espécie, referência rotulada ou 60 fotos. Uma consulta vazia por caráter
não é evidência de ausência anatômica.
