# Triagem de origem antes da aquisição de fotos

31/12/2026 UTC. Em duas aquisições reais recentes, quatro arquivos repetiram
bytes já arquivados embora os localizadores fossem diferentes: um espelho
Wikimedia/iNaturalist e três painéis de um artigo. Comparar SHA-256 somente
depois do download detecta os quatro, mas não evita trabalho redundante.
Inferir origem pelo nome de arquivo tem risco de confundir identificadores
de foto, observação e catálogo. Escolhemos uma terceira via: usar metadados
oficiais de procedência e verificar a indicação antes de buscar os pixels.

A CLI offline `python -m finder_audit.source_photo_provenance_leads --help`
lê registro e lista de localizadores prospectivos privados, fixados por
SHA-256, opcionalmente uma resposta também fixada da API Commons. A lista
não necessita de arquivo, quantidade de bytes nem SHA-256 de foto. Compara
URLs literais, IDs de mídias iNaturalist reconhecíveis (inclusive tamanhos
variantes), referências Wikimedia a originais iNat e página do documento
(vínculo pelo URL ou digest do PDF). Para um espelho, exige um link inequívoco
à mesma foto em `Credit` e em `extlinks` da página Commons conhecida; não
interpreta o nome do arquivo. Uma página de artigo pode conter muitas
fotos distintas; coincidência de documento/página é só indicação de revisão,
nunca confirmação de cópia. Não reutiliza HMAC de observadores como se fossem
comparáveis entre bancos, nem retorna identificadores privados.

## Reexecução com os localizadores reais

Consultamos a [API MediaWiki Commons](https://commons.wikimedia.org/w/api.php)
em uma chamada para sete páginas de fotografias existentes no banco 16;
a oitava mídia Wikimedia está sob retenção de direitos e não foi necessária.
Seis páginas declararam explicitamente o original iNat de maneira
inequívoca. As duas ondas já observadas foram reexecutadas sem ler os
arquivos de imagem e sem usar seus digests na lista prospectiva:

| Onda | Localizadores | Indicações de revisão antes do download | Cópias constatadas posteriormente pelo SHA-256 |
|---|---:|---:|---:|
| *A. bahianus* histórico, 2023 ou anterior | 6 | 1 espelho declarado | 1 |
| Estapé 2025, suplemento de fotos | 3 | 3 mesma página de documento | 3 |

As cinco outras propostas da primeira onda continuaram sem indicação por
este filtro. Os resultados são retrospectivos e não demonstram taxa de
acerto/erro para novas fontes; a CLI não confirma que dois pixels sejam
iguais (ou distintos). Os resultados foram reproduzidos com a resposta
Commons minimizada, sem coordenadas, preservando campos de procedência.
Arquivo privado de metadados restaurado e integridade confirmada. Sem
novas imagens, treino ou teste independente. [Agregados](SOURCE_PROVENANCE_LEADS_DEV_AGGREGATE.json).

**Aplicação:** antes de aquisição, consultar registro e localizadores;
examinar sugestões sem descartar fotos distintas da mesma página. Após
admissão de direitos e identificação, verificar bytes e quase duplicatas
pelo fluxo existente; verificar grupos de captura e eventos antes de
qualquer split. O filtro não autoriza treinamento nem garante independência.
Quatro regressões sintéticas passaram, incluindo metadados ambíguos,
variante de tamanho e pin incorreto.

## 01/01/2027: localizador de suplemento, não identidade da fotografia

A recuperação dos dois painéis de [Pinheiro et al. 2015](ACANTHURUS_TRINDADE_DOCUMENTARY_REPLAY_20270101.pt-BR.md)
mostrou que chegam links diferentes para o mesmo suplemento. Três maneiras
de tratá-los: (1) igualdade literal, simples e conservadora, mas falha
quando a referência vem pelo DOI; (2) equivalência limitada de localizadores
com gramática documentada pelo próprio publicador e página explícita;
(3) extrair um DOI genérico ou truncar o identificador do suplemento,
o que misturaria artigo, suplementos diferentes e hospedagens arbitrárias.
Adotamos (2) apenas para PLOS ONE: identificador completo de suplemento
no resolvedor DOI ou no endpoint original `/plosone/article/file` com
`type=supplementary` e `id` inequívocos. Sem buscas externas; não tenta
normalizar S3, outros publicadores ou URLs desconhecidas. Preserva
igualdade literal/digest e retorna contagem separada de aliases adicionais.

Reexecução offline do banco16 pinado (85 registros, 20 pares de
documento/página distintos):

| Proposta | Literal/digest | Alias específico |
|---|---:|---:|
| Dois painéis, URL original PLOS | 2/2 | 0/2 |
| Mesmos dois painéis, DOI real do suplemento | 0/2 | 2/2 |
| Quatro variantes artificiais de codificação e ordem dos parâmetros | 0/4 | 4/4 |
| Dez controles artificiais (artigo, outro suplemento, outra página, parâmetro extra, domínio estranho) | 0/10 | 0/10 |

Os dois painéis ocupam **uma única página documental**, não são dois
grupos independentes. Aliases são indícios de revisão, não prova de
identidade do documento ou dos pixels. Não descartar outros painéis por
terem o mesmo DOI e página. Sem novas imagens, treino ou validação
científica. Duas reproduções idênticas do
[agregado](SOURCE_SUPPLEMENT_LOCATOR_DEV_AGGREGATE.json),
SHA-256 `e4c7e174419323eefe53bc8372e4455abd513ca0977325a950cca046d315a207`.

```sh
PYTHONPATH=src:. python -m experiments.source_photo_supplement_locator_replay \
  /privado/Finder-Acanthurus-bank16-snapshot-metadata.zip
```
