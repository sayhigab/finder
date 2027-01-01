# Revisão temporal do indivíduo focal nos vídeos FishEye

01/01/2027 UTC. Continuação da [triagem preliminar de cenário de 31/12](ACANTHURUS_FISHEYE_VIDEO_CONTEXT_20261231.pt-BR.md), não uma aquisição de novas amostras. Os sete arquivos oferecidos pelo próprio autor no Vimeo foram obtidos por sua opção oficial 1080p; os tamanhos e SHA-256 coincidem exatamente com os sete originais já catalogados (59.789.473 bytes). Nenhum indivíduo ou fonte nova, e nenhum download do Dryad que exige login. A documentação dos vídeos no [Dryad](https://doi.org/10.5061/dryad.mcvdnckcp) confirma CC0, inclusive a marca nos vídeos, não nas fotografias estáticas ou ilustrações do site.

## Escolha do próximo passo

O [artigo original](https://doi.org/10.1111/2041-210X.70149), Tabela 1 e seções 2.2–2.4, sustenta a identificação do emissor acústico durante determinado evento, não o rótulo de cada peixe no quadro. Comparamos: (a) três instantes igualmente espaçados, já investigados; (b) revisão no início do evento e arredores temporais fixos, para saber se o animal se torna observável sem escolher depois do resultado; (c) quadros automaticamente selecionados pelo melhor score, opção rejeitada por circularidade; (d) fotografia isolada ligada a exemplar científico, prioritária para novas aquisições. A segunda alternativa revalida o sinal de identidade realmente estabelecido nesta fonte e resolve a pendência de uma única leitura preliminar. Não escolhemos clips ou novos tempos depois de observar previsões.

O [plano prévio](ACANTHURUS_FISHEYE_EVENT_WINDOW_PLAN.txt), SHA-256 `8ff1b6c049cbdf0a160eeec0a2729f02c03395180aac1f2bfe94334b99027ccd`, fixou o título em 1 s como documentação e os tempos 6, 7,5, 8, 8,5, 10 s para revisão de visibilidade em todos os clipes. Os títulos declaram Curaçao, espécie e catálogo; início 08:00 em todos, final 08:04 ou 08:08 (segundos:quadros, não segundos decimais). Dois revisores examinaram separadamente os quadros, antes de comparar os pareceres; leituras da fonte e resultados reconciliados. Não temos associação de cada clipe a dia, local ou indivíduo independente.

## Visibilidade: duas leituras

| Catálogo (rótulo nominal do emissor) | Limite observado em torno de 8 s |
|---|---|
| FEC-00006 (*A. coeruleus*) | Cardume em contraluz e perspectiva inferior; diversos indivíduos não separáveis. |
| FEC-00007 (*A. coeruleus*) | Região circulada atravessa gorgônia; forma parcial, pequena e ocluída. |
| FEC-00008 (*A. coeruleus*) | Rocha e várias formas pequenas junto à região acústica; peixe posterior não vinculado ao emissor. |
| FEC-00009 (*A. coeruleus*) | Fenda de recife de baixo contraste, oclusão; contexto de interação e som concorrente. |
| FEC-00010 (*A. coeruleus*) | Brilho intenso, gorgônias e silhuetas pequenas; falta um alvo focal resolvido. |
| FEC-00011 (*A. tractus*) | Vários peixes na região e interação documentada com *A. coeruleus*; não converter tudo em rótulo *tractus*. |
| FEC-00012 (*A. tractus*) | Silhuetas pequenas sobrepostas; indivíduo posterior não vinculado de forma inequívoca. |

Concordância dos dois revisores: **0/7 registros e 0/35 quadros de revisão** apresentaram alvo emissor único com perfil lateral completo e características suficientemente visíveis nos instantes congelados. Os sete títulos são documentação, e todos explicitam o rótulo: não são imagens de peixe para inferência. Dos 35 quadros, 7 (8 s) repetem um instante da triagem anterior; 28 são instantes novos nos mesmos clipes, não novos grupos. Não se conclui que todos os demais quadros sejam inadequados. Pareceres separados preservados no arquivo de evidência privada; SHA-256 A `30cdf020ee8becd3abffa6fc4a144040b3993cc29978a279b54982c7c215456b`, B `b8a90c26015fc003a70de0588a70cec436f05d9cdcf5ebf330785fef088806cc`. A origem dos vídeos é a mesma colaboração; não há certificação de independência, nem rótulo negativo de espécie para um peixe vizinho.

## Controle reprodutível de tempo

Uma diferença importante: a seleção de vídeo por tempo aproximado pode deslocar a conferência de um evento com janela de quatro quadros. A função `event_review_indices` exige linha temporal exata, CFR inteiro e origem zero, valida o intervalo de códigos SS:FF e rejeita quadros ausentes, duplicados ou tempos fora do clipe; nunca arredonda para o próximo quadro. O título/documento não pode se sobrepor à janela ou às amostras de revisão. Nas cópias verificadas, cada vídeo tem 480 quadros a 30 fps (2048×1024). O início 08:00 corresponde ao índice 240 e o final ao 244 ou 248, considerados inclusivos para a conferência. Os índices 180, 225, 240, 255, 300 são a amostragem prescrita, apenas um deles na janela acústica; os quatro restantes fornecem contexto, não uma espécie adicional. O título é o índice 30.

Comparação material: seleção exata por índice, busca temporal `-ss` e títulos de cada arquivo. Em 42/42 quadros a extração por índice produziu exatamente os mesmos PNGs da busca temporal; sem áudio, sem saída de quadros ou identificadores privados no agregado. Isso verifica a extração, não classifica o peixe. O [agregado](ACANTHURUS_FISHEYE_EVENT_WINDOW_DEV_AGGREGATE.json) preserva as contagens, com 7 títulos e 35 amostras para avaliação visual manual. Duas execuções completas produziram o mesmo agregado, SHA-256 `e8b5c7a0fd524eae48588a38f2fa7512cb930d2bd3590e320c302b6ce2b07ae3`.

O replay requer FFmpeg/FFprobe disponíveis e os sete vídeos originais locais nomeados como no [manifesto público](ACANTHURUS_FISHEYE_EVENT_WINDOW_MANIFEST.json) (somente nomes de catálogos públicos, SHA-256 e códigos da fonte, sem mídia).

```bash
PYTHONPATH=src python experiments/fish_video_event_window.py \
  --raw-root /caminho/privado \
  --manifest docs/fish-keys/ACANTHURUS_FISHEYE_EVENT_WINDOW_MANIFEST.json \
  --manifest-sha256 f4ff7ba7c35c4b69ac76d221463c7aba2f7e9e1045e86044cb8734913833b127
```

Nenhuma imagem elegível nova, nenhuma alteração de galeria e nenhum treino, score taxonômico ou alegação de 80%. O banco de desenvolvimento de fotos continua separado. Não reavaliar estes mesmos clipes como fonte nova em próximas buscas; ao retomar, priorizar uma fonte independente de fotos ligadas a espécimes, especialmente das espécies costeiras brasileiras.
