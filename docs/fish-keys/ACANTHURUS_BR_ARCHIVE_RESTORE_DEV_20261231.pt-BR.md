# Recuperação real, offline, do banco de desenvolvimento de Acanthurus

31/12/2026 UTC. Um reinício do ambiente removeu a área temporária de execução.
O banco privado de imagens e as revisões tinham checkpoints preservados.
Restaurá-los sem novas transferências dos sites de origem é preferível a
reconstruir a coleta, pois uma URL pode mudar de conteúdo ou licença.

## Três formas de resolver

- Repetir a coleta a partir dos sites originais: preservaria a relação com a
  fonte se as mesmas fotos continuassem disponíveis, mas exigiria revalidar
  cada ativo e não asseguraria os mesmos bytes.
- Recuperar as partes históricas: permite conferir a cadeia de coleta
  e restaurar todos os bytes fixados, porém exige reunir 14 arquivos ZIP.
- Reduzir o checkpoint a duas partes balanceadas, sem alterar os originais,
  com manifesto de recuperação separado: facilita a retomada em outro ambiente.
  As partes históricas permanecem preservadas; o novo backup não muda origem,
  rótulo, grupo, licença, direitos ou função da imagem.

Escolha: as duas últimas, com verificação integral por SHA-256. A rotina não
consulta a rede nem extrai os caminhos contidos em ZIP para o filesystem:
copia somente os membros declarados aos nomes aprovados no registro.

## Resultado da execução real

| Verificação | Partes históricas | Snapshot consolidado |
|---|---:|---:|
| Arquivos ZIP | 14 | 2 |
| Membros inspecionados | 239 | 85 |
| Originais restaurados pelos bytes registrados | 85 | 85 |
| Metadados restaurados pelo hash | 3 | 3 |
| Referências de galeria com caixas revisadas | 14 | 14 |
| Registros com hold de direitos preservado | 1 | 1 |

Os 88 arquivos produzidos (85 originais, registro, caixas filtradas e hold)
são byte a byte idênticos entre as duas execuções. Todas as 85 imagens têm
o tamanho e SHA-256 declarados no registro anterior; a disposição do
registro foi reavaliada e correspondeu exatamente à auditoria pinada. O
hold permaneceu no manifesto e fora da galeria. Arquivos regulares privados,
permissões 0600, sem hardlinks remanescentes. As duas partes têm 115.124.541
bytes combinados, com os manifestos de recuperação em pacote separado.
Os três backups privados foram verificados por leitura de retorno.

A [CLI](SOURCE_PHOTO_ARCHIVE_RESTORE_DEV.pt-BR.md) não restaura pesos ou caches
automaticamente. Os metadados opcionais (cache anterior e regiões) seguem
pinados separadamente, e devem passar seus próprios gates. A recuperação
não reativa imagens em hold, não altera pesos, não aumenta o número de
referências, não adiciona suporte independente e não mede acurácia. O banco
segue restrito a desenvolvimento.

## Retomada do motor depois da recuperação

No ambiente que reiniciou, as dependências opcionais e pesos também
estavam ausentes. Restauramos os dois encoders dos **mesmos releases
oficiais pinados** (DINOv2-small e BioCLIP, quatro SHA-256 conferidos), e
recriamos um runtime CPU isolado. As oito versões verificadas pelo cache
coincidiram com o snapshot anterior: Python, NumPy, Pillow, PyTorch,
torchvision, OpenCLIP, Transformers e safetensors. O cache anterior foi
copiado separadamente, pelo pin exato; o próprio CLI verificou a sua
ligação com o registro, as caixas, descritores e runtime. Nenhum peso
é distribuído pelo Finder.

Uma consulta pré-exposta, idêntica à prova anterior, foi repetida
em modo offline e com a galeria restaurada. O dicionário JSON da
resposta foi **integralmente igual** à resposta arquivada anterior,
sem campos divergentes: 13 referências candidatas (das 14), status
de abstenção, sem confiança nem identificação confirmada. Isso comprova
retomada operacional após a perda da área temporária, **não** uma nova
amostra, validação ou melhora de acurácia. O próximo ensaio deve usar
material novo, com qualidade e fonte verificadas, e não pontuar de novo
essa mesma fotografia.
