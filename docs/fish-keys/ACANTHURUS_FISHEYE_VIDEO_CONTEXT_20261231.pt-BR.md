# Vídeos científicos de Acanthurus: fonte distinta e alerta de cenário

31/12/2026 UTC. Aquisição experimental de **contexto de vídeo externo**,
não corpus independente brasileiro, treino ou teste de espécie.

## Qual rota vale a pena?

Comparamos três alternativas para obter registros cujo rótulo tenha uma
origem verificável, sem solicitar imagens a pesquisadores.

1. Fotos individuais em acervos e artigos continuam prioritárias para os
   caracteres visuais e a evidência do exemplar. A escala e a verificação
   de direitos são limitações.
2. Registros audiovisuais originais de estudo com referência por evento
   podem aumentar a rastreabilidade do indivíduo mais que uma imagem
   solta, mas vários frames do mesmo vídeo jamais equivalem a novos
   indivíduos. É a nova rota testada neste ciclo.
3. Vídeo 360° cru de pesquisa permitiria selecionar enquadramentos sem
   sobreposição gráfica. O conjunto encontrado oferece as versões
   processadas e catalogadas; a publicação não estabelece licença e
   disponibilidade de todos os arquivos crus. Não presumimos acesso.

A rota 2 foi escolhida por conter sete mídias efetivamente catalogadas,
direitos explícitos e possibilidade de acesso pelo próprio publicador,
não pela quantidade potencial de frames.

## Fonte e direitos

[Dantzker et al. (2025), Methods in Ecology and Evolution,
16:2622–2637](https://doi.org/10.1111/2041-210X.70149),
seções 2.2–2.4, resultados e Tabela 1. O trabalho associa sons naturais
observados por câmera de 360° a fontes acústicas localizadas no recife.
A certeza é sobre a atribuição do som no contexto do evento; os autores
reconhecem dificuldade de identificação quando espécies semelhantes se
sobrepõem, há oclusão ou baixa visibilidade. As gravações publicadas
abrangem onze dias e treze locais da campanha em Curaçao; isso **não**
resolve a associação a dias/locais de cada um dos sete clipes.

O [depósito Dryad, DOI 10.5061/dryad.mcvdnckcp](https://doi.org/10.5061/dryad.mcvdnckcp)
descreve 156 mídias processadas de 46 espécies. A seção do README sobre
vídeos declara autorização da FishEye Collaborative sob **CC0**, inclusive
para a marca inserida nos vídeos. O depósito lista os arquivos compactados
de *A. coeruleus* (120,98 MB) e *A. tractus* (47,36 MB); porém o botão de
download requer login. Não tentamos contornar essa exigência.

A declaração de disponibilidade no artigo indica também a biblioteca
própria da FishEye Collaborative
([*A. coeruleus*](https://www.fisheyecollaborative.org/fish-sounds/acanthurus-coeruleus),
[*A. tractus*](https://www.fisheyecollaborative.org/fish-sounds/acanthurus-tractus)).
As páginas, Tabela 1 e galerias oficiais do Vimeo
([D](https://vimeo.com/showcase/11585010?share=copy),
[T](https://vimeo.com/showcase/11585012?share=copy)) apresentam os mesmos
sete números de catálogo. Todos ofereceram explicitamente download 1080p
sem login; adquirimos os sete por esses controles, não por extração
de streams ou acesso aos arquivos do Dryad. As versões são as cópias
1080p da galeria do autor, não afirmamos igualdade de bytes com o ZIP
do Dryad. A autorização CC0 é dos vídeos catalogados; a foto estática
creditada a Aaron Rice e ilustrações da página não são abrangidas por
ela e não foram adquiridas.

| Táxon nominal da fonte | Catálogo de registros | Clipes adquiridos |
|---|---|---:|
| *A. coeruleus* (D) | FEC-00006 a FEC-00010 | 5 |
| *A. tractus* (T, controle externo) | FEC-00011 e FEC-00012 | 2 |

O próprio site especifica uma interação de *A. tractus* com
*A. coeruleus* no registro FEC-00011: a espécie no nome do clipe não
rotula todos os peixes na cena. Nenhum clipe de B ou C. A aquisição
preserva 59.789.473 bytes de vídeo (H.264, 2048 × 1024, 30 fps, 16 s e
480 frames em todos os sete), os links e SHA-256 de cada arquivo.
São registros externos de Curaçao, de uma mesma colaboração, não sete
eventos independentes verificados, e não resolvem o teste brasileiro.

## Triagem visual pré-definida

Antes de observar pixels, fixamos os três instantes 4, 8 e 12 s (25%,
50%, 75%) nos sete clipes, sem alterar a seleção por qualidade ou score.
Os 21 frames PNG foram extraídos localmente, sem o canal de áudio, com
`ffmpeg -ss S -i CLIP -an -frames:v 1 -threads 1 FRAME.png`. Os hashes
e dimensões dos frames foram conferidos. Uma revisão preliminar dos
quadros completos encontrou um clipe com cardume em contraluz e seis
com peixes pequenos/distantes, oclusão ou múltiplos possíveis focos.
Nenhum dos 21 quadros observados passou na triagem de indivíduo focal
utilizável. Não concluímos que todos os 3.360 frames dos vídeos são
inutilizáveis. Não escolhemos outro instante após ver os resultados
para inflar a amostra. Sem promoção ao banco fotográfico de 85 originais,
sem nova referência de galeria, treino ou pontuação taxonômica.

## Um teste real de atalhos e vazamento entre vídeos

As 21 imagens exibem, além do cenário, texto de timecode, marca do
publicador e espectrograma. A [coincidência por legenda em fotos
estáticas](ACANTHURUS_BR_COPY_GEOMETRY_DEV_20261231.pt-BR.md) mostrou
por que essas partes da imagem merecem atenção. Antes da pontuação,
declaramos três retângulos que cobrem as sobreposições observadas:
superior esquerdo `(0,0,.22,.08)`, superior direito
`(.80,0,1,.25)` e barra inferior `(0,.84,1,1)`. Não eliminamos
círculos/acústica no corpo da cena, não produzimos imagens limpas
para treino e não generalizamos essas regiões para outras fontes.

Com o mesmo SIFT/homografia do Finder, em CPU, comparamos todos os 210
pares de frames: 21 dentro de cada clipe e 189 entre clipes diferentes.
Nenhum par era idêntico em bytes. O resultado foi reproduzido com o
[script versionável](../../experiments/fish_video_scene_qc.py), que
reconfere os pins, exige uso de desenvolvimento, nunca emite IDs ou
coordenadas de pontos no agregado e conserva a lista privada de
candidatos sem decidir a identidade do peixe.

| Pares de frames | N | Candidatos sem exclusão | Candidatos após exclusão gráfica |
|---|---:|---:|---:|
| Dentro do mesmo clipe | 21 | 21 | 21 |
| Entre clipes | 189 | 156 | 9 |

Sem máscara, os candidatos entre clipes abrangeram todos os 21 pares
de clipes distintos. Em 150 dos 156 pares, **todos** os centros de
inliers estavam dentro das regiões gráficas em ambas as vistas;
em 156 dos 156, mais da metade estava lá. Após máscara, seis dos
candidatos anteriores permaneceram e três novos surgiram (os 150
restantes desapareceram). Portanto a exclusão não é monotônica:
a sobreposição também pode esconder correspondências do cenário.
Todos os nove pares mascarados ligam os dois clipes catalogados como
*A. tractus*. A revisão preliminar mostra fundo de recife semelhante;
isso sugere compartilhamento de cenário e deve impedir uma presunção
de independência, mas não estabelece que sejam o mesmo indivíduo,
evento ou captura.

Distinguir três conceitos: a fonte fornece um clipe catalogado; bytes
diferentes não garantem capturas diferentes; e correspondência
geométrica pode refletir cenário ou texto, não peixe. Para treinar
com vídeos, agrupar por captura/deployment quando isso for comprovado
e verificar relações de cenário antes do split. Usar máscaras
específicas à fonte, documentadas, jamais cortar todos os vídeos da
mesma forma sem observar as sobreposições. Os clipes permanecem
contexto privado. Não utilizar como amostra independente nem
converter os 156 candidatos sem máscara em duplicatas confirmadas.

O [agregado de cena](ACANTHURUS_FISHEYE_SCENE_QC_DEV_AGGREGATE.json)
é público, sem frames, coordenadas de pontos ou identificadores privados.
No ambiente com extensão `geometry`, o comando é:

```bash
PYTHONPATH=src python experiments/fish_video_scene_qc.py \
  --private-root /caminho/privado --manifest frames-manifest.json \
  --manifest-sha256 "$FRAMES_SHA" --usage development_only_not_independent \
  --region 0 0 .22 .08 --region .80 0 1 .25 --region 0 .84 1 1 \
  --private-candidates scene-qc-candidates.json
```

Defina `FRAMES_SHA` com o pin do manifesto previamente verificado. O
CLI de comparação recebe apenas frames autorizados e o plano de região
declarado; não decide licença nem elegibilidade biológica sozinho.

Atualização de 01/01/2027: a [revisão temporal independente dupla](ACANTHURUS_FISHEYE_EVENT_WINDOW_20270101.pt-BR.md)
reconferiu os mesmos sete clipes e não encontrou um alvo focal admissível
nos cinco instantes predefinidos em torno dos eventos; títulos documentais
foram mantidos separados. Não são sete novas amostras.
