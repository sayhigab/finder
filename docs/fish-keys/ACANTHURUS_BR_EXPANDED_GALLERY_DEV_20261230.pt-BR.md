# Segunda galeria de desenvolvimento de Acanthurus — 2026-12-30

## Aquisição orientada pela lacuna, não pelo número de fotos

O objetivo é identificar peixes brasileiros. A cor e o contorno de
*A. coeruleus* variam, e *A. tractus* é um distrator importante para
*A. bahianus*. Por isso, ampliamos a cobertura nominal do primeiro e
incluímos referências caribenhas do segundo, sem torná-lo alvo brasileiro.
As três classes-alvo continuam as mesmas.

Metadados da API iNaturalist: pesquisa mundial de imagens de observações
research grade, selvagens, CC BY/CC0 e datas de observação desde 2025-01-01.
As contagens no momento da consulta eram 323 *A. coeruleus*, 198
*A. tractus* e 9 *A. bahianus* (primeira página de até 100 observações
por espécie; não são contagens de indivíduos ou imagens de boa qualidade).
A seleção conservadora comparou identificações comunitárias exatas,
ausência de divergência, direitos específicos da foto e fotógrafos já
conhecidos. No resultado pequeno de *A. bahianus* não apareceu fotógrafo
adicional elegível dentro dos critérios. Selecionamos previamente quatro
novos registros CC BY de *A. coeruleus* e seis de *A. tractus*, com
contribuidores distintos entre si e dos já conhecidos. Os últimos três
controles foram priorizados por número de concordâncias e resolução, após
os primeiros apresentarem problemas de nitidez/pose. Nenhuma pontuação
do encoder foi calculada para selecionar essas fotos.

As dez fotos originais foram realmente adquiridas e verificadas, não
apenas catalogadas a partir de metadados. Duas leituras visuais cegas
independentes quanto aos rótulos e às anotações uma da outra examinaram
essas dez fotos, um controle anterior e quatro fotos-alvo existentes.
Elas avaliaram focal, perfil, marcas de texto, caixas, legibilidade e
atributos aparentes; nenhum leitor inferiu a espécie. O manifesto de caixas
manteve o requisito anterior de concordância IoU ≥ 0,70, área ≥ 5% e
dimensão mínima de recorte 160×90. Para novas entradas também foram
excluídas baixa legibilidade e oclusão significativa, antes de qualquer
nova comparação. O controle anterior com rótulo incorporado não entrou.
Um novo controle tinha perfil lateral, mas falhou por discordância das
caixas; não ajustamos as caixas para passar. Outro apresentou turbidez e
pose quase dorsal. Das quinze fotos examinadas, somente cinco acrescentaram
referências à galeria: dois novos *A. coeruleus*, um novo *A. tractus*,
um *A. bahianus* e um *A. chirurgus* anteriormente catalogados.
As demais permanecem como material contextual ou desenvolvimento sem
entrada na galeria. Nenhuma se torna uma amostra independente por isso.

Banco privado: 51 arquivos reais, incluindo 43 alvos nominais (12
*A. bahianus*, 18 *A. coeruleus*, 13 *A. chirurgus*), 7 controles *A. tractus*
e 1 candidato *Mugil*. Galeria congelada: 13 referências, quatro B,
cinco C, três D, uma T. O corpus tem captura individual desconhecida:
44 rótulos de evento, quatro compartilhados, um ausente e nenhum grupo
de captura individual verificado. Registros e revisão ficam em armazenamento
privado; nenhum arquivo/identificador pessoal foi publicado.

## Comparação do encoder congelado

Os descritores e critérios do ensaio anterior foram mantidos. Em 12
consultas nominais de desenvolvimento sobre a galeria, excluímos o próprio
arquivo e referências de mesmo evento/crédito. O controle entra como
possível vizinho, não como alvo. Tabela de contagens internas, **não
acurácia/benchmark independente**:

| Método | Foto inteira | Recorte focal |
|---|---:|---:|
| Cor | 4/12 | 3/12 |
| Forma | 2/12 | 5/12 |
| Cor + forma | 3/12 | 4/12 |
| DINOv2-small congelado | 7/12 | 8/12 |

Mesmo com mais referências, o encoder não resolve todas as confusões.
Não se escolheu uma nova configuração a partir desses números. O recorte
focal continua uma hipótese útil, não garantia. As fotos já tinham sido
vistas; a galeria desigual, pequena, nominal e não independente impede
generalização. Registro SHA-256 eb588df38253af7be11a929869c0de70135c78aba28e26f44f3fbdb6e22d54e0;
caixas SHA-256 d47a5a2bb3873a33f7730c5deb4b2a2cfbea082a5f12f0b8e54f9c3e3585b16b.

### Repetição da demonstração funcional

As mesmas três consultas já vistas, fora da galeria, foram repetidas
pela foto integral com quatro pistas nominais disponíveis. Uma quarta,
do controle de baixa legibilidade fora da galeria, foi incluída antes
dos scores. Resultados:

| Nominal da fonte | Primeira pista, galeria anterior | Primeira pista, galeria ampliada |
|---|---|---|
| *A. bahianus* | *A. bahianus* | *A. tractus* |
| *A. coeruleus* | *A. bahianus* | *A. coeruleus* |
| *A. chirurgus* | *A. chirurgus* | *A. chirurgus* |
| *A. tractus* (distrator) | não executado | *A. tractus* |

Um erro mudou de forma: C passou a ser a primeira pista nominal naquela
foto, mas a inclusão de T revelou confusão com B. Isso
é um resultado útil para orientar investigação, e não demonstra ganho
global de desempenho ou rejeição confiável de desconhecidos. Todas as
respostas permaneceram `status: abstain`, confiança nula e sem identificação
final. A inclusão de um distrator não constitui teste de rejeição. O caso
B/T sugere a necessidade de informação localizada nas margens caudal e
dorsal, conforme a [revisão de Bernal & Rocha 2011](https://mapress.com/zt/article/view/zootaxa.2905.1.5),
além de um descritor global. Precisamos medir essa alternativa com caixas
anatômicas predefinidas, sem escolher características ou amostras após
pontuar e sem confundir reflexos, fase cromática e ausência de evidência.

## Acervos: por que nem toda foto séria deve entrar

* Smithsonian STRI: catálogo atual de *A. tractus* confirma a espécie,
  mas os sete arquivos listados na [galeria institucional](https://biogeodb.stri.si.edu/caribbean/en/gallery/specie/4241)
  têm avisos individuais de direitos reservados. As cópias de alguns
  arquivos em Commons alegam domínio público; há conflito que não
  resolvemos presumindo autorização. Não foram baixados/admitidos.
* NOAA: [Atlas histológico de 2003](https://repository.library.noaa.gov/view/noaa/35362)
  e [guia de 2009](https://repository.library.noaa.gov/view/noaa/558) têm
  documentos marcados domínio público; o primeiro contém fotos com
  copyright explícito J. E. Randall e Luiz A. Rocha, o segundo foto
  atribuída a Juan Torres sem licença individual demonstrada. Não foram
  admitidas como dados abertos. Não extrapolamos licença de documento
  a mídia de terceiros.
* Coimbra: [foto CC0 de Daderot em Commons](https://commons.wikimedia.org/wiki/File:Acanthurus_bahianus_-_Museu_da_Ci%C3%AAncia_da_Universidade_de_Coimbra_-_University_of_Coimbra_-_Coimbra,_Portugal_-_DSC09250.jpg)
  mostra um exemplar histórico montado (etiqueta Teuthis hepatus,
  Barbeiro, Acarauna, FF-5), com pigmento original alterado e olho
  preparado. A [comparação documental de Casaleiro et al.](https://www.uc.pt/org/historia_ciencia_na_uc/Textos/redesc/redes)
  relaciona os nomes populares do inventário ZOO.0000052 ao nome
  *A. bahianus* em Nomura 1998 e identifica a origem histórica brasileira
  do acervo; a reidentificação taxonômica contemporânea do material
  era trabalho em andamento. Não tratamos uma aproximação histórica
  de nomes como identificação taxonômica atual, sem a confirmação de
  voucher e revisão. Conservamos a foto, individualmente licenciada,
  apenas como referência histórica excluída. Ela não entra no número
  de 51 arquivos, nem na modalidade de fotos modernas de corpo íntegro.
  **Reconsulta 31/12/2026:** o próprio [catálogo ictiológico MCUC](https://www.gbif.org/dataset/08a16f68-b1b7-4573-84ff-a79bf938aaab)
  atualmente publica [ZOO.0000052](https://www.gbif.org/occurrence/6517458352)
  como *Acanthurus bahianus*, Brasil, PRESERVED_SPECIMEN, preparo `fish herbaria`,
  sem data de coleta e sem mídia anexada. A consulta direta por nome e
  por número de catálogo retornou o mesmo registro, de uma coleção de 823
  registros. Isso fortalece a identidade documental do inventário, mas
  não prova que o arquivo Commons (cuja legenda não mostra o número moderno)
  está ligado a esse registro, nem elimina a alteração do corpo conservado.
  Ceríaco et al. 2023 ([DOI](https://doi.org/10.11646/zootaxa.5391.1.1))
  revisaram os peixes históricos de Coimbra e Lisboa; o tratamento p. 67
  foi localizado, mas o servidor Plazi retornou HTTP 500 quando solicitamos
  seu conteúdo, portanto nenhuma nova leitura integral é declarada. A
  foto permanece apenas histórica, fora da galeria e do teste.

**Decisão:** DINOv2 continua baseline de desenvolvimento, sem treino e sem
afirmação de acurácia. A próxima alternativa merece comparar informação
global e regiões anatômicas localizadas, com anotação cega independente,
antes de definir qualquer método de classificação final. O protocolo
de validação e a separação dos dados de teste permanecem sem mudanças.
