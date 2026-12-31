# Diodon: triagem de modalidade após a onda de oito originais

31/12/2026, 23h07 UTC. A [onda 1](DIODON_EXPLORATORY_DEVELOPMENT_WAVE1_20261231.pt-BR.md) teve 0/8 subaquáticos verificáveis. Diferença entre uma foto genuína/licenciada e uma foto apropriada ao problema. Oito grupos adicionados à exclusão prospectiva, identidades de evento/mídia reconfirmadas na fonte. Duas consultas globais em ordens opostas coincidiram. Mesmo filtro de 800 px, licença declarada por ativo, identificação comunitária exata, corroboração, grade 30°×15° e retenções anteriores.

Comparamos anotações e texto público reduzidos a indicadores booleanos em memória (não guardamos texto, tags, localizações ou IDs): atributo Alive or Dead, positivo Alive, negativos Dead e Cannot Be Determined; termos multilingues declarados de mergulho/subaquático; negativos explícitos de emersão, restos ou animal encontrado na praia. Um conflito ou negativo exclui o registro das estratégias de modalidade. Sem descrição não significa sem problema. Sem anotação Alive não significa morto. A retrospectiva aos oito exemplos conhecidos serve somente para verificar um modo de falha, não estimar erro geral nem calibrar modelo.

| Filtro | Observadores holo/hystrix em células compartilhadas | Máximo global equilibrado /60 | Das oito fotos inadequadas já vistas, passariam |
|---|---:|---:|---:|
| Sem novo filtro de modalidade | 79/90 | 60 | 8 |
| Sem anotação/texto explicitamente negativo | 67/84 | 60 | 5 |
| Alive apenas, sem negativos | 1/2 | 2 | 0 |
| Texto positivo apenas, sem negativos | 1/2 | 2 | 0 |
| Alive ou texto positivo, sem negativos | 7/7 | 12 | 0 |
| Alive e texto positivo, sem negativos | 0/0 | 0 | 0 |

O máximo usa igualdade por célula e papel e um observador por vaga. As 12 vagas do filtro união não atendem 60 e não são fotos subaquáticas confirmadas. A exclusão de sinais negativos sozinha mantém o limite matemático mas ainda aceitaria cinco dos oito erros observados. Entre os caminhos estritos, a união reúne quatro células compartilhadas e maior capacidade, e barraria os oito erros vistos; por isso é a melhor **triagem de candidatos de desenvolvimento para a próxima onda**, com revisão visual cega posterior. A fase de avaliação depende de qualificar imagens reais; não declarar sucesso por falta de anotação negativa.

## Metadado de projetos de mergulho como outra alternativa

Verificamos na API pública as descrições e IDs de cinco projetos: Sealife Collection 51670, Underwater adventures 267801, Underwater Observations 301630, Underwater Life of LEX 165693 e Clidive Marine Observations 275428. São iniciativas de mergulho/observação marinha, algumas também permitem poças de maré ou outros métodos; adesão não confirma cada mídia. As consultas nominais recentes com os mesmos filtros retornaram zero para as duas espécies em quatro projetos; no LEX, dois holocanthus e zero hystrix. O campo de observação SCUBA Image sous-marine / Underwater image (18802, Yes/Oui ou No/Non) e Underwater (17240, Saltwater ou Freshwater) existem no endpoint público de definições, mas a consulta de observações com os valores positivos retornou zero nos dois pares; ausência nesse endpoint não prova que não existam fotos subaquáticas. Não somar projetos como conjuntos independentes.

Assim, uma busca baseada exclusivamente em projetos/observação anotada não escala aqui. A próxima onda pode escolher candidatos positivos por união, com observadores totalmente novos e duas leituras de miniaturas/originais cegas, reservar todos os grupos efetivamente expostos, evitar generalizar proporções de acerto a partir do desenvolvimento. Se precisar de uma alternativa, usar prévia visual em grupos prospectivamente separados em vez de baixar indiscriminadamente fotos grandes. Nenhuma escolha de amostra, pixel, treinamento, score ou validação nesta etapa; Acanthurus continua independente e prioritário.

[Agregado](DIODON_MODALITY_METADATA_PREFLIGHT_AGGREGATE.json). Reprodução: PYTHONPATH=src:. python -m experiments.diodon_modality_metadata_preflight --archives <privado> --wave-plan <privado> --wave-plan-sha256 <pin>.
