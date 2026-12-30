# Acanthurus brasileiro — SAMP, PAPIIT/UNAM (30/12/2026)

**Resultado:** fonte institucional genuína de fotografias subaquáticas extrarregionais, não um conjunto de exemplares controlados. A documentação própria restringe fotografias sem autorização explícita por ativo, apesar da etiqueta pública CC BY 4.0 no Roboflow. Zero novos ativos elegíveis; não importar anotações, pesos ou fotografias, nem classificar a série mexicana como teste brasileiro.

## Origem, independência e versões

O [cadastro institucional IN208124 da UNAM](https://siia.unam.mx/siia-publico/v/include/modulo_productos/proyectos.php?id=123012-IN208124) confirma o projeto de monitoramento integrado de biodiversidade recifal em Yucatán, 2024–2026. O trabalho de Guerra-Castro et al., [An autonomous imaging system for reef fish monitoring in the southern Gulf of Mexico](https://doi.org/10.3389/fmars.2026.1969343), descreve observações não invasivas de peixes no recife Bajo de Diez, México, com câmeras fixas e amostragem nominal de três minutos. São séries temporais de um recife com campos de visão distintos, não réplicas independentes de recifes nem identidades individuais demonstradas (Métodos 2.2, 2.4; Resultados 3.1).

O [Bajo10_fusion v1, 01/12/2026](https://universe.roboflow.com/papiit2024/bajo10_fusion/dataset/1) declara 12.844 imagens (10.668/1.188/988 nas partições), sem aumento artificial ou pré-processamento; a [página do projeto](https://universe.roboflow.com/papiit2024/bajo10_fusion) lista 138 classes e, entre os cinco alvos/controles, somente *chirurgus*, *coeruleus* e *tractus*. O projeto [SAMP_CV](https://universe.roboflow.com/papiit2024/samp_cv) apareceu no índice com descrição e licença de projeto semelhantes; a segunda leitura encontrou 12.080 imagens e zero versões no índice, mas a abertura ao vivo falhou. Não somar projetos como fontes independentes: mesmo grupo, iniciativa e recife sem crosswalk de originais. Não interpretar a data de exportação como data de captura.

O artigo descreve outra configuração operacional final (Métodos 2.4.4), combinando fotografias SAMP e referências externas curadas (Caribe/Golfo do México). São 8.517/698/520 imagens-base por partição e 34.068 exportações de treino após aumento. A ontologia tem 52 categorias e o índice temporal usa 51. A identificação da versão final permanece separada dos 138 rótulos da publicação Roboflow v1; não há prova de coincidência de arquivo.

## Apoio publicado por classe operacional

Repositório original [reef-fish-rfdetr tag v1.0.1](https://github.com/edlinguerra/reef-fish-rfdetr/tree/v1.0.1), árvore API `aee0aa4558f5ca3e0c94a5370cfb16d4291a492f`. Os arquivos textuais `config/class_ontology.csv` (52 classes), `data/derived/dataset/class_representation_by_split.csv` (156 linhas) e `data/derived/evaluation/per_class_test_performance.csv` (52 linhas) confirmam apenas duas classes do gênero no detector final. São rótulos de espécie, sem agrupamento Acanthurus na ontologia final. Os três demais táxons fixados estão ausentes das classes operacionais.

Contagens de imagens-base por partição da publicação, discriminando SAMP e externas (categorias de origem do autor, não indivíduos):

| Táxon | Treino SAMP/externas | Validação SAMP/externas | Teste SAMP/externas | Caixas no teste |
|---|---:|---:|---:|---:|
| A. chirurgus (159580) | 7/54 | 1/10 | 0/10 | 31 |
| A. coeruleus (159581) | 14/69 | 4/6 | 1/9 | 29 |

Os dois rótulos têm 10 imagens de teste cada; leitura de `test_ground_truth.coco.json` (520 imagens, 1.846 anotações) confirma as 31 e 29 caixas. AP50 publicado é respectivamente 0,7574 e 0,9122. Uma caixa não é um peixe único ou evento independente. AP de detecção e teste externo/caribenho não equivalem a top-1 de espécie em fotos brasileiras. Nem sequer o volume SAMP (8/19 imagens-base por espécie somando partições) alcança, por si, o piso brasileiro/protocolo de campo e não prova grupos distintos.

## Proveniência externa e direitos

O original [manifesto de proveniência](https://github.com/edlinguerra/reef-fish-rfdetr/blob/v1.0.1/metadata/EXTERNAL_IMAGE_PROVENANCE.md) separa a compilação textual das fotografias. A auditoria independente da tabela CSV (3.141 registros incluindo 448 não finais) e dos campos de classe operacional do projeto encontrou:

| Táxon operacional | Registros externos | URL recuperada | Correspondência ambígua | Licença individual preenchida |
|---|---:|---:|---:|---:|
| A. chirurgus | 74 | 47 | 27 | 0 |
| A. coeruleus | 85 | 42 | 43 | 0 |

Os registros podem ter múltiplas classes por foto. Nos dois táxons não há creator ou ID de observação preenchidos nas linhas operacionais; os 47 e 42 IDs de foto recuperados são distintos dentro de cada classe, não identidade de indivíduo. A distribuição por partição de *coeruleus* no manifesto é 70/6/9, um registro a mais no treino externo que a tabela por classe (69/6/9); preservamos a divergência em vez de harmonizar automaticamente. Cinco linhas com *tractus* no campo da planilha de origem têm classe operacional vazia, quatro não finais e uma URL recuperada. Não convertê-las em casos rotulados de controle. Não reproduzir os IDs ou caminhos por fotografia.

A [política de licenciamento dos próprios autores](https://github.com/edlinguerra/reef-fish-rfdetr/blob/v1.0.1/docs/LICENSING_NOTES.md) estabelece PolyForm Noncommercial para código e CC BY-NC-SA 4.0 para derivados autorais, com exceções por material. Fotografias de terceiros e fotos SAMP sem liberação separada ficam excluídas. A etiqueta CC BY 4.0 incluída no COCO/Roboflow não concede por si direitos de fotografias originais; verificar original por ativo. A [disponibilidade](https://github.com/edlinguerra/reef-fish-rfdetr/blob/v1.0.1/docs/DATA_AVAILABILITY.md) não inclui imagens brutas, exportação mista ou checkpoint na árvore Git. API dos registros Zenodo 23172672 e 23005643 retornou HTTP 403 nas duas leituras (não houve tentativa de contorno ou aquisição de arquivos).

## Segunda leitura e conclusão

A segunda leitura foi realizada por outro leitor a partir do artigo original, duas fichas Roboflow, cadastro UNAM, GitHub v1.0.1 e API Zenodo. Reconfirmou a árvore, ontologia, os seis totais por partição e origem, caixas e AP50, os 74/85 registros operacionais externos e 47/42 URL recuperadas, as cinco linhas de *tractus* sem classe operacional e as restrições explícitas. O primeiro leitor verificou também diretamente o COCO de ground truth e a tabela de origem 6.502/355/185 SAMP e 2.015/343/335 externas no conjunto final completo. As duas leituras preservam a diferença de uma linha externa de *coeruleus*, e não atribuem classe ao material não final.

É uma possível rota para dados subaquáticos complementares de *chirurgus/coeruleus* e eventualmente *tractus* como controle extrarregional em um projeto diferente da ontologia final. Exigir direitos individuais e ligação de origem/evento, verificar taxonomia e qualidade, deduplicar com o material iNaturalist já avaliado e agrupar por recife, implantação e câmera antes de avaliar o [gate](ACANTHURUS_BR_INTAKE_GATE.pt-BR.md). Não usar as séries mexicanas como teste brasileiro recente. Não houve download de imagens brutas/pesos, novo diagnóstico estruturado, treinamento ou contato externo.
