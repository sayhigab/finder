# NOAA: novo acervo primário de Acanthurus em imagens de campo

1/1/2027 UTC. **Fonte externa ao Brasil, desenvolvimento apenas.**
A aquisição de fotografias raras uma por uma é útil, mas relações
explícitas entre anotações, imagens e rastros de levantamento são
mais informativas do que somar resultados de pesquisa pelo nome.
Avaliamos uma fonte primária nova sem contactar terceiros.

### Alternativas e escolha

- [FishTrack23, Dawkins et al. WACV 2024](https://openaccess.thecvf.com/content/WACV2024/papers/Dawkins_FishTrack23_An_Ensemble_Underwater_Dataset_for_Multi-Object_Tracking_WACV_2024_paper.pdf),
  compilação multi-institucional, com rastros anotados por especialistas;
  não equivale a amostragem do Brasil, e a coleção histórica pode
  sobrepor imagens de outros arquivos NOAA.
- [SEAMAPD21 primário](https://github.com/SEFSC/SEAMAPD21/tree/e434a2b61e5619f75305e37ed350599e2dd1b9b8),
  README na revisão de 21/10/2026: 90 mil anotações de 130 espécies em
  levantamentos de 2018–2019, mas o endpoint histórico foi desativado.
  O próprio mantenedor direciona ao novo [acervo oficial NOAA NODD, Gulf
  of Mexico Reef Fish Annotated Library](https://console.cloud.google.com/storage/browser/nmfs_odp_sefsc/PEMD/Gulf%20of%20Mexico%20Reef%20Fish%20Annotated%20Library).
  A versão nova inclui anotações e imagens extraídas além de vídeos e
  dados posteriores a 2021. Preferimos verificar o acervo primário
  atual por arquivo e por rótulo, em vez de baixar os 26 GB antigos.
- Literatura e fotografias de museus: continuamos a buscar material
  com espécie, direitos de imagem e origem verificáveis, mas
  não tratamos uma foto sem voucher/grupo como equivalente a um
  rastro. A fonte NOAA pode fornecer controles reais do domínio
  subaquático, não substitui nova fotografia brasileira.

Duas leituras independentes da documentação institucional
concordaram: o README não atribui a cada rastro identificação
independente/voucher; o método FishTrack23 (p.7170, §2.3.3) descreve
o subconjunto SEAMAP com câmeras estacionárias no Golfo do México,
imagens monocromáticas e classes desbalanceadas; dados da compilação
não são contagens da versão atual. O formato VIAME admite campos
opcionais, não garante que tenham sido preenchidos. Os rastros
não são indivíduos geneticamente confirmados nem estações
necessariamente independentes. No FishTrack23 (§5), parte dos
rótulos foi produzida por correções de propostas de modelos,
com verificação manual final; não extrapolamos a fração ou método
para cada objeto do novo acervo.

A [licença do repo](https://github.com/SEFSC/SEAMAPD21/blob/e434a2b61e5619f75305e37ed350599e2dd1b9b8/License.txt)
aplica-se ao código governamental, não é licença de mídia.
A [FAQ oficial NOAA NODD](https://www.noaa.gov/big-data-project-frequently-asked-questions)
declara acesso gratuito aos dados NODD sem restrições de uso
e sem cadastro; a política de disseminação do programa ampara
esta aquisição pública do acervo primário. Verificamos metadados
de cada um dos cinco objetos selecionados, sem campo customizado
de restrição ou crédito contrastante; o acervo NOAA vincula
anotações e objetos, não certifica titularidade individual
ou identidade taxonômica. Uso privado documental, não publicação
das imagens nem inclusão no conjunto de treino.

## Metadados atuais e contagem verificável

API pública GCS do bucket `nmfs_odp_sefsc`, com prefixo
`PEMD/Gulf of Mexico Reef Fish Annotated Library/`, HTTP 200;
a planilha de acompanhamento de 16/07/2026 (geração
1785857945543863, SHA pinado) e o vocabulário
`Label Files/labels_object_classifier.txt` (geração
1785869353421923) mostram exatamente dois rótulos relevantes
de Acanthurus entre 192 linhas do vocabulário: gênero
`ACANTHURUS-125908` e espécie `ACANTHURUSCOERULEUS-159581`.
Nenhum rótulo explícito das outras duas espécies-alvo. O número
159581 coincide com o identificador aceito na revisão WoRMS
do piloto; isso é nomenclatura, não ratificação do espécime.

| Rótulo de fonte | Linhas de arquivo na planilha | Anotações | Campos station_name distintos |
|---|---:|---:|---:|
| Acanthurus, gênero | 10 | 781 | 8 |
| A. coeruleus, nominal | 4 | 61 | 4 |

A planilha de agrupamentos de 17/07/2026 informa 667 anotações
agregadas para Acanthurus em 13 linhas/campos de estação. Essa é
outra representação, não 667 novos indivíduos ou imagens e não
uma soma com a planilha anterior. Não promovemos rótulos de gênero
a espécie. Campos da planilha são proxies de agrupamento, não
coordenadas nem campanhas independentemente verificadas.

Quatro arquivos CSV exatos foram localizados no subdiretório
correspondente de `For_Training` (o caminho plano inicial 404
não era o formato de armazenamento desses itens). A listagem
oficial revelou subpastas de sequências de PNGs; os quatro CSVs
foram baixados com geração, tamanho, MD5 do servidor e SHA-256
fixados. Confirmação local: 61 linhas de classe nominal exata,
escores auxiliares e de rótulo iguais a 1, rótulo de espécie
único por linha, distribuídas em **5 rastros** de quatro
arquivos (15, 4, 13, 9 e 20 anotações). Escore de anotação 1
não é probabilidade validada de identidade. As 61 linhas não
correspondem a 61 peixes independentes.

## Aquisição e avaliação cega

Antes de abrir quaisquer imagens, selecionamos **uma** anotação
por rastro: maior área de caixa anotada, empate por frame inteiro
e nome. Sem substituição por foto de melhor aparente desempenho.
Cinco PNGs originais diferentes, cinco nomes de clip e três datas
extraídas dos nomes dos arquivos, quatro campos de estação
da planilha; três arquivos selecionados compartilham a mesma
data nominal. A independência de indivíduos/observações não foi
estabelecida. Cada imagem possui geração GCS, MD5 de metadado
conferido, SHA-256 local e arquivo de anotação exato; não usamos
imagem de espelho/compilação sem conferir origem.

Os cinco originais são 1920 × 1200, mas as caixas focais medem
somente 48–147 × 39–105 pixels (intervalos marginais), área
mediana 6.560 pixels². Dois leitores independentes receberam
somente recortes anonimizados na resolução nativa, com pequena
borda de contexto (expansão de ceil(largura/7) e
ceil(altura/7), no mínimo 4 pixels por lado; sem ampliação).
Um recorte tem canais RGB exatamente iguais; os outros não são
numericamente iguais, mas ambos os leitores descreveram a
baixa qualidade cromática. Não tratamos diferenças de canais
como cor biológica confiável.

| Critério | Ambos afirmaram | Ambos negaram | Ambos incertos | Discordaram |
|---|---:|---:|---:|---:|
| Um peixe focal claramente visível | 2 | 0 | 1 | 2 |
| Caixa contém todo o peixe focal visível | 1 | 0 | 3 | 1 |
| Padrão do flanco discernível | 0 | 4 | 0 | 1 |
| Cor das margens caudal/dorsal discernível | 0 | 5 | 0 | 0 |

Pose: 0/5 concordâncias laterais, uma oblíqua, três incertas,
uma divergência. Clareza: nenhum recorte considerado adequado por
qualquer leitor, um marginal por ambos, três inutilizáveis por ambos
e um discordante marginal/inutilizável. Sombra, desfoque,
oclusão aparente e escala local impedem leitura confiável.
Leitores não receberam nomes, origem, anotação de espécie nem
classificador; observação não é verificação de identidade biológica.

**Decisão:** preservar esses cinco originais como fonte de
desenvolvimento externa de baixa observabilidade, com rótulo
nominal de origem e direitos declarados, **zero elegíveis** na
galeria de reconhecimento. Não atribuir os 781 rótulos de gênero
aos três alvos, não promover as cinco amostras a validação, não
baixar todos os frames quase duplicados para aumentar contagem.
Um teste com outras vistas de um rastro exigiria seleção de
qualidade fixada previamente e permaneceria controle daquele
mesmo rastro, não nova amostra independente. Nenhum treino,
acurácia, identificação, confiança nem meta 80% independente.
Esta é uma fonte realmente adquirida, não só auditoria de link,
mas não resolve o requisito de fotografias diagnósticas brasileiras.

## Reprodução

[JSON agregado](ACANTHURUS_NOAA_SEAMAP_DEV_AGGREGATE.json).
O programa verifica bytes pinados das planilhas, vocabulários,
quatro CSVs e cinco PNGs, rederiva a seleção por rastro e os recortes,
e agrega as duas leituras. Repetição local byte-idêntica.
Python 3.12, NumPy não necessário nesta reprodução; Pillow 13.0.0
e openpyxl (dependência opcional para a planilha). Não há downloads
nem acesso à rede no script.

```sh
PYTHONPATH=src:. python -m experiments.acanthurus_noaa_seamap_replay \
  --private-folder /absolute/private/folder
```

Somente agregados e procedimento foram publicados; nenhuma
imagem bruta, crop, estação, coordenada, identificador de
rastro ou anotação individual é redistribuída.
