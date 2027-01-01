# Caracteres observados versus a literatura: ponte sem identificação forçada

31/12/2026 UTC. O motor de recuperação visual confundiu *A. bahianus* e
*A. tractus*, e os comparadores locais de regiões não resolveram isso.
Uma alternativa é expor observações anatômicas ao lado das declarações de
cada fonte, preservando a incerteza. Isso não transforma uma descrição em
verdade sobre o indivíduo fotografado, não pontua espécies e não cria um
rótulo de treino. Comparamos três rotas: (1) vizinhança da imagem inteira
ou recorte; (2) afinidade de região caudal/dorsal; (3) explicitação da
observação visual por caráter e fonte documental, sem inferência. As duas
primeiras já foram testadas; nenhuma teve validação científica. A terceira
foi implementada como ferramenta adicional de rastreabilidade, não como
substituta automaticamente melhor do encoder.

## Ensaio retrospectivo com cinco fotografias de desenvolvimento

Reutilizamos apenas as dez leituras regionais cegas (duas por quadro) do
[ensaio anterior](ACANTHURUS_BR_EXTERNAL_REGIONS_DEV_20261231.pt-BR.md),
três originais B novos e dois desafios anteriores, com identificadores
anônimos. O programa lê declarações, não imagens. Caixa normalizada,
IoU ≥70%, área ≥2% e recorte ≥50×30: o CLI verifica geometria declarada,
não autentica observador, visibilidade efetiva, pixels, calibragem de cor
ou condição do peixe. Todos os cinco registros foram assinalados com
incerteza da iluminação: fotos subaquáticas sem calibração de pigmento;
aquisição incerta adicional quando indicada nas revisões. Não remover
essa ressalva para compensar o pequeno tamanho da amostra.

Duas categorias fotográficas foram reconhecidas como sobreposições
possíveis com duas expressões documentais específicas: amarelo da caudal
de B para `warm_yellow_orange`, margem dorsal clara/branca de T para
`light_blue_white`. Nenhuma tradução literal alega equivalência física.
Os outros literais não são mapeados automaticamente: branco ou azul vivo
não é exatamente a categoria fotográfica azul-claro/branco; ausência de
margem pálida distinta não equivale a outra cor; o próprio protólogo de T
não determina tonalidade moderna na fotografia. A expressão dorsal de B
está sob a [cautela documental Falcón/Bernal](ACANTHURUS_BR_FALCON2023_CONFLICT_AUDIT.pt-BR.md),
assim como a de T; manter as duas fontes separadas. O mapa é uma pequena
lista explícita de correspondências por arquivo/linha, URL e localizador;
não é um dicionário universal, taxonomia ou tabela de rótulos.

O CLI novo [source_photo_documentary_observation](SOURCE_PHOTO_DOCUMENTARY_OBSERVATION_DEV.pt-BR.md)
consultou **todas as quatro espécies** fixadas, sem seleção por sugestão do
modelo: *bahianus*, *chirurgus*, *coeruleus*, *tractus* (controle). Ledger
WoRMS e corpus permissivo eram os mesmos pins já verificados. Recuperou
as afirmações documentais pertinentes sem fundi-las, mantendo a condição
legacy não declarada de elegibilidade; nenhum fato da nova obra de direitos
incertos foi importado. A cautela tem referências verificadas externamente,
mas o CLI não autentica autoridade do mapa ou da cautela. Foram seis fatos
relevantes entre esses caracteres (B 2, D 1, C 0, T 3); a ausência de dados
para C não é uma observação de ausência no peixe.

| Caráter | Cor aparente concordante | Outra condição / desconhecida | Comparação disponível após condição de iluminação |
|---|---:|---:|---:|
| Caudal distal | 3 (2 quentes, 1 outras) | 2 | 0 |
| Dorsal | 0 | 5 | 0 |

As três concordâncias caudais são apenas estados aparentes: 3/3 com
incerteza explícita. Os cinco quadros permaneceram sem estado biológico
confirmado. O cotejo dorsal B/T sinalizou cautela de conflito, sem tentar
resolver discrepância entre fontes. Para os demais caracteres/fatos o
sistema emitiu indisponível/incerto; para evidência não recuperada, manteve
estado desconhecido. Nenhum erro ou acerto taxonômico foi contado aqui,
nenhuma comparação foi promovida a inferência. Todas as saídas de alto
nível mantêm abstenção, identificação nula, confiança nula.

**Decisão:** a separação de cor aparente, estado biológico e evidência
literária é necessária antes de tentar aprender variáveis. Não adicionar
um classificador de atributos com os mesmos rótulos e dúvidas. A próxima
comparação deve investigar reprodutibilidade de marcos morfológicos em
fotos novas e como obter dados observáveis explicitamente por condição,
sem amostrar para maximizar uma métrica retrospectiva. Nenhuma alteração à
galeria de 14, nenhum treinamento nem acurácia declarada.

## Reprodução após atualização do corpus (1/1/2027 UTC)

A ampliação documental pelo [caso merístico de Malta](ACANTHURUS_EVANS2017_DOCUMENTARY_REPLAY_20270101.pt-BR.md)
não deve invalidar silenciosamente as cinco observações privadas nem
autorizar uma mudança automática de pin. Comparamos três caminhos:
reutilizar o mapa antigo (o CLI rejeitou), substituir seu hash sem
revisão (inaceitável), ou reproduzir e verificar o conteúdo antes de
reemitir o mapa (executado). Isso preserva os dados de desenvolvimento
já obtidos, sem declarar validação visual.

O arquivo privado original foi recuperado e todos os hashes declarados
do arquivo foram conferidos. A versão anterior do corpus foi reconstruída
em cópia isolada, omitindo exclusivamente
`SUP-ACANTHURUS-EVANS2017-MALTA-CASE.jsonl`. Confirmou-se o pin
anterior, 934 arquivos / 45.588 linhas, e o ledger permaneceu igual.
O CLI com o mapa original reproduziu integralmente o JSON salvo.
No corpus novo (935 arquivos / 45.595 linhas) o mapa antigo foi rejeitado
com `Invalid bounded documentary mapping`.

Para reemitir o mapa verificamos as consultas **completas** dos quatro
táxons, com limite 200, zero deslocamento e sem página seguinte.
As consultas anteriores coincidiram integralmente com o snapshot;
na base nova, todos os registros retornados, incluindo arquivo, linha,
digest, identidade, licença, escopo, literal e proveniência de autoridade,
e a paginação, permaneceram iguais:

| Espécie | Registros retornados (antes/depois) | Excluídos explicitamente (antes/depois) |
|---|---:|---:|
| A. bahianus | 2 / 2 | 4 / 4 |
| A. chirurgus | 17 / 17 | 7 / 14 |
| A. coeruleus | 25 / 25 | 11 / 11 |
| A. tractus | 30 / 30 | 2 / 2 |

Somente após essa igualdade exata, trocou-se o pin do corpus no mapa
privado, sem editar qualquer outra declaração. A execução nova coincidiu
com o JSON original em todos os campos, exceto os pins de corpus e mapa.
Os seis registros utilizados (2/1/0/3) permanecem idênticos. As cinco
observações continuam com estado comparável desconhecido em ambos os
caracteres; saída `abstain`, identificação e confiança nulas.

Pins SHA-256 do corpus: anterior
`fb4479abca13b09b791bbb930df0fc105c8a6367be47b757fb9ab2b123994e1b`;
atual
`e90ec351c83b1639290dedfb42b0610433a6131a154edbbb1e986e691f33a1f0`.
Ledger `d7da1c47df8441a1d2bfa32c9b74db440af3a4d9070d797f8a73f930694c92a4`.

**Limite:** este procedimento verifica a estabilidade da comparação
declarada, não autentica o mapa, as observações, suas fotos ou fontes.
Se novos registros admissíveis, escopo, licença, identidade, linhas
ou proveniência mudarem, é necessária revisão do mapa, não simples
atualização do pin. Nenhuma nova foto, treino, teste independente ou
acurácia foi obtida neste replay.
