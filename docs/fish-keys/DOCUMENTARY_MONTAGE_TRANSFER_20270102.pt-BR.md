# Transferência de extração documental: a geometria funcionou, o rótulo falhou

**Escopo:** fontes de figuras científicas para acelerar triagem humana, não
reconhecimento de espécies. Nenhum novo exemplar Acanthurus, treino ou teste
biológico. Esta experiência não aumenta a cobertura do piloto costeiro.

## Fonte externa e protocolo

Limeira-Filho et al. (2023), *Fish diversity in the rivers that drain the
Baixada Maranhense and the Mearim basin in northeastern Brazil*, Brazilian
Journal of Biology 83:e273525, DOI [10.1590/1519-6984.273525](https://doi.org/10.1590/1519-6984.273525).
[Publicação](https://www.scielo.br/j/bjb/a/8vBTDbVzns3YSzN5sMDKbGy/) e
[PDF original](https://www.scielo.br/j/bjb/a/8vBTDbVzns3YSzN5sMDKbGy/?format=pdf&ilang=en&lang=en),
licença [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) vinculada
pela página. A figura 2 (página 8) não apresenta crédito separado a terceiros
na legenda. O texto relata identificação com bibliografia e confirmação por
especialista coautor; a legenda traz 15 nomes nominais e 15 códigos MZUEL
distintos (conferidos no PDF), não uma prova de independência biológica,
de IDs revisados atualmente ou de acesso às fotos originais. O estudo inclui
ambientes dulcícolas e estuarinos. Nenhum dos 15 painéis é Acanthurus.

A fotografia composta é um JPEG de 1191 × 892, três colunas, cinco linhas,
letras minúsculas brancas abaixo do corpo, ao contrário da configuração
em Santana et al. (2025). Um único leitor anotou retângulos aproximados
diretamente na prévia antes das predições. Os parâmetros da experiência
anterior foram mantidos para o primeiro ensaio: duas colunas fixas,
componentes não pretos e ordenamento, e componentes + OCR de letras
maiúsculas com âncora superior. Escore de IoU arredondado a 3 casas ≥ 0,8,
associação um-a-um e letra correta normalizada em maiúscula, como antes.
A comparação é de transferência de layout entre publicações, não validação
de identidade taxonômica ou uma coorte de peixes independente.

| Método congelado | Corpo (15) | Corpo + letra corretos | Letra errada em corpo válido | Sem letra em corpo válido |
|---|---:|---:|---:|---:|
| Grade fixa 2 colunas | 0 | 0 | 0 | 0 |
| Componentes + ordem heurística | 15 | 12 | 3 | 0 |
| Componentes + OCR original | 15 | 0 | 1 | 14 |

A área do 15º componente é 43,8954 vezes a área do 16º. Isso não
mede a qualidade de máscara dos peixes. A IoU média dos componentes foi
0,95167; a mesma IoU foi preservada nos métodos abaixo. A ordem heurística
trocou J/K/L; o OCR atribuiu C a F. Portanto, um retângulo correto
não autoriza atribuir o nome da legenda, e o resultado favorável obtido
em Santana não se generalizou. A placa azul de Marceniuk et al. (2019)
não foi reprocessada: a URL institucional anteriormente funcional retornou
404 nesta tentativa. Nenhuma busca por cópias para contornar essa falha.

## Três alternativas após a falha (desenvolvimento nesta mesma figura)

| Alternativa | Corpo + letra corretos (15) | Erradas | Sem letra |
|---|---:|---:|---:|
| Ordem por 3 colunas e 5 linhas declaradas pelo leitor | 15 | 0 | 0 |
| OCR minúsculo, âncora inferior esquerda | 7 | 0 | 8 |
| Proposta apenas quando as duas coincidem | 7 | 0 | 8 |

A primeira não pressupõe a mesma ordem de altura entre diferentes colunas
e recusa grupos desbalanceados, mas o layout regular é informado por um
leitor, não inferido. A segunda amplia as alturas candidatas e a margem
para letras com pontos, usa OCR minúsculo, unicidade, confiança ≥65 e
distância à parte inferior esquerda; é específica desta figura.
A terceira não usa ordem geométrica como substituto para OCR ausente ou
contraditório. São ajustes desenvolvidos **depois** de observar a falha:
15/15 da ordem por colunas não é resultado externo da nova estratégia, e
7/15 não garante precisão em outros artigos.

**Decisão:** separar candidatos de corpo (apresentação para revisão) da
atribuição de letras, manter a associação humana obrigatória e impedir
admissão automática. Usar a concordância apenas para priorizar revisão.
Testar em outra publicação com rótulos minúsculos e layout declarado,
sem mudar os parâmetros, antes de promover qualquer candidato. Não usar
a ordem como fallback. Não remover caracteres/aplicar preenchimento artificial a fotos para fabricar
originais; direitos, voucher, espécie, modalidade, evento e duplicatas
continuam sendo verificações independentes.

## Reproduzir (sem imagens no Git)

Salve o PDF original com o nome `limeira2023.pdf` em um diretório local
fora do repositório, verifique SHA-256
`4635c92b1559334aba0692f1298574dac5b137c46201f5134600f9de57e63785`
(2.244.182 bytes). Extraia o raster original, sem reamostragem:
`pdfimages -f 8 -l 8 -j limeira2023.pdf limeira`. O primeiro JPEG tem
190.279 bytes, SHA-256 `b60e7cdc4a18c651d809c06548b75e2cee6078ff1a394545b11f6a0fd8358d70`.
Dependências iguais ao experimento anterior. No repositório:
`python -m experiments.documentary_montage_transfer.screen DIRETORIO`.
O JSON agregado é reproduzido sem incorporar pixels nem exportar crops.
Os 3 métodos congelados foram novamente comparados com o resultado
pré-adaptação, sem mudança. O resultado agregado foi reproduzido duas vezes
com bytes idênticos no mesmo ambiente.
