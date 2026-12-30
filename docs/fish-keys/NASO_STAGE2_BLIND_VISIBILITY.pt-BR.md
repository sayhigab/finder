# Naso — primeira inspeção cega de fotografias de campo

**30/12/2026 UTC. Estudo qualitativo exploratório, 18 imagens.** Não é o conjunto de treino/calibração/teste F1, não permite estimar proporção de fotos elegíveis na população, não confirma rótulos de espécie e não mede acurácia ou transferência controlada→campo. A [etapa controlada](NASO_STAGE1_BLIND_VISIBILITY.pt-BR.md) permanece separada.

## Fonte, direitos e aquisição

A [triagem de direitos e acesso](NASO_STAGE2_LICENSE_ACCESS_PREFLIGHT.pt-BR.md) predefiniu 18 registros, três de cada um de seis nomes provisórios (não classes finais), 12 CC BY e seis CC0. Código/licença e atribuição da foto individual na API e mapeamento oficial iNaturalist fixado. A página HTML individual retornou 403 no exame anterior e não foi contornada. Os arquivos públicos documentados foram verificados por HEAD. Acessibilidade não equivale a licença.

Aquisição posterior: 18/18 JPEGs, 13.365.640 bytes (igual ao total HEAD), 18 SHA-256 distintos. Originais, atribuição e proveniência individual preservados privadamente. A seleção inicial por ordem de ID e licença não é aleatória. Três registros têm apenas uma concordância comunitária registrada; nenhum é diagnóstico especializado certificado. Direitos e rótulos exigem nova confirmação antes do uso quantitativo.

Cópias privadas PNG com nomes aleatórios e metadados removidos; três receberam retângulos neutros sobre carimbo de data/hora ou crédito visível, preservando originais e registro do retângulo. Nenhum pixel de peixe foi intencionalmente alterado. Nenhuma imagem, ID, mapeamento, localização, atribuição pessoal ou anotação individual é publicada.

## Método

Dois leitores automatizados independentes, sem rótulo, URL, localidade, fonte ou anotações do outro, visualizaram individualmente as 18 cópias. Mesma definição O = observável, N = região não visível/oculta/recortada no quadro, I = indeterminada. Acrescentaram-se domínio, focalidade, escala relativa e qualidade. Aparentemente vivo e subaquático é observação visual, não prova de condição selvagem, local ou indivíduo independente. Não houve identificação de espécie nem pessoa.

O comando privado `finder-audit naso-reconcile` reproduziu a agregação morfológica após o encerramento das duas leituras; agregação independente conferiu os campos de domínio e qualidade. [Agregado morfológico sem identificadores](NASO_STAGE2_VISIBILITY_AGGREGATE.json). Discordâncias permanecem explícitas; não produzir rótulos de treinamento com essas anotações.

## Observabilidade

| Região/característica | O leitor A | O leitor B | O/O | Acordo O/N/I |
|---|---:|---:|---:|---:|
| Contorno inteiro lateral | 6 | 5 | 5 | 17 |
| Perfil cefálico/rostro | 8 | 7 | 7 | 14 |
| Padrão visível do flanco | 12 | 12 | 12 | 18 |
| Estruturas superficiais pedunculares | 7 | 4 | 4 | 15 |
| Forma da caudal | 7 | 10 | 7 | 15 |
| Pigmento da dorsal | 11 | 11 | 11 | 18 |
| Pigmento da anal | 9 | 8 | 8 | 17 |

Rostro: acordo categórico em 6/7 casos O/O; caudal: 5/7. Estas proporções são concordância entre leitores, não acurácia. Nos 4 casos O/O de estruturas pedunculares, não inferir número de placas em todos indivíduos, nem converter 14 casos restantes em ausência.

- Domínio: 17 imagens aparentemente subaquáticas com peixes vivos para ambos; uma não subaquática (vários peixes em contexto de captura). A marcação não cativo não garante domínio nem elegibilidade.
- Foco: 15 sujeitos focais únicos claros para ambos; uma múltipla/ambígua por ambos e duas discordantes. Escala relativa: quatro pequenas, quatro médias e nove grandes em acordo; uma discordância média/grande.
- Qualidade: dois casos bons para ambos, 13 limitados, um inadequado, dois discordantes.
- Interseção de domínio subaquático em ambos, focal único em ambos e nenhuma avaliação inadequada: 14 fotos. Apenas cinco têm contorno lateral inteiro O/O; apenas duas qualidade boa O/O. Nenhuma habilitada para treino.

Turbidez, sujeito distante, múltiplos peixes, reflexos, alteração de cor pela iluminação e nadadeiras em posição desfavorável são problemas observados. Uma cena inclui mergulhador, não é controle de ausência de peixe. A comparação com os 32 controlados (32/32 contorno lateral O/O) é descritiva: conjuntos não pareados, não aleatórios, não equivalentes em espécie, estágio ou condição.

## Quase duplicatas e conclusão

18 SHA distintos, nenhum coincidente com os 32 controlados. Funções Finder dHash/pHash, Hamming ≤6, todos os pares dentro de campo (153) e entre etapas (576) tanto em originais quanto em cópias de revisão: zero candidatos no limiar em qualquer método. Não prova inexistência de transformações, indivíduos ou fontes compartilhadas.

A auditoria confirma a necessidade de estados não observáveis/indeterminados e abstenção. Os rótulos comunitários ainda carecem de revisão independente; **0 imagens marcadas model_eligible**. A [testemunha de corte de arestas](NASO_FIELD_EDGE_CUT_PREFLIGHT.pt-BR.md) é viabilidade de metadados, não partição final. O suporte pode diminuir após revisão de direitos/qualidade/identidade e grupos. Não houve treino ou medição de acurácia.
