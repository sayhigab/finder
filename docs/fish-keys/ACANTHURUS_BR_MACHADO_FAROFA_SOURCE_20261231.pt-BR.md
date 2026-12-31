# Novas rotas de busca: Cagarras, FAROFA e fotografia de espécie fora do catálogo

31/12/2026 UTC. O gargalo de *A. bahianus* não deve ser mascarado com
fotos de outro gênero, nomes históricos do Caribe ou quadros repetidos de
um mesmo vídeo. Comparação autônoma entre busca direta por imagem de
artigo, dados científicos anotados por vídeo e portais de fotografias.

## 1. Imagem publicada em estudo de Cagarras

Machado et al. (2022), *Rocky reef fish biodiversity and conservation in a
Brazilian Hope Spot region*, [DOI 10.1590/1982-0224-2022-0032](https://doi.org/10.1590/1982-0224-2022-0032)
([SciELO](https://www.scielo.br/j/ni/a/VBVdTcpXXhtZKbSc3qnJkrK/?lang=en)).
Duas leituras documentais independentes (sem pixels ou resultados de outra
leitura) concordaram: Tabela 1 lista os três alvos em cinco áreas de estudo,
com censos visuais, vídeo rotativo e observação. Não fornece número de fotos
ou identificação por indivíduo. O texto associa *A. bahianus* e
*A. chirurgus* a um vídeo de março de 2019, Redonda, profundidade 8 m.
Figura 8A explicita *A. bahianus* próximo ao focal *Heniochus acuminatus*;
*chirurgus* não é individuado na legenda, *coeruleus* consta apenas na lista.
Figura 8B é uma foto de *H. acuminatus* de abril de 2022, crédito Augusto A.
Machado. Não é nova imagem de *Acanthurus*. Reobservação de fevereiro de 2022
também se refere ao peixe exótico, não aos alvos.

O [suplemento S1](https://www.ni.bio.br/content/v20n3/1982-0224-2022-0032/supplementary/1982-0224-ni-20-03-e220032-s1.pdf)
descreve o mesmo vídeo/ocasião e declara CC BY 4.0. O link direto do MP4
respondeu HTTP 200 com `text/html`, não um arquivo de vídeo verificado.
Nenhum vídeo foi adquirido e nenhuma independência de captura foi inferida.

O artigo é CC BY 4.0; seu [depósito de figuras Figshare](https://doi.org/10.6084/m9.figshare.21340630.v1)
confirma essa licença e contém 20 JPEGs, sem vídeo. A [Figura 8 original
publicada](https://minio.scielo.br/documentstore/1982-0224/VBVdTcpXXhtZKbSc3qnJkrK/b145100d4e00b6540ce343fc5ce1e34c1f9ccd38.jpg)
foi obtida diretamente: 1.039.487 bytes, 1820×675 RGB; MD5 coincide com a
ficha oficial Figshare. Atribuição aos autores, painel B especificado acima.
O painel A é um frame, não foto lateral controlada. Dois recortes de painel
sem redimensionamento, preservando letras impressas, foram reservados em
fila separada de desafio de desenvolvimento. Dois revisores cegos (sem
texto, rótulos ou resultado do modelo) concordaram:

- A: dois formatos de peixe distinguíveis, ambos aproximadamente 4% do
  quadro; baixo contraste e contorno incerto. Nenhum recorte focal elegível
  pelo piso fixo de 5%; não atribuir o contorno visual a uma espécie por score.
- B: um peixe focal, caixa-union com aproximadamente 42% da área e IoU
  0,989 entre as duas revisões. Letra fora do indivíduo. O gênero documental
  *Heniochus* não está entre os 127 candidatos do catálogo congelado;
  sua família Chaetodontidae está na lista de famílias documentais.

Comparação com 82 registros de mídia anteriores (165 pares incluindo o
par novo; dois hashes perceptuais independentes por par, limiar ≤6): zero
candidatos de duplicação exata ou perceptual. Isso não certifica independência
biológica ou exposição no pré-treino. Os dois painéis permanecem **fora** da
regra de galeria, treino, calibração e teste formal; galeria operacional
inalterada com 14 referências após o bloqueio de direitos. Nenhum foi
incorporado ao registro principal de 82 imagens.

### Desafio real, catálogo congelado e recuperação fechada

Sem ajustar prompts ou ampliar o catálogo após conhecer a espécie, dois
formatos fixos de nome de gênero, vista inteira do A (contexto sem alvo
inequívoco) e vista inteira + recorte predefinido do B. Para o mesmo par,
executamos DINOv2 e BioCLIP pelo cache filtrado de 14 referências. Todos os
resultados mantiveram abstenção, confiança e identificação nulas.

| Quadro | Contraste de catálogo: topo de nome isolado / com prefixo | Recuperação fechada DINOv2 / BioCLIP |
|---|---|---|
| A, contexto inteiro | *Mugil* / *Balistes* | *A. bahianus* / *A. bahianus* |
| B, inteiro | *Melichthys* / *Anisotremus* | comparação combinada abaixo |
| B, recorte | *Scarus* / *Holacanthus* | combinação de quadro + recorte: *A. coeruleus* / *A. bahianus* |

A concordância dos modelos no contexto A é uma **pista nominal**, não
prova de identidade de um peixe nem validação de espécie: há vários
animais e baixa resolução. Para B, a espécie da fonte é de gênero ausente
do catálogo e fora da galeria fechada. Todos os quatro tops de gênero são
de famílias distintas da família documental Chaetodontidae. A recuperação
fechada sugeriu duas espécies do gênero errado. Logo saída forçada seria
um erro, e concordância não é critério suficiente para eliminar consultas
sem focal. A abstenção explícita deve ser mantida; um único negativo não
mede sensibilidade ou especificidade. Sem treino, sem limiar escolhido,
sem acurácia de espécie, gênero ou família declarada.

## 2. FAROFA: annotations são promissoras, mas não são os vídeos

Salvetat et al. (2022), [DOI 10.1038/s41598-022-12409-9](https://pmc.ncbi.nlm.nih.gov/articles/PMC9130204/).
Três campanhas em Fernando de Noronha (2017, 2018, 2019); o artigo relata
49h51 de vídeo, quatro sistemas ópticos e anotação de espécies. Tabela 3
registra *A. coeruleus* TMaxN 8 em dois vídeos rebocados e um perfil vertical;
*A. chirurgus* TMaxN 21 em um vídeo de suporte do transdutor. *A. bahianus*
não aparece nessa tabela. TMaxN é uma soma de máximos por intervalo de
observação, não quantidade de fotografias. A discussão informa 11
indivíduos de *chirurgus* em um vídeo, enquanto a tabela informa TMaxN 21;
a relação entre as duas contagens não é reconciliada, e não as somamos. Os métodos não
confirmam identidade entre frames.

A declaração de disponibilidade especifica anotações, dados oceanográficos
e acústica degradada. O [registro DataCite/SEANOE 10.17882/76019](https://doi.org/10.17882/76019)
confirma CC BY 4.0 no dataset de observações; página do repositório retornou
503 na consulta direta, sem inventário disponível. Não atribuir licença das
anotações ao vídeo bruto nem presumir que ele esteja publicado. Uma segunda leitura documental independente confirmou tabela, divergência,
direitos e o HTTP 503, sem acessar pixels. Nenhum arquivo de vídeo ou
grupo adicional elegível foi confirmado. É pista
bibliográfica, não solução imediata do déficit B.

## 3. Portais e buscas pelo nome

A busca de mídia pelo nome popular/científico é útil para encontrar fontes,
mas procedimentos de autorização não podem ser substituídos pelo prestígio
institucional. Exemplos examinados sem baixar mídias restritas:

- [Portal de Zoologia de Pernambuco](https://www.portal.zoo.bio.br/media2477)
  e outros registros recentes de *bahianus* (incluindo mídia de cardume e
  juvenil) declaram CC BY-NC-SA por mídia, fora da política do piloto.
- [Project Noah, registro brasileiro de 2011](https://projectnoah.org/spotting/786908)
  não declara licença permissiva por foto; seus [termos](https://projectnoah.org/terms)
  limitam reutilização e alteração. Não adquirir para o corpus.
- [STRI, DFM 12810](https://biogeodb.stri.si.edu/bioinformatics/dfm/metas/view/12810)
  tem nome nominal *A. bahianus*, crédito e copyright individual, sem data
  de criação ou local de captura inequívocos; [termos](https://biogeodb.stri.si.edu/bioinformatics/dfm/pages/copy)
  não estabelecem permissão aberta para derivação. Não confundir foto
  institucional com CC0. [WoRMS, painel comparativo Bernal/Rocha](https://www.marinespecies.org/photogallery.php?album=698&pic=134846)
  declara CC BY-NC-SA 4.0.

**Decisão:** aquisição de figuras abertas com identificação focal é a rota
mais rápida para desenvolvimento com direitos claros; busca em acervos
abertos com dados por evento é potencialmente mais escalável, mas neste
caso trouxe anotações, não o original rotulado. Portais genéricos geram
pistas, frequentemente com licenças incompatíveis ou conceitos antigos.
Não ampliar a galeria de Acanthurus com os painéis acima e não fazer a
busca de espécie depender de novos e-mails. Priorizar novas capturas
focais abertas por fonte; conservar avaliação brasileira recente e manter
procedimento de revisão de qualidade antes de baixar originais.
