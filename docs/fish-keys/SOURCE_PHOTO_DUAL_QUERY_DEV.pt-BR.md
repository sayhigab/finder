# Consulta dual de desenvolvimento: DINOv2 e BioCLIP

Recebe uma foto e devolve duas listas separadas de sugestões nominais de
espécies da pequena galeria conhecida. Não é um classificador, sistema
calibrado, modelo validado ou consenso taxonômico. A resposta é **sempre
abstain**, não identifica táxon final e não afirma suporte de gênero, família
ou espécie. A concordância de duas listas fechadas não prova classificação
de uma espécie desconhecida nem independência dos encoders. Sobreposição
de pré-treinamento com fotos públicas é desconhecida.

## Execução privada offline

Reutilize o registro de fotos-fonte e caixas focais aprovadas e pinadas, como
em [SOURCE_PHOTO_QUERY_DEV.pt-BR.md](SOURCE_PHOTO_QUERY_DEV.pt-BR.md). Use os
artefatos oficiais locais exatos de DINOv2 e BioCLIP da
[SOURCE_PHOTO_BIOCLIP_DEV.pt-BR.md](SOURCE_PHOTO_BIOCLIP_DEV.pt-BR.md).
Apenas basenames distintos dos arquivos na mesma raiz POSIX absoluta,
privada owner-only e fora Git; arquivos regulares sem symlinks/hard links.
A imagem é JPEG/PNG RGB opaco e orientada por EXIF, com pin próprio.
A qualidade e o foco da foto de consulta não são certificados; use uma
foto de peixe inequívoco, sem rótulos visíveis.

Exemplo de comando (os hashes são variáveis dos seus arquivos privados, não
de um banco real compartilhado):

```sh
PYTHONPATH=src python -m finder_audit.source_photo_dual_query \
  --private-root /caminho/privado \
  --usage development_only_not_independent \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes boxes.json --boxes-sha256 "$BOXES_SHA256" \
  --holds holds.json --holds-sha256 "$HOLDS_SHA256" \
  --query query.jpg --query-sha256 "$QUERY_SHA256" \
  --dino-weights model.safetensors --dino-config dino-config.json \
  --bioclip-weights bioclip.bin --bioclip-config bioclip-config.json \
  --copy-guard hash_geometry --top-k 3
```

Opcional `--query-box 100 100 900 900` declara uma caixa manual normalizada
0–1000 na orientação EXIF, com as mesmas regras (5% de área, 160×90 pixels)
da consulta single-encoder. Sem caixa, compara somente vistas inteiras.
Com caixa, cada encoder calcula a média fixa dos cossenos da vista inteira
e recorte do **mesmo** vizinho, como na consulta individual. Sem ajuste por
resultado, recorte automático, prompt/texto ou OCR.

Os dois pares oficiais são verificados antes de importar o ambiente opcional
ou carregar um modelo (mesmo quando não há suporte). BioCLIP usa o carregador
restrito já existente, com SHA, tamanho, inspeção de globals, weights_only
CPU e state_dict de tensores estrito. DINO usa safetensors pinados. Runtimes
CPU exatos previstos na documentação BioCLIP; sem dependências obrigatórias
novas, download, rede, Hub ou instalação/fallback automáticos. Encoders
são alocados em sequência e não gravam vetores. Falha de qualquer encoder
bloqueia toda a resposta com exit 2 e erro genérico; não há lista parcial.

## Entrada direta da sua foto, sem copiar para o banco

Para uma entrada nova com revisão focal declarada, guarda combinada
obrigatória e contexto documental em memória, prefira o
[comando integrado de desenvolvimento](SOURCE_PHOTO_UPLOAD_DEV.pt-BR.md).
Ele bloqueia pistas quando o operador não declara um alvo inequívoco,
sem afirmar que há verificação automática de presença.


No comando acima substitua `--query query.jpg --query-sha256 "$QUERY_SHA256"`
por `--query-stdin` e acrescente `< /caminho/minha-foto.jpg` ao final da
linha (shell POSIX). Os demais arquivos privados e os pins verificados de
registro, caixas e pesos continuam obrigatórios. Funciona com uma única
foto JPEG/PNG RGB opaca de até 32 MiB, delimitada pelo fim do stream,
usando o decodificador e orientação EXIF existentes. A foto é lida somente
em memória, não copiada para a galeria, não transmitida nem incluída na
saída. Sem `--query-sha256` o hash dos bytes recebidos é calculado localmente
para exclusões de proveniência; não é atestado independente. Se fornecido,
o pin precisa coincidir. Esta entrada de desenvolvimento não é um modo de
treino ou teste científico.

Na entrada stdin, o padrão é `--copy-guard hash_geometry` para proteger
contra cópias transformadas. Requer o extra `geometry`; se indisponível
a consulta falha sem fallback. Pode selecionar expressamente `hash`
(com cobertura menor), ou `off` somente para reprodução histórica.
O fluxo original por arquivo privado exige pin e mantém o padrão
histórico `off`. Em ambos, o resultado continua uma abstenção com
eventuais pistas nominais, nunca uma identificação validada.

O fluxo integrado exige o manifesto atual de holds. Nas consultas dual e
DINO diretas, com ou sem cache, `--holds holds.json --holds-sha256 "$HOLDS_SHA256"`
é obrigatório em registros com contexto documental ou de cardume. O vínculo
ao registro, exclusão de aliases digitais e recusa de caixas antigas com
mídia em hold ocorrem antes da decodificação. Sem contexto, o par pode ser
omitido apenas na reprodução histórica sem suspensão conhecida, não como
verificação atual de direitos. Quando fornecido, o SHA-256 do manifesto
verificado acompanha a resposta e seu contexto documental offline. Recibos
históricos sem esse campo continuam legíveis, sem atestado de direitos. A
entrada integrada é recomendada para novas consultas.

## Guarda opcional de cópias digitais

Para uma nova consulta, acrescente `--copy-guard hash_geometry` (extra
`geometry`), recomendado após o [ensaio com fotos reais](ACANTHURUS_BR_QUERY_COPY_GUARD_DEV_20261231.pt-BR.md).
`--copy-guard hash` usa apenas hashes globais transformados, mais rápidos
mas menos sensíveis a recortes. Com candidato, a consulta se abstém sem
listas de pistas (`digital_copy_candidate_review_required`); não altera
rótulos nem confirma duplicata. Sem candidato, ainda não há prova de
independência. O modo histórico `off`, padrão na entrada por arquivo privado,
retorna `copy_screen.status: not_run`. A guarda tem orçamento de 128
referências selecionadas e não faz fallback automático.

Com `hash_geometry`, as fotografias de cardumes e os contextos documentais
(incluindo aliases digitais declarados) que não entraram no rastreio da
galeria são examinados no rastreio `context_copy_screen`, respeitando
direitos, holds e o orçamento separado de 128. O fluxo com e sem cache
tem a mesma proteção; uma candidatura em qualquer rastreio impede ambos
os encoders de emitir pistas. Os modos históricos `off`/`hash` de banco
somente com cardumes não incluem o segundo rastreio; um banco com contexto
documental sem vínculo individual exige geometria.

## Mesmo filtro, duas opiniões separadas

Reusa a galeria aprovada por dupla revisão, o filtro de identidade (inclusive
transitivo com registros excluídos), SHA, evento e crédito, o tratamento de
proveniência ausente e o piso de suporte da consulta individual. Referências
da mesma foto conhecida, do mesmo evento/crédito conhecido ou com proveniência
ausente são excluídas. Origem da consulta sem correspondência exata permanece
unknown_not_certified. São necessários dois rótulos-alvo, cada um com duas
referências divergentes em evento e crédito declarados, para emitir pistas.
O número/identidade dos vizinhos consultados é igual nos dois encoders.
Controle tractus, quando há referência válida, só é distrator. A falta
aparece como control_missing; não é preenchida com dados inventados.
A rejeição aberta de desconhecidos não foi validada, com ou sem controles.

Cada lista é ordenada independentemente pelo melhor vizinho nominal do seu
encoder, top-k 1–4, desempate por SHA e nome, sem combinar scores dos
encoders. `agreement.status` informa apenas top_nominal_same ou
top_nominal_different; `shared_nominal_candidates_count` é o número de
nomes em comum nas duas listas truncadas (não uma probabilidade). Sem
suporte, listas vazias, status not_applicable e interseção null. A lista
não inclui scores e o campo rank de cada candidato é o nível taxonômico
nominal do rótulo da referência, não uma identificação da consulta.

Fragmento ilustrativo de saída, **não resultado de foto**, mostrando que
até a concordância permanece abstain:

```json
{
  "status": "abstain",
  "reason": "unknown_rejection_not_validated",
  "confidence": null,
  "identified_taxon": null,
  "supported_taxonomic_rank": null,
  "unknown_rejection_validated": false,
  "control_missing": true,
  "candidates": {
    "dinov2_frozen": [
      {"taxon_name": "Acanthurus bahianus", "rank": "species", "role": "target_nominal"}
    ],
    "bioclip_frozen": [
      {"taxon_name": "Acanthurus bahianus", "rank": "species", "role": "target_nominal"}
    ]
  },
  "agreement": {"status": "top_nominal_same", "shared_nominal_candidates_count": 1},
  "model_eligible": false,
  "scientific_validation": false,
  "training_performed": false,
  "independence_certified": false
}
```

O restante da saída é status, contagens e pins dos artefatos públicos/manifestos
fixos. Não publica identidade, caminhos, imagens, pin da imagem de consulta,
coordenadas nem escores. Não use a concordância como teste científico.

### Repetição em processo local

A política CPU permanece exatamente uma thread intra-op e uma inter-op.
O runtime consulta a configuração atual antes de fixá-la: PyTorch não
permite repetir indiscriminadamente `set_num_interop_threads` após o
primeiro processamento. Se a configuração já é adequada, reutiliza-a;
se não puder ser estabelecida e reconferida, a operação falha, sem aceitar
outra política silenciosamente. Mesmas versões pinadas e sem downloads.
No ensaio de 31/12/2026 UTC, duas consultas reais sequenciais no mesmo
processo retornaram resultados integralmente iguais às duas execuções
CLI separadas, ambas com abstenção. Quatro testes regressivos cobrem
repetição, processo previamente conforme, falha em processo incompatível
e setter que não aplica a política. Isso é verificação de execução,
não acurácia, nem suporte a concorrência de modelos no mesmo processo.
