# Consulta dupla do Finder — teste funcional de desenvolvimento

31/12/2026 UTC. O [CLI de consulta dupla](SOURCE_PHOTO_DUAL_QUERY_DEV.pt-BR.md)
recebe uma única foto privada e produz duas listas nominais independentes,
DINOv2 e BioCLIP, com indicação de concordância ou discordância. As
representações são comparadas à própria galeria de referências congelada;
não usamos pesos de fusão, probabilidades, limiares ajustados ou ranking
taxonômico final. Ambas as famílias de pesos foram restauradas pelos
localizadores oficiais e conferidas contra os hashes fixados. O banco
privado, os 51 originais, o manifesto de 13 focais e seus hashes foram
restaurados exatamente de arquivos privados previamente verificados após
a reinicialização do ambiente, sem novas escolhas de imagens.

O teste funcional empregou as mesmas quatro fotos reais, previamente
vistas e deixadas fora da galeria, já usadas na [demonstração anterior](ACANTHURUS_BR_EXPANDED_GALLERY_DEV_20261230.pt-BR.md).
Fixamos a vista inteira e as duas listas com até quatro candidatos.
A regra de exclusão de conteúdo/identidade, evento e crédito de origem foi
mantida, bem como o controle *A. tractus*.

| Fonte nominal | Primeira pista DINOv2 | Primeira pista BioCLIP |
|---|---|---|
| *A. bahianus* | *A. tractus* | *A. tractus* |
| *A. coeruleus* | *A. coeruleus* | *A. coeruleus* |
| *A. chirurgus* | *A. chirurgus* | *A. chirurgus* |
| *A. tractus*, controle | *A. tractus* | *A. tractus* |

As duas opiniões concordaram inclusive **no erro nominal de B/T**.
Isso constitui uma demonstração concreta de que concordância de
modelos não pode ser tomada como confirmação taxonômica. A incerteza
é especialmente relevante porque as listas fechadas compartilham dados
da galeria e podem compartilhar atalhos, fontes ou pré-treino.
Todos os quatro resultados mantiveram `status: abstain`, nenhuma
confiança, nenhum rank sustentado e nenhuma identificação final.
Não é uma medição de acurácia, um teste independente ou de rejeição
de desconhecidos. O resultado nominal do controle não demonstra
especificidade.

O próximo avanço explicável deve expor os caracteres úteis das fontes
taxonômicas para distinguir candidatos visualmente semelhantes, sem
inventar a observação de margens das nadadeiras, pigmento ou merística.
Não se escolhe entre os encoders com base nestas quatro fotos. A avaliação
independente com autores, eventos, classes e direitos adequados continua
necessária. O arquivo agregado `ACANTHURUS_BR_DUAL_QUERY_DEV_AGGREGATE.json`
não contém fotos, identificadores de ativos ou scores individuais.

## Contexto documental anexado à consulta

A consulta real que confundiu B/T foi usada como entrada do novo
[SOURCE_PHOTO_CANDIDATE_CONTEXT](SOURCE_PHOTO_CANDIDATE_CONTEXT.pt-BR.md).
O módulo preservou a união alfabética dos quatro candidatos, o pin
do resultado e a taxonomia WoRMS e corpus verificados. Recuperou 22 fatos
categóricos no perfil de visibilidade lateral/lateral estendida
(2 B, 4 D, 5 C e 11 T), sem inferir uma única característica da foto.
O exemplo mais útil à confusão é a margem posterior da cauda e a da
dorsal: Bernal & Rocha 2011 separa as descrições nominais do
*A. bahianus* (amarelo caudal, laranja a vermelho dorsal) de
*A. tractus* (branca/azul caudal, azul clara/branca dorsal).
Esses são fatos documentais com escopo, fonte e licença registrados,
não observações feitas pelo programa. A ausência de descrição explícita
é sempre desconhecida; nenhum carácter é preenchido automaticamente.
A resposta permaneceu `abstain`; o corpus não confirma qual peixe está
na foto. A integração já fornece ao usuário critérios concretos para
inspecionar, sem converter a concordância dos modelos em identificação.
