# Revisão do piloto de mamíferos (25/12/2026)

**Decisão: protótipo útil como pesquisa, não validado como identificador.** O novo objetivo passa a ser um recorte taxonômico de peixes, definido em conjunto antes da implementação. Esta branch nasce de `main`, cuja auditoria permanece preservada. A branch experimental [dev/species-engine](https://github.com/sayhigab/finder/tree/dev/species-engine) está preservada no commit `62909cec8e7556a001d282a3700a4338cf440d41`; não foi integrada à main.

## O que foi efetivamente construído

Um classificador de seis rótulos históricos, com pesos próprios de classificação e localização, usando um extrator visual genérico ImageNet MobileNetV3-Small congelado. A V2 utilizou 213 fotos de classificação e um detector treinado em 249 fotos de animais e 19 vazias (268). Inferência e treinamento foram executados localmente, não por API de identificação. O software/testes são reais; os dados de treino e a avaliação não comprovam que o modelo identifica espécies com robustez.

| Experimento | Resultado | Interpretação |
|---|---|---|
| [Orinoquía](https://github.com/sayhigab/finder/blob/dev/species-engine/experiments/SPECIES_ENGINE_EXTERNAL_RESULTS.md) | 20/33 top-1 (60,6%), 29/33 top-3 (87,9%) | Primeira cabeça; quatro rótulos conhecidos suportados. |
| [Commons, V2](https://github.com/sayhigab/finder/blob/dev/species-engine/experiments/SPECIES_ENGINE_COMMONS_RESULTS.md) | 13/22 top-1 (59,1%), 19/22 top-3 (86,4%) | Cinco rótulos, amostra abaixo do mínimo pré-especificado; paca 0/4, quati 0/5. |
| [Oregon, detector V2](https://github.com/sayhigab/finder/blob/dev/species-engine/experiments/SPECIES_ENGINE_OREGON_RESULTS.md) | 10/43 caixas com IoU ≥ 0,5 | Localização de animais desconhecidos, não classificação de espécies. |
| [Island Conservation](https://github.com/sayhigab/finder/blob/dev/species-engine/experiments/SPECIES_ENGINE_PRESENCE_ISLAND_RESULTS.md) | 14/17 pares corretamente ordenados, corte exploratório detecta 12/17 animais e 0/17 vazios | Presença, amostra pequena, sem calibração. |

O top-3 não satisfaz o objetivo de identificação da espécie. Conjuntos e modelos mudaram; 60,6% e 59,1% não constituem comparação pareada de evolução. Nenhuma avaliação demonstrou o mínimo de 80% de acerto top-1 em um conjunto externo adequado. Os escores de desconhecidos muito altos também impedem aceitar identificações automáticas. Todos os protótipos preservam abstenção. O material não é validação brasileira.

## O que vale reaproveitar

Protocolo pré-especificado, controle de proveniência e licenças, testes de duplicação e independência de locais, inspeção de viés, relatórios por grupo, avaliação de incerteza e execução reprodutível. A auditoria do Finder é uma vantagem científica do futuro identificador, mas não substitui a definição de caracteres diagnósticos por um biólogo. A avaliação do sistema para peixes será nova; não transferir pesos especializados de mamíferos nem forçar o mesmo recorte de dados.

Próximo passo: construir conhecimento taxonômico e decidir o grupo e o tipo de evidência com o responsável biológico. O critério de 80% deve ser aplicado a top-1 externo com suporte por espécie; protocolo exato de cobertura, incerteza e falsa aceitação ainda será acordado. Nenhum treinamento de peixes antes dessa definição.
