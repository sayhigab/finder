# Acanthurus — cenas brasileiras e anotações NOAA externas

31/12/2026 UTC. Continuação da aquisição após as duas novas fotografias
científicas da onda Europe PMC. Não altera o piloto costeiro brasileiro,
classes, galeria, bloqueios de direitos, limiares ou o protocolo independente.

## Comparação de caminhos

1. Figuras científicas brasileiras: boa identificação nominal e proveniência
   editorial, mas a fotografia pode ser um quadro de baixa resolução ou
   conter vários peixes. Nova fonte mesofótica Costa dos Corais encontrada.
2. Agregador EOL e museus: boa possibilidade de atributos e crédito por imagem,
   mas API clássica EOL retornou HTTP 403 para as quatro consultas exatas
   (*A. bahianus*, *chirurgus*, *coeruleus*, *tractus*); sem repetição ou
   tentativa de burlar o bloqueio. Museus e guias históricos requerem
   verificação de identificação contemporânea (ver abaixo).
3. **Biblioteca anotada de vídeo NOAA**: embora externa, possui arquivos
   originais, coordenadas de caixas, IDs de tracks e estação. Escolhida para
   um teste de viabilidade de aquisição seletiva, sem baixar dezenas de GB.
   Não substitui os requisitos de fontes brasileiras ou validação taxonômica.

## Costa dos Corais: figura nova mas inadequada para espécie isolada

Pereira et al. (2022), [Diversity 14:760](https://www.mdpi.com/1424-2818/14/9/760),
[DOI](https://doi.org/10.3390/d14090760), Figura 8, [PNG original](https://mdpi-res.com/diversity/diversity-14-00760/article_deploy/html/images/diversity-14-00760-g008.png).
Estudo brasileiro em recifes mesofóticos (30–68 m), usando ROV, BRUV e SCUBA.
Artigo CC BY 4.0, figura sem ressalva individual na legenda. A página
editorial e os pixels do PNG 2206×2661 foram inspecionados. O PDF via rota
indicada não estava acessível (403), mas a figura original publicada foi
obtida com sucesso, SHA-256 `20c34914f2a5b7adfdd6118b694ea28675e37104ccc80a25076515c165133c72`.

- Quadro da segunda linha à esquerda: o alvo `f` é nominalmente *A. chirurgus*,
  pequeno, escuro, desfocado; o peixe dominante `g` é outro gênero.
- Quadro da segunda linha à direita: `l` (nominalmente *A. bahianus*) é escuro
  sobre fundo complexo com outros peixes; `m` (nominalmente *A. coeruleus*)
  está próximo à borda e sem detalhes diagnósticos suficientes. Ambos no
  mesmo quadro; não são duas imagens de eventos certificados.
- Não usar o nome da legenda como rótulo global da figura, nem selecionar
  automaticamente o maior peixe. Letras sobrepostas vazariam a referência.
  A fonte foi preservada como **uma figura contextual com dois quadros
  relevantes**, não três fotografias elegíveis para treinar/validar espécie.
  O evento exato e método de aquisição de cada painel não são individualmente
  identificados pela legenda. Atributos merísticos não foram medidos.

## NOAA NODD — verificação concreta por arquivo, não contagem de imagens

O [repositório SEAMAPD21](https://github.com/SEFSC/SEAMAPD21) foi descontinuado
em 2026 e aponta para a biblioteca atualizada NOAA NODD. Não baixar arquivos
antigos ou a coleção completa. Usamos listagem pública GCS do bucket
`nmfs_odp_sefsc`, prefixo `PEMD/Gulf of Mexico Reef Fish Annotated Library/`.
O [catálogo SEAMAP Reef Fish Survey Videos](https://catalog.data.gov/dataset/seamap-reef-fish-survey-videos)
identifica NOAA/SEFSC e licença CC0; [política NOAA Fisheries](https://www.fisheries.noaa.gov/national/about-us/website-policies-and-disclaimers)
exige atenção ao crédito e direitos de terceiros. A biblioteca processada
aponta para os vídeos da pesquisa federal; anotador único nos exemplos.
Preservação de desenvolvimento para inspeção, sem afirmar certificação de
licenças dos derivativos individuais, nem usar dados restritos.

Listagem mostra `For_Training/`, `Groupings Annotations/`, `Label Files/`.
Baixadas três pequenas tabelas de rótulos e as planilhas públicas de
inventário de 16 e 17 de julho de 2026. Verificação de MD5 contra metadado
GCS e SHA-256 local. Tabela de classificação e contagens por arquivo:

| Nome nominal | Detecções anotadas | Arquivos | Grupos do inventário |
|---|---:|---:|---:|
| Acanthurus (Aphia 125908) | 781 | 10 | 8 |
| Acanthurus coeruleus (Aphia 159581) | 61 | 4 | 4 |
| Acanthurus bahianus / chirurgus / tractus | 0 rótulos nominais | 0 | 0 |

O zero nesta tabela não implica ausência biológica dos táxons, só ausência
nominal nas tabelas conferidas. O arquivo agrupado colapsa as 61 detecções
específicas em `ACANTHURUS`; não usar essa versão como se ela contivesse
espécie. Conferimos os quatro CSVs originais específicos em suas pastas
`For_Training/`, cada um com digest correspondente, sem baixar vídeos. Os
CSV originais reproduzem exatamente 15, 4, 13 e 29 detecções *A. coeruleus*,
61 frames anotados, **5 tracks** e, por ligação exata ao arquivo de câmera
nos metadados georef, **5 estações distintas** (2018/2019). O número de
pastas do inventário não é o número de estações. Não publicar coordenadas,
IDs de estações ou dados individuais. Não presumir independência científica:
uma mesma biblioteca, protocolo e anotador; repetições de frame não são
indivíduos. Pares de dataset e metadados preservados na custódia privada.

### Aquisição seletiva real de cinco frames

Antes de abrir os pixels, selecionamos exatamente **um frame por
(estação, vídeo, track)**, maior área de caixa anotada, desempate por menor
índice de frame e nome. Cinco PNGs foram recuperados individualmente pelo
endpoint GCS e conferidos contra tamanho + MD5 da revisão do objeto.
As imagens são 1920×1200; as caixas fornecidas são respectivamente
147×105, 48×39, 91×49, 70×104 e 82×80 px. Sem reamostragem ou melhora
artificial. Inspeção visual dos cinco recortes mostra silhuetas desfocadas,
pequenas/escuras, quase monocromáticas. Nenhum permite confirmar marcas
específicas de forma confiável; médias da amplitude RGB por pixel entre
0 e 2,50/255. Não confundir o rótulo nominal da NOAA com confirmação por
observação independente. O teste foi de aquisição e qualidade de mídia,
não desempenho de modelo. SHA-256 dos cinco frames distintos não coincide
com os 85 originais históricos nem os dois painéis PMC; sem triagem
perceptual entre bancos pois estes contextos permanecem fora do corpus.

**Decisão:** preservar cinco frames externos como negativos de visibilidade
(não como imagens sem peixe e não como espécies erradas) para um futuro
ensaio de abstenção/qualidade cuidadosamente pré-especificado. Não são
positivos de treino, não contar na meta de 80%, nem calibrar após exposição.
A pesquisa seletiva poupou download integral da coleção e revelou que 61
rótulos não correspondem a 61 indivíduos, e que nem o maior recorte por
track necessariamente contém caráter diagnóstico.

## Outras referências (sem aquisição ou rótulo novo)

- Tese Åskerød 2025, [repositório NMBU](https://static02.nmbu.no/mina/studier/moppgaver/2025-Askerod.pdf),
  Fig. 2, estudo Maceió/Ponta Verde, foto nominal *A. bahianus*. Licença
  individual não estabelecida no repositório; contexto não determina evento.
- [Daderot 2019, Museu de Coimbra](https://commons.wikimedia.org/wiki/File:Acanthurus_bahianus_-_Museu_da_Ci%C3%AAncia_da_Universidade_de_Coimbra_-_University_of_Coimbra_-_Coimbra,_Portugal_-_DSC09250.jpg):
  fotografia CC0 de montagem antiga, mas texto na placa *Teuthis hepatus*,
  nome cujo tipo atual é *Paracanthurus hepatus*, com nomes comuns ambíguos.
  Documento histórico de Coimbra relaciona inventário ZOO.0000052 e os nomes
  populares a *A. bahianus*, não certifica que esta foto corresponda ao
  espécime moderno/redeterminado. A identificação não foi resolvida; não
  baixar para classe-alvo. Tratamento Plazi da coleção Veloso 2023 aponta
  para Zenodo 10434833, que retornou 403 na API; não confundir coleções.
- [Santos et al. 2023, Maracaípe](https://revistas.ufrj.br/index.php/oa/article/view/51045)
  tem legenda nominal B/D, mas licença individual não localizada na página
  do artigo e políticas. Acesso aberto não é autorização de reutilização.
- [Padovani-Ferreira et al. 2026 IUCN RLE](https://ecoevorxiv.org/repository/view/15667/),
  DOI 10.32942/x2x984, Fig. 6a: *A. chirurgus*, crédito específico Dráusio
  Véras/UFRPE na p. 32; direitos por foto e evento não estabelecidos.

Banco operacional continua com 85 originais e 14 referências, suplemento
PMC com 2 painéis. Seis novos ativos **contextuais** (cinco frames e uma
prancha), sem mudança de galeria, sem treino, sem acurácia, sem experimento
independente. Próximo passo: buscar fotos brasileiras com detalhe e
identidade confiável; verificar novos catálogos e fontes independentes, sem
extrapolar contagens nem baixar toda a base NOAA por rotina.

O [replay retrospectivo de baixa visibilidade de 01/01/2027](ACANTHURUS_NOAA_LOW_VISIBILITY_20270101.pt-BR.md)
executou cinco quadros e cinco recortes nativos no fluxo de upload; nenhum gerou identificação.
