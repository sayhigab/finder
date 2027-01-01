# Cache privado de galeria congelada (consulta dual)

O cache evita recalcular as duas vistas de **cada referência** a cada
consulta. Não evita carregar os dois encoders para a nova foto; não é um
modelo treinado, teste independente, cache de consultas ou cache de
validação/holdout. As listas, filtros, regras de comparação e abstention do
[SOURCE_PHOTO_DUAL_QUERY_DEV.pt-BR.md](SOURCE_PHOTO_DUAL_QUERY_DEV.pt-BR.md)
permanecem idênticos. O cache nunca é enviado a repositório, serviço
externo, log público ou resposta.

## Construção uma única vez por snapshot

Requer a mesma raiz privada POSIX absoluta owner-only, fora de Git,
basenames distintos e arquivos regulares sem symlinks/hard links do
protocolo de consulta dual. Reutilize o registro V1 e o manifesto focal
congelado por dois leitores. Os dois pares de pesos/config são os oficiais
e exatos verificados pelo código dos encoders (ver documentação BioCLIP e
DINOv2). Nenhum novo download, instalação, rede, query ou treinamento.

```sh
PYTHONPATH=src python -m finder_audit.source_photo_gallery_cache \
  --private-root /caminho/privado \
  --usage development_only_not_independent \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes boxes.json --boxes-sha256 "$BOXES_SHA256" \
  --holds rights-hold.json --holds-sha256 "$RIGHTS_HOLD_SHA256" \
  --dino-weights model.safetensors --dino-config dino-config.json \
  --bioclip-weights bioclip.bin --bioclip-config bioclip-config.json \
  --output gallery-cache.json
```

O manifesto de suspensão de direitos é obrigatório para registros com
contexto documental ou de cardume. Use o mesmo manifesto
atual e as caixas já filtradas que serão usados na consulta. O par de flags
pode ser omitido somente na reprodução histórica sem esse contexto (nunca
para ignorar uma suspensão conhecida). Uma caixa ainda vinculada a uma
imagem suspensa é rejeitada; os bytes são conferidos, mas as imagens
suspensas e seus aliases conhecidos não são decodificados nem codificados.
A build valida todos os demais originais e caixas, inclusive geometria e
orientação, antes da codificação. Somente referências do `reviewed_gallery` são computadas:
foco inequívoco, duas caixas acordadas, modalidade/táxon permitidos,
originais verificados. Não tem argumento de foto de consulta.
Calcula vetores nas duas vistas, com os mesmos encoders/preprocessadores.
O carregamento de BioCLIP continua restrito a weights_only/CPU e tensores,
pesos/config exatos; DINO usa safetensors. Aloca ambos serialmente.

Cria arquivo regular 0600 de forma exclusiva e atômica, com read-back do
conteúdo; não sobrescreve nem reutiliza saída existente. Nomes de cache
contendo segmentos query, test, validation, holdout, reserved ou equivalentes
são rejeitados. Emite apenas status de desenvolvimento, pin SHA-256 de cache,
pins de registro/caixas, contagens de referências e flags negativas;
guarde o pin independentemente em sua custódia privada, junto com o snapshot.

## Formato V1 (privado, nunca dado de treino)

JSON estrito, sem pickle ou outro desserializador de objetos, no máximo
32 MiB e 512 referências (limite existente de caixas). Não há truncamento.
Contém:

- schema `finder-source-photo-gallery-cache-v1`, usage
  `development_only_not_independent`, exposure `previously_viewed`,
  rule `frozen_gallery_whole_and_reviewed_crop_float32_json_v1`;
- pins registry/boxes e, quando informado, rights_hold_manifest_sha256,
  regra de recorte focal, modelos/revisões/weights bytes
  e respectivos SHA/config SHA, preprocessing e dimensões 384/512;
- versões de Python, NumPy, Pillow, Torch, torchvision, OpenCLIP,
  transformers e safetensors do ambiente de construção;
- exatamente uma linha por referência revisada, ordenada pelo ID de
  registro, incluindo ID, SHA e bytes do original e os quatro inteiros da
  união focal aprovada; vetores separados pelas chaves de encoder e vista
  (dinov2_frozen/bioclip_frozen; whole/crop).

Cada vetor é a representação decimal JSON exata dos valores IEEE float32
originais (sem quantização, arredondamento ou ajuste). O parser exige
float JSON, dimensão exata do encoder, todos os valores finitos,
round-trip float32 exato e norma L2 próxima de 1 (tolerância 1e-4).
Não aceita vetores/linhas faltantes, repetidas, reordenadas ou extras.
Não aceita mudança de identidade, original, coordenadas, versão, regra,
encoder ou snapshot. Versões incompatíveis exigem reconstruir com
artefatos/ambiente autorizados; não silenciar erro.

O SHA fornecido independentemente detecta alteração de bytes. Mesmo um
cache sintaticamente válido, com pin recalculado, não prova
autenticidade de embeddings ou independência científica; a validação não
re-encoda para comprovar semântica dos vetores. Não substitua o pin confiável
por um pin recalculado de arquivo incerto. As mesmas versões não garantem
identidade numérica em hardware diferente.

## Consulta opcional com cache

Acrescente ao comando dual existente o par:

```sh
--gallery-cache gallery-cache.json --gallery-cache-sha256 "$GALLERY_CACHE_SHA256"
```

Sem o par, o caminho sem cache permanece inalterado. Se o par for fornecido,
verifica o cache e seus vínculos, todas as referências originais e as caixas
atuais e ambos os pares de pesos/config antes de importar/carregar modelos;
não usa vetores stale, não re-encoda silenciosamente se cache divergir.
Registros com contexto documental ou de cardume também exigem o manifesto
na consulta com cache. Se a consulta tiver manifesto de suspensão, o cache deve estar vinculado
ao mesmo pin, mesmo quando o conjunto de caixas não mudou. Reconstrua em
novo arquivo se o manifesto mudar ou o cache histórico não tiver esse pin.
Não ignore a suspensão para reutilizar um cache antigo. A consulta sem
cache, com o manifesto atual, permanece disponível enquanto a reconstrução
é feita.
Usa o mesmo filtro de identidade/transitividade/evento/crédito da consulta
individual para selecionar apenas as referências válidas daquele query.
As duas vistas aprovadas da galeria são reutilizadas; a foto de consulta
é codificada em memória, nunca gravada no cache. Se qualquer modelo falhar,
não devolve lista parcial.

O formato/valores da saída dual continuam exatamente o mesmo do fluxo
sem cache: sempre abstain, listas separadas, concordância não validada,
confiança null, nenhuma classificação científica. O pin de cache fica no
registro da build e no comando da consulta (não adiciona campos ao JSON
dual, que é consumido pelo CLI de contexto documental). Nenhum vetor,
ID/caminho privado ou score é emitido por qualquer fluxo.

Testes sintéticos com encoders simulados verificam igualdade da saída
whole/crop, número de chamadas (apenas consulta no caminho cached),
exclusões de origem e recusa de hash/schema/versão/crop/linha/vetor
adulterados. Regressão sintética adicional: a construção antes aceitava
um registro documental sem manifesto e inspecionava imagens excluídas. Agora
o comando exige o manifesto antes de decodificar, rejeita caixas suspensas,
vincula o cache ao manifesto e preserva a igualdade das saídas com e sem
cache; alteração do pin bloqueia antes dos encoders.
Sem medição de tempo real por este módulo; o ganho esperado é
apenas remover a codificação repetida das referências, não eliminar o
custo fixo de carga, verificação e consulta.

### Replay do snapshot bank16 (01/01/2027)

No arquivo privado de metadados restaurado com SHA-256 verificado, o
registro tinha 85 linhas, uma suspensão declarada e o cache histórico
14 referências. Esse cache anterior não contém o pin do manifesto de
suspensão. Repetição local somente dos metadados: o construtor recusa
o registro sem manifesto antes da inspeção de qualquer imagem, e o
parser recusa o cache histórico com a suspensão atual. Nenhum original
fotográfico ou peso foi aberto nesta repetição; não se presume que o
cache anterior codificou pixels suspensos. Nessa verificação inicial, ainda não havia novo cache real: era necessário
reconstruir com os encoders originais, manifesto atual e caixas filtradas,
ou consultar sem cache; não editar os vetores históricos
para adicionar um pin retroativamente. Os testes de igualdade usam
fixtures sintéticas, não um teste independente de espécies.

### Reconstrução real e comparação local (mesmo dia)

Depois, os 85 originais foram restaurados pelo manifesto de duas ZIPs
pinadas; 14 referências permaneceram aprovadas, uma identidade em suspensão.
As duas configurações e os pesos oficiais exatos (DINOv2 88.249.960 bytes,
BioCLIP 598.599.013 bytes) foram verificados por SHA-256. O cache foi criado
em 43,311 s, com as mesmas caixas filtradas e o pin do manifesto atual.
O novo cache permanece privado e não contém originais nem pesos.

No script [source_photo_cache_rights_replay.py](../../experiments/source_photo_cache_rights_replay.py),
o primeiro exemplar previamente revisado na ordenação por SHA e ID, com
suporte de dois alvos e um controle após exclusão de procedência, é
selecionado sem consultar escores. Com recorte congelado, guarda
hash/geometria e os dois encoders locais, comparar a consulta com e sem
cache. A rede fica bloqueada; instrumentam-se verificações de formato e
decodificações para não permitir nenhuma identidade em suspensão.

| Reprodução | Sem cache | Com cache | JSON de saída |
|---|---:|---:|---|
| 1 | 42,622 s | 10,543 s | Idêntico |
| 2 | 45,947 s | 11,005 s | Idêntico |

Em cada execução, 252 verificações de formato, 68 decodificações de
originais não suspensos, **zero** tentativas de abrir formato ou pixels
da identidade em suspensão. Galeria 14, 13 referências após exclusão de
origem, listas nominais não vazias e abstenção por rejeição aberta ainda
não validada, confiança nula. Nenhuma consulta nova escrita no disco.
A execução de ponta a ponta foi cerca de quatro vezes mais rápida nesta
máquina e nesta única consulta histórica repetida; não é um benchmark
independente de latência ou acurácia, nem comprovação de 80% de acerto.
Ambiente CPU: Python 3.12.16, Torch 2.6.0+cpu, torchvision 0.21.0+cpu,
OpenCLIP 2.32.0, Transformers 4.48.3, safetensors 0.5.3, NumPy 2.3.5,
Pillow 13.0.0 e OpenCV 4.13.0.

[Agregado real](SOURCE_PHOTO_CACHE_RIGHTS_REPLAY_DEV_AGGREGATE.json).
Nenhuma imagem nova, classe, conhecimento taxonômico ou treinamento
adicionado por esta correção. As duas execuções repetem o mesmo exemplar
já visto; não expandem a população de validação.
