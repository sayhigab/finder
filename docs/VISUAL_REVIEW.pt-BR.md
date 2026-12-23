# Revisão visual de candidatas (offline)

A varredura do Finder gera possíveis duplicatas para revisão, não
duplicatas confirmadas. A nova página local mostra as duas imagens
lado a lado, permite registrar decisões e baixar um CSV completo.

## 1. Gere a varredura

```sh
python -m pip install -e ".[demo]"
finder-audit scan --manifest runs/my-dataset/manifest.csv --output runs/scan
```

Você também pode usar [scan-geometry](GEOMETRY.pt-BR.md) com o extra
opcional de geometria. Use uma varredura concluída nesta versão:
a revisão visual precisa do registro dos arquivos originais na ordem
do manifesto. Varreduras antigas continuam compatíveis com a revisão
CSV; refaça-as apenas se quiser a interface visual.

## 2. Abra a página de revisão privada

```sh
finder-audit visual-review --run runs/scan --manifest runs/my-dataset/manifest.csv --include-images --locale pt-BR --output runs/visual
```

Abra `runs/visual/visual_review.html` no navegador. Não precisa de
servidor, conta ou internet. Compare as duas miniaturas e escolha
Duplicata, Distinta, Incerta ou Não revisada. A miniatura tem até
480 pixels e mostra a orientação original, sem a máscara geométrica.
Para conferir em resolução completa, localize a amostra pela posição
no manifesto (amostra 1 = primeira linha de dados, sem o cabeçalho).

Clique em **Baixar CSV completo de revisão**. Todas as candidatas
do scan estarão no arquivo, mesmo as que não aparecem nesta página,
com as medidas originais preservadas. O HTML não altera os dados nem
salva automaticamente. Guarde o CSV antes de fechar.

## 3. Continue outro lote

Por padrão são 50 pares por página. Use `--limit` (1–100) e
`--offset` (começa em zero). Ao terminar as primeiras 50,
mova o CSV baixado para uma pasta local e rode:

```sh
finder-audit visual-review --run runs/scan --manifest runs/my-dataset/manifest.csv --include-images --locale pt-BR --offset 50 --limit 50 --previous-review runs/my-decisions.csv --output runs/visual-next
```

As decisões e notas anteriores são preservadas; a página não edita
as notas do CSV. Baixe o CSV atualizado em cada lote. O recurso
visual rejeita filas acima de 5.000 pares, arquivos de entrada acima
de 16 MiB, páginas acima de 40 MiB e imagens acima de 40 milhões de
pixels. Reduza o tamanho da página ou use o CSV original para filas
maiores. Nenhuma candidata é descartada silenciosamente.

## 4. Valide as decisões

```sh
finder-audit review --scan runs/scan/scan.json --review runs/my-decisions.csv --output runs/review-summary
```

O verificador confirma a identidade e as medidas de todas as
candidatas e resume as decisões. Nenhuma imagem é modificada,
movida ou apagada.

## Privacidade e integridade

A opção `--include-images` é obrigatória: **o HTML contém as imagens**,
que podem revelar locais de fauna, datas, cenas privadas e notas
anteriores. Mantenha-o local; não publique, envie ou adicione ao Git
sem revisar o conteúdo. As miniaturas JPEG não carregam nome nem
metadados originais; o texto visível continua na imagem. Importe
notas CSV como texto, não como fórmulas. A página não usa scripts
externos e não se comunica com a rede.

O Finder registra um resumo criptográfico dos arquivos em ordem
antes e depois do scan. A página verifica o arquivo de resultados,
o manifesto e os bytes das imagens antes de renderizar, e verifica
os dados novamente após a renderização. Recusa scans antigos sem
esse registro e dados alterados. São verificações de integridade
local, não assinaturas, travas ou garantia de proveniência; não
modifique os dados durante a execução. O JSON e o CSV originais
permanecem os registros oficiais da execução. Buscas incompletas
são sinalizadas. Uma decisão não comprova ausência de vazamento
nem verdade científica.

O fluxo foi validado com as 53 candidatas geométricas do estudo do
Malawi, no Chromium offline em desktop (1280 px) e celular (390 px).
As miniaturas abriram, duas seleções temporárias de teste foram
registradas e o download das 53 linhas passou pelo verificador
existente. Essas seleções testaram a interface, não a identidade
científica das imagens.
