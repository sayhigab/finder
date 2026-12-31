# Aquisição por qualidade antes de baixar originais: piloto brasileiro

31/12/2026 UTC. Depois de comparar o filtro de metadados com previews no
piloto técnico *Naso*, aplicamos o procedimento à espécie brasileira que
continua sendo o gargalo: *Acanthurus bahianus*. Não substituir esse alvo
por um grupo mais fácil, nem chamar fotos do mesmo autor de teste novo.

## Comparação de rotas e seleção congelada

Uma nova consulta da [API oficial iNaturalist](https://api.inaturalist.org/v1/observations?taxon_id=1032318&quality_grade=research&captive=false&photo_license=cc0%2Ccc-by&per_page=100)
retornou 19 observações mundiais RG, 36 imagens com licença individual
CC BY/CC0, identificação comunitária exatamente da espécie, data declarada
e zero desacordo. Todos os autores de candidatos ainda não catalogados
já apareciam no banco. Em vez de somar imagens à galeria e inflar o
suporte, cruzamos também arquivos espelhados, observações, crédito e data
com o histórico. Separamos quatro eventos nominais autor-dia ainda não
representados no histórico, cinco fotos individuais BY. São apenas proxies
de captura e três autores já presentes na galeria. Nenhuma identidade
individual, grupo biológico independente ou direito autoral certificado.

Três opções consideradas antes de usar scores dos novos originais:

1. Baixar todos os cinco originais e revisar depois. Simples, mas desperdiça
   aquisição em cenas sem um exemplar focal legível.
2. Primeiro revisar todos os cinco previews autorizados, fixar no máximo
   um original por observação/evento aceito (desempate por maior dimensão
   original declarada e identificador), preservar o papel previamente
   fixado de desafio técnico. Esta foi a opção executada.
3. Acrescentar os candidatos à galeria e comparar o mesmo autor em nova
   foto. Aumentaria a contagem de referências, mas também a correlação e o
   risco de memorizar contexto. Rejeitada: todos os novos originais ficam
   fora da galeria, treino, calibração e avaliação científica.

Seleção de cinco previews `large` (variantes documentadas do bucket
[iNaturalist Open Data](https://github.com/inaturalist/inaturalist-open-data/blob/main/README.md)),
ordem e funções fixadas antes de pixels/score. Cada ativo declara CC BY
4.0 no campo de licença fotográfica; não derivar direitos de observação
ou de licenças de compilação. Revisores A/B cegos quanto à fonte/táxon
avaliaram foco, pose, oclusão e caixa. Dupla concordância em 5/5:
três utilizáveis, uma abaixo de 5% da área e outra ocultada por substrato.
O [gate offline](SOURCE_PHOTO_PREVIEW_GATE_DEV.pt-BR.md) com manifestos
privados pinados reproduziu três aceitas e duas contextuais.

Adquirimos **três originais** RGB em três eventos nominais, dimensões
2048×1365, 1071×1056, 447×520. Evitamos dois dos cinco downloads de
original (40% neste lote); isso mede uma economia operacional, não
melhor acurácia do modelo ou resultado causal generalizável. As três
fotos do original passaram dupla revisão técnica independente adicional
(C/D, sem acesso aos previews). Os revisores A/B também concordaram nas
três como verificação suplementar. União de caixas C/D fixada antes de
scores, IoU 0,992, 0,981 e 0,965; área ≥5%, recorte ≥160×90. Dois originais
têm contraste ou nitidez limitados; não inferir detalhes finos de cor ou
ausência de caráter. O terceiro é de 447×520, mas atende os pisos focais.
Nenhuma identificação de espécie foi atribuída pelos revisores visuais.
A identificação é nominal comunitária. Um mesmo autor contribuiu com
imagens anteriores à galeria e à consulta, motivo para ser excluído da
recuperação em cada caso, não certificado como grupo independente.

Triagem digital: 84 arquivos anteriores (82 registrados e dois painéis de
Machado mantidos separadamente) versus três novos, 255 pares incluindo
os pares entre novos; zero igualdade exata, zero candidatos dHash/pHash
em distância ≤6. Não certifica ausência de duplicatas ou indivíduos
independentes. Banco principal: 85 arquivos, três novos alvos nominais
somente de desafio. Galeria operacional preservada em 14 referências,
B3/C4/D5/T2 (contagem corrigida pelo manifesto pinado, sem alterar ativos), com bloqueio B01 explicitamente reaplicado ao registro novo.
Cache reconstruído; as 14 linhas de caixas e os descritores correspondem
exatamente ao snapshot filtrado anterior. Não consultar o cache antigo.

## Desafio real: exclusão de mesmo autor e comparação de vistas

Antes dos scores, fixamos duas variantes: foto inteira e média igual da
foto/caixa-union de dois leitores, com os mesmos encoders congelados,
DINOv2 e BioCLIP. Em cada consulta uma referência de mesmo crédito foi
excluída antes da comparação: 13 referências consideradas, incluindo dois
controles *A. tractus*. Três fotos com rótulo nominal *A. bahianus*, três
eventos autor-dia de três autores, mas todos conhecidos na galeria;
não avaliar independência de captura, fotógrafo ou pré-treino.

| Consulta nominal | DINOv2 inteira / combinada | BioCLIP inteira / combinada |
|---|---|---|
| 1 | *A. bahianus* / *A. bahianus* | *A. bahianus* / *A. bahianus* |
| 2 | *A. tractus* / *A. tractus* | *A. tractus* / *A. tractus* |
| 3 | *A. tractus* / *A. tractus* | *A. coeruleus* / *A. chirurgus* |

Cada encoder por variante colocou o rótulo nominal da fonte no topo em
1/3. Concordaram corretamente no primeiro e concordaram em um rótulo
nominal divergente no segundo. O recorte não corrigiu a confusão
*bahianus/tractus* e alterou a pista do BioCLIP na terceira. Todas as seis
saídas emitiram abstenção, confiança e identificação nulas. Não são
estimativas de acurácia: conjunto minúsculo, apenas uma classe nominal,
sem avaliação independente. A concordância entre modelos não garante
verdade taxonômica, e a meta de 80% segue não avaliada. Não ajustar esses
encoders usando esse desafio nem incorporá-lo à galeria.

**Decisão:** manter triagem visual e seleção por grupo como padrão de
engenharia de aquisição, não como correção de identificação. A distinção
entre *bahianus* e *tractus* exige mais evidências de caracteres e origens
verificáveis. Priorizar fontes focais novas em vez de repetir autores ou
contar frames correlacionados. Seguimos com o alvo brasileiro, sem novas
mensagens a pesquisadores.
