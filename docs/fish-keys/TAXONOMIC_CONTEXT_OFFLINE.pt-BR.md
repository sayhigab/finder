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
