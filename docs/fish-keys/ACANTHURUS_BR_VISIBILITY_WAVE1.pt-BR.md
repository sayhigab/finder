# Acanthurus brasileiro — primeira observabilidade cega de campo

30/12/2026 UTC. **Estudo exploratório de nove fotos, não treino, validação ou teste independente de espécie.** Aplica a [aquisição prospectiva](ACANTHURUS_BR_ACQUISITION_PLAN.pt-BR.md) e o precedente [Naso](NASO_STAGE2_BLIND_VISIBILITY.pt-BR.md) apenas como método de verificação. Nenhum estado de espécie foi anotado; não foi feita identificação científica pelos leitores.

## Seleção e direitos

Antes de abrir qualquer pixel, consulta à API iNaturalist para cada nome/ID exato da [pré-triagem](ACANTHURUS_BR_METADATA_PREFLIGHT.pt-BR.md), Brasil 6878, research grade, não cativo, foto CC BY/CC0, data de observação até 31/12/2023. Foram retornadas 10 observações nominais *bahianus*, 14 *chirurgus*, 15 *coeruleus*. Seleção de três observações por táxon em ordem de ID crescente, primeira foto com código de licença permitido e atribuição em ordem de ID, observador distinto entre todos os selecionados; nenhuma substituição por qualidade posterior. Datas de observação 2006–2023. Nove candidatos com nove observadores indicados: não é prova de nove indivíduos ou eventos/locais/coortes independentes.

Conferência individual de código CC BY e atribuição no objeto de foto da API, nove JPEGs recuperados via tamanho original do domínio iNaturalist Open Data, HEAD e comprimento de arquivo verificados, total 8.212.427 bytes, nove hashes SHA-256 distintos. Veja [política de licença](https://help.inaturalist.org/en/support/solutions/articles/151000169918-can-i-use-the-photos-and-sounds-that-are-posted-on-inaturalist-) e [tamanhos](https://help.inaturalist.org/en/support/solutions/articles/151000233085-how-to-download-a-photo-from-inaturalist). A atribuição, URLs exatas, códigos de licença e mapeamento foram preservados privadamente. Cópias PNG com orientação EXIF aplicada e metadados removidos, nomes aleatórios, nenhum recorte ou alteração intencional de pixels. Nenhuma foto ou anotação individual é publicada. A identidade comunitária não é confirmação especializada.

Esta onda **não pode integrar teste independente futuro**. Excluir de qualquer holdout as observações vistas, grupos canônicos de captura e duplicatas; futuras avaliações devem usar outras coortes sem vínculos. Os nove também não são autorizados automaticamente para treino. A escolha de datas antigas preserva o reservatório recente 2024+ para eventual teste ainda não verificado; não elimina dependência por fotógrafo/sítio entre épocas.

## Duas leituras cegas

Leitor A e leitor B avaliaram visualmente cada arquivo separadamente, nomes aleatórios sem rótulo, origem, metadados ou anotação do outro leitor. Receberam campos e critérios de observabilidade, não tarefa de identificar taxon. A aquisição tinha contabilidade separada; nenhum leitor usou a associação de ID cego e espécie para a anotação. A leitura A foi congelada antes do retorno B. O = discernível na imagem, N = região ocultada, ausente do enquadramento ou não visível, I = indeterminado por ângulo/qualidade/foco; foco ambíguo sem peixe visualmente predominante recebe I para anatomia. Cor é aparente, não calibrada; contagem só O se todos os raios relevantes puderem ser separados, não pela mera presença da nadadeira. Leitores automatizados, não especialistas validadores de espécie.

| Campo | O A | O B | O/O | Acordo O/N/I |
|---|---:|---:|---:|---:|
| Contorno lateral inteiro | 3 | 4 | 3 | 8 |
| Padrão do flanco | 3 | 3 | 3 | 9 |
| Cor aparente do corpo | 5 | 6 | 5 | 8 |
| Margem posterior da caudal | 4 | 3 | 3 | 8 |
| Margem da dorsal | 3 | 5 | 3 | 7 |
| Margem da anal | 3 | 3 | 3 | 9 |
| Pedúnculo caudal | 4 | 4 | 4 | 9 |
| Contabilidade raios dorsal | 0 | 0 | 0 | 9 |
| Contabilidade raios anal | 0 | 0 | 0 | 9 |

Todos os nove parecem peixes vivos sob água, segundo ambos, sem prova independente de habitat selvagem. Seis têm um foco visual predominante para ambos, três são ambíguos. Dois boa qualidade por ambos, três limitada por ambos e quatro A inadequada/B limitada. Mesmo nas duas boas, raios dorsais e anais não puderam ser separados integralmente; sobreposição/retração da nadadeira impede a contagem. Acordo em I não significa que o atributo foi visto. Há discordâncias de margem dorsal, caudal, contorno e cor; preservadas sem relabelar. [Agregado integral](ACANTHURUS_BR_VISIBILITY_WAVE1_AGGREGATE.json) apresenta os marginais e todas as combinações observadas.

Problemas recorrentes: cardume misto/identidade focal indefinida, peixes menores cobrindo a cabeça e flanco do maior, forte desfoque/turbidez, ângulo oblíquo ou nadadeiras não completamente abertas. Assim o Finder precisará distinguir visibilidade da confiança no estado; não deve usar mera silhueta ou cor geral como prova de espécie, nem imputar raio não observável. O resultado não estima frequência populacional da qualidade, pois a seleção é pequena, histórica, não aleatória.

## Duplicação

Todas as 36 combinações internas de pares foram examinadas com os próprios algoritmos Finder dHash/pHash 64-bit em originais e cópias cegas, Hamming <=6: zero candidatos em ambos; mínimos 17 dHash / 22 pHash em ambas representações. Isso não prova ausência de recortes, identidade de indivíduo, campanha ou conteúdo compartilhado com bases externas. A auditoria de rótulo e agrupamento permanece pendente.

**Resultado:** 9 imagens analisadas qualitativamente, zero habilitadas para treino, teste ou inferência. A meta de 80% top-1 de espécie segue não medida. O primeiro resultado prático é que contagem merística exige outra modalidade: campos de contabilidade zerados na amostra; apenas três contornos laterais e três margens dorsais/caudais comuns a ambos os leitores, não estados taxonômicos confirmados.
