# Fundo da foto: retenção anatômica antes de pontuar a espécie

31/12/2026 UTC. Comparamos o recorte focal existente com dois métodos de
máscara. A pergunta é se remover mais fundo vale a pena, sem sacrificar as
nadadeiras usadas em descrições taxonômicas. Nenhuma classificação final,
validação de máscara, treino ou métrica de acurácia de espécie foi realizada.

Usamos as mesmas 15 referências naturais prontas, com caixas previamente
congeladas. A seleção não foi ajustada por resultados. Orientação EXIF e
redimensionamento máximo de 768 px; ambos os métodos operam com a caixa
original, não com caixa inferida nem recorte preenchido de ponta a ponta.
Fundo da máscara substituído por cinza neutro. Nenhum limiar foi ajustado.

- **GrabCut** (OpenCV headless 4.11.0.86, CPU, 5 iterações, seed 0,
  inicialização retangular, sem pesos). Wheel Linux x86_64 pip oficial,
  SHA-256 `0e0a27c19dd1f40ddff94976cfe43066fbbe9dfbb2ec1907d66c19caef42a57b`.
- **MobileSAM upstream** Apache-2.0, [commit fixo](https://github.com/ChaoningZhang/MobileSAM/tree/f706ad9c4eb7f219c00d9050e46328518ffb65d2),
  checkpoint oficial 40.728.226 B, git blob
  `7ef2d090979fd9853adf17b7a99c8b94a1c5a6a7`, SHA-256
  `6dbb90523a35330fedd7f1d3dfc66f995213d81b29a5ca8108dbcdd4e37d6c2f`.
  Carregamento restrito `weights_only=True`, map CPU, sem globals extras,
  439 tensores, `checkpoint=None`, `load_state_dict(strict=True)`, `.eval()`
  após a carga (10 buffers de atenção conferidos), rede bloqueada,
  Torch 2.6.0 CPU. Única caixa XYXY, `multimask_output=False`, nenhuma
  seleção por pontuação, sem refinamento iterativo. As advertências de
  registro TinyViT/timm foram confinadas a processo isolado. Não instalar
  o código upstream no projeto nem redistribuir seus pesos.

A versão ONNX universal v0.70.0 da Qualcomm declara um único ponto fixo
na entrada do decodificador; não equivale ao prompt de dois cantos por caixa.
Por isso não a baixamos nem a substituímos silenciosamente.

## Qualidade visual (duas leituras independentes)

Dois leitores revisaram pares anônimos de recorte original e máscara,
sem nome científico, resultado de outro leitor ou score de recuperação.
Critério conservador: manter integralmente peixe focal e nadadeiras,
retirando a maior parte do fundo. Classificar perda, vazamento, ambos ou
indeterminado quando apropriado. Não existe máscara GT per-pixel, IoU ou
validação independente. As fotos são de desenvolvimento previamente vistas.

| Método | Aceitável por ambos | Perda material (qualquer leitor) | Vazamento (qualquer leitor) | Concordância exata | Mediana tempo operação |
|---|---:|---:|---:|---:|---:|
| GrabCut | 3/15 | 9/15 | 7/15 | 13/15 | 1,135 s |
| MobileSAM | 10/15 | 4/15 | 2/15 | 14/15 | 2,091 s |

MobileSAM preservou melhor o focal, embora quatro máscaras tenham tido
perda material indicada por pelo menos um leitor, incluindo regiões de
nadadeiras. As métricas de tempo são operações CPU em ambiente cloud,
sem comparação portátil, controle de carga ou garantia no PC do usuário.
Não confundir execução bem-sucedida (15/15 nos dois) com máscara correta.

## Recuperação nominal no subconjunto comum

Para saber se vale a pena adicionar a máscara, congelamos as dez referências
MobileSAM aceitas por ambos antes de pontuar. Comparamos os mesmos nove
alvos e um controle, nove consultas-alvo suportadas após filtros por
SHA/evento/crédito, em três vistas: inteira reduzida, focal original,
e máscara. Os recortes focal e máscara têm os mesmos pixels/dimensões
antes da remoção de fundo. A vista inteira foi reduzida com o default
Pillow; comparar focal/máscara isola melhor o efeito de remover fundo.
Encoders DINOv2 e BioCLIP congelados, vizinho permitido de maior cosseno,
sem ajuste ou agregação de notas entre encoders.

| Vista | DINOv2 nominal | BioCLIP nominal |
|---|---:|---:|
| Inteira | 5/9 | 8/9 |
| Focal | 7/9 | 7/9 |
| Máscara MobileSAM | 7/9 | 7/9 |

A máscara não melhorou a contagem de correspondências nominais em relação
à caixa focal neste subconjunto. A vista inteira foi melhor para BioCLIP,
mas pior para DINOv2. Nenhum resultado é métrica científica; nove consultas
previamente vistas, selecionadas por qualidade, não são teste independente.

**Decisão:** conservar as alternativas de vista inteira e recorte; não
adotar máscara automática como entrada padrão. MobileSAM melhora a remoção
visual comparado ao GrabCut, porém acrescenta peso e custo CPU, ainda corta
nadadeiras em alguns casos e não melhorou a recuperação nominal neste ensaio.
Uma ferramenta futura pode oferecer máscara opcional com controle explícito
de qualidade, não obrigar o usuário a utilizá-la, e requer validação nova
antes de qualquer promoção. Não introduzimos dependência obrigatória nem
alteramos o motor existente. [Agregado](ACANTHURUS_BR_MASK_COMPARISON_DEV_AGGREGATE.json).
