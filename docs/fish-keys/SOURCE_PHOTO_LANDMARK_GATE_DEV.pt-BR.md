# Gate geométrico de pontos anatômicos (desenvolvimento)

Compara duas declarações humanas sobre um recorte focal já orientado, sem
localizar pontos automaticamente. Mede apenas cobertura e concordância
geométrica declarada; não verifica contorno, identidade anatômica, forma
biológica ou espécie, não produz rótulos/treino ou validação científica.
Os dois leitores distintos são declarações externas não autenticadas.

## Manifesto privado

JSON UTF-8 estrito, tamanho≤4 MiB, 1–512 fotos focais, IDs/basenames/SHA
únicos. Topo exatamente `schema: finder-source-photo-landmark-gate-v1`,
`usage: development_only_not_independent`, `rows`. Uma linha contém exatamente
`record_id`, `focal_file`, `focal_sha256`, `focal_bytes`, `focal_width`,
`focal_height`, `regions`. As dimensões declaradas inteiras devem corresponder
aos bytes realmente decodificados como RGB opaco JPEG/PNG na orientação EXIF,
com limites existentes de bytes e pixels. `regions` tem exatamente as chaves
`caudal_posterior` e `dorsal_margin`, cada qual nula ou lista com dois objetos
exatos: `reviewer`, `visibility`, `visible_label_or_marker`, `box`, `landmarks`.
O `box` é nulo ou quatro inteiros normalizados 0–1000 no focal. Visibilidade
`observable`, `indeterminate`, `unobservable`; marcador booleano ou `uncertain`.

Para cauda, `landmarks` possui exatamente `dorsal_distal_tip`,
`ventral_distal_tip`, `deepest_concavity`. Para dorsal, exatamente
`anterior_visible_free_edge`, `posterior_visible_free_edge`,
`outer_margin_x_midpoint`. Cada ponto é `{visibility,visible_label_or_marker,point}`
onde `point` = `[x,y]` inteiros em **pixels do focal orientado**, 0 ≤ x < W,
0 ≤ y < H se `observable`; nulo se indeterminado ou não observável. Não
interpolar, extrapolar ou estimar ponto oculto. O ponto de margem ao x médio
só é utilizável se ambos os endpoints estiverem observáveis sem marcador
em cada leitura (não reconstruído pelo software, nem confirmado como
anatomia pelo gate). Se o midpoint foi declarado apesar de endpoint ausente,
é indeterminado para o teste e não resgata o conjunto de três pontos.

Exemplo de uma declaração caudal (dentro da lista de duas leituras de região):

```json
{
  "reviewer": "reader-a",
  "visibility": "observable",
  "visible_label_or_marker": false,
  "box": [700,200,990,800],
  "landmarks": {
    "dorsal_distal_tip": {"visibility":"observable","visible_label_or_marker":false,"point":[280,45]},
    "ventral_distal_tip": {"visibility":"observable","visible_label_or_marker":false,"point":[280,130]},
    "deepest_concavity": {"visibility":"observable","visible_label_or_marker":false,"point":[250,88]}
  }
}
```

A caixa e os pontos têm critérios distintos:

- Baseline: uso do `region_box` existente, dois leitores concordantes,
  IoU≥70%, área da união≥2%, recorte≥50×30 pixels.
- Pontos: três pares homólogos utilizáveis, cada distância euclidiana ≤5%
  da diagonal focal. Usa comparação inteira inclusiva `400 × (dx²+dy²) ≤
  W²+H²`, sem arredondamento de distância. Marcador na região impede pontuação
  do conjunto de pontos; marcador no ponto impede aquele par. Falha da caixa
  não significa automaticamente falha geométrica dos pontos, e o contrário
  tampouco. Nenhum método infere anatomia que o leitor não observou.

## Comando

Arquivos privados regulares 0600 e raiz POSIX absoluta 0700 fora Git, sem
links; SHA do manifesto e de cada foco conferidos. Erro de bytes, geometria
malformada, alfa ou EXIF inválido bloqueia o resultado inteiro. Sem rede,
modelos ou escrita de imagens/recortes.

```bash
PYTHONPATH=src python -m finder_audit.source_photo_landmark_gate \
  --private-root /absolute/private-dev \
  --manifest landmarks.json --manifest-sha256 "$MANIFEST_SHA256" \
  --usage development_only_not_independent
```

A saída agregada registra para cada região concordância da caixa, concordância
dos três pontos, cruzamento (ambos, somente caixa, somente pontos, nenhum),
contagens por ponto e motivo. Não expõe coordenadas, IDs, caminhos ou imagens.
Não declara precisão, confiança, posição anatômica biologicamente verificada,
identificação ou independência. Uma caixa com alta IoU pode não permitir
leitura de todos os pontos; não equiparar os dois critérios nem usar como
seleção de espécie. Não usar fotografias reservadas de teste neste fluxo.

```bash
PYTHONPATH=src python -m unittest discover -s tests \
  -p test_source_photo_landmark_gate.py -v
```

O [ensaio geométrico Mirror Fish](MIRROR_FISH_AXIS_SCREEN_20270102.pt-BR.md)
mostrou por que não inferir automaticamente marcos a partir de terços de uma
caixa: mesmo com eixo orientado por cabeça e forquilha anotadas, 75 de 224
vistas completas não posicionaram todos os pontos-alvo nos terços esperados.
É evidência de outra família e modalidade, não uma taxa de acerto de
*Acanthurus*; não muda o gate manual nem seus limiares.
