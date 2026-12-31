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
