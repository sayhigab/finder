# Acanthurus — recortar um cardume não resolve a identidade focal

01/01/2027 UTC. Ensaio operacional de desenvolvimento; não é teste de espécie.

## Escolha da fonte e do procedimento

Comparamos (1) fotos estáticas de um peixe isolado, adequadas a referências
individuais mas incapazes de testar a escolha entre vários animais; (2)
frames de vídeo, que têm contexto temporal porém podem duplicar a captura;
(3) uma fotografia de cardume com procedência e licença por ativo. Escolhemos
3 para testar a seleção de alvos antes do ranking. A escolha foi feita pela
legenda documental de cardume, antes de consultar pixels ou scores.

[Arquivo NOAA sanc1516, revisão preservada do Commons](https://commons.wikimedia.org/w/index.php?title=File:Acanthurus_coeruleus_-_Sanc1516.jpg&oldid=921665641).
Fotografia de G. P. Schmahl, Flower Garden Banks National Marine Sanctuary,
NOAA Photo Library; Golfo do México, 5/08/2007; legenda nominal de cardume
*A. coeruleus*. A página registra CC BY 2.0 e revisão da licença do Flickr
em 02/07/2021; EXIF atribui NOAA/FGBNMS/Schmahl. O [original indicado na ficha](https://upload.wikimedia.org/wikipedia/commons/1/10/Acanthurus_coeruleus_-_Sanc1516.jpg)
foi obtido diretamente do arquivo público, 4.437.888 bytes, 2645×1759 px,
SHA-1 `bd2a2a18cd4799a10ba1a5369e031cc2ab08d8b4` igual ao publicado,
SHA-256 `76125f2d22f98036df9560618abd3ad6a668d825a64de1ba0f9034264955d031`.
O Flickr original apontado pela ficha não foi acessado. Direitos do arquivo
individual são documentados pelo Commons; não presumimos domínio público
por ser NOAA. [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/).
A legenda da foto inteira não identifica cada exemplar, não comprova voucher,
e a origem é externa ao Brasil. Nada foi incluído no banco de referências. A conferência posterior do
snapshot bank16 demonstrou SHA-256 idêntico a uma foto contextual já
registrada. Portanto, esta aquisição repetiu um ativo conhecido; não
aumenta a contagem do banco. Veja a [correção e o fluxo vinculado](ACANTHURUS_BOUND_CROP_UPLOAD_20270101.pt-BR.md).

## Dupla leitura e ensaio real

Antes das leituras, pedimos a dois revisores que, separadamente e sem a
legenda ou informação taxonômica, identificassem até três animais abrangentes
com corpo e cauda visíveis, aproximassem caixas em pixels nativos e avaliassem
pose, isolamento e visibilidade. Ambos concluíram que não existe um indivíduo
focal inequívoco na cena original; dois alvos maiores no centro têm vizinhos
sobrepostos; outro no alto à esquerda é o mais isolado, porém a margem
ventral inclui possível elemento de outro peixe. Ambos indicaram que a
escolha exigiria uma regra de isolamento explícita. Não declaramos isolamento
completo, não forçamos uma espécie para nenhum desses animais. As caixas,
pareceres e imagem permanecem em arquivo privado. Sem comparação de scores.

Aplicamos o mesmo limiar de IoU 70% usado nas caixas anteriores, agora com
associação **mutuamente única** entre as duas listas, sem escolher o primeiro
par em caso de ambiguidade. O [novo módulo](../../src/finder_audit/source_photo_scene_preflight.py)
confere original e manifesto pinados, calcula união das caixas em pixels
nativos, testa a triagem existente e emite somente contagens. Nenhum pixel é
ampliado e os recortes temporários não viram registros da galeria.

| Estratégia | Resultado |
|---|---:|
| Cena inteira, declaração real de contexto de cardume | abstenção |
| Pares de caixas IoU ≥70%, mutuamente únicos | 3 |
| Pares com pose e completude declaradas por ambos | 3 |
| Pares com isolamento declarado por ambos | 0 |
| União das caixas: ≥160×90 px nativos | 3/3 |
| União ocupa menos de 5% da foto original | 3/3 |
| Contrafactual favorável: caixas no original passam geometria existente | 0/3 |
| Contrafactual favorável: crops nativos com área reiniciada a 100% | 3/3 |
| Candidatos admitidos para desenvolvimento taxonômico | 0 |

As três IoUs foram 0,872/0,984/0,900; as proporções nativas de área foram
3,32%, 2,49% e 1,89%. Isso revela que reenviar um recorte sozinho pode
contornar a regra relativa de 5%, sem aumentar a informação original nem
resolver a presença de outros animais. O contrafactual força declarações
favoráveis (focal inequívoco, lateral, sem marcador) apenas para isolar a
mudança de coordenadas; não descreve a realidade dos peixes. Não invocamos
encoders nem calculamos rankings. O limite de 160×90 mantém seu valor, mas
não basta para garantir visibilidade ou isolamento. Não é uma brecha para
usar esses alvos; é uma advertência sobre metadados de recorte.

A melhor próxima arquitetura para fotos com múltiplos animais é conservar
o original e a transformação, permitir indicação explícita de um alvo, e
verificar o contexto antes do ranking. Não é suficiente escolher a maior
caixa ou declarar o recorte inteiro como animal; não mudamos o gate atual
nem seus limiares. Este preflight não autentica revisores, não é detector,
não mede sensibilidade, acurácia, independência de captura ou identidade.

## Reproduzir

```bash
PYTHONPATH=src python -m finder_audit.source_photo_scene_preflight \
  --private-root /caminho/privado --manifest manifest.json \
  --manifest-sha256 "$MANIFEST_SHA" --usage development_only_not_independent
```

O manifesto privado deve ligar duas listas independentes ao SHA-256 da
imagem original e aos bytes conferidos. O [resultado agregado](ACANTHURUS_NOAA_SCHOOL_CROP_DEV_AGGREGATE.json)
foi reproduzido byte a byte duas vezes. Esse ensaio não valida a meta de
80%, nem altera o corpus, a galeria ou o conjunto independente brasileiro.
