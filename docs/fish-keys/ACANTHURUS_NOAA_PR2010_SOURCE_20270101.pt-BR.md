# Acanthurus — novas fotos documentais NOAA em Porto Rico (01/01/2027)

## Seleção do caminho

A pesquisa direta por fotografias documentadas revelou três alternativas:
(1) o [relatório IUCN sobre recifes brasileiros de 2026](https://ecoevorxiv.org/repository/view/15667/)
contém uma fotografia de *A. chirurgus*, mas sua licença é não comercial;
(2) o [relatório Florida Middle Grounds de 2004](https://library.oarcloud.noaa.gov/noaa_documents.lib/CoRIS/CRCP/Florida_middle_grounds_study_2004.pdf#page=76)
contém duas imagens de *A. chirurgus*, porém é produto de uma colaboração
financiada pela NOAA, sem permissão individual estabelecida nesta leitura;
(3) o memorando técnico NOAA 107, de Pittman et al. (2010), contém três
fotografias com nomes taxonômicos explícitos. Escolhemos a terceira rota:
o [registro institucional](https://repository.library.noaa.gov/view/noaa/566)
declara domínio público, e a seção sobre o documento (p. iii) atribui
as fotografias à divisão de biogeografia da NOAA em Porto Rico, salvo
crédito em contrário. Nas três legendas não há indicação de outro autor.
É um conjunto documental externo à costa brasileira, não um teste
brasileiro e não um lote de três capturas independentes.

## Proveniência e extração

[PDF oficial](https://repository.library.noaa.gov/view/noaa/566/noaa_566_DS1.pdf)
com SHA-256 `34d123c7dfa8824e6763557fb5fe2e650d83362557e5ca656aa421bc4fc2620d`,
idêntico ao checksum publicado pela NOAA, 207 páginas. A consulta
das páginas 138–140 com Poppler e PyMuPDF confirmou três objetos de
imagem CMYK/JPX individuais, ao contrário de uma captura de tela da
página completa, que incluiria texto, gráficos e fundo. Preservamos os
fluxos JPX nativos e geramos uma cópia RGB sem mudança de resolução
(PyMuPDF 1.26.6). Comparação com a renderização da posição na página,
em 150 dpi, verificou diferença absoluta média no interior de 0,315,
1,799 e 1,755 (escala de canal 0–255), respectivamente. Não é uma
certificação radiométrica: CMYK para RGB é conversão, não sensor original.

| Item | Página impressa / PDF | Nome literal do relatório | Dimensão nativa | Objeto PDF |
|---|---:|---|---:|---:|
| X | 112 / 138 | *A. bahianus* | 431×294 | 1143 |
| Y | 113 / 139 | *A. chirurgus* | 402×267 | 1157 |
| Z | 114 / 140 | *A. coeruleus* | 307×209 | 1175 |

O registro X precede a revisão de *A. tractus* de 2011; em Porto Rico
o nome antigo é especialmente problemático. Não atribuir X a
*tractus* ou *bahianus* atuais sem evidência independente da identidade.
Datas de cada fotografia e identificação voucher-individual não foram
estabelecidas. O período de monitoramento reportado (2001–2007) não
é data confirmada de captura da cada foto.

## Revisão visual dupla e comparação com o banco16

Dois leitores trabalharam separadamente com as três imagens RGB
anonimizadas, sem legendas. Concordaram sobre a caixa focal (IoU
0,9863 / 0,9494 / 0,9922). A diferença de interpretação de X foi
reconciliada conservadoramente: o peixe dominante é reconhecível,
mas outro peixe sobrepõe cabeça e região ventral e a cauda toca
a margem, portanto contexto apenas. Em Y ambos localizaram um
peixe lateral isolado, cauda visível, barras de contraste fraco.
Em Z ambos relataram flanco escuro, marca caudal e extremidade
da cauda próxima à borda; a integridade não é suficientemente clara.
Não inferir ausência de barras em X ou Z por baixa visibilidade.

- X: somente contexto e rótulo histórico a reconciliar; nunca referência de classe.
- Y: uma nova **candidata visual documental de desenvolvimento**, não admitida à galeria.
- Z: somente documentação, até resolver a completude do contorno e contraste.
- O agrupamento continua no nível conservador da publicação/programa,
  sem contagem de indivíduos ou eventos distintos.

Triagem de cópia: os SHA-256 do fluxo nativo e RGB não coincidem com
os 85 registros do banco16 pinado. O screen dHash/pHash transformado
já existente (distância ≤6, inclui reflexões, rotações e corte central)
comparou cada nova imagem com 82 ativos não retidos e suportados pela
decodificação: 246 pares, zero candidatos. Um ativo em hold não foi
decodificado; dois formatos/ativos não suportados foram excluídos da
comparação perceptual. Não houve verificação geométrica SIFT nem
triagem de todos os bancos satélite. A ausência de candidato não prova
novidade ou independência e não exclui cópia por recorte/transformação
não coberta.

Reprodução em dois replays exatos, com a publicação e os três ZIPs
privados do banco16:

```sh
PYTHONPATH=src:. python -m experiments.acanthurus_noaa_pr2010_source_replay \
  /privado/NOAA-NCCOS107.pdf /privado/banco16
```

[Agregado](ACANTHURUS_NOAA_PR2010_DEV_AGGREGATE.json), SHA-256
`be764f895e7b999dd66029c9d2ffb0e178c41dcde72d8f65bbe82b4ffa6802ac`.
Três ativos documentalmente catalogados, nenhum promovido a treino/teste,
nenhum novo grupo brasileiro independente; sem execução de modelo ou
medida de acurácia. Os originais e registros de leitura ficam em arquivo
privado, não no Git.
