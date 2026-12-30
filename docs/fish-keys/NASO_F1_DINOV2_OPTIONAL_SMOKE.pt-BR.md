# Smoke opcional DINOv2 — engenharia offline

O teste `tests/test_dinov2_real_smoke.py` executa a mesma rota local de encoder
F1 com o checkpoint DINOv2-S/14 fixado no código. Usa somente formas geométricas
RGB geradas em memória, nunca um arquivo de fotografia, dataset, label, head
ou treinamento. Não demonstra acurácia, transferência científica ou autorização
para avaliar imagens reais.

Por padrão a descoberta unittest pula este teste. Para executá-lo, forneça
explicitamente os **dois arquivos locais já obtidos e verificados** e use um
ambiente Python que já possua as dependências opcionais `naso-field`. Não há
download nem instalação automática. O checkpoint Apache-2.0, revisão
`ed25f3a31f01632728cabb09d1542f84ab7b0056`, deve permanecer externo ao Git.

Na raiz do checkout:

```bash
FINDER_DINOV2_SMOKE_CONFIG=/caminho/local/config.json \
FINDER_DINOV2_SMOKE_WEIGHTS=/caminho/local/model.safetensors \
python -m unittest discover -s tests -p test_dinov2_real_smoke.py -v
```

O SHA-256 exato e tamanho esperado do config são
`1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d` (547 bytes);
dos pesos, `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`
(88.249.960 bytes). A validação existente também confere o config, o número de
parâmetros, dtype, CPU e tensores finitos. O processo isolado usa flags offline
e bloqueia resolução de endereços, conexão, bind e envio por socket via audit hook
do Python (com exceção de bind efêmero loopback usado em sondagem de
capacidade da biblioteca, sem conexão ou envio) antes das importações
opcionais. Esta defesa de execução não é um firewall do sistema operacional.
O hook é autoverificado sem tentar conectar. O teste falha se o código tentar
realizar uma operação de rede bloqueada após essa autoverificação, inclusive se capturar a exceção.

Com CPU e uma thread intra/inter-op, são executadas duas inferências no mesmo
processo, usando os mesmos bytes e a mesma instância do encoder. Ambas devem
retornar 384 valores float32 finitos, com igualdade exata inclusive dos bytes.
Não se presume igualdade entre CPUs, versões de bibliotecas ou processos
diferentes. Ausência ou corrupção dos arquivos explícitos e dependências
ausentes produzem falha, sem exibir caminhos privados nos logs. As saídas do
processo são capturadas; o unittest não publica o vetor.
