# Separação de fotografias em pranchas taxonômicas — ensaio de desenvolvimento

**Resultado:** a combinação de componentes conexos com leitura OCR da letra encontrou corretamente 24 de 25 recortes nas duas pranchas reservadas, com uma letra não vinculada e nenhuma letra errada entre os recortes com IoU ≥ 0,8. É um ensaio de localização e vínculo documental com a legenda, **não** identificação de espécie ou avaliação independente do Acanthurus. Não houve treino, importação ao banco-piloto nem publicação de imagens.

## Fonte e problema concreto

Santana, T. C. et al. (2025), *The marine and estuarine bony fishes (Teleostei) of the Golfão Maranhense on the eastern Amazon coast, northern Brazil*, Brazilian Journal of Biology 85, e286625, [DOI 10.1590/1519-6984.286625](https://doi.org/10.1590/1519-6984.286625). O [artigo original SciELO](https://www.scielo.br/j/bjb/a/cRcpBscX6rYWB3b9vJDtXBs/?ilang=en&lang=en) liga explicitamente a licença [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). As figuras 2–4 são atribuídas ao estudo, com letras, nomes científicos, códigos de vouchers e barras de 30 mm, sem exceção de direitos indicada nas três legendas. A seção 2.2 descreve coletas de 2022–2024 e depósito em coleções. A fonte também examina material anterior: não se pode inferir o ano de cada foto pelo intervalo geral de coleta. O artigo não é uma coleção de fotos independentes para treino.

A busca manual encontra uma figura com 12–16 peixes, mas a própria figura é um mosaico irregular: e.g., um peixe ocupa uma linha quase inteira e outros três ocupam uma linha. Atribuir espécies pelo índice da posição é inseguro. A associação entre foto e letra, e depois entre letra e voucher publicado, é uma etapa distinta de reconhecimento biológico; uma letra lida incorretamente pode fabricar um rótulo de treino.

O PDF oficial disponível retornou HTTP 200, 5.769.621 bytes, sha256 `cb587ec4cb7c7503911dd947e80157c262b83f731579e229bf9ced44d2b999fd`. Extraídas somente as três imagens JPEG embutidas nas páginas 14, 15 e 16 (não screenshots, nem renderizações de outros painéis). A leitura das legendas recuperou 41 nomes nominais e 41 vouchers distintos, 16+12+13. Nenhum é um alvo Acanthurus; códigos e rótulos são autoria do artigo, não validação de Finder. As imagens brutas permanecem fora do Git.

## Comparação

Antes da avaliação: desenhei, em uma leitura visual, retângulos aproximados ao redor do corpo visível de cada exemplar, sem a letra e barra de escala. Coordenadas no preview, normalizadas na reprodução. A tela da figura mostrou layouts não retangulares; por isso, a referência é a caixa do corpo, não uma célula de página. A figura 2 foi usada para ajustar os limites geométricos e OCR. Figuras 3 e 4 não foram usadas para ajustar parâmetros; contudo, o mesmo leitor viu todas as figuras para anotar os retângulos. Portanto a avaliação de layout é reservada dentro de **um artigo**, não independente por fonte, fotógrafo ou exemplar. A revisão de caixas não foi cega, nem realizada por dois leitores.

As três alternativas foram fixadas antes de avaliar as duas pranchas reservadas:

- A, grade uniforme de duas colunas, a opção mais simples, assume ordem de leitura.
- B, componentes de pixels não pretos (limiar 25), selecionando os N maiores pela contagem conhecida da legenda; o rótulo é inferido pela ordem vertical/horizontal com tolerância 0,07.
- C, os mesmos componentes e OCR das letras isoladas, Tesseract PSM10, alfabeto limitado, confiança OCR mínima 65, rejeição de letras duplicadas, pareamento global por distância ao topo de cada caixa. Distância máxima 0,07. Não assume que a letra ausente seja a próxima na sequência. O índice de confiança do OCR não é probabilidade de correspondência científica.

Correspondência 1:1 pela maximização de IoU com as caixas manuais, limiar >=0,80 (replay arredondado a 3 casas). Acerto completo exige também a mesma letra visível. Em cada célula abaixo: caixas válidas / caixas com letra correta.

| Método | Fig. 2 desenvolvimento (16) | Fig. 3 reservada (12) | Fig. 4 reservada (13) | Total reservado (25) |
|---|---:|---:|---:|---:|
| A grade | 2 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| B componentes + ordem | 15 / 12 | 12 / 12 | 13 / 13 | 25 / 25 |
| C componentes + OCR | 15 / 15 | 12 / 11 | 13 / 13 | 25 / 24 |

B apresentou três letras erradas em caixas geometricamente adequadas na figura 2. C apresentou nenhuma letra errada nas caixas válidas do conjunto, mas absteve-se no painel B da figura 3. O painel G da figura 2 teve IoU 0,796: fica abaixo do limiar sem ajuste a posteriori. C teve 39/41 vínculos completos no conjunto total (inclui desenvolvimento). O IoU médio dos componentes no conjunto reservado é aproximadamente 0,962. O método B foi perfeito nas duas outras pranchas, mas não é a escolha mais segura para aquisição: sua falha estrutural na primeira figura revela que geometria e nomes não são equivalentes. Preferência **C, como gerador de candidatos com revisão visual**, nunca aceitar opção B silenciosamente quando o OCR não encontrar uma letra. A não inferência é preferível a um rótulo errado.

## Reprodução

Com os quatro arquivos legítimos do artigo fora do repositório, baixe o PDF do endereço em `experiments/documentary_montage/plan.json` e confira o hash. Use Poppler `pdfimages -f 14 -l 16 -j santana2025.pdf montage` na mesma pasta; o código exige os hashes e dimensões dos três JPEGs. Execute:

```sh
python experiments/documentary_montage/screen.py /caminho/fonte
```

Usados Python 3.12.16, OpenCV 4.13.0.92, NumPy 2.3.5, SciPy 1.17.0, Pillow 13.0.0, Tesseract 5.5.0, Poppler. Além do teste das imagens reais, há quatro regressões para pin, separação de IoU e letra, rejeição de duplicatas e geometria de letras. Ver [resultado agregado](DOCUMENTARY_MONTAGE_DEV_AGGREGATE.json). O programa é um experimento fixado a esta publicação, não pipeline genérico nem API de inferência.

**Limites:** o N conhecido impõe a contagem; não detecta quantos peixes existem. Fundo preto e peixes separados favorecem componentes conexos; não generalizar para fundo irregular, texto sobre peixe, múltiplos exemplares tocando-se, diagramas, escamas ou fotos subaquáticas. IoU de retângulo não mede integridade de nadadeiras, contaminação por texto/escala/peixes vizinhos, ou máscara anatômica. A leitura/autoria documentais não confirmam taxonomia individual; ainda exige conferência de identidade, licença por ativo, modalidade, grupos independentes e revisão dos recortes. Resultado não altera o suporte Acanthurus, nem a meta de top-1 de espécie ≥80%. Nenhum dos 41 exemplares é admitido como dado de treino/teste.
