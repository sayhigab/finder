# Entrada com recorte vinculado ao original

01/01/2027 UTC. **Ensaio de funcionamento, sem modelo ou avaliação biológica.**
A [triagem de cardume](ACANTHURUS_NOAA_SCHOOL_CROP_20270101.pt-BR.md)
mostrou que mudar a origem das coordenadas para um recorte pode reiniciar
sua área relativa. Ao revisar a cópia contra o snapshot bank16, verificamos
mais um problema: a fotografia NOAA sanc1516 era **o mesmo arquivo já
registrado como contexto de cardume**, SHA-256 integral idêntico, não um
novo registro. Repetimos as leituras para testar o mecanismo, não para
somar uma nova foto ou indivíduo ao banco. A identificação nominal continua
sendo da legenda da cena, não de cada peixe.

## Escolha da implementação

1. Continuar recebendo somente o recorte: aceita a nova geometria relativa
   e pode perder a exclusão de procedência pela identidade do original.
2. Exigir sempre o original sem permitir recortes: preserva contexto,
   mas impede fluxo legítimo em que o usuário já selecionou uma região.
3. Receber recorte e original pinado com retângulo nativo explícito,
   verificar igualdade de pixels, aplicar a geometria na origem e usar a
   identidade do original na consulta. Escolhemos esta opção para arquivos
   com origem disponível. A entrada sem original continua possível, com
   ausência de contexto declarada, jamais com procedência certificada.

O [módulo de vínculo](../../src/finder_audit/source_photo_crop_binding.py)
integra-se ao [upload](SOURCE_PHOTO_UPLOAD_DEV.pt-BR.md). Confere SHA-256
do original, verifica manifesto de direitos e registro pinados **antes**
de decodificar ambos os arquivos. Qualquer identidade digital conhecida
em hold impede esse fluxo. Um recorte cujo SHA já pertence a um componente
registrado mas não ligado ao original declarado também é recusado, para
não descartar a exclusão de procedência. Não presume relação por semelhança.

O recorte precisa ser exatamente uma região RGB nativa da imagem orientada
por EXIF: mesma largura, altura e pixels. Recompressão JPEG, ampliação e
transformações que mudem pixels não são aceitas como igualdade exata.
A caixa do peixe informada na escala 0–1000 do recorte é mapeada ao original;
o limite de 5% e a dimensão nativa mínima 160×90 são conferidos antes da
normalização externa, evitando promoção por arredondamento. A caixa
normalizada entregue ao motor mantém a regra de arredondamento externo
existente (pode acrescentar pixels de borda), e o SHA e bytes consultados
são do original. Um cardume contextual conhecido pelo registro não passa
mesmo quando o operador declara contraditoriamente um focal inequívoco.

A entrada retorna `source_crop_provenance: exact_native_crop_verified` se
a relação de pixels foi verificada, ou `original_context_not_provided` sem
original. `source_context_certified` permanece falso: as declarações não
provam identidade nem presença. Sem confirmação da origem, o fluxo antigo
não adivinha se uma foto foi recortada. Este recurso não é um detector de
fraude, rótulo automático ou autorização de uso de imagens.

## Exercício com dados reais

[Script](../../experiments/source_photo_bound_crop_replay.py) pinou os três
arquivos bank16 e o arquivamento de revisão NOAA. A verificação encontrou
uma correspondência exata da foto NOAA no registro anterior (85 originais,
14 referências com caixas, um hold digital). Não há nova entrada de galeria.
Usamos os três pares de caixas já definidos pelos leitores e as duas
primeiras referências individuais naturais em ordem de identificador privado
entre as caixas aprovadas, sem scores; reaproveitamos as declarações de pose
existentes para as duas fotos focais. Não decodificamos o ativo em hold.

| Ensaio | Resultado operacional |
|---|---:|
| Cardume, recorte isolado, declaração artificial favorável | 3/3 chegam à chamada do ranker |
| Cardume com original, declaração focal contextual (declaração real) | 3/3 abstenções antes do ranker |
| Cardume com original, declaração focal inequívoca (contrafactual) | 3/3 abstenções antes do ranker |
| Repetição do contrafactual vinculado no CLI real, sem arquivos de modelo | 3/3 abstenções |
| Duas fotos focais previamente revisadas, sem/com origem | 2/2 chegam a cada modalidade de chamada |
| Identidade conhecida e grupo excluído no filtro de metadados, com origem | 2/2 |
| Identidade conhecida no filtro, recorte sem origem | 0/2 |
| Original em hold, teste de política antes de abrir pixels | 1/1 bloqueio |

No ensaio das duas fotos individuais, a origem vinculada excluiu uma
referência adicional cada (a própria foto original e seu grupo declarado,
que neste caso continha apenas ela na galeria). O teste termina
**na entrada do ranker**, com sentinela que não retorna recibo nem chama
encoders, e avalia o filtro efetivo de procedência sobre os metadados
pinados. Isso prova o encaminhamento correto, não o comportamento de uma
inferência ou a qualidade de rankings. Na cena de cardume, a abstenção é
o retorno real do upload; sem lista candidata, sem contexto documental.
O ensaio CLI usa os argumentos reais e arquivos privados temporários.

[Agregado](ACANTHURUS_BOUND_CROP_UPLOAD_DEV_AGGREGATE.json) idêntico em duas
execuções. Sem pesos, downloads, treino, independência de captura ou
estimativa de 80%. Nenhum recorte foi publicado ou promovido à galeria.

```bash
PYTHONPATH=src:. python experiments/source_photo_bound_crop_replay.py \
  /privado/arquivos-bank16 /privado/Finder-NOAA-school-documentary-20270101.zip \
  /privado/temporarios
```

A terceira pasta deve estar fora de Git e permitir criar subpastas
owner-only. O script verifica todos os pins antes de ler os membros ZIP.
