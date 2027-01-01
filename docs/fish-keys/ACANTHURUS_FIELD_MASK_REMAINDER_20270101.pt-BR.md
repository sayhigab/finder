# Acanthurus: extensão congelada do ensaio de contorno em campo

1/1/2027 UTC. Continuação da [primeira onda](ACANTHURUS_FIELD_MASK_COMPARISON_20270101.pt-BR.md),
**sem escolher fotos pelo resultado dos métodos** e sem acrescentar dados
ao banco. Dos 14 registros de galeria já expostos, seis são cenas de
cardume (fora da modalidade lateral individual), quatro estavam na
primeira onda e quatro cumpriam os mesmos critérios de entrada
restantes: subaquático natural individual, dois leitores anteriores
indicando pose lateral e ausência de marcador. Todos os quatro
restantes foram selecionados antes de calcular máscaras, em ordem de
digest. A declaração de modalidade individual não garante ausência de
peixe adicional: o portão visual posterior é indispensável.

Reusamos o protocolo anterior, mesmos originais e caixas pinados
(banco 16), scripts, versões, limiar de cor 35, GrabCut em uma thread
com RNG 1701 e cinco iterações, e MobileSAM ONNX CPU com as mesmas
duas caixas (original e expansão de 5% por lado) e pesos pinados.
Nenhuma escolha de máscara ou limiar guiada por resultados.
Duas novas leituras independentes e cegas aos resultados receberam
somente as vistas anonimizadas e caixas. IoU do contorno com cada
leitor ≥0,85 e diferença relativa de aspecto ≤0,05 continuam os
critérios técnicos prévios. Nenhuma máscara automática é tomada como
verdade anatômica nem autoriza inferência taxonômica.

## Resultado

Nas quatro vistas novas (Q05–Q08), ambos os leitores retiveram Q06
por sobreposição visível de outro peixe, Q07 por borda anterior/dorsal
escura e desfocada. Não executamos algoritmo nesses casos. Q05 e Q08
tiveram contornos completos concordantes: IoU entre leitores 0,970519
e 0,964273, diferenças relativas de aspecto 0,003448 e 0,006689.

| Método | Q05, IoU dos dois leitores | Q08, IoU dos dois leitores | Passes nesta onda | Passes nas duas ondas |
|---|---:|---:|---:|---:|
| Branco | 0,221264 / 0,218837 | 0,136730 / 0,137293 | 0/2 | 0/4 |
| Mediana da borda | 0,628780 / 0,628007 | 0,901310 / 0,896728 | 1/2 | 2/4 |
| GrabCut original | 0,978120 / 0,973836 | 0,904782 / 0,904841 | 2/2 | 4/4 |
| GrabCut expandido | 0,978139 / 0,973813 | 0,894958 / 0,895053 | 2/2 | 3/4 |
| MobileSAM original | 0,980588 / 0,977720 | 0,970241 / 0,960390 | 2/2 | 4/4 |
| MobileSAM expandido | 0,980780 / 0,978082 | 0,970409 / 0,960320 | 2/2 | 4/4 |

Nas duas ondas, a cobertura manual foi **4/8** vistas individuais
pré-selecionadas; cada um dos quatro casos avaliáveis recebeu uma
máscara por rota, não é contado duas vezes pela expansão da caixa.
Todos os quatro passes de caixa exata foram reproduzidos por GrabCut
e MobileSAM; MobileSAM teve IoU maior frente a cada leitor em todos os
quatro casos da amostra e um passe adicional com caixa expandida.
Q08: diferença de aspecto expandida de GrabCut 0,040975/0,047938,
perto do limite, contra 0,000299/0,006388 de MobileSAM. O ganho de
robustez aparente não significa superioridade em uma população geral.
Não há evidência de generalização para fotos de cardume, outras poses
ou condições ocultas. Sem identificação, rank ou confiança.

Reexecutamos o ensaio e obtivemos JSONs byte-idênticos por rota.
Tempos completos em CPU (incluem I/O, integridade e baselines):
clássico 8,43/8,55 s; com MobileSAM 13,94/13,56 s; não são
latências individuais do modelo ou medidas no computador do usuário.

## Decisão

Manter GrabCut como opção técnica simples (sem pesos externos) e
MobileSAM como comparador mais robusto à caixa no conjunto observado.
Não há razão para ajustar limiar por esta galeria nem encaixar os
contornos automaticamente no motor de identificação. O próximo
gargalo não é repetir a mesma máscara, mas conseguir imagens novas
de origem independente, verificar o valor de caracteres biológicos e
aferir cobertura e recusa sem depender de uma caixa previamente
fornecida. Nenhuma espécie foi identificada, nenhum treino ou
validação independente aconteceu, e a meta top-1 de 80% continua
pendente.

## Reprodução

Use o mesmo ambiente, banco e arquivos privados da primeira onda,
mais plano, seleção e dois leitores da segunda. O programa verifica
a seleção anterior e deriva deterministicamente a população restante.

```bash
PYTHONPATH=src:. python -m experiments.acanthurus_field_mask_comparison \
  --private-folder /absolute/private/folder \
  --selection-sha256 "$REMAINDER_SELECTION_PIN" \
  --readings-sha256 "$REMAINDER_READINGS_PIN" --remainder
# Repetir com --mobilesam para a comparação completa.
```

[JSON clássico](ACANTHURUS_FIELD_MASK_REMAINDER_CLASSICAL_DEV_AGGREGATE.json) e
[JSON MobileSAM](ACANTHURUS_FIELD_MASK_REMAINDER_MOBILESAM_DEV_AGGREGATE.json).
Nenhum original, polígono, dado de observador ou peso foi publicado.
