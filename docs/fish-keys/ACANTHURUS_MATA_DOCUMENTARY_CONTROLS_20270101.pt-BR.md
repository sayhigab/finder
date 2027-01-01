# Dois controles documentais novos de Acanthurus mata

01/01/2027. A prioridade continua o piloto dos três Acanthurus da costa
brasileira. O experimento não treina outra espécie e não é um teste
independente. A pergunta é se três comparadores visuais podem fornecer
pistas coincidentes, mas erradas, de uma espécie do mesmo gênero fora
da galeria. Comparamos três caminhos de aquisição: imagem avulsa sem
voucher; pranchas de acervo com direitos individuais não demonstrados;
e fotografias de coautores publicadas em artigo com data e local da
observação. Escolhemos a última opção, pois permite testar um controle
desconhecido com fonte taxonômica específica e sem depender de contato.

## Fonte e seleção

[Robertson, Morgan-Estapé e Estapé (2021)](https://doi.org/10.15560/17.6.1609),
Check List 17(6):1609–1614, [versão publicada no STRI](https://stri-apps.si.edu/docs/publications/pdfs/Robertson_et_al_2021_Acanthurus_mata_in_the_Galapagos.pdf),
SHA-256 `5762148a869db503eaa50c835eb23e7e81f0a06df544737c6af8f91b36cf8fc5`.
Duas leituras documentais separadas (segunda diretamente do PDF, sem
conhecer a leitura inicial) concordaram: artigo CC BY4, créditos de figuras
2A e 3A a Allison Morgan-Estapé, uma coautora. As outras fotografias
têm créditos ou permissões distintas; nenhuma foi adquirida como ativo.
Dois indivíduos distintos segundo os autores, observados em dois
mergulhos no mesmo sítio (Isla Darwin, Galápagos) em 15/07/2021, a 5 m.
Não há atribuição de mergulho específico a cada foto nem acesso a
indivíduos/vouchers genéticos. Vinte fotografias foram feitas, uma
mostrava quatro indivíduos; **somente dois painéis estão disponíveis aqui**.
Agrupados como uma unidade de procedência, não duas capturas independentes.
Os autores corrigiram identificação inicial como *A. xanthopterus* após
comparação com diagnósticos e imagens da literatura. O nome da fonte
é *A. mata* Cuvier 1829 (o 1828 na introdução é inconsistente com título
e tratamento); não foi reidentificado pelo modelo. A combinação de
linhas longitudinais, marcas oculares e formato discutida pela fonte é
contexto taxonômico, não uma regra simples baseada em cor.

Os dois objetos incorporados (19 e 21, p.3) são pranchas JPEG compostas
em Adobe RGB. Convertidos com PyMuPDF para RGB, somente os painéis de
coautora foram recortados: V (fig.2A), 633×402; W (fig.3A), 315×215.
Não são arquivos de captura. A leitura de geometria A e B recebeu
somente os dois recortes, sem a espécie ou relatório dali; ambas
registraram um peixe único, inteiro, lateral e marca gráfica A fora
do focal. IoU das caixas 0,9880 e 0,9703. A união conservadora de
562×196 e 280×104 pixels foi usada, sem pixels de letra.

Plano de seleção prévio SHA `9ab9da90b22ef07d57b0b95a3a8037046200642d98920f6ecf10505d26a8bb4f`;
leituras e reconciliação `10faee0033d2bc307ea3682ed56c812c24602a858ce3f8bc2f947846e19c2aa8`;
plano de comparação fixado antes dos scores
`10ecd30584537ac93df21b77807d0b7fe2920e860eea60b2b019d5854ec21d0b`.

## Deduplicação e contraste real

Comparámos painel inteiro e união focal com 82 originais anteriormente
decodificáveis sem hold, cinco contextos documentais NOAA e as duas
variantes do outro painel. Zero candidatos por dHash/pHash transformados
e SIFT (incluindo espelho); zero pares sem descritores. Um ativo retido
por direitos não foi decodificado; dois sem suporte de decodificação
continuam fora. Nenhum SHA de painel coincide com o registro. Essa
triagem não confirma independência individual ou de pré-treino.
Assim, duas imagens de fonte documental novas, **uma unidade de
procedência**, zero novas referências promovidas.

A galeria histórica congelada permanece com 14 focais, 4 rótulos
nominais (3 alvos + *A. tractus*); nenhum *A. mata*. Excluímos
a priori crédito declarado contendo Estapé (nenhum dos 14).
Recomputámos os vetores dos focais e consultas usando DINOv2-small
oficial pinado (revisão ed25f3a31f01632728cabb09d1542f84ab7b0056,
pesos SHA ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1),
CPU FP32, PyTorch 2.6.0+cpu, Transformers 4.48.3, safetensors
0.5.3, OpenCV 4.13.0; sem treinamento. A comparação utiliza cosine
para encoder e descritor fixo forma+cor; afinidade de Bhattacharyya
para cromaticidade. Empate pelo digest. Só a união focal, sem letra.

| Painel | Nome nominal mais próximo DINOv2 | Forma+cor | Cromaticidade |
|---|---|---|---|
| V | *A. chirurgus* | *A. chirurgus* | *A. chirurgus* |
| W | *A. coeruleus* | *A. coeruleus* | *A. chirurgus* |

**Nenhum dos nomes retornados coincide com o nome declarado pela
fonte.** Em V, três caminhos computacionais concordam com um nome
incorreto; W expõe discordância. Os três compartilham os mesmos
pixels e a mesma galeria, portanto a concordância não mede confirmação.
Isso reforça que uma regra de consenso simples não é suficiente.
Não é taxa de erro de um identificador independente; estes são
dois exemplares conhecidos, estreitamente vinculados. Ambos recebem
**abstenção**, sem classe final e sem confiança numérica. Não ampliar
galeria, não adaptar limiares nem promover os dados.

[Agregado do replay](ACANTHURUS_MATA_DOCUMENTARY_DEV_AGGREGATE.json).
A reprodução requer os ZIPs privados do banco16, PDFs/originais NOAA,
o artigo e os dois planos e leituras conservados separadamente; não
redistribuímos imagens ou pesos no Git.

```sh
PYTHONPATH=src:.:/privado/runtime-dino/deps:/privado/runtime-opencv/deps \
  python -m experiments.acanthurus_mata_documentary_controls \
  /privado/mata /privado/bank16 /privado/noaa-flickr \
  /privado/noaa-pr2010/blind /privado/runtime-dino
```

As duas execuções produziram agregados byte-idênticos, SHA-256
`c2f9b0fd7d7ac3b929a3ac1140b9aa77fd0ba7dc5da7cd4ecbe89553ad115bf6`.
