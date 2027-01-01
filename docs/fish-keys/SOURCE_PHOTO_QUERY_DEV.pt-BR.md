# Consulta de desenvolvimento por foto-fonte

Este utilitário **não identifica a espécie**. Ele recebe uma foto privada e
mostra pistas nominais da pequena galeria de desenvolvimento anteriormente
vista, não independente e não validada. O status da resposta é sempre
`abstain`, a confiança é sempre null, e não há uma classe final, probabilidades,
escores individuais ou garantia de que o peixe pertença às espécies exibidas.
Uma espécie fora da galeria pode receber pistas equivocadas.

## Uso

Reutilize o registro privado V1 de fotos-fonte e o manifesto de caixas aprovado
por dois leitores, fixados antes de qualquer comparação, conforme
[SOURCE_PHOTO_RETRIEVAL_DEV.pt-BR.md](SOURCE_PHOTO_RETRIEVAL_DEV.pt-BR.md). A raiz
POSIX absoluta deve ser owner-only, fora do Git, sem symlinks ou hard links.
Todos os argumentos de arquivo são basenames nessa mesma raiz. A foto da
consulta é JPEG/PNG RGB opaco, orientada por EXIF, com pin SHA-256 próprio.
Não são usados OCR, metadados de espécie, serviços externos, download ou
instalação automática. Use uma foto sem rótulos/legendas e com um peixe
inequívoco; essa qualidade na consulta não é certificada pelo programa.

Exemplo **sintético** de comando (variáveis representam hashes reais, não dados
de uma galeria particular):

```sh
PYTHONPATH=src python -m finder_audit.source_photo_query \
  --private-root /caminho/privado \
  --usage development_only_not_independent \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes boxes.json --boxes-sha256 "$BOXES_SHA256" \
  --holds holds.json --holds-sha256 "$HOLDS_SHA256" \
  --query query.jpg --query-sha256 "$QUERY_SHA256" \
  --backbone model.safetensors --backbone-config config.json \
  --copy-guard hash_geometry --top-k 3
```

Para registros com contexto documental ou de cardume, o manifesto atual de
suspensões de direitos e seu pin são obrigatórios, mesmo se a caixa já estiver
filtrada e a consulta não usar cache. A recusa ocorre antes de inspeção ou
decodificação; um manifesto válido exclui as identidades suspensas e seus aliases
documentados. Sem contexto, omitir o par só é aceitável para reprodução
histórica sem suspensão conhecida. Ver [o protocolo de bloqueio de direitos](SOURCE_PHOTO_RIGHTS_HOLD_DEV.pt-BR.md).
A consulta continua sem certificar a autoridade de direitos ou a independência.

DINOv2-small congelado em CPU, revisão
`ed25f3a31f01632728cabb09d1542f84ab7b0056`, pesos e configuração exatos
já documentados no protocolo. O comando exige os artefatos locais, sem rede
nem fallback. A configuração deve ter SHA-256
`1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d`.
Os SHA do registro/caixas e, quando fornecido e verificado, o do manifesto
de suspensões são emitidos; o pin da foto privada da consulta, IDs, URLs,
caminhos, imagens e escores não são emitidos. O pin do manifesto registra
qual entrada foi usada, sem certificar a autoridade ou a atualidade dos direitos.

Opcional: `--query-box 100 100 900 900` declara manualmente a caixa da consulta
[x0,y0,x1,y1] com inteiros normalizados 0–1000 na orientação EXIF. A área mínima
é 5%, largura mínima 160 e altura mínima 90 pixels; arredonda para fora.
Sem caixa, usa apenas a foto inteira; com caixa, compara foto inteira com
foto inteira e recorte com recorte, média igual dos dois cossenos do MESMO
vizinho. Não mistura vizinhos de vistas diferentes, não cria crop automaticamente,
não escolhe uma vista por resultado. Seleciona o melhor vizinho por rótulo
nominal e mostra no máximo top-k (1–4). Empates usam SHA lexicográfico e nome.

## Entrada direta da sua foto, sem copiar para o banco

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

Em `hash_geometry`, o rastreio separado `context_copy_screen` inclui também
fotografias de cardume ou contexto documental não selecionadas na galeria,
inclusive representantes de aliases digitais declarados, com direitos
verificados e sem hold. Cada referência já comparada na galeria é omitida
desse segundo rastreio; o orçamento de 128 se aplica a cada rastreio.
Qualquer candidatura bloqueia a lista nominal. Em registros somente com
cardumes, `off`/`hash` preservam reproduções históricas, mas não pesquisam
esse contexto; contexto documental sem identidade exige geometria.

## Guardas e interpretação

- Recalcula o audit do registro, verifica os hashes de originais e restringe à
  seleção de caixas previamente aprovada. Só fotos subaquáticas naturais,
  sem marca/texto declarado pelos leitores, com foco inequívoco e pose
  lateral/oblíqua declarada. Fotos de contexto não viram capturas múltiplas.
- Consulta com SHA conhecido em qualquer linha do registro, inclusive
  quarentena/duplicata, liga identidades declaradas transitivamente via SHA,
  localizador de ativo, HMAC de duplicata/captura e voucher quando presentes.
  Exclui a rede de identidade, eventos-fonte iguais e créditos iguais
  (casefold/colapso de espaços). Se alguma proveniência da rede é ausente, não
  produz pistas. Consulta sem correspondência exata permanece
  `unknown_not_certified`: não há prova de origem distinta ou ausência de
  cópias visualmente semelhantes.
- Referências sem evento/crédito são excluídas. Um rótulo-alvo deve ter pelo
  menos duas referências distintas em SHA, evento e crédito, com declaração
  válida; requer pelo menos dois rótulos-alvo apoiados para produzir pistas.
  Os alvos são somente *A. bahianus*, *A. chirurgus* e *A. coeruleus*. A condição
  de dois rótulos é piso operacional da demo, não validação ou amostra
  independente; nenhum rótulo sem suporte é oferecido.
- *A. tractus*, se houver referência válida com contraste de evento e crédito,
  entra como distrator explícito. Sua ausência aparece em `control_missing`
  e `reason: unknown_rejection_not_validated`; não é preenchida com dados
  inventados e não impede mostrar pistas nominais caso o piso operacional
  de dois alvos seja atendido. Não existe rejeição de gênero/espécie desconhecida
  cientificamente validada.
- Com menos de dois rótulos-alvo apoiados, candidatos ficam vazios e
  `reason: insufficient_gallery_support`. Entrada adulterada/insegura
  encerra com exit 2, mensagem genérica, sem candidatos.

Fragmento ilustrativo da resposta (nomes ilustram o contrato, **não** resultado
de foto):

```json
{
  "status": "abstain",
  "reason": "unknown_rejection_not_validated",
  "control_missing": true,
  "confidence": null,
  "candidates": [
    {"taxon_name": "Acanthurus bahianus", "rank": "species", "role": "target_nominal"}
  ],
  "model_eligible": false,
  "scientific_validation": false,
  "training_performed": false,
  "independence_certified": false
}
```

A ordem é apenas similaridade a referências nominais disponíveis. Não substitui
chave taxonômica, confirmação humana, amostra independente ou teste científico.
