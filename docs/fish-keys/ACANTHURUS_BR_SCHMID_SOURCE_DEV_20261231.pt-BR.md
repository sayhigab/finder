# Novo domínio visual de desenvolvimento: frames BRUVS de Fernando de Noronha

31/12/2026 UTC. O contraste de gêneros funcionou nominalmente em 14/15
referências *Acanthurus* previamente vistas, mas é essencial testar outros
contextos sem selecionar a fonte por pontuação. Usamos outro domínio de
imagem, novo para o banco privado do Finder, e mantivemos as opções do
motor previamente congeladas. Isso não é avaliação científica independente:
uma mesma campanha, possíveis imagens no pré-treino e rótulos de artigo,
sem autenticação independente de cada indivíduo. As fotos são todas
excluídas permanentemente da galeria, treino, calibração e teste formal.

## Procedência e segunda leitura independente

Schmid, K.; da Silva, F. R. M.; dos Santos, B. J. V.; Bezerra, N. P. A.;
Garla, R. C.; Giarrizzo, T. (2020). *First fish fauna assessment in the
Fernando de Noronha Archipelago with BRUVS: Species catalog with underwater
imagery*. Biota Neotropica 20(4), e20201014.
[DOI](https://doi.org/10.1590/1676-0611-BN-2020-1014) e [publicação original](https://www.scielo.br/j/bn/a/kn3kQ5FYdwDS8XHwydN5Qxc/?format=html&lang=en&ilang=en).
Licença individual da obra: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
link explícito no rodapé do publicador. Autores creditados coletivamente,
sem indicação de fotógrafo individual ou exceção de direitos nas legendas.
O método descreve extração das imagens dos vídeos registrados no próprio
estudo: 81 unidades BRUVS, agosto de 2017, uma campanha em Fernando de
Noronha, sem IDs de câmera/frame/evento vinculados a cada painel. Não
transformamos a contagem de observações/indivíduos da tabela em fotos ou
amostras independentes. Não baixamos vídeos; originais publicados TIFF.

Dois leitores independentes enumeraram os textos de todas as 26 figuras
3–28 e cruzaram com a Tabela 1, sem acessar as imagens ou resultados da
outra leitura. Reconciliados: 47 painéis nas legendas, 46 nomes únicos,
47 localizadores na tabela em 46 linhas com imagem; 43 concordâncias de
painel (42 nomes únicos), três conflitos taxonômicos e uma ambiguidade de
localização. Tabela com 64 linhas visíveis (18 sem foto, três genéricas),
sem substituir por contagem de 66 espécies, 49 fotos e figuras 3–27 citadas
no texto. Inconsistências concretas:

- Fig. 4a: legenda *Hypanus americanus*, tabela *H. berthalutzae*.
  Excluído do lote; não modernizar o nome nem escolher uma espécie.
- Fig. 16a/16b: legenda *Acanthurus bahianus* e *A. chirurgus*;
  tabela indica a ordem inversa. Conservamos o gênero documental comum
  *Acanthurus* e conflito permanente, sem rótulo de espécie para ambos.
- Fig. 8b: legenda *Sparisoma axillare* fase terminal, tabela indica 7b
  (não presente na legenda). Excluído até resolução, sem adivinhar.
- Fig. 9a/9b: *Sparisoma amplum* com fases distintas na legenda, ambos
  localizados na mesma linha da tabela. Não inferir indivíduos separados.

## Seleção congelada e qualidade focal

Antes de pixels e pontuações: primeiros painéis concordantes de 12 famílias
não Acanthuridae distintas, em ordem de figura, com mapeamento WoRMS atual
do catálogo de contraste. Incluir *Abudefduf* e *Chaetodon* para manter
comparadores de desafio anteriores (a primeira estava entre as 12 famílias),
e os três painéis Fig. 16, com o conflito de espécie em 16a/b segregado.
Total 16 painéis em 13 figuras oficiais TIFF; 2700 px de largura, download
original e SHA conferidos. Extração de painel em PNG sem redimensionar,
cortar retângulo com margem de 10 px junto às emendas entre painéis;
letras e setas impressas mantidas, nenhuma manipulação do animal.
Cada original e derivação tem SHA/retângulo, URL, licença e crédito no
registro privado. Não redistribuímos a fotografia ou anotação.

Revisão visual em quatro leitores (pares independentes, oito painéis por
par, aleatorizados/sem fonte, rótulo ou saída do modelo). Concordância de
16/16 sobre uso focal: sete inicialmente utilizáveis, nove contexto. Um
focal (Fig. 16a) falhou a área mínima fixa de 5% do quadro (3,8%); não
relaxamos esse filtro. Nenhum dos três *Acanthurus* satisfaz a entrada focal
final: 16a pequeno e espécie em conflito, 16b indicação por seta e animal
pequeno, 16c cardume. Seis dos demais mantêm caixa de dois leitores,
IoU ≥70%, pixel mínimo e ausência de anotação sobre o focal. Os outros dez
são contexto inteiro; não atribuir diagnóstico à silhueta no fundo ou
inferir ausência de caracteres. Isso também explica por que contagem de
imagens não equivale a quantidade de exemplos úteis.

Triagem digital pré-scores: 66 fotos/derivações anteriores (64
screenable, dois formatos excluídos), 16 novos painéis; 1.144 pares novos
× anteriores/novos, 2.288 verificações dHash e pHash com distância ≤6,
zero pares candidatos e zero duplicatas exatas. Isso não demonstra
independência biológica. Registro privado 82 originais/derivações ao todo,
15 referências intactas, todos os 16 novos vinculados ao mesmo grupo de
campanha e excluídos da galeria e validação. Espécie de fonte em 14 painéis,
gênero documental em dois conflituosos; nenhum rótulo independente.

## Desafio real sem alteração de prompts

Mantivemos os 127 gêneros e 69 famílias (o checklist OBIS do mesmo estudo
participa da lista de candidatos, não de imagens de treino). Comparação
entre as três opções previamente estudadas, todas com prefixo `a photo of`:
nome isolado, caminho taxonômico da fonte e caminho sem o campo ordem.
BioCLIP CPU pinado offline, lotes 16, cosseno, sem limiar ou softmax.
22 vistas: seis quadros focais inteiros e seus seis recortes, dez contextos
inteiros (incluindo Fig.16 a/b/c). Não selecionar segundo saída. Identidade
ou rank sustentado sempre nulos. Contagens abaixo referem-se a concordância
nominal com gênero ou família de fonte, não acurácia validada.

| Grupo / vista | n | Gênero nome isolado / caminho / sem ordem | Família direta nome isolado / caminho / sem ordem | Família mapeada nome isolado / caminho / sem ordem |
|---|---:|---:|---:|---:|
| Focal novo / inteiro | 6 | 2 / 1 / 2 | 1 / 1 / 0 | 2 / 1 / 2 |
| Focal novo / recorte | 6 | 2 / 1 / 1 | 1 / 0 / 0 | 2 / 1 / 1 |
| Contexto novo / inteiro | 10 | 4 / 4 / 4 | 1 / 3 / 5 | 5 / 5 / 5 |

Nenhum dos focais teve concordância nominal correta simultânea da família
direta e família mapeada. Não como validação, os três painéis de *Acanthurus*
contextuais mostraram top nominal de gênero *Melichthys* (16a), *Haemulon*
(16b), *Acanthurus* (16c) em todas as três variantes. Isso não resolve o
conflito entre as duas espécies nem confirma a espécie de cardume da última.
Nenhum negativo de fora de *Acanthurus* colocou o gênero no topo, mas há
outros gêneros errados: não há rejeição calibrada. Todos os 22 resultados,
com as três variantes, permaneceram abstenção.

**Decisão:** o desempenho nominal observado nas referências antes vistas
não se sustentou nessa nova fonte visual. Seis focais de uma única campanha
não medem acurácia de espécie ou generalização ampla, mas constituem um
contraexemplo útil à ideia de promover texto zero-shot a identificador.
Também não há justificativa para ajustar prompts repetidamente sobre essas
mesmas fotos. O próximo trabalho precisa aumentar qualidade/diversidade
de fotos verificáveis por gênero (diferentes fontes, dispositivos, grupos,
ângulos e modalidades) e testar métodos num conjunto independente realmente
congelado, antes de concluir qualquer rank. A meta de 80% top-1 de espécie
continua não avaliada. A captura BRUVS constitui fonte visual distinta,
mas não demonstra origem independente nem ausência de exposição do modelo.
