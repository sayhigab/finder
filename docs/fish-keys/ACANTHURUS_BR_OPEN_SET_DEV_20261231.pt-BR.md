# Um vizinho visual não prova que o peixe pertence ao gênero

31/12/2026 UTC. Desafio privado de desenvolvimento, não benchmark
independente. Um buscador com galeria formada exclusivamente por
*Acanthurus* sempre poderá encontrar um *Acanthurus* parecido, mesmo
quando a foto pertence a outro gênero. Abstenção continua obrigatória.
Nenhuma imagem deste desafio é referência, treino, calibração ou teste.

## Três caminhos comparados

1. **Buscar vizinhos somente na galeria atual:** barato com cache, mas
   incapaz de representar gêneros ausentes. Conservamos a galeria congelada
   de 15 referências (4 B, 5 C, 4 D e 2 *A. tractus*).
2. **Contrastar nomes científicos de vários gêneros com o encoder de texto
   BioCLIP já instalado:** oferece contraste real sem novas fotos de treino,
   sem baixar pesos ou mudar o escopo do piloto. É uma lista finita; não dá
   rejeição de desconhecidos nem confiança calibrada.
3. **Ampliar referências de outros gêneros e calibrar rejeição por rank:**
   objetivo futuro cientificamente mais forte, mas exige positivos e
   negativos representativos, rótulos e eventos independentes congelados. Não
   inventamos limiar a partir de cinco fotos de desenvolvimento.

## Aquisição e qualidade antes das pontuações

Planejados *Abudefduf saxatilis*, *Chaetodon striatus* e *Sparisoma
axillare*, como contrastes costeiros, sem substituir o piloto. API pública
[iNaturalist v1](https://www.inaturalist.org/api), parâmetros
`place_id=6878`, `quality_grade=research`, `captive=false`,
`photo_license=cc0,cc-by`, até 50 registros por espécie mais recentes por
data. Resultados totais 137, 28 e 17, respectivamente. Seleção fixa antes
de pixels: nome e táxon comunitário exatos, dois acordos e nenhum desacordo,
CC BY por foto com crédito explícito, original mínimo 800 px no menor lado,
crédito e observador não repetidos na coleção/seleção. Ordem decrescente de
data/ID, primeira foto elegível por ID crescente. Duas origens por espécie
quando disponíveis. Obtivemos duas fotos por gênero primeiro e segundo,
nenhuma terceira. Rótulo comunitário não é identificação de especialista.

Duas revisões cegas e concordantes: 0/4 com focal utilizável. Cardume,
refração de superfície, sujeito pequeno ou mais de um peixe. Uma delas é
contexto de cardume; três têm modalidade de câmera incerta. Não promovemos
as quatro a recortes de peixe; apenas consultas de quadro inteiro para
robustez a contexto. Busca adicional por tag `scuba diving` encontrou
3/4/1 observações respectivamente; todos créditos coincidiram com o banco
ou seleção. Não foi usada como nova origem independente.

Como alternativa de fonte institucional, antes de qualquer pontuação
adquirimos [NOAA Coral Kingdom reef1572](https://www.flickr.com/photos/noaaphotolib/9730772233/),
*Abudefduf saxatilis*, Mar do Caribe (não amostra brasileira), com crédito
Dr. Dwayne Meadows, NOAA/NMFS/OPR, CC BY 2.0 conferida no link da fonte e
[cópia revisada](https://commons.wikimedia.org/wiki/File:Abudefduf_saxatilis_-_Reef1572.jpg)
com dimensão 2938 × 2056, tamanho e SHA1 verificados. Os dois leitores
aprovaram o indivíduo único lateral. Caixa focal união de duas leituras;
sem escolha segundo a saída dos modelos. Não certifica identidade
independente ou ausência de exposição no pré-treino.

Triagem digital: 61 originais anteriores (59 decodificáveis; 2 formatos
excluídos), cinco novos, 305 pares novos×anteriores/novos×novos,
610 verificações dHash/pHash, distância ≤6. Zero pares candidatos ou
hashes exatos repetidos. A triagem não prova independência biológica.
Registro privado ampliado a 66 originais, sem entrada de nenhum dos cinco
na galeria; cache reconstruído com as mesmas 15 linhas e vetores idênticos.

## Resultado do desafio de recuperação fechada

Cada consulta usou os dois encoders CPU pinados, cache e o mesmo conjunto de
referências. Em cinco quadros inteiros e uma consulta adicional com foco,
os dois encoders apontaram um *Acanthurus* como primeiro vizinho nominal
em todas as seis execuções. Top nominal diferente entre os encoders em
6/6. Todas retornaram `status=abstain`, sem gênero ou espécie sustentada,
sem identificação nem confiança; nenhum dos rótulos de consulta pertence
à galeria. A foto focal de fonte institucional também recebe um vizinho
*Acanthurus* se for comparada apenas àquela galeria. Discordância não é
um detector calibrado de desconhecidos e coincidência não confirmaria
identificação. As fotos contextuais não provam identidade individual.

## Contraste nominal textual fixo (BioCLIP)

Conjunto finito congelado antes dessa pontuação: `Abudefduf`, `Acanthurus`,
`Chaetodon`, `Haemulon`, `Halichoeres`, `Mugil`, `Naso`, `Scarus`,
`Sparisoma`, `Stegastes`. São dez candidatos, não a taxonomia completa;
*Sparisoma* não tem consulta positiva. Dois formatos fixos, nome do gênero
sozinho e `a photo of {genus}`. O
[BioCLIP original](https://github.com/Imageomics/bioclip) combina imagem e
texto; este experimento é contraste personalizado, não o classificador
oficial TreeOfLife. Usamos o mesmo checkpoint BioCLIP local pinado utilizado
no Finder, execução offline CPU, tokenizer BPE local 77 tokens, imagem e
texto L2 normalizados e cosseno. Sem softmax, sem limiar, sem publicar
scores individuais, sem ajuste de prompts, sem usar rótulos como entrada.
Nas 15 referências existentes via cache verificado, comparamos quadro inteiro
e crop; nas quatro contextuais apenas quadro inteiro, na focal NOAA ambas
as vistas separadas. Não são exemplos prospectivos independentes.

| Conjunto / vista | Total | Nome sozinho, topo coincide com gênero da fonte | `a photo of`, idem |
|---|---:|---:|---:|
| Referências *Acanthurus*, inteira | 15 | 5 | 14 |
| Referências *Acanthurus*, focal | 15 | 2 | 8 |
| Contextos brasileiros fora do gênero, inteira | 4 | 2 | 3 |
| Focal NOAA fora do gênero, inteira | 1 | 1 | 1 |
| Focal NOAA fora do gênero, crop | 1 | 1 | 1 |

Nenhum dos cinco quadros de fora do gênero colocou *Acanthurus* no topo
em nenhum dos dois formatos; NOAA focal também não. Isso evidencia
utilidade de um contraste nominal mais amplo, não acurácia científica,
rejeição de desconhecidos ou confirmação de família, gênero ou espécie.
A consulta pode pertencer a um gênero que não consta no contraste;
o top-1 sempre existirá. Resultados contextuais não verificam espécie.
A vista inteira teve mais coincidências nesta amostra de referência, sem
justificar mudança de uma regra calibrada, pois essa calibração inexiste.

**Decisão:** seguir contrastes de gênero explícitos como sinal auxiliar
experimental, jamais como gate de rejeição, não misturar notas ou transformar
em probabilidade. Próximo passo: conjunto próprio com outros gêneros e
modalidades, hierarquia taxonômica versionada e teste prospectivo com
identidades independentes, seleção de limiar somente em calibração separada.
Não treinar nem marcar o motor como aprovado para o litoral brasileiro.

Arquivos privados contêm os planos e hashes originais, as duas leituras,
metadados de licenças, registros, saídas e script do ensaio. A figura original
não é publicada; não há nomes pessoais de observadores, IDs ou coordenadas
no agregado público. Não declarar a meta de 80% sem teste independente no
nível de espécie.

### Interface experimental

O [comando de contraste finito](SOURCE_PHOTO_GENUS_CONTRAST_DEV.pt-BR.md)
implementa o mesmo protocolo em consulta local arbitrária. Execução real
no peixe focal NOAA e em uma referência já vista da galeria, com as vistas
inteira e recorte manual: as quatro combinações de imagem/vista, nos dois
formatos, reproduziram integralmente a ordem nominal dos dez gêneros no
ensaio congelado (oito listas, 80 posições). Todas permaneceram em
abstenção, sem ID, rank sustentado, confiança, caminho ou hash da consulta
na saída. Essa é verificação do fluxo executável, não teste científico.
