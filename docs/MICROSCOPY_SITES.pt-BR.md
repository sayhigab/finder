# Inventário de sítios e canais de microscopia

[English](MICROSCOPY_SITES.md)

Use esta pré-verificação após a [auditoria de poços](MICROSCOPY_WELLS.pt-BR.md).
Ela detecta problemas de cobertura dos canais sem baixar ou decodificar imagens.
Forneça três CSV em UTF-8 com estes cabeçalhos exatos:

```csv
plate_id,well_id,split
P1,A01,train
P2,A01,test
```

```csv
acquisition_id,plate_id,well_id,site_id,channel_id,file_reference
A1,P1,A01,1,DNA,referencia_1.tif
A1,P1,A01,1,RNA,referencia_2.tif
```

```csv
channel_id
DNA
RNA
```

O plano de poços é o **escopo declarado do inventário**, não necessariamente
a base inteira. Use uma linha por poço de cada placa física, em uma única
partição. O ID de aquisição distingue repetições de uma captura; cada sítio
pertence à sua aquisição, placa e poço. Todos os canais de um sítio herdam a
partição do poço. Declare os IDs dos canais sem inferir rótulos biológicos.
As referências de arquivo são comparadas como texto exato, nunca abertas;
use um identificador consistente para cada arquivo. Não misture protocolos
de canais incompatíveis na mesma execução.

```sh
finder-audit microscopy-sites --metadata pocos.csv --inventory imagens.csv --channels canais.csv --output runs/auditoria-sitios --report-locale pt-BR
finder-audit render-metadata-report --run runs/auditoria-sitios --output runs/auditoria-sitios-en
```

O resultado inclui JSON agregado, relatório HTML offline e os hashes dos
três arquivos de entrada. A cobertura distingue poços declarados sem arquivos,
registros sem poço vinculado, aquisições repetidas, sítios observados, canais
esperados ausentes ou inesperados, registros duplicados do mesmo sítio/canal
e referências reutilizadas (inclusive entre partições). O histograma mostra
quantos sítios são observados por aquisição/poço. Um sítio observado só é
completo se cada canal esperado aparecer uma vez, sem canais extras nem
referências reutilizadas. O inventário não permite inferir sítios totalmente
ausentes. Sobreposição zero com uma única partição preenchida não comprova
independência. Um inventário vazio é válido, mas não completo.

Cada entrada tem limite de 64 MiB e 500 mil linhas. Os campos não podem ser
vazios, distinguem maiúsculas de minúsculas e têm até 256 caracteres
(referências até 2.048). Declare de 1 a 64 canais distintos. Nenhum ID ou
referência de arquivo é exportado. O resultado não verifica conteúdo dos
pixels, disponibilidade dos arquivos, segmentação, acurácia de modelos
nem independência biológica.

[Conferência real da listagem pública CPJUMP1](../experiments/CPJUMP1_SITES_RESULTS.md).

Para decodificar uma seleção limitada de canais TIFF locais em escala de
cinza, consulte a [pré-verificação de canais TIFF](MICROSCOPY_TIFFS.pt-BR.md).
