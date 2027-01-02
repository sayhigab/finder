# Acanthurus brasileiro — ponte entre caracteres e observabilidade

30/12/2026 UTC. **Matriz de cobertura documental e pré-requisitos de anotação, não uma chave, um classificador ou um conjunto de treino.** Cruza os fatos publicados em [KEY1091](reports/KEY-1091.pt-BR.md), já submetidos à [dupla leitura](reviews/KEY-1091.pt-BR.md), com os campos de observabilidade da [primeira onda cega](ACANTHURUS_BR_VISIBILITY_WAVE1.pt-BR.md). Não equivale a reler as publicações originais ou extrair novos fatos. O [JSON](ACANTHURUS_BR_CHARACTER_COVERAGE.json) fixa os hashes dos dois insumos, todos os 36 identificadores distintos de caráter, as modalidades, os pré-requisitos e as contagens. Nenhum estado individual foi anotado nem os rótulos nominais foram revelados aos leitores.

## 1. Cobertura da evidência existente

Cada linha abaixo é um fato da literatura, não uma variável independente, um espécime ou um voto. Várias linhas podem descrever o mesmo caráter em fontes ou fases distintas; inclusive as descrições históricas compatíveis que estão no arquivo principal mantêm seu escopo original. Os dados históricos segregados não são usados. As 24 linhas suplementares sem elegibilidade para inferência individual (11 morfometria/anatomia, 10 citogenética, 3 anomalia) também estão fora da matriz.

| Táxon | Papel | Fatos / caracteres distintos | Região correlata O/O em alguma foto da onda | Pré-requisito de contagem O/O = 0 | Sem campo específico observado / exame diferente |
|---|---|---:|---:|---:|---:|
| *A. bahianus* | alvo | 2 / 2 | 2 | 0 | 0 |
| *A. chirurgus* | alvo | 17 / 16 | 4 | 4 | 9 |
| *A. coeruleus* | alvo | 25 / 18 | 4 | 10 | 11 |
| *A. tractus* | controle | 30 / 23 | 7 | 8 | 15 |
| *A. monroviae* | controle | 0 / 0 | 0 | 0 | 0 |
| Total | | 74 | 17 | 22 | 35 |

As colunas de cobertura são contagens de **linhas** com um pré-requisito regional mapeado na amostra global de nove fotos, não cobertura por espécie. Por exemplo, os dois registros de *bahianus* são de cor de margem da caudal e dorsal, para as quais houve três fotos O/O cada em toda a onda. Não sabemos se são as mesmas fotos, nem atribuímos nenhuma delas ao táxon. Não multiplicar, somar ou tomar o mínimo dessas contagens como número de imagens diagnosticáveis. Zero de *monroviae* aqui é lacuna da fonte, não inexistência de caracteres ou ausência geográfica.

### Caracteres prioritários a examinar sem imputar estados

| Campo de visibilidade | O/O em nove | Evidência textual que poderá ser cotejada *se houver estado válido* |
|---|---:|---|
| Margem posterior da caudal | 3 | Pigmento de margem descrito para *bahianus*, *tractus* e *chirurgus* |
| Margem da dorsal | 3 | Pigmento de margem descrito para *bahianus* e *tractus* |
| Padrão do flanco | 3 | Barras verticais de *chirurgus* e *tractus*; padrão longitudinal na descrição de *coeruleus* |
| Cor aparente | 5 | Estados cromáticos de *coeruleus* dependentes de estágio; descrição de *tractus* |
| Contorno lateral | 3 | Perfil corporal descrito de *coeruleus* |
| Pedúnculo | 4 | Cor peduncular de *chirurgus*; região próxima à base da caudal de *tractus*, sem garantir que a base foi vista |
| Margem anal | 3 | Pigmento de margem de *tractus* |
| Contabilidade dorsal / anal | 0 / 0 | Espinhos e raios moles, separados, conforme definições e fontes |

A visibilidade de uma região não garante que seja possível julgar pigmento, resolução, estado ou ausência. Em especial, borda posterior não equivale à abertura completa da cauda ou concavidade; margem dorsal não equivale à superfície inteira da dorsal; pedúnculo discernível não prova legibilidade da base caudal ou do espinho; contabilidade de raios não distingue por si espinhos e raios moles. Os campos sem anotação direta (caudal inteira estendida, superfície peitoral e dorsal, macros, medidas calibradas e exames) ficam com **null** na matriz, não zero observado. Nenhum dado interno ou contextual passa para foto comum.

## 2. Contrato prospectivo de anotação

Antes de disponibilizar dados para um modelo de atributos, separar três coisas:

1. **Foco e condição:** indivíduo focal inequívoco; modalidade, pose, oclusão, iluminação, resolução e nadadeira estendida. Foco ambíguo bloqueia anotação anatômica individual. Vista lateral insuficiente não permite proporção. Campo não anotado, não visível e indeterminado são distintos.
2. **Visibilidade por região e por caráter:** usar O/N/I como no estudo, e deixar o estado nulo em N/I. O é só permissão para avaliar o estado. Para pigmento, preservar cor aparente, iluminação e estágio documentado separadamente; para barras, exigir flanco suficiente e contraste para julgar ausência; para contagem, exigir todos os elementos resolvíveis, distinguir modalidade e tipo de raio. Para forma, delimitar contorno completo e extensão. Nunca completar número a partir do nome da espécie.
3. **Estado observado (futura leitura independente):** valor e operador/unidade definidos pelo caráter, descrição explícita da evidência e fatores de incerteza, leitor/versão e referência de região por indivíduo. Um estado explicitamente ausente exige visibilidade e confirmação, não mera falta de registro. Discordâncias permanecem sem estado consolidado até resolução, sem voto da etiqueta do táxon. Identificação especializada e vínculo com o espécime/evento entram em uma tabela separada; o rótulo não preenche atributos. Nenhum estado é derivado retrospectivamente das nove fotos.

Regiões devem poder ser revisitadas pelo revisor sem metadados de taxonomia; usar identificador cego para o indivíduo, não um identificador de espécie. Manter estados de adultos/juvenis, desvio após deformidade, estado cromático e ambiente como escopos documentados, não regras de exclusão. A arquitetura de inferência só poderá usar o estado confirmado com método compatível, fonte exata e escopo adequado; faltas e conflitos devem reduzir a informação disponível, jamais criar evidência contrária. O contrato não define pesos, limiares, predições ou probabilidades.

## 3. Consequência prática para aquisição

Priorizar fotografias controladas laterais com cauda e dorsal inteiras, pigmento preservado, repetição de vista por indivíduo e escala/marcos documentados; região e resolução específicas para merística quando necessária. Para o campo, vídeo original pode ajudar a resolver oclusão, mas frames do mesmo evento não são independentes e a identidade focal precisa persistir. O estudo de nove imagens não demonstra que as margens sejam suficientes para separar as três espécies nem que o controle *tractus* seja resolvido pela fotografia. A falta de perfil moderno estruturado de *monroviae* permanece uma lacuna de documentação, que não impede tratar o controle como desconhecido.

**Estado:** 74 linhas documentais mapeadas, 24 contextualizadas explicitamente excluídas, zero estados individuais de atributos, zero imagens habilitadas, zero treinamento, acurácia não medida. O [plano de aquisição](ACANTHURUS_BR_ACQUISITION_PLAN.pt-BR.md) mantém seus pisos e holdout intactos.

Em 02/01/2027, a [triagem de legibilidade do espinho peduncular](ACANTHURUS_PEDUNCLE_VISIBILITY_20270102.pt-BR.md) revisitou as 14 referências filtradas do bank16 em 224, 448 e nativo. O único leitor sequencial declarou a região visível em 14/14 focos nativos, mas aparência de estrutura estreita discernível em apenas 7/14. Não são estados anatômicos confirmados, nem rótulos elegíveis. O recorte de pedúnculo não substitui localização e revisão específica do espinho.
