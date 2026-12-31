# Novo acervo fotográfico documentado: Estapé et al. (2025)

31/12/2026 UTC. A prioridade continua *Acanthurus* da costa brasileira.
Comparamos (i) buscar fotografias diretamente em sites de autores e museus,
(ii) buscar imagens em publicações científicas com suplemento de mídia
**licenciado pelo próprio autor**, e (iii) usar agregadores de espécimes.
A segunda via produziu três ativos reais de desenvolvimento desta vez;
a primeira serve para encontrar originais, a terceira para conferir
proveniência. Não alteramos classes, modalidade nem requisitos de teste.

## Proveniência verificável

Estape, C. J.; Morgan Estape, A.; Robertson, D. R.; Pena, E.; Dunlap-Smith,
A. G. (2025), *An update to the inventory of reef-fishes for Colombia's
Caribbean mainland coast with a catalog of photographic vouchers*,
Journal of the Ocean Science Foundation 43:45–66.
[Publicação original](https://oceansciencefoundation.org/josf43d.html),
[DOI do artigo](https://doi.org/10.5281/zenodo.16891444).
A equipe fez 204 mergulhos em 59 locais entre junho e setembro de 2023,
com 316 espécies documentadas; 170 mergulhos em Tayrona e arredores,
20/06 a 17/08. A biblioteca mencionada de 5.751 fotos não implica 5.751
originais permitidos para reuso; não copiamos o acervo externo.

O [registro específico do Suplemento 4](https://doi.org/10.5281/zenodo.16951568)
e os metadados [DataCite](https://api.datacite.org/dois/10.5281/zenodo.16951568)
concordaram em CC BY 4.0. O Zenodo declara um DOCX de 19.113.760 bytes;
a solicitação do arquivo recebeu HTTP 403, portanto não há cópia dele.
O [PDF institucional Smithsonian STRI](https://stri-sites.si.edu/docs/publications/pdfs/Estape_et_al_2025_Colombian_continental_coast_fishes.pdf)
reúne o artigo e suplementos, 52 páginas, e contém o Suplemento 4 na
página PDF 35, Prancha P1. Sua introdução atribui as fotografias a Allison
Morgan Estapé e Carlos J. Estapé (uma exceção de outra espécie), ambos
autores da publicação. Não atribuir a cada foto uma pessoa específica
quando o crédito é coletivo; a licença do suplemento é a evidência
aplicável, não uma suposta licença generalizada a todo o PDF ou galeria.

## Ativos realmente conservados

Foram decodificados os três objetos RGB da primeira linha da prancha
P1 (sem recorte, ampliação ou remoção da legenda) para PNG. A renderização
integral da página e os três objetos extraídos foram visualizados; ordem,
nomes e crédito coincidem. Os originais embutidos são JPEG2000; o
registro conserva o pin do contêiner PDF e os bytes PNG derivados,
não os apresenta como os arquivos da câmera. Todos rotulados Tayrona:

| Rótulo científico da fonte | Dimensões PNG | Observação visual limitada |
|---|---:|---|
| *A. chirurgus* | 407 × 271 | Focal lateral, barras escuras aparentes, bordas de nadadeiras azuis. |
| *A. coeruleus* | 407 × 272 | Focal lateral azul, pequena região clara no pedúnculo, outro peixe parcial no fundo. |
| *A. tractus* (controle) | 407 × 271 | Focal lateral castanho-acinzentado, margem caudal azul visível. |

Os três objetos incluem o nome impresso na própria imagem. Preservamos
as legendas para rastreabilidade e **excluímos todos do encoder, galeria,
treino e teste**: removê-las depois da observação não os tornaria cegos.
São referências documentais de campo para estudar visibilidade, não
três capturas independentes verificadas. Não atribuímos fase individual
apenas por cor, tamanho, espécie ou legenda geral da prancha. Não há
vínculo individual a voucher físico, data exata, mergulho ou fotógrafo
individual. O controle *tractus* não é *bahianus*; nenhuma foto brasileira
nova foi obtida nesta fonte.

O registro offline já implementado aceitou os três PNGs, seus hashes,
direitos e referência documental após conferir o formato e os bytes:
três `dev_visual_reviewed`, um rótulo de evento compartilhado, três
focais sem grupo de captura, nenhuma quarentena automática. A revisão
é declarada pelo agente, não por especialista independente. Banco
satélite privado, sem mesclar com os 85 anteriores ou alegar que são
únicos entre bancos. Ainda falta comparação de quase duplicatas entre
bancos e confirmação individual de eventos. [Agregado sem imagens](ACANTHURUS_COLOMBIA_PHOTOVOUCHERS_DEV_AGGREGATE.json).

## Duas referências complementares, separadas

- [Castro & Andrades, Anais da Semana de Biologia da UFES, vol. 7 (2026)](https://periodicos.ufes.br/sebivix/en/article/view/51609),
  [PDF p. 3, Figura 2C](https://periodicos.ufes.br/sebivix/en/article/download/51609/36174#page=3):
  mostra uma fotografia lateral nominal de *A. bahianus*, em painel de
  espécies encontradas no estudo de poças do Espírito Santo. Coletas
  11/2024–08/2025, captura por anestésico à base de cravo, identificação
  conforme Carvalho-Filho 2023, 1.263 indivíduos de 29 espécies no total.
  A figura credita três fotógrafos coletivamente e não vincula o quadro
  C a um voucher/data; o HTML declara copyright dos Anais, sem licença
  permissiva por imagem. Referência útil; nenhuma foto extraída/admitida.
- [Vignaud et al., Marine Biology (2025) 172:106](https://doi.org/10.1007/s00227-025-04658-9),
  [PDF p.4](https://orbi.uliege.be/bitstream/2268/332820/1/Vignaud%20et%20al%202025%20%28Mar%20Biol%29.pdf#page=4):
  mostra três fases de *A. chirurgus* em perfil com landmarks e escala,
  útil para investigar a mudança de forma durante ontogenia. O PDF traz
  licença exclusiva à Springer Nature, sem direitos permissivos confirmados
  para os painéis. Não extrair nem interpretar a escala como medida
  geral de espécie; procurar separadamente dados originais licenciados.

**Decisão:** perseguir suplementos de fotografia feitos pelos próprios
pesquisadores, com DOI e direitos explícitos, antes de baixar bases de
imagens sem origem por ativo (como WildFish, cujo card tem somente
imagem/rótulo e texto de README vazio na consulta). Fonte institucional/GBIF
alternativa para espécimes pode esclarecer identidade, não substitui
fotografia. Sem treino, sem mudança de piloto e sem validação de 80%.
