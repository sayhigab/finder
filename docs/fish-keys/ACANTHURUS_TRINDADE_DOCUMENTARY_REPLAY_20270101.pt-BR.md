# Trindade: dois registros documentais reencontrados, não duas novas fotos

O [levantamento anterior](ACANTHURUS_BR_FIELD_SOURCE_AUDIT.pt-BR.md)
identificou dois painéis no suplemento de Pinheiro et al. 2015, mas
não extraiu os pixels naquela auditoria. Havia três caminhos: procurar
uma cópia do acervo institucional SADUNESP/ZUEC (vínculo potencial a
exemplares, mas os três Acanthurus da tabela de Souza et al. 2018
[doi:10.1590/1676-0611-BN-2017-0380](https://www.scielo.br/j/bn/a/whtyTLqzLLyXJ5kFvRW6Cmv/?lang=en)
têm registros UND/VIS/LIT, sem indicação PHO nem número de voucher
individual); buscar imagens avulsas, com identidade e licença incertas;
ou verificar o suplemento original com autoria e licença da editora.
Optamos pela terceira rota: recuperação auditável, sem contato externo.
A licença não se estende automaticamente às fotos inéditas do acervo.

Fonte: [Pinheiro et al., 2015](https://doi.org/10.1371/journal.pone.0118180),
[S1](https://doi.org/10.1371/journal.pone.0118180.s001), PDF do
publicador, SHA-256 `31ba6266731f6bfefa48f4aa7ccef1776903cb5a7c47d22817a3038a69729a51`,
38 páginas verificadas via PyMuPDF. A página 32, figuras S.90 e S.91,
atribui ambas as fotografias a H.T. Pinheiro (coautor). A [política PLOS](https://journals.plos.org/plosone/s/licenses-and-copyright)
especifica CC BY 4.0; [termos da editora](https://plos.org/terms-of-use/)
abrangem materiais acompanhantes salvo indicação contrária. Não
identificamos exceção nesses painéis. Isso permite uso do material
publicado com crédito, não certifica captura individual, nem licença de
todos os arquivos não publicados. Mantivemos a atribuição e os bytes
nativos, sem redistribuir as imagens no Git.

Os dois objetos DCT incorporados usam Adobe RGB (1998), não são
originais da câmera. Extração direta, conversão RGB pelo PyMuPDF e
comparação da colocação renderizada a 300 dpi (diferenças médias internas
3,1214 e 0,7409 níveis RGB de 255; não igualdade pixel a pixel).
Duas leituras cegas independentes confirmaram um focal completo em cada
foto, sem marcadores, com contorno de cauda aparentemente enquadrado.
T: 472×287, pose lateral, bordas parcialmente confundidas com substrato.
U: 472×308, pose lateral ou levemente oblíqua, iluminação azul e
contraste baixo. IoU das caixas 0,9793 e 0,9856. Não houve identificação
taxonômica pelos leitores.

## Resultado da deduplicação

Os dois JPEGs são **exatamente** os bytes de dois registros já no
banco 16, com página, rótulo nominal, hash documental, direitos e
ausência de voucher/capture group correspondentes. Nenhum dos dois
faz parte das 14 referências da galeria. Assim, zero novos registros.
Comparação com 82 registros decodificáveis e cinco contextos NOAA:
cada foto teve apenas o candidato correspondente à sua própria cópia
já arquivada; zero candidatos nos cinco NOAA e entre T e U. Um ativo
em hold não foi decodificado; dois ativos permitidos não decodificáveis
não entraram na comparação de hashes transformados. Sem geometria
confirmatória nem prova de independência. A publicação tem os dois
rótulos documentais (*A. bahianus* e *A. coeruleus*), mesma localidade
e fotógrafo, sem data por foto ou vínculo explícito com os vouchers.
Não promover ao modelo ou ao teste.

Duas reproduções byte-idênticas:
[agregado](ACANTHURUS_TRINDADE_DOCUMENTARY_DEV_AGGREGATE.json)
SHA `ac1d8591e59fe554590738ce59a244c2262a3c0beb066cd085782e387ce8c947`.

## Novo recorte visual: contraste e flanco

As mesmas duas fotos foram submetidas a uma segunda leitura cega
independente de região de flanco, com plano fixado, sem escolher pela
resposta de método. Em U ambos registraram incerteza (baixo contraste);
nenhum método recebeu seu recorte. Em T ambos marcaram uma região ampla
interna sem três bandas escuras discerníveis; interseção 66×33 pixels
(supera o piso 64×32), ambos reconfirmaram o estado nessa interseção.
O método fixo original e os métodos de [inclinação](ACANTHURUS_FLANK_ORIENTATION_20270101.pt-BR.md)
não produziram pista positiva na região T nem em suas cinco variantes
técnicas. Não conta como cinco negativos independentes; não é ausência
biológica nem dado novo de validação. O agregado reproduz a abstenção:
[flanco](ACANTHURUS_TRINDADE_FLANK_DEV_AGGREGATE.json)
SHA `244d37c1911e5903934434d994f1e4f3ef803d252b053bf8cebcb6e4f2633460`.

**Decisão:** manter as duas fotos como documentação já catalogada;
nenhuma alteração dos bancos, caixas, limiares ou treino. Não ampliar
uma contagem com espelhos/cópias exatas. A ferramenta existente
`source_photo_provenance_leads.compare`, reproduzida com as duas propostas
e o banco16, sinalizou 2/2 páginas documentais já conhecidas, sem afirmar
identidade até verificar bytes. Usar esse preflight antes de baixar;
normalizar DOI e variantes de links da editora em etapa futura, sem
tratar o DOI de um documento inteiro como equivalência de todas as fotos.

## Reprodução

O ZIP privado contém o PDF pinado, os streams extraídos, as conversões,
o recorte e as declarações cegas; use os três ZIPs do banco16 e os
arquivos NOAA verificados em replays anteriores.

```sh
PYTHONPATH=src:. python -m experiments.acanthurus_trindade_documentary_replay \
  /privado/trindade /privado/bank16 /privado/noaa-pr2010/blind \
  /privado/noaa-flickr d1efce05bd8ac76ae12cd63b4cc4653e8a8b3b8818d3cc510bb6c4ab49af4cb3
PYTHONPATH=src:. python -m experiments.acanthurus_trindade_flank_replay /privado/trindade
```
