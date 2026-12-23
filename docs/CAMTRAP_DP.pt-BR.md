# Pré-verificação de metadados Camtrap DP

[English](CAMTRAP_DP.md)

O Finder verifica um pacote local [Camtrap DP](https://camtrap-dp.tdwg.org/)
1.0.2 antes de avaliar um classificador. É uma **verificação limitada de
metadados**, não uma validação Frictionless completa nem uma conversão
automática em manifesto de imagens.

## Execute

Com o Finder instalado, aponte para o descritor local:

```sh
finder-audit camtrap-dp --package runs/package/datapackage.json --output runs/package-preflight
```

Os três CSVs UTF-8 (deployments, media e observations) devem estar dentro
da pasta do pacote, com as referências de perfil e esquema da versão 1.0.2
do exemplo oficial. Não acessamos tabelas remotas ou URLs de mídia.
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
Nenhuma candidata é baixada ou convertida em manifesto. Rótulos,
dimensões reais, qualidade e direitos ainda precisam de revisão.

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

## Evidência e privacidade

Testamos os quatro arquivos de metadados do
[exemplo oficial da versão 1.0.2](../experiments/CAMTRAP_DP_EXAMPLE.md).
Consulte as especificações TDWG de [dados](https://camtrap-dp.tdwg.org/data/)
e [metadados](https://camtrap-dp.tdwg.org/metadata/) para validação completa,
licenças e publicação. A saída agrega contagens e hashes, sem publicar
coordenadas, identificadores brutos, nomes, datas, rótulos ou caminhos.
Os arquivos de entrada podem conter dados sensíveis; mantenha-os locais
e revise os agregados antes de compartilhar.
