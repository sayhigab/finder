# Validação do protótipo (2026-12-22)

Ambiente utilizado: Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0, scikit-learn 1.8.0. Apenas CPU, semente 42. 200 imagens sintéticas de treinamento; 160 de teste: 80 das câmeras declaradas no treinamento e 80 de uma câmera simulada distinta, na qual a associação entre fundo e rótulo é invertida deliberadamente.

| Classificador | Acurácia em câmeras conhecidas | Acurácia na câmera reservada para teste |
|---|---:|---:|
| Regressão logística com a imagem inteira | 100% | 0% |
| Controle com limiarização do primeiro plano | 100% | 100% |

Sobreposições de grupos detectadas: 2; sobreposições de eventos e de pixels decodificados idênticos entre partições: 0. O classificador que usa a imagem inteira mantém 100% de acurácia ao mascarar o primeiro plano em câmeras conhecidas; cai para 82,5% ao mascarar o fundo. Na câmera inédita, retirar o fundo recupera 50%, não 100%. O controle perde 50 pontos percentuais com o primeiro plano mascarado e mantém 100% com o fundo mascarado. São resultados sintéticos medidos, não resultados de fauna silvestre. A correlação exagerada testa o método; o controle não é um modelo de propósito geral.

Naquele momento, nove verificações unittest passaram: geometria, área de controle e reprodutibilidade, sobreposição entre partições, metadados de treino ausentes, controles pareados ausentes, validação do manifesto e do preditor, macro-F1 e benchmark controlado.

Requisitos de lançamento definidos na época: validação independente com imagens reais e partições conhecidas, permissões dos dados e modelos, melhoria das estimativas de incerteza, licença pública, verificação do nome, revisão de código e segurança e estudo de caso reproduzível com dados reais.
