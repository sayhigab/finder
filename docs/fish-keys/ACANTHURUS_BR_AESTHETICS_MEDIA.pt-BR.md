# Langlois et al. 2022: procedência de imagens usadas para avaliar estética de peixes

**30/12/2026 UTC, duas leituras independentes do artigo e dos suplementos de metadados.** Langlois et al., *The aesthetic value of reef fishes is globally mismatched to their conservation priorities*, PLOS Biology 20(6): e3001640, [DOI](https://doi.org/10.1371/journal.pbio.3001640). Artigo CC BY, publicado em 07/06/2022. O objetivo é estimar valor estético, não validar identificação de espécie. A disponibilidade de dados distingue os endereços do material original e a eventual obtenção de fotografias livres de copyright mediante solicitação. Não contatar autor nem presumir direito de reutilização.

## Metadados auditados

- [S4 Data](https://doi.org/10.1371/journal.pbio.3001640.s005): XLSX de 232.778 bytes, SHA-256 `f098242928ac738e0b245ecdaef1e8275fb5698bb3b2922deb1aedbf55e26c05`, duas colunas (nome de arquivo e fonte), 4.881 linhas de dados, 4.689 strings de fonte distintas; não equivale a 4.689 imagens. Há 4.722 linhas com endereço HTTP(S) explícito e 4.683 dessas strings únicas; 143 linhas indicam endereço indisponível, 12 coleção pessoal, três entradas de texto data: (não decodificadas) e uma referência sem esquema. Nenhuma mídia embutida como arquivo no XLSX.
- [S1 Data](https://doi.org/10.1371/journal.pbio.3001640.s002): XLSX de 81.876 bytes, SHA-256 `7355d93535c2d2ba1fbb93201e342173e67a0c851a9deacc4bfff03cc4d47645`. O título identifica direitos de imagem das figuras, não dos 4.881 originais. Não encontramos menção literal aos cinco táxons fixados no conteúdo do suplemento. Não extrapolar permissões das figuras para o conjunto. Nenhuma imagem, pacote fotográfico ou URL de arquivo de imagem foi requisitada; apenas artigo, metadados e páginas de origem textuais.

| Táxon | Referências nominais no S4 | Origem declarada |
|---|---:|---|
| *A. bahianus* | 1 | FishBase, upload de usuário |
| *A. chirurgus* | 1 | domínio bossen.ch |
| *A. coeruleus* | 3 | domínio Wix, FishBase, Wikimedia Commons |
| *A. tractus* | 0 | — |
| *A. monroviae* | 0 | — |

As cinco referências têm URLs distintas no S4; nenhuma representa prova de exemplar independente. Não há data, país, observação, campanha, voucher ou licença individual nas duas colunas. Rótulo A/J no nome de arquivo não comprova estágio sem dados de origem. O FishBase de *bahianus* tem um endereço histórico que não corresponde exatamente a arquivo no índice atual. O *coeruleus* juvenil do FishBase coincide com arquivo listado na galeria atual, ficha individual referente ao México, data em branco e direitos não comerciais; não incluir. Os domínios bossen.ch e Wix são referências diretas de mídia, sem página de origem inequívoca com licença confirmada na consulta textual. Não abrir a fotografia para tentar inferir identificação ou origem.

### Commons versus STRI

A [ficha Commons de *A. coeruleus*](https://commons.wikimedia.org/wiki/File:Acanthurus_coeruleus_SI.jpg) declara Curaçao, data desconhecida, crédito Smithsonian e um rótulo de domínio público dos EUA. A fonte apontada é a [galeria STRI](https://biogeodb.stri.si.edu/caribbean/en/gallery/specie/4243). Duas consultas independentes encontraram 15 fichas individuais acessíveis, todas com direitos reservados e pedido de autorização; duas têm o mesmo local e crédito que a ficha Commons. Sem identificador original inequívoco que vincule qual delas ao arquivo Commons, não provar a correspondência por crédito/local. Há conflito potencial de proveniência/direitos que impede promoção, além de local não BR e captura não confirmada. Não usar datas EXIF ou upload como captura verificada. A licença do artigo não resolve direitos de terceiros.

## Efeito sobre caracteres do Finder

Nos Métodos, os autores descrevem remoção do fundo, orientação horizontal, seleção individual e correção de saturação (sobretudo azuis e verdes) e luminosidade quando necessário; a análise utiliza versões padronizadas. Isso é adequado ao objetivo estético, mas pode alterar a evidência de caracteres de coloração, bordas, proporções e contexto de um peixe. Não tratar as imagens processadas como fotos originais independentes nem verdade de rótulo visual, e não misturá-las ao holdout. Os cinco endereços são pistas históricas (publicação de 2022, anterior ao corte 2024), não corpus novo; fontes FishBase/Commons já conhecidas são espelhos ou registros sem direitos suficientemente confirmados.

**Zero novas inclusões elegíveis, zero capturas independentes demonstradas.** Não extrair rótulos visuais da manipulação de cor, não estimar acurácia. As duas leituras coincidiram nos cinco registros, origem, falta de evidência individual e direitos reservados nas fichas STRI.
