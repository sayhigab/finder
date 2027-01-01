# Acanthurus — quando um ranking de espécie não deve chegar ao usuário

01/01/2027 UTC. Ensaio retrospectivo de engenharia, não teste científico.
O [levantamento NOAA anterior](ACANTHURUS_NOAA_MESOPHOTIC_CONTEXT_20261231.pt-BR.md)
preservou cinco quadros da biblioteca de vídeo do Golfo do México. Cada
um é nominalmente anotado como *A. coeruleus*, mas nenhum permitiu
confirmar caracteres específicos. São contextos de visibilidade negativa
já examinados, não cinco identificações de referência independentes, nem
cinco imagens sem peixe. Direitos individuais da exportação continuam
pendentes; não foram promovidos para treino, galeria ou avaliação de espécie.

## Três caminhos comparados antes dos resultados

1. Alimentar diretamente um encoder visual com o quadro inteiro, recorte
   nativo e duas vistas emparelhadas. É barato e produz ranking mesmo
   quando o alvo é ilegível. Usamos somente como contrafactual offline.
2. Executar primeiro a triagem de upload existente, com caixa de anotação
   original e também o recorte nativo inteiro. É simples, impede o uso
   de pixels insuficientes e não exige carregar modelos quando bloqueia.
3. Treinar com os 61 frames da biblioteca ou adicionar estes cinco
   exemplares à galeria. Rejeitado: rótulo do anotador não estabelece
   identidade, frames de um track não são indivíduos e o detalhe visual
   já era insuficiente. Não há dados para aprender o que não é visível.

O protocolo fixou todos os cinco quadros anteriormente selecionados,
sem escolher pela resposta do encoder. Não alterou os limiares
(área mínima de 5% e recorte mínimo de 160×90 pixels). A declaração
manual utilizada é deliberadamente favorável: focal inequívoco,
pose lateral e marcador ausente; ela **não é uma afirmação** sobre os
animais reais. A caixa inteira usa arredondamento externo para não
recortar pixels. As imagens não foram ampliadas para passar pelo filtro.

## Resultado efetivo de upload e contrafactual

| Procedimento | Resultado |
|---|---|
| Upload dos cinco quadros completos (1920×1200) com caixa de origem | 5/5 abstenções por caixa inválida/pequena |
| Upload dos cinco recortes nativos, caixa cobrindo todo recorte | 5/5 abstenções por caixa inválida/pequena |
| DINOv2 contrafactual, quadro inteiro | 5/5 rankings nominais |
| DINOv2 contrafactual, recorte nativo | 5/5 rankings nominais |
| DINOv2 contrafactual, combinação de vistas | 5/5 rankings nominais |

Os dez uploads reais retornaram sem chamar o ranker ou o contexto
documental (sentinelas de teste fariam o ensaio falhar se chamados).
Nenhum retornou uma identificação. O contrafactual sem o filtro
produziu nomes, mesmo sem evidência de caracteres diagnósticos:

| Nome no topo | Quadro inteiro | Recorte | Emparelhado |
|---|---:|---:|---:|
| *A. bahianus* | 1 | 3 | 1 |
| *A. chirurgus* | 1 | 0 | 0 |
| *A. coeruleus* | 3 | 2 | 4 |
| *A. tractus* (controle) | 0 | 0 | 0 |

Em três dos cinco quadros as três estratégias concordaram no primeiro
nome nominal. Isso não confirma esse nome, tampouco estima erro
taxonômico: a identidade não foi verificada independentemente. É uma
demonstração de que consenso de ranking não substitui visibilidade e
que uma imagem grande pode conter um alvo muito pequeno.
As cinco caixas reais tinham 147×105, 48×39, 91×49, 70×104 e 82×80 px.

## Reprodutibilidade e limites

- [Script](../../experiments/acanthurus_noaa_visibility_replay.py) opera
  apenas sobre quatro arquivos privados autorizados e pinados (três
  snapshots bank16 e o arquivo NOAA). Verificou os bytes das cinco imagens,
  recortes e igualdade de pixels do recorte ao retângulo original. Não
  grava imagens, IDs, coordenadas, scores individuais ou embeddings.
- Galeria de 14 fotos preservada, um ativo retido pelos direitos não
  decodificado. Os 28 vetores (quadro/crop) DINOv2 foram recalculados com
  o modelo e configuração oficiais já pinados, CPU FP32 single-thread,
  Transformers 4.48.3 idêntico ao cache: diferença máxima 0, cosseno
  mínimo 0,99999988. Pré-requisito de versão divergente abortou antes
  dos scores; foi instalada a versão registrada, não relaxado o teste.
- 70 pares por vista (5×14), zero sinais pelo filtro de hashes
  transformados; não houve verificação geométrica de duplicatas,
  confirmação de independência ou diagnóstico biológico.
- Execute da raiz do repositório com os arquivamentos privados existentes,
  pesos/configuração com SHA verificado e runtime registrado:

  `PYTHONPATH=src:. python experiments/acanthurus_noaa_visibility_replay.py /caminho/privado`

  [Resultado agregado](ACANTHURUS_NOAA_LOW_VISIBILITY_DEV_AGGREGATE.json).
  O corpus taxonômico, banco, galeria, limites e código de produção não
  mudaram. Este teste não demonstra sensibilidade/especificidade do
  filtro, rejeição de espécies desconhecidas, treino ou acurácia de
  espécie. Nenhum resultado NOAA substitui o teste independente brasileiro.

O mesmo replay foi executado duas vezes com JSON agregado byte a byte idêntico.
A suíte geral permaneceu em 870 testes (848 aprovados, 22 opcionais omitidos).
