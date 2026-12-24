# Pré-verificação de canais TIFF locais

[English](MICROSCOPY_TIFFS.md)

Após a [conferência do inventário](MICROSCOPY_SITES.pt-BR.md), selecione TIFFs
locais para a leitura dos pixels. Prepare um manifesto explícito com as
sete colunas nesta ordem:

```csv
acquisition_id,plate_id,well_id,site_id,channel_id,split,image
A1,P1,A01,1,DNA,sitio-a-dna.tif
A1,P1,A01,1,RNA,sitio-a-rna.tif
```

Use o mesmo contrato de canais esperados (CSV channel_id) do inventário.
A conferência abrange os arquivos locais selecionados, não o inventário
inteiro. Cada poço físico deve ter uma partição. Não atribua dois canais
ao mesmo caminho ou arquivo físico. Os caminhos devem ser relativos,
portáveis e permanecer em uma pasta local confiável, sem links simbólicos.

```sh
finder-audit microscopy-tiffs --metadata selecionados.csv --channels canais.csv --image-root imagens-locais --output runs/auditoria-tiff --report-locale pt-BR
finder-audit render-metadata-report --run runs/auditoria-tiff --output runs/auditoria-tiff-en
```

Formatos aceitos: TIFF de página única, escala de cinza MINISBLACK sem sinal,
8 ou 16 bits, uma amostra por pixel, orientação normal e sem amostras extras.
O Pillow deve decodificar a profundidade original e a forma bidimensional.
Não há conversão RGB, normalização de intensidades, empilhamento de canais,
redimensionamento, alinhamento ou segmentação. Erros de decodificação detectados ou formatos
incompatíveis interrompem a execução. Limites: 4.096 arquivos, 64 MiB por
arquivo, 2 GiB de bytes no total, 40 milhões de pixels por arquivo e
500 milhões de pixels decodificados no total. Os CSV mantêm os limites do
inventário.

O relatório agregado inclui histograma de dimensões/profundidades, canais
esperados ausentes ou extras, divergências de forma e profundidade dentro
de sítios observados e grupos de bytes/pixels exatamente iguais entre
partições. Um sítio tem geometria completa quando contém os canais
esperados, sem extras, com as mesmas dimensões e profundidade. Isso não
comprova alinhamento óptico nem independência. O hash de pixels inclui
dimensões, profundidade e valores sem sinal em ordem de linhas (little-endian).
Uma recodificação pode preservar os pixels sem preservar os bytes.

O JSON e o registro de execução guardam contagens agregadas e o hash da lista
ordenada de hashes de bytes/pixels, sem IDs brutos ou hashes individuais.
Os relatórios podem ser gerados novamente sem os TIFFs. Nenhuma imagem é
copiada, reescrita ou exportada; nenhum modelo é executado.

[Resultado real com TIFFs CPJUMP1](../experiments/CPJUMP1_TIFFS_RESULTS.md).

Para preparar uma entrada float32 multicanal com contrato explícito e
precisão de origem recuperável, consulte o [contrato de entrada](MICROSCOPY_TENSORS.pt-BR.md).
