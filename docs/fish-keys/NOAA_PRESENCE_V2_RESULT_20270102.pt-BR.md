# NOAA V2: o conflito de dados foi resolvido; o baseline visual não passou

O [piloto anterior](NOAA_PRESENCE_GATE_20270102.pt-BR.md) bloqueou o
treino por suporte insuficiente. A [triagem de geometria](NOAA_PRESENCE_DUPLICATE_TRIAGE_20270102.pt-BR.md)
mostrou que dispensar candidatos não era defensável: a geometria
perdeu cópias sintéticas. Mantivemos aquele resultado e criamos
um **novo conjunto prospectivo de grupos nunca usados**, com seleção
por grafo de conflitos antes de ajustar qualquer modelo.

## Aquisição e seleção reais

[Plano V2](NOAA_PRESENCE_V2_PLAN.txt) SHA
e38c16a0e2363e38db6fb1e4ede9200bd96d23117ae68dd3f48a329ae358fcfc
e [pool congelado](NOAA_PRESENCE_V2_CANDIDATE_POOL_DEV_AGGREGATE.json)
SHA privado 30887a0aa0315c4c891f108870bdecf2333a2d9b1fa1d4b69fd985951b3ae638.
Adquirimos e verificamos 358 novos originais (34.402.396 bytes) em seis
lotes privados, 179 grupos peixe/vazio de sete localizações anônimas;
zero prefixos reutilizados do V1 e zero SHA de imagem coincidentes
com os 341 originais anteriores. Nenhuma mídia original no Git.

O [grafo executado](NOAA_PRESENCE_V2_CONFLICT_GRAPH_DEV_AGGREGATE.json)
obteve 52.196 pares de imagens entre locais, 874 candidatos por hash e
404 conflitos entre grupos, zero pares SHA idênticos. O solver HiGHS
de SciPy 1.18.1 demonstrou quota 11 inviável, depois encontrou solução
ótima com quota 10 em cada local, sem reduzir o mínimo de 8.
Selecionou 70 pares (140 imagens), com verificação posterior de
todos os conflitos; 3 locais treino, 2 calibração, 2 retidos.
Seleção privada SHA aea08aa8d22511cea708eb61f236266e36da6a4f31186ac62dc6ff3126d83d57.
Isto resolve a restrição de suporte do desenho novo, não prova
independência. O filtro visual pode favorecer imagens mais distintas.

## Resultado técnico real

Ajuste L2 logístico fixo em descritores CLS unitários do DINOv2 FP32
ONNX CPU, 60 imagens de desenvolvimento. Limiar selecionado nas 40 de
calibração por média de balanced accuracy por local (57,5%). Nenhum
ajuste ou seleção após acesso às características das 40 imagens retidas.
Comparação com os baselines congelados:

| Retido (20 peixe, 20 vazio) | Balanced accuracy | Recall peixe | Especificidade vazio | TP / TN / FP / FN |
|---|---:|---:|---:|---|
| Sempre vazio | 50% | 0% | 100% | 0 / 20 / 0 / 20 |
| Sempre peixe | 50% | 100% | 0% | 20 / 0 / 20 / 0 |
| Metadados | 50% | 100% | 0% | 20 / 0 / 20 / 0 |
| DINO CLS + logístico | **50%** | 60% | 40% | 12 / 8 / 12 / 8 |

Nos dois locais anonimizados, balanced accuracy 45% e 55%:
o primeiro aceitou todas as 10 imagens vazias, o segundo aceitou 2/10,
mas perdeu 7/10 peixes. Em 14/20 pares o peixe teve escore maior
que o vazio, porém o limiar não generalizou. A perda otimizada
caiu de 0,693147 para 0,683985; não equivale a melhor resultado retido.

O [agregado](NOAA_PRESENCE_V2_PROBE_DEV_AGGREGATE.json) registra as
métricas completas. O baseline visual **não superou sequer o constante
no retido**, portanto não será promovido a gate. O V2 não incluiu
caranguejos, não representa prevalência real, não é validação
independente no Brasil, não é treino taxonômico e não alcança a meta de
80% de espécie. Não reutilizar estes resultados retidos para escolher
um novo limiar. O problema de localizar peixes pequenos antes de
classificar a imagem integra a próxima investigação.

## Limites e alternativas

A primeira seleção foi insuficiente e não treinou. A segunda conseguiu
suporte sem relaxar a guarda, mas mostrou que a representação global
CLS mais uma cabeça simples não basta, neste recorte. O resultado
negativo é útil: não vender uma interface como detector só porque
ela apresenta candidatos nominais.

Próxima comparação: manter o CLS como baseline; usar propostas de
localização de detector genérico (já observou falsos positivos em
vazios no DeepFish); ou investigar os tokens espaciais do mesmo
DINO com caixas reais do desenvolvimento NOAA. A última rota pode
explorar evidência localizada sem novo peso, sem treinar espécie e
sem usar os locais retidos para ajustar um método novo. Só avaliar
em amostra nova prospectiva antes de qualquer afirmação de generalização.
