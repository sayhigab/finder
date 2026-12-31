# Bloqueio preventivo de cópias na consulta — 31/12/2026

**Problema concreto:** uma cópia com bytes diferentes da mesma foto pode passar
pelo filtro de proveniência exata e receber pistas de espécie a partir dela
mesma. Um JPEG redimensionado, um espelho ou um recorte não são capturas
independentes. Isso importa mesmo sem treinar o Finder.

Comparamos três formas de lidar com o problema, sem alterar a galeria:
(1) apenas o filtro existente de SHA/evento/crédito — rápido, mas não encontra
uma cópia fora do registo; (2) hashes globais dHash/pHash e transformações
fixas, baratos, mas vulneráveis a recortes; (3) a união de hashes com
correspondência geométrica SIFT de todos os pares, incluindo espelhos. O
[ensaio digital anterior](ACANTHURUS_BR_COPY_GEOMETRY_DEV_20261231.pt-BR.md)
encontrou 57/60 cópias artificiais e um candidato de legenda. A terceira
alternativa é a recomendada para novas consultas de desenvolvimento, sem
decidir identidade automaticamente. O modo hash é explicitamente limitado.

## Proteção real antes do encoder

Os comandos individual e dual aceitam `--copy-guard hash_geometry` (requer o
extra `geometry`) ou `--copy-guard hash`. A seleção de referências
permanece a mesma, incluindo exclusões transitivas. A guarda lê e confere
os bytes/pins de cada uma das referências efetivamente selecionadas; compara
o quadro integral da consulta com cada original inteiro, no máximo 128.
Não usa hashes como pré-filtro para geometria. Sem OpenCV solicitado, dados
inválidos ou orçamento excedido, falha fechada; não faz fallback automático.

Ao encontrar pelo menos um candidato, ambos os comandos retornam
`status: abstain`, `reason: digital_copy_candidate_review_required`, listas
vazias e zero referências utilizadas no ranking. Ainda verificam pins de
pesos/configuração, mas não carregam os modelos. Nenhuma foto, classe, grupo,
split ou licença muda; um candidato exige revisão. Em modo `off` (padrão
histórico, mantido para reproduzir as comparações anteriores) o campo
`copy_screen.status` informa `not_run`. Não usar modo desligado para
alegar proteção contra cópias. São publicados apenas contagens agregadas,
não pares privados, hashes individuais ou escores.

## Ensaio operacional com o banco existente

Restauramos de dois arquivos privados pinados os 85 originais e metadados,
reaplicando o manifesto de caixas que exclui o ativo com direito pendente.
Os 14 originais da galeria filtrada são os mesmos de antes. Selecionamos
o primeiro original da galeria pela ordem lexical do SHA, sem consultar
qualquer resultado dos encoders. Foram geradas em memória, sem persistência,
três cópias distintas da mesma origem. O SHA de cada cópia difere do original
e nenhuma corresponde exatamente ao registro; o filtro original deixa
as 14 referências disponíveis em todos os casos.

| Alteração | Somente hash | Hash + geometria | Tempo hash / combinado |
|---|---|---|---|
| Redução + JPEG qualidade 50 | 1 candidato | 1 candidato | 1,703 s / 4,765 s |
| Espelho horizontal | 1 candidato | 1 candidato | 1,756 s / 4,766 s |
| Recorte fora do centro | 0 candidatos | 1 candidato | 1,658 s / 4,684 s |

A união sinalizou as três consultas e o recorte que escapou aos hashes;
apenas um candidato por consulta combinada. Nenhum dos 42 pares combinados
ficou sem descritores em todas as vistas. Tempos da etapa de guarda nesta
máquina cloud (OpenCV 4.14.0), não latência do PC de Gabriel nem do motor
completo. O [agregado](ACANTHURUS_BR_QUERY_COPY_GUARD_DEV_AGGREGATE.json)
não contém originais, IDs, créditos, URLs ou identidade das consultas.

A escolha pela combinação não aumenta o tamanho da coleção nem comprova
precisão, taxa de falsos positivos, identidade biológica ou independência:
são três edições de **uma** foto já conhecida. A guarda também pode sinalizar
legendas ou fundos comuns; hashes podem colidir e geometria pode falhar em
textura escassa, recortes extremos e outras alterações. Não substitui a
triagem entre todos os splits nem avaliação prospectiva independente.
Nenhuma espécie foi prevista, nenhum encoder carregado e nenhuma métrica de
identificação de espécie foi produzida; a meta de 80% permanece não aferida.

## Reproduzir

Com os arquivos já restaurados e verificados do snapshot privado, e a
extensão `geometry` disponível:

```sh
PYTHONPATH=src python experiments/source_photo_query_copy_guard_smoke.py \
  --private-root /caminho/privado \
  --registry registry16.json --registry-sha256 "$REGISTRY_SHA" \
  --boxes boxes-rights-hold-registry16.json --boxes-sha256 "$BOXES_SHA" \
  --holds rights-hold-registry16.json --holds-sha256 "$HOLDS_SHA"
```

Usar os pins de custódia independentemente verificados, não calcular novos
pins para confiar em material não verificado. O ensaio não requer pesos
de espécie, nem rede; os testes sintéticos dos dois CLIs verificam que
um candidato de cópia impede ambos os encoders de produzir sugestões.
