# Finder — preparação científica para identificação de peixes

**Documento preliminar: nenhuma família, espécie, área ou modalidade de imagem foi escolhida definitivamente.** O passo anterior ao aprendizado de máquina é o recorte de interesse definido em conjunto com o responsável biológico. Última revisão bibliográfica: 25/12/2026.

**Atualização de 26/12/2026:** o levantamento começa pelas [chaves dicotômicas taxonômicas](FISH_DICHOTOMOUS_KEYS.pt-BR.md), independentemente de região. As comparações regionais abaixo ficam preservadas como hipóteses anteriores de viabilidade, não como limites do produto nem da pesquisa. O grupo biológico continua a definir.

## 1. Fontes e função de cada uma

- [Eschmeyer's Catalog of Fishes, California Academy of Sciences](https://www.calacademy.org/scientists/projects/catalog-of-fishes/): nomes válidos, autoria, sinonímia e bibliografia sistemática. Usar como referência nomenclatural com data/versão da consulta.
- [WoRMS](https://marinespecies.org/about.php): nomes aceitos, sinônimos e identificadores taxonômicos para organismos marinhos. Conferir divergências com Catalog of Fishes; uma ocorrência não confirma espécie.
- [FishBase — MORPHOLOGY](https://www.fishbase.se/manual/english/FishBaseThe_MORPHOLOGY_Table.htm): distinguir caracteres descritivos, medidas corporais e contagens. É uma fonte inicial para encontrar descrições e referências, não substitui revisão taxonômica e validação de especialista.
- [Ribeiro et al., 2019, checklist da Ilha de Santa Catarina](https://www.biotaneotropica.org.br/BN/article/view/1652): lista regional costeira; Sciaenidae, Carangidae e Engraulidae são famílias particularmente diversas nesse levantamento. Não equivale à lista de todo o Brasil nem banco de imagens de treino.
- [Acervo ictiológico CIE/M, NEMAR-UFSC](https://vitrine.sites.ufsc.br/colecao/cie-m/): exemplares estuarinos e marinhos de SC com proveniência de coleção. A existência do acervo não implica acesso a imagens, nem permissão de reutilização; futuro contato exige autorização.
- [Levantamento de rios costeiros catarinenses, Check List](https://www.biotaxa.org/cl/article/view/11.5.1781): alternativa para recorte continental, com destaque para Characidae e Loricariidae. Conferir nomenclatura atual; ocorrência histórica não é rótulo confiável de imagem.
- [FAO, guia do Atlântico Centro-Ocidental, vol. 2](https://www.fao.org/4/y4161e/y4161e00.htm) e [vol. 3](https://www.fao.org/4/y4162e/y4162e00.htm): referência de método, glossário de caracteres, diagnósticos e chaves. Área FAO 31 não cobre a costa de Santa Catarina: buscar literatura regional e revisões por grupo antes de transformar diagnóstico em regra. Não copiar chaves ou ilustrações protegidas.
- [Menezes et al. 2015, revisão de Mugil](https://doi.org/10.11646/zootaxa.3918.1.1): integrou morfologia, dados cromossômicos e moleculares, corrigindo identificações e distribuição. Exemplo de por que um grupo pequeno de espécies não é necessariamente fácil de reconhecer visualmente.

## 2. O significado de reconhecer uma espécie

Separar quatro níveis de evidência, sem presumir que um caráter está ausente apenas porque não aparece na imagem:

| Grupo de caracteres | Exemplos de informação a investigar | Limite operacional |
| --- | --- | --- |
| Externo descritivo | Silhueta, forma da caudal, posição da boca, padrão de manchas, presença de barbilhões | Orientação, reflexos, idade, sexo, estado de conservação e oclusões tornam aparência variável. |
| Merístico | Raios e espinhos de nadadeiras, escamas em séries, outras contagens diagnósticas | Pode exigir nadadeiras abertas, macrofotografia, ângulo correto, contagem manual ou radiografia; não estimar de modo fictício. |
| Morfométrico | Proporções entre pontos anatômicos, comprimento padrão/total, comprimento da cabeça | Perspectiva e curvatura distorcem medidas. Medição absoluta exige escala e pose; pontos ocultos não podem ser medidos. |
| Interno ou molecular | Otólitos, estruturas internas, DNA e caracteres não visualizáveis | Não inferir a partir de foto comum. Preferir gênero/família ou abster quando o diagnóstico depender disso. |

Estas são categorias gerais de caracteres, não uma chave diagnóstica para uma família em particular. Cada caráter do futuro escopo deve ter fonte bibliográfica precisa, definição operacional, variação intraespecífica, contraste com espécies semelhantes e indicação de como pode ser observado. A matriz taxonômica terá estados presente, ausente, não observável e desconhecido, evitando usar ausência de evidência como evidência de ausência.

## 3. Recortes para deliberar

| Alternativa preliminar | Por que estudar | Risco |
| --- | --- | --- |
| Peixes marinhos costeiros/estuarinos de SC: uma família, por exemplo Carangidae ou Sciaenidae | Ocorrência regional documentada, interesse em identificação de campo; literatura de ictiologia catarinense. | Muitas espécies semelhantes; identificar caracteres e verificar dados por espécie antes de escolher. |
| Peixes de água doce de uma bacia costeira catarinense: uma família ou gênero | Delimitação biogeográfica controlável e literatura de riachos da Mata Atlântica. | Taxonomia e endemismos complexos; a foto pode não mostrar os caracteres necessários. |
| Gênero Mugil (tainhas/paratis) | Grupo de especial interesse costeiro e literatura taxonômica específica. | Revisão integrada indica complexidade e risco de confusão com espécies próximas; não escolher só porque há poucas espécies. |

A orientação atual é **estudar as chaves disponíveis, sem fronteira geográfica obrigatória, e selecionar uma única família ou gênero com caracteres verificáveis**. A decisão final pertence ao responsável biológico. Não há contagem confirmada de dados treináveis por grupo neste documento.

## 4. Dados possíveis, ainda não selecionados

- [Fish-Vista, artigo CVPR 2025](https://openaccess.thecvf.com/content/CVPR2025/html/Mehrab_Fish-Vista_A_Multi-Purpose_Dataset_for_Understanding_and_Identification_of_Traits_CVPR_2025_paper.html) e [dataset card](https://huggingface.co/datasets/imageomics/fish-vista): cerca de 60 mil imagens de peixes de coleções, 1.900 espécies no conjunto geral, subconjunto de classificação ~48 mil/419 espécies; anotação de nove regiões externas em 2.427 imagens. Excelente referência metodológica para separar identificação e caracteres. Conjunto global CC BY-NC 4.0 com licenças por imagem distintas, inclusive ND; não incorporar seus derivados ao produto open-source sem revisão de direitos. Acervo de espécimes preservados não simula automaticamente fotografia de animal vivo.
- [Fish-AIR](https://fishair.org/data.html), [acesso e licenças](https://fishair.org/access.html): origem com metadados de proveniência dos objetos; consultar licença de cada registro original e não confundir múltiplos recortes com indivíduos independentes.
- [FathomNet](https://registry.opendata.aws/fathomnet/): candidato para fotos subaquáticas independentes; conferir nível taxonômico de cada anotação, licença de imagem e de anotação, local/campanha, e cobertura real do recorte. Nem todo objeto anotado está no nível espécie.
- [Fishnet Open Images, The Nature Conservancy](https://www.fishnet.ai/download): imagens de pescarias com licença declarada CC BY-SA 4.0, contexto de captura e rótulos a verificar por classe. Não presumir a presença das espécies brasileiras. Não é o mesmo conjunto que outros trabalhos chamados FishNet.

Nenhum arquivo de imagem foi baixado, nem foi feito treinamento. A existência de uma fonte não prova que possamos obter amostras independentes/licenciadas e verificadas das espécies que vierem a ser escolhidas.

## 5. Ordem das decisões e porta de entrada para ML

1. Levantamento das chaves independentemente da região, cobertura taxonômica e objetivo prático (exemplares de laboratório, foto de campo em mão, subaquática etc.).
2. Família/gênero e lista limitada de espécies-alvo plus espécies próximas que confundem a identificação. Consultar literatura diagnóstica e sinonímia; rever com estudante/especialista.
3. Matriz de caracteres com rastreabilidade, modalidade de observação, qualidade e possibilidade de conflito. Definir claramente quando a identificação ao nível espécie é impossível por foto.
4. Confrontar a matriz com dados realmente disponíveis e autorizados, com rótulos no nível taxonômico exato e identificação de exemplar/observação. Não coletar exemplares novos como requisito sem autorização apropriada.
5. Acordar protocolo de treino, validação independente por exemplar/evento/local/fonte, teste de espécies desconhecidas e imagens ruins; avaliar top-1, macro por espécie, cobertura, abstenção e falsa aceitação. Meta proposta mínima de 80% top-1 externo, não treino ou top-3; definir suporte e risco com o responsável antes de medir.
6. Somente depois da aprovação, construir motor próprio que detecta/mede caracteres observáveis, propõe candidato e explicita evidências ou a impossibilidade de decidir. Comparar um baseline por imagem ao caminho guiado por caracteres; não afirmar que uma pontuação neural é diagnóstico científico.

O objetivo é um identificador auditável que explique **por que** uma espécie é uma hipótese plausível e o que falta para confirmá-la, sem fingir que uma foto contém todos os dados de uma chave.
