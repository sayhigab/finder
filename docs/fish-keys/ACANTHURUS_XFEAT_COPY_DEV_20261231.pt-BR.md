# XFeat oficial como controle de cópias digitais transformadas

31/12/2026 UTC. Experimento de desenvolvimento com originais conhecidos,
**não é identificação de peixe, teste independente ou confirmação de
duplicatas naturais**.

## Alternativas

- Continuar a união de hashes e SIFT do
  [ensaio anterior](ACANTHURUS_BR_COPY_GEOMETRY_DEV_20261231.pt-BR.md):
  encontrou 57/60 cópias sintéticas, restando três cópias da família de
  recorte. A barreira de procedência é importante mesmo sem treino.
- Uma conversão ONNX de XFeat apareceu hoje em
  [SpatialHub](https://huggingface.co/api/models/SpatialHub/xfeat-onnx?blobs=true),
  2.663.857 bytes, metadado Apache-2.0. O cartão não estava acessível
  (HTTP 429). Sem verificar a proveniência dos pesos, I/O e paridade, não
  baixar nem executar o artefato.
- Comparar o [XFeat oficial, CVPR 2024](https://github.com/verlab/accelerated_features/tree/e92685f57f8318b18725c5c8c0bd28c7fe188d9a),
  pesquisa da VerLab/UFMG, que fornece código e checkpoint no repositório
  Apache-2.0. Uma representação local treinada pode recuperar transformações
  difíceis, mas também casar legendas, textura de fundo ou imagens de peixes
  distintos. Escolhida para confronto com SIFT, sem substituir o motor,
  adicionar dependência obrigatória ou copiar código upstream.

## Plano congelado antes da medição

Usar o mesmo banco16 privado, hold e regra anterior da comparação:
82 originais decodificáveis, todos os 3.321 pares naturais, 12 origens
distintas selecionadas por ordem SHA e cinco transformações fixas
(JPEG reduzido, recorte fora do centro, rotação 90°, espelho e recorte
+ rotação + JPEG). Sem prefixar por hash, rótulo ou plausibilidade de
cópia. Nenhuma imagem transformada persistida como dado de treino.

Entradas para os dois extratores em luminância, lado maior ≤640,
máximo 256 pontos, mesma família de homografias e regra de decisão:
matches recíprocos, razão 0,75, ≥8 inliers, fração ≥0,5, cobertura
convexa ≥1% em ambos os quadros e erro de reprojeção de 3 px; ambas as
direções de espelho, igual ao comparador anterior. XFeat mantém seu
limiar de detecção oficial de 0,05; o módulo oficial faz seu
redimensionamento interno e ajusta coordenadas. Não ajustar parâmetros pela
contagem de hits. Comparar hashes, SIFT direto/espelhado, XFeat
direto/espelhado e as três uniões. Medir extração e carga de revisão
dos candidatos naturais, não confundir candidatos com verdade de campo.

O [script](../../experiments/fish_xfeat_copy_compare.py) foi congelado
antes da primeira pontuação (SHA-256
`3f10c046ae9af2198ea80f090b302d1af40c90816358e3c4c842489756031430`).
Checkpoint oficial `weights/xfeat.pt` de 6.247.949 bytes, SHA-256
`0f5187fd7bedd26c7fe6acc9685444493a165a35ecc087b33c2db3627f3ea10b`,
carregado com `weights_only=True`. Verificação SHA dos módulos oficiais,
licença e peso antes do import; execução offline CPU, sem torch.hub,
sem LightGlue, sem publicar pesos e sem instalar no PC do usuário.
Ambiente temporário PyTorch 2.6.0+cpu, OpenCV 4.12.0 (wheel 4.12.0.88),
NumPy 2.2.6, Pillow 13.0.0, tqdm 4.67.3. A combinação inicialmente
planejada NumPy 2.3.5 e OpenCV 4.12 não satisfazia a dependência
declarada; escolheu-se 2.2.6 antes da execução, sem mudar parâmetros.

Em paralelo à execução, a [cartilha PELD-ILOC de Trindade e Martin Vaz](https://peldiloc.sites.ufsc.br/pt/wp-content/uploads/sites/2/2022/02/Cartilha-peixes-recifais_Trindade-e-Martin-Vaz_PELD-ILOC.pdf) confirma nomes nominais B e D na página 2 e créditos conjuntos de cinco fotógrafos, mas não individualiza crédito/licença por ativo nem prova origem independente das figuras PLOS já usadas. Não extrair imagens. O link de dissertação UESC localizado na busca não abriu nesta consulta, sem inferir ausência de material.

## Resultado da execução

Mesmo conjunto esperado, 82 originais, 1 hold excluído antes da leitura,
2 outros originais não decodificáveis ou acima do limite; 3.321 pares,
12 origens e 60 cópias sintéticas. Todos os originais decodificados
geraram descritores XFeat. O baseline hash/SIFT reproduziu exatamente as
contagens anteriores por transformação e nos pares naturais.

| Transformação (12 de cada) | SIFT + espelho | XFeat + espelho | Hash + SIFT | Hash + XFeat | União dos três |
|---|---:|---:|---:|---:|---:|
| JPEG reduzido | 11 | 10 | 12 | 12 | 12 |
| Recorte fora do centro | 11 | 11 | 11 | 11 | 12 |
| Rotação 90° | 11 | 0 | 12 | 12 | 12 |
| Espelho | 11 | 12 | 12 | 12 | 12 |
| Recorte + rotação + JPEG | 10 | 0 | 10 | 0 | 10 |
| Total | 54 | 33 | 57 | 47 | 58 |

XFeat direto recuperou 21/60; com espelho 33/60. A união tripla
recupera **uma** cópia adicional de recorte, mas não as duas cópias
com rotação composta que o filtro antigo perdeu. Nos 3.321 pares
naturais, SIFT manteve o único candidato anterior associado a legenda;
XFeat e hashes não produziram candidatos. Isso não mede falsos positivos
ou falso-negativos naturais, pois não há verdade de referência de todos os
pares; e o original positivo sintético é só de 12 fotos, não 60 eventos.

Tempos nesta execução na CPU cloud: 199,217 s para todas as descrições
anteriores (hashes e SIFT, inclusive escrita temporária PNG), 18,853 s
para descrições XFeat com a prévia orientada em memória, 18,892 s para
comparações dos 3.321 pares com ambos os métodos. Os tempos de extração
incluem originais e cópias, não são comparação isolada de SIFT versus
XFeat nem tempo de consulta no computador de Gabriel. Não se ajustou
limiar durante a execução.

**Decisão:** manter hash + SIFT atual: 57/60 contra 47/60 para hash +
XFeat. A união tripla chega a 58/60, insuficiente para tornar o novo
checkpoint e runtime dependências obrigatórias. XFeat oferece um controle
opcional de recortes, sem resolver rotação no protocolo atual; uma hipótese
futura de orientação explícita exigiria novo pré-registro e dados distintos,
não recalibrar retrospectivamente por estes resultados. Não provar
identidade biológica, licença da fotografia ou independência através de
correspondência geométrica. Nenhuma foto, vetor, lista privada de pares ou
modelo de espécie publicado. Não houve treino, promoção de galeria nem
teste prospectivo. [Agregado](ACANTHURUS_XFEAT_COPY_DEV_AGGREGATE.json).
