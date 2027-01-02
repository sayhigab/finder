# NOAA: o hash conservador reteve demais, mas a geometria não resolve

Triagem técnica separada dos 341 originais já expostos, com plano SHA
3071fc58c063b4005100a5288363d7efdb82b0eb1e9e016db7b72df7358c69dd.
Reproduziu integralmente a [exclusão anterior](NOAA_PRESENCE_GATE_20270102.pt-BR.md).
Nenhuma exclusão original foi alterada.

| Comparação | Pares | Candidatos geométricos | Pares sem descritores suficientes |
|---|---:|---:|---:|
| Candidatos de hash entre locais | 1.394 | 0 | 960 |
| Amostra fixa de não candidatos de hash | 200 | 0 | 84 |

Não concluir que os 1.394 sejam falsos positivos nem que as imagens sejam
independentes. 960/1.394 não tiveram sequer descritores suficientes nos
pares de vistas; os outros 434 não satisfizeram os critérios geométricos.
A amostra de não candidatos não tem rótulo independente de ausência de
cópia.

Transformações de cópia conhecidas em 20 originais escolhidos por hash:

| Transformação | Hash candidato | Geometria candidata | Sem descritores |
|---|---:|---:|---:|
| Espelho + JPEG85 | 20/20 | 12/20 | 4/20 |
| Recorte central 80% + JPEG85 | 20/20 | 10/20 | 7/20 |

A geometria perdeu 8 e 10 cópias conhecidas: não pode ser usada isoladamente
para liberar candidatos de hash neste tipo de imagem turva. Os 212
originais retirados continuam retirados. Pares retidos por localização
(sem revelar identidades): desenvolvimento 1,3,6,18; calibração 4,11;
retido 6,12. O gate real abortou antes de extrair descritores de modelo.

[Agregado da triagem](NOAA_PRESENCE_DUPLICATE_TRIAGE_DEV_AGGREGATE.json).
Não treinado, nenhuma métrica de presença ou espécie.

## Próxima hipótese prospectiva

A inspeção **somente de metadados** encontrou 184 grupos mistos não
utilizados, excluindo todo prefixo selecionado anteriormente. Suporte por
localização: 2,3,11,15,19,20,26,32,56; sete locais atingem oito grupos,
179 grupos nos sete. Podemos congelar candidatos de grupos nunca usados,
aplicar prevenção de candidatos a cópia **antes** de construir a nova
amostra, e escolher uma subamostra balanceada por local baseada só no
grafo de conflitos, não na previsão de um modelo. A meta mínima continua
oito pares por localização; o primeiro experimento permanece falho.
Isto mede presença genérica em uma seleção curada, não desempenho
prospectivo populacional nem validação brasileira.

A alternativa de dispensar a guarda geométrica/hash para aproveitar
todos os dados foi rejeitada pelos controles de cópia. DeepFish exigiria
novo acesso e agrupamento dos prefixos; Brackish tem uma única estrutura
de câmera. A rota de novos grupos NOAA conserva fonte, licença, rótulos
originais e baixo custo de aquisição, sem usar o resultado de um modelo
para escolher exemplos.
