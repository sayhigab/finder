# Restauração offline do banco fotográfico privado de desenvolvimento

CLI `finder_audit.source_photo_archive_restore` restaura uma versão específica
já autorizada de registro fotográfico e manifestos de caixas filtradas e
bloqueios de direitos, com originais de arquivos ZIP locais pinados. Não usa
rede, não adquire direitos, não altera fontes, não cria cache de descritores,
não carrega modelos nem treina. Fotos sob bloqueio ficam armazenadas no
histórico (quando a custódia privada é autorizada), porém não podem aparecer
nas caixas operacionais restauradas. Não presumir que a versão fornecida seja
a mais recente: o custodiante deve selecionar os pins atuais independentes.

## Manifesto estrito

JSON UTF-8 máximo 8 MiB, chaves exatas. Exemplo ilustrativo, substituir todos
os pins/tamanhos pelos valores verificados previamente:

```json
{
  "schema": "finder-source-photo-archive-restore-v1",
  "usage": "development_only_not_independent",
  "registry": {"file":"registry.json","sha256":"REGISTRY_PIN"},
  "boxes": {"file":"filtered-boxes.json","sha256":"BOX_PIN"},
  "holds": {"file":"rights-hold.json","sha256":"HOLD_PIN"},
  "archives": [{"file":"source01.zip","sha256":"ARCHIVE_PIN","bytes":123456}],
  "originals": [{"file":"original.png","archive":"source01.zip","entry":"photos/original.png","sha256":"ORIGINAL_PIN","bytes":12345}]
}
```

Arquivos de entrada e saída em duas raízes POSIX absolutas existentes fora
Git, distintas e 0700. A raiz de saída deve estar completamente vazia,
inclusive arquivos ocultos. Entradas regulares owner-only 0600, sem symlink ou
hardlink, basenames simples. Manifestos `registry`, `boxes`, `holds` devem
estar disponíveis separadamente na raiz de entrada com SHA exato. A versão
restaurada contém exatamente o mesmo conteúdo dos três arquivos e todos os
originais únicos no registro. Cada mapeamento de original usa basename no
registro, o arquivo ZIP, o nome de membro exato (caminho POSIX relativo) e
comprimento/SHA iguais ao registro; nenhum mapeamento extra, ausente ou
duplicado. Cada ZIP declarado deve fornecer pelo menos um original mapeado;
espelhos redundantes não utilizados não são necessários no manifesto.

Limites: até 128 ZIPs, 256 MiB por ZIP, 1 GiB total comprimido, 50.000 membros
no total, 2 GiB de tamanho expandido declarado no total, máximo 256 MiB
por membro (originais no máximo 32 MiB pelo leitor existente, 512 MiB
agregados). ZIPs STORED/DEFLATED não criptografados. Verifica metadados de
todos os membros dos ZIPs utilizados, inclusive não selecionados. Nomes
absolutos, segmentos `.`/`..`/vazios, barras invertidas, dois-pontos,
caracteres não imprimíveis, duplicatas, membro especial/symlink e conflitos
arquivo/diretório são rejeitados; diretórios normais permitidos, não
extraídos. Não descompacta conteúdo não mapeado. Cada membro selecionado é
lido como bytes limitados, CRC/length/SHA verificados; nunca usa um nome de
membro ZIP como caminho no filesystem. Não modifica bytes originais.

## Comando

```bash
PYTHONPATH=src python -m finder_audit.source_photo_archive_restore \
  --input-root /absolute/private-input --output-root /absolute/private-empty-output \
  --manifest restore.json --manifest-sha256 "$MANIFEST_PIN" \
  --usage development_only_not_independent
```

Staging privado temporário dentro da raiz vazia. Antes da promoção, o registro
é revalidado por `reviewed_gallery` (todos os originais e auditoria recomputada)
e as caixas e bloqueios são cruzados pelo pin do registro. Qualquer linha
bloqueada ou alias de identidade digital transitivamente ligado (SHA,
localizador ou grupo de duplicata declarado) presente na galeria impede toda
a restauração. Não resolve divergências modificando a galeria ou arquivo
histórico. Saídas são promovidas com criação exclusiva sem sobrescrita,
verificadas novamente por SHA após promoção, e arquivos recém-criados são
removidos em falha controlada. A promoção não é uma transação de filesystem
atômica contra outros leitores ou encerramento abrupto da máquina: não acessar
raiz de saída durante execução; após interrupção abrupta, não assumir
completude, consultar a custódia e repetir em nova raiz vazia. Não apaga
arquivos alheios ou limpa raiz preexistente. Nenhuma mídia é publicada.

A CLI retorna exclusivamente agregados e pins: contagens de arquivos
originais, metadados, arquivos/membros ZIP, registros bloqueados e referências
na galeria; nunca nomes, caminhos, tokens, URLs ou imagens. `rights_certified:
false`, `model_eligible: false`, `training_performed: false`,
`scientific_validation: false`, `independence_certified: false`. A restauração
é prova de consistência de bytes, não de suficiência de dados, direitos
vigentes ou validação de espécie. Não restaura pesos, caches, consulta ou
holdouts automaticamente. A custódia deve verificar a versão corrente dos
bloqueios antes de usar a galeria em qualquer comando futuro.

```bash
PYTHONPATH=src python -m unittest discover -s tests \
  -p test_source_photo_archive_restore.py -v
```

A auditoria atual valida o manifesto pinado de hold antes de inspecionar
imagens da fonte. Os bytes de ativos em hold e aliases continuam
verificados por tamanho e SHA; para eles, a inspeção de formato do
registro histórico pinado é preservada sem abrir o arquivo como imagem.
As caixas restauradas não podem incluir nenhuma identidade em hold.
