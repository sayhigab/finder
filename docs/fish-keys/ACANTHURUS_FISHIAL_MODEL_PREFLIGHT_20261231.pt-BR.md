# Fishial — por que um classificador de peixes já treinado não resolve o piloto

31/12/2026 UTC. Comparamos reutilizar um identificador especializado em
peixes, continuar com os encoders genéricos congelados mais conhecimento
taxonômico do Finder, ou treinar o próprio classificador com referências
licenciadas e grupos independentes. A primeira via é tentadora por já
oferecer segmentação e classes; foi verificada antes de baixar peso ou
consultar um modelo externo com fotos privadas.

A [documentação oficial Fishial](https://docs.fishial.ai/api/specieslist)
lista a versão 10 (865 nomes), com *Acanthurus chirurgus* e *A. coeruleus*,
mas não contém o nome nominal *A. bahianus*. Também lista *Naso unicornis*.
A revisão pública do [repositório de código](https://github.com/Wye-Foundation/Fishial-Fish-Identification)
`f43074efba44a7c833457d0ecf2b96a403e8283d`, consultada pelo GitHub API, tem
[labels.json](https://github.com/Wye-Foundation/Fishial-Fish-Identification/blob/f43074efba44a7c833457d0ecf2b96a403e8283d/labels.json)
com 775 entradas e SHA-256
`86d7d3652a0d33aa710e61d04043abcfbba0a92dd07f13bbad05071bf77323da`.
Nesse arquivo há C/D e *N. unicornis*, mas não B, *A. tractus*, *N. lituratus*
ou *N. brevirostris*. Não inferimos a cobertura exata do checkpoint mais
recente a partir desse arquivo: o README atual anuncia um pack de 866
classes, a lista publicada de API indica 865, e o JSON de código tem 775.
A correspondência versão–rótulos–pesos ainda precisa ser estabelecida.

O código de treino/segmentação do repositório declara MIT; não se pode
herdar essa licença automaticamente para os checkpoints hospedados fora
do Git. Há uma [discussão pública ainda aberta sobre os direitos dos pesos](https://github.com/Wye-Foundation/Fishial-Fish-Identification/issues/11)
sem resposta de maintainer observada. A [página de soluções](https://www.fishial.ai/solutions)
indica conjunto de imagens rotuladas de uso não comercial; não fornece
proveniência/licença individuais dos exemplares brasileiros nem um split
independente. A API exige acesso próprio; não enviamos arquivos privados,
não criamos conta, não solicitamos chave ou fizemos chamadas de reconhecimento.
O pack anunciado usa TorchScript; não o executamos nem presumimos sua
licença, segurança, latência CPU ou independência do banco de treinamento.

**Decisão:** Fishial é uma referência técnica para segmentação/embedding
(especialmente DINOv2 + pooling e FPN ResNet18), mas não substitui a coleta
ou validação independente do piloto brasileiro. Não oferece evidência
suficiente para resolver *bahianus*, não esclarece exposição dos checkpoints
às nossas fontes e não é uma rota autorizada para importar um corpus
MIT de terceiros. O motor do Finder continua com código/encoder reutilizável
sob licenças verificadas e abstenção; para validar, ainda são necessárias
imagens de origem e classes independentes. Nenhuma inferência, novo dado de
imagem, compartilhamento, treino ou integração foi executado.
