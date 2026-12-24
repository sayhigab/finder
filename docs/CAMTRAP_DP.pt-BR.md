# Pré-verificação Camtrap DP e importação local revisada

[English](CAMTRAP_DP.md)

O Finder verifica um pacote local [Camtrap DP](https://camtrap-dp.tdwg.org/)
(TDWG 1.0.2 ou GBIF 1.0) antes de avaliar um classificador. É uma **verificação limitada de
metadados**, não uma validação Frictionless completa nem uma conversão
automática em manifesto de imagens.

## Execute

Com o Finder instalado, aponte para o descritor local:

```sh
finder-audit camtrap-dp --package runs/package/datapackage.json --output runs/package-preflight
```

Os três CSVs UTF-8 (deployments, media e observations) devem estar dentro
da pasta do pacote, com as referências fixas do TDWG 1.0.2 ou do
GBIF 1.0. As definições dos campos utilizados e as chaves coincidem
nesse subconjunto; o TDWG considera vazio, NA, NaN e nan como valores
ausentes; o GBIF considera apenas vazio. Não
aceitamos famílias misturadas nem acessamos tabelas remotas ou URLs de mídia.
Recursos adicionais são ignorados. O limite é de 64 MiB por arquivo e
500 mil linhas por CSV. A saída contém `camtrap_dp.json` e `run.json`,
com os hashes SHA-256 dos metadados. Nenhuma foto ou modelo é aberto.

A verificação confere chaves, referências, datas e geometria normalizada
das caixas; diferencia local de instalação de dispositivo da câmera;
contabiliza IDs ausentes, eventos reutilizados, referências de mídia
repetidas, anomalias de horário e níveis/tipos de observação.

A contagem de candidatas com uma caixa é conservadora: foto marcada como
pública, uma única observação direta de animal com nome científico, caixa
válida, evento associado a uma única instalação, horário compatível e
nenhuma observação humana ou de veículo ligada ao evento nos metadados
disponíveis. Observações por evento não são projetadas nas fotos.
A pré-verificação não baixa nem converte candidatas. Rótulos,
dimensões reais, qualidade e direitos ainda precisam de revisão.

## Geometria normalizada exata das caixas

A pré-verificação e a importação usam a mesma validação decimal e
racional. Uma coordenada completa deve ser um número decimal finito,
com até 256 caracteres, 64 dígitos no coeficiente e expoente decimal
de módulo até 128 (notação científica aceita). A origem deve ser não
negativa, largura e altura positivas, e as bordas direita e inferior
exatas não podem ultrapassar 1. Não há tolerância de ponto flutuante
nem recorte. Valores ausentes são tratados conforme o perfil antes
da validação.

O resumo `box_rows` mantém ausente/parcial/inválida/válida.
`box_validation_details` distingue caixas ausentes, parciais, números
inválidos, precisão não suportada, largura/altura não positiva,
caixas fora dos limites e caixas válidas. O filtro de candidatas usa
essa mesma regra antes de decodificar as imagens. Na importação as
bordas válidas são arredondadas para fora até pixels inteiros. Caixas
positivas muito pequenas continuam positivas. Uma ultrapassagem
decimal mínima é um sinal para revisão, não prova de problema visual;
os metadados originais não são alterados.

[Verificação geométrica independente](../experiments/CAMTRAP_DP_GEOMETRY_RESULTS.md).

## Verifique uma divisão existente

Forneça, opcionalmente, um CSV privado `deploymentID,split`, atribuindo
cada instalação exatamente uma vez a `train`, `validation` ou `test`.

```sh
finder-audit camtrap-dp --package runs/package/datapackage.json --split-plan runs/package-splits.csv --output runs/package-split-preflight
```

O resultado conta locais, dispositivos, referências idênticas de mídia e
IDs de eventos reutilizados entre as partições. IDs ausentes e partições
vazias aparecem separadamente. O plano se aplica às instalações inteiras,
não a uma divisão por foto. Sem plano, a comparação fica nula, não zero.
Sobreposição de ID não confirma imagens duplicadas ou vazamento; ausência
de sobreposição não comprova independência.

## Avalie conjuntamente o local e o dispositivo

Toda pré-verificação inclui `location_device_components`: grupos conexos de
instalações que compartilham local ou dispositivo. Se uma câmera muda de
local, une os dois locais. Se outra câmera foi usada em um desses locais,
ela também se une ao grupo. Local e dispositivo de mesmo texto são chaves
distintas. Valores ausentes não criam ligações.

Para separar simultaneamente os dois tipos de identidade declarada, cada
grupo deve ficar inteiro na mesma partição. Confira quantos grupos têm
imagens, o tamanho dos maiores e a fração de imagens do maior grupo. Com
menos de três grupos contendo imagens, não há como formar três partições
com imagens sem quebrar essas ligações ou excluir dados. IDs incompletos
e imagens em grupos afetados são contabilizados separadamente.

Se você fornecer um plano, o campo `split_plan` dentro desse diagnóstico
conta os grupos repartidos e as instalações/mídias/imagens pertencentes a
eles; não conta duplicatas comprovadas. Sem plano o campo fica nulo.
Nenhum ID, vínculo individual ou plano novo é exportado. O gráfico de
ligações não resolve identidade física, eventos, referências repetidas,
equilíbrio de classes ou conteúdo visual. Veja o
[teste complementar na Colômbia](../experiments/GBIF_COMPONENTS_RESULTS.md).

## Suporte entre as candidatas elegíveis

O agregado `candidate_support` diferencia imagens elegíveis de
instalações, IDs de local, dispositivos, eventos e categorias declaradas.
IDs ausentes são contados separadamente; a contagem do maior evento
mostra quantas imagens podem representar um único evento. O relatório
conta categorias em um só evento, sem local conhecido ou em um só local
conhecido, sem publicar nomes. Com plano de divisão, apresenta as mesmas
contagens por partição e categorias candidatas ausentes do treino; sem
plano, o resultado por partição é nulo. A importação informa
`selected_support` apenas sobre as imagens selecionadas. São unidades
declaradas, não prova de independência, visibilidade ou acurácia.
Uma importação que só contém teste não tem comparação entre partições.

## Converta imagens locais em um manifesto privado

Depois de conferir os metadados e os direitos de uso, prepare um CSV
`mediaID,image` com a associação revisada entre cada ID de mídia e o arquivo
local que você verificou. IDs e nomes abaixo são ilustrativos:

```csv
mediaID,image
sua-midia-1,sessao-a/foto1.jpg
sua-midia-2,sessao-b/foto2.jpg
```

Os caminhos são relativos a `--image-root`, não à pasta do pacote.
Caminhos absolutos, travessia de diretórios e links que escapam da pasta
são rejeitados. O plano de divisão deve cobrir todas as instalações e a
seleção deve incluir pelo menos uma imagem de teste.

```sh
finder-audit import-camtrap-dp --package runs/package/datapackage.json --split-plan runs/package-splits.csv --image-map runs/reviewed-images.csv --image-root runs/local-photos --output runs/imported
finder-audit scan --manifest runs/imported/dataset/manifest.csv --output runs/imported-scan
```

São aceitas apenas as candidatas públicas com uma caixa e observação de
animal descritas acima, com locationID preenchido, JPEG ou PNG local de
um quadro e tipo compatível com o declarado. Imagens com rotação EXIF
são rejeitadas para não interpretar as caixas de modo ambíguo. A conversão
arredonda o canto superior esquerdo para baixo e o inferior direito para
cima em pixels reais; não recorta caixas inválidas nem inventa rótulos.
A divisão por instalação é preservada. Os aliases de locais e eventos
mantêm o agrupamento dentro da importação, sem expor os IDs brutos;
não são estáveis entre seleções diferentes.

A saída contém `dataset/manifest.csv`, cópias das imagens originais em
`dataset/images/`, `camtrap_import.json` com contagens e hashes e `run.json`.
Limites: 10 mil imagens, 64 MiB e 40 milhões de pixels por imagem, 2 GiB
no total. Se uma seleção falhar na validação, não há conjunto final.
Nenhuma URL de mídia é acessada e nenhuma divisão ou anotação é inferida.
O CSV declara a associação feita por você; não comprova a identidade da
foto. O número de arquivos com bytes repetidos não substitui a detecção
de pixels duplicados. Execute o scan e revise os pares antes da auditoria.

**Mantenha o conjunto privado:** as cópias preservam bytes e metadados
incorporados, inclusive EXIF; o manifesto contém nomes científicos que
podem indicar espécies sensíveis. A marcação pública não é licença nem
revisão de privacidade. Não publique os dados no GitHub. A importação foi
testada com imagens locais sintéticas, inclusive falhas e scan pelo CLI;
uma [importação real de três fotos](../experiments/CAMTRAP_DP_IMPORT_RESULTS.md) também conferiu os bytes originais e as caixas em pixels.

## Evidência e privacidade

Testamos os quatro arquivos de metadados do
[exemplo oficial da versão 1.0.2](../experiments/CAMTRAP_DP_EXAMPLE.md).
Consulte as especificações TDWG de [dados](https://camtrap-dp.tdwg.org/data/)
e [metadados](https://camtrap-dp.tdwg.org/metadata/) para validação completa,
licenças e publicação. A saída da pré-verificação agrega contagens e hashes, sem publicar
coordenadas, identificadores brutos, nomes, datas, rótulos ou caminhos.
Os arquivos de entrada podem conter dados sensíveis; mantenha-os locais
e revise os agregados antes de compartilhar.

O [teste independente de um pacote do GBIF](../experiments/GBIF_CAMTRAP_RESULTS.md) analisou 21.396 registros de mídia de 82 instalações na Colômbia. Nenhuma imagem foi elegível: todas foram declaradas não públicas e não havia IDs de evento. Na divisão ilustrativa por localização, duas identidades de dispositivo ainda apareceram em partições diferentes. Não houve acesso a fotos nem inferência.

Para o formato alternativo COCO Camera Traps, veja a [pré-verificação de metadados](COCO_CAMTRAP.pt-BR.md).

[Guia do relatório HTML](METADATA_REPORT.pt-BR.md)
