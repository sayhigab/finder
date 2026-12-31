# Ensaio real: descritor de cor, DINOv2 por região e custo local

31/12/2026 UTC. Comparação de desenvolvimento preexposta, sem treino e sem
validação de espécie. A pergunta é se vale substituir os encoders por uma
alternativa de cor barata, e quanto custa consultar os dois encoders.

## Resultado na mesma população

Foram usados os manifestos do [lote adicional de controle](ACANTHURUS_BR_POSTRELEASE_CHALLENGE_DEV_20261231.pt-BR.md).
De 14 referências focais, sete não têm as duas regiões aceitas pelas regras
fixas. Restam seis referências-alvo e um controle. Das seis consultas-alvo,
cinco têm vizinho nominal de mesma espécie e contraclasse por evento/crédito.
O controle não é consulta-alvo. Nenhum parâmetro de cor foi ajustado após o
resultado. O comparador DINO por regiões, após refatoração, reproduziu os
mesmos números do ensaio anterior.

| Descritor | Corpo focal | Duas regiões, peso igual |
|---|---:|---:|
| HSV, histograma fixo | 3/5 | 3/5 |
| Cromaticidade RGB relativa, histograma fixo | 2/5 | 1/5 |
| DINOv2 congelado | 3/5 | 5/5 |

DINOv2 híbrido, metade corpo e um quarto por região: 2/5. As contagens
representam correspondência ao rótulo nominal existente no banco, não
acurácia, validação independente, suporte para identificar uma espécie,
confiança ou observação de um caráter biológico. Cinco consultas, dois
rótulos suportados e apenas um controle não resolvem o problema B/T.
O [protocolo de cor](SOURCE_PHOTO_PALETTE_DEV.pt-BR.md) não remove fundo,
mascara tecido ou corrige absorção de luz na água; mesmo em regiões
anatômicas o histograma pode confundir cor da espécie, iluminação e contexto.
Não promover a cor isolada nem ajustar seus bins a esse resultado. Manter
os comparadores como ferramentas de desenvolvimento e testar futuros
atributos com declarações visuais independentes, não simplesmente por tons.

## Custo real, não estimativa de hardware do usuário

Linux x86_64 cloud, CPU. Python 3.12.16; NumPy 2.3.5, Pillow 13.0.0;
Torch 2.6.0+cpu para os encoders, com uma thread declarada. Em processos
separados, `time.monotonic()` cerca da execução do CLI e `os.wait4()` para o
pico RSS e tempo CPU do filho. A carga/validação das imagens, pins, modelos,
processamento e serialização fazem parte do tempo. O cache do sistema não
foi limpo e outras tarefas cloud podem ter concorrido. Não é benchmark de
latência de um dispositivo alvo, nem conjunto de medições repetidas de escala.

| CLI de comparação regional, mesma população | Tempo parede | RSS máximo |
|---|---:|---:|
| Paleta fixa | 1,045 s | 96,5 MiB |
| DINOv2 por regiões | 9,941 s | 564,6 MiB |

Também foram repetidas as duas consultas já vistas do desafio pós-release,
ambas whole-only com 14 referências admitidas. Ordem fixada DINO/dual para
uma, dual/DINO para outra. Processos distintos; as listas nominais e a
abstenção reproduziram exatamente os resultados anteriores.

| Modo de consulta | Tempo parede (duas execuções) | RSS máximo (duas execuções) |
|---|---:|---:|
| DINOv2 | 18,333 / 16,705 s | 590,9 / 583,5 MiB |
| DINOv2 + BioCLIP | 25,914 / 27,253 s | 2157,7 / 2153,8 MiB |

A alternativa de apenas cor é barata, mas seu desempenho nominal nesta
amostra não justifica substituir o encoder. DINO sozinho economiza memória,
porém eliminaria a segunda opinião, que já mostrou valor e também falhas.
O próximo alvo de engenharia é evitar recomputar referências congeladas a
cada consulta: cache local dos descritores, estritamente ligado a hashes dos
originais, recortes, encoder/configuração e regra; validar equivalência de
saídas, exclusões e invalidar em qualquer alteração. A economia ainda não
foi medida. Não armazenar dados de consulta nem expor embeddings no Git.
Um modo opcional ou escalonado só deve ser escolhido após comparações
pré-declaradas, sem confundir concordância de encoders com certeza.

[Agregado reproduzido](ACANTHURUS_BR_PALETTE_COST_DEV_AGGREGATE.json).
Nenhum novo treino, classificação final nem garantia de generalização.
