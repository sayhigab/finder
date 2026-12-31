# Agrupamento conservador de procedência — replay histórico Acanthurus

**Desenvolvimento já visto; não é teste independente.** 31/12/2026, UTC.
O banco 16 e os dois satélites históricos continuam separados; nenhuma imagem
foi adquirida, promovida à galeria ou rotulada novamente.

## Escolha e correção

A comparação histórica de 17:45 UTC usava equivalência literal de créditos
normalizados, além da componente transitiva de SHA, locator, evento, captura,
voucher e documento. Encontramos uma diferença de representação concreta:
o campo de crédito recebido pelo iNaturalist pode conter o nome de exibição
simples ou a atribuição literal `(c) NOME, some rights reserved (CC BY)`.
Várias fotos antigas apareciam desligadas de referências com o mesmo nome
explícito por causa dessa representação. Comparar mais encoders sobre os
mesmos dados não corrigiria esse problema. Buscar mais fotos em sites
institucionais também é útil quando existir um ativo realmente novo, mas
não elimina relações já presentes; a via de correção do agrupamento é
imediatamente verificável, sem ampliar a amostra.

A regra v2 acrescenta, ao conjunto v1, três ligações conservadoras:

- identificador canônico de observação iNaturalist em URL reconhecida;
- identificador de foto em URL reconhecida do CDN iNaturalist, independente
  dos tamanhos suportados;
- nome de exibição já declarado em mídias desse CDN, removendo apenas o
  invólucro literal de atribuição CC BY acima.

Não se infere identidade pessoal por nome parecido, não se usa o número de
um arquivo escrito no título de Commons, não se generalizam URLs arbitrárias
e não se pressupõe que duas fotos da mesma observação sejam o mesmo
indivíduo. Até nomes de exibição exatamente iguais podem pertencer a pessoas
distintas: a exclusão conservadora pode diminuir o suporte, não é confirmação
de identidade, de duplicata digital ou de independência. A política v1 segue
explicitamente disponível para reproduzir ensaios anteriores. A seleção
operacional de galeria e os comparadores usam v2.

## Replay de metadados e pixels

`experiments/source_photo_explicit_provenance_replay.py` lê apenas registros,
caixas e holds de arquivos privados com pins já fixados, e verifica que
nenhuma componente antiga é dividida, que o novo filtro não admite
referências excluídas anteriormente e que o filtro de consulta real produz
o mesmo conjunto. Não decodifica pixels. Resultado: 97 registros (85 do
banco 16 + 12 satélites), 62 → 57 componentes-proxy, 14 referências
continuam em 14 componentes distintas. Cinco das doze consultas excluem uma
referência adicional: uma das duas laterais amplas, três das cinco focais
parciais e uma das cinco sem focal inequívoco. Esta última já era retida
sem inferência. Nenhum identificador pessoal é publicado.

O script histórico `experiments/acanthurus_historical_satellite_compare.py`
aceita agora `--explicit-provenance`. Somente o filtro de procedência muda;
o recorte, categorias de visibilidade, três métodos e as 14 referências
permanecem fixos. Essa variante foi definida antes de executar, mas usa
fotos já vistas: não é um protocolo prospectivo de teste. A versão anterior
continua recuperável omitindo essa opção. Com DINOv2 CPU e a mesma versão
e pins usados no ensaio anterior, re-encoding das 14 referências coincide
com o cache (máximo absoluto 0; cosseno mínimo 0,9999998807907104).

| Vista (nominais do material-fonte) | Cor+forma 1NN v1→v2 | DINOv2 1NN v1→v2 | DINOv2 centroide v1→v2 |
|---|---:|---:|---:|
| Lateral ampla (2) | 1→1 | 2→2 | 2→2 |
| Parcial ou oblíqua (5) | 2→2 | 1→2 | 1→1 |
| Total (7) | 3→3 | 3→4 | 3→3 |

As cinco consultas sem focal continuam excluídas antes de decodificar,
e a foto com hold não foi decodificada. Cada consulta pontuada retém
13–14 referências, em vez das 14 originais. As listas nominais não são
identificações: não afirmar ganho de acurácia com este pequeno material
já visto, não escolher o método pelo resultado nem extrapolar para a
costa brasileira. A regra mais conservadora foi escolhida por procedência,
não por acertar uma consulta a mais. As saídas mantêm abstenção, confiança
e táxon identificado nulos, sem treino, promoção, calibração ou validação.

Resultados agregados: [metadados](ACANTHURUS_EXPLICIT_PROVENANCE_REPLAY_DEV_AGGREGATE.json)
e [ensaio visual v2](ACANTHURUS_EXPLICIT_PROVENANCE_DINO_DEV_AGGREGATE.json).
O [ensaio visual v1](ACANTHURUS_HISTORICAL_SATELLITE_DINO_20261231.pt-BR.md)
permanece registrado separadamente. A reexecução da v1 reproduziu exatamente
o resultado bruto anterior, exceto o tempo de execução (22,676 s contra
23,619 s), enquanto a v2 levou 22,813 s. Os scripts tinham SHA-256
`67da1f6aa9783758c60e9e55e7065cbcc6370a08a54ac4da96d3050fd3a6be98`
(metadados) e `dae4ae4531a801b546fe9b150a4188c28976b880c9fdb8023f2df5cc4c7dce23`
(visual) antes dos resultados.
