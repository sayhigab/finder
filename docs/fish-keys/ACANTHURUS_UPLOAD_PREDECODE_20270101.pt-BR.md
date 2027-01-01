# Acanthurus — bloqueio no upload antes de abrir a imagem (01/01/2027 UTC)

## Problema e decisão

O upload com original explicitamente vinculado já verificava o manifesto
de direitos antes de decodificar. Em contraste, no caminho sem vínculo,
a geometria era avaliada antes da verificação de direitos pelo motor
dual (que ocorria apenas quando a geometria passava). Isso deixava duas
lacunas: uma imagem exata em hold podia ser aberta no intake, e uma foto
de cardume reconhecida no registro podia avançar mediante uma declaração
favorável de focal.

Comparamos três soluções: (1) manter a verificação tardia no motor
dual, preservando a interface mas deixando a lacuna; (2) verificar
registro e hold em absolutamente todo upload, mesmo quando a própria
declaração já impede qualquer processamento; (3) recusar declarações
insuficientes sem abrir a imagem e verificar, nos demais casos,
as identidades digitais declaradas nos metadados pinados antes de
decodificar. A terceira conserva a recusa barata sem modelos ou
metadados para a declaração incompleta, e fecha a lacuna para uma
declaração favorável. Não é um detector de identidade ou de direitos
para imagens inéditas, nem decide se a declaração do operador é verdadeira.

## Implementação

- Caminho sem original: valida tamanho e eventual pin, recusa declaração
  insuficiente sem decodificação, ou verifica o SHA calculado contra
  registro e hold. Se for identidade em hold, retorna erro sem abrir a
  imagem; se corresponder ao cardume declarado, abstém-se também sem
  decodificar. Só então avalia geometria.
- O caminho com vínculo mantém as verificações de recorte original e
  pixels. Rótulo de cardume propaga somente aos aliases **digitais**
  declarados (SHA, localizador de ativo, grupo de duplicata e identificador
  da mesma foto); não ao conjunto de fotos do fotógrafo ou evento inteiro.
- `query_rights_preflight_checked` distingue a inspeção dos metadados
  da verificação completa na consulta dual. Não afirma certificação
  jurídica. Uma recusa sem abrir o arquivo também não confirma que os
  bytes representam uma imagem válida.
- O fluxo não abre o ativo em hold, não copia bytes, não altera o
  registro privado e não mascara abstensão como identificação.

## Replay real, sem modelos nem abertura de pixels

Dois replays idênticos do banco16, com os três arquivos ZIP privados
pinados e o hold congelado: 85 registros históricos; todos os 28 ativos
não retidos marcados como contexto de cardume (não 28 indivíduos) foram
reapresentados como consulta sem vínculo, com declaração artificialmente
favorável. Todos os 28 produziram abstensão antes de abrir o arquivo como
imagem. O único ativo ligado ao hold foi acessado apenas como bytes
para verificação do hash e recusado; com declaração desconhecida,
também não se abriu o arquivo. Instrumentação em ambos os pontos de
inspeção de imagem e no motor confirmou zero chamadas. Os testes
sintéticos incluem alias digital, pin incorreto e caminho favorável que
continua chegando ao motor.

Reprodução (os arquivos privados permanecem fora de Git):

```sh
PYTHONPATH=src:. python -m experiments.source_photo_query_predecode_replay \
  /privado/banco16 /privado/temporarios
```

[Agregado](ACANTHURUS_UPLOAD_PREDECODE_DEV_AGGREGATE.json), SHA-256
`f7a8bf9f06ab6e063f30c4332ed81dd3866c4e97f5c5e9e56e0d68acd65b4d5d`.
Nenhuma nova foto, captura independente, treino ou inferência executada.
O teste não mede identificação biológica nem rejeição automática de uma
espécie desconhecida. A meta de 80% continua sem validação independente.
