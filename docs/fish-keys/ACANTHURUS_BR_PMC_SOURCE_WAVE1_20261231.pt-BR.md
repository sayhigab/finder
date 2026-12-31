# Aquisição de fotografias científicas por legenda — Acanthurus, onda 1

31/12/2026 UTC; desenvolvimento apenas, sem avaliação independente. A prioridade
continua sendo as três espécies costeiras brasileiras aprovadas. A busca de
figuras não muda as classes, limiares ou o protocolo em duas modalidades.

## Escolha de método

- Busca manual pelo binômio (Google/editora): alta utilidade para fotos raras
  com identificação explícita, inclusive fora de repositórios de biodiversidade;
  baixa reprodutibilidade e muitos resultados sem licença por ativo.
- API de ocorrências (GBIF/iNaturalist): boa escala para imagens reais e dados
  de evento; proveniência e identificação dos indivíduos são limitadas,
  especialmente no piloto brasileiro. Continuação apenas com novas fontes.
- **Europe PMC: busca de texto aberto, triagem das legendas JATS em lote e
  leitura manual das figuras selecionadas**. Reproduzível por artigo/figura,
  permite encontrar fotografias de publicação que não aparecem em catálogos,
  mas não cobre literatura fora do índice nem fotos descritas só em suplemento
  ou no texto. Licença do artigo não prova a licença individual de todos os
  ativos. Escolhida como complemento de maior qualidade nesta rodada; não
  substituir busca manual quando um artigo relevante não fornece XML.

Consultas em `https://www.ebi.ac.uk/europepmc/webservices/rest/search`:
`OPEN_ACCESS:Y AND "Acanthurus bahianus"` / `chirurgus` / `coeruleus`,
`format=json&pageSize=100&resultType=core`. 52/51/55 resultados, 101 PMCIDs
únicos. 87 com metadado CC BY e seis CC0 (93 candidatos); cinco NC-ND,
um NC e dois sem licença foram excluídos. Fetch sequencial em duas filas,
com um segundo de intervalo por fila, do endpoint oficial
`https://www.ebi.ac.uk/europepmc/webservices/rest/{PMCID}/fullTextXML`.
87 XML recebidos e processados (650 figuras); quatro HTTP 500, dois timeouts.
A triagem computacional retornou 29 legendas em 15 artigos. Não é uma
estimativa de recall de todas as fotografias: nomes abreviados de outra forma,
legendas sem binômio, suplementos ou XML indisponíveis podem ocultar casos.

A CLI de triagem **offline** não abre imagens nem rede:

```bash
PYTHONPATH=src:. python -m experiments.acanthurus_pmc_caption_screen \
  --metadata /private/metadata.json --xml-dir /private/xml \
  --output /private/caption-screen.json
```

O manifesto de entrada é um objeto por PMCID com `pmcid`, `doi`, `licenses`
(lista de licenças declaradas na busca) e, opcionalmente, outros metadados;
filtra apenas licença exatamente `cc by` ou `cc0` e nunca trata isso como
certificação da figura. A saída inclui hash XML/legenda, localizador de figura,
nomes textuais e indicador de possíveis nós de crédito/ressalvas. Todo hit
começa sem foto, direitos ou independência verificados. Os dados crus,
originais, IDs privados e imagens não foram publicados.

## Aquisição real: dois painéis inéditos em suplemento de desenvolvimento

1. **Thompson et al. (2024), Microbial Ecology 87:110**,
   [DOI 10.1007/s00248-024-02423-x](https://link.springer.com/article/10.1007/s00248-024-02423-x),
   [Figura 1](https://link.springer.com/article/10.1007/s00248-024-02423-x/figures/1).
   A legenda identifica o painel A como *A. chirurgus*; B–D são outros táxons.
   A figura foi visualmente conferida na página da editora, no PNG original
   e no JPEG xref 118 extraído do PDF, p. 3. O recorte RGB [45,0,969,460) sem
   redimensionamento exclui a letra A e o restante da prancha. Peixe único,
   lateral, corpo e nadadeiras visíveis, barras verticais discretas, lesões
   aparentes; não é foto subaquática. O estudo coletou 16 exemplares em
   Abrolhos, quatro por espécie, em fevereiro de 2016 e outubro de 2017;
   a legenda não vincula a foto a um exemplar, voucher ou evento específico.
   A modalidade formal fica `unknown`, embora pareça exemplar em fundo
   controlado. Não inferir estado fresco/preservado, sexo, idade, contagens
   de raios ou coloração viva. A política da editora inclui imagens no
   CC BY 4.0 salvo crédito separado, ausente nessa legenda. Atribuição aos
   autores e fonte, recorte explicitado; fotógrafo individual não informado.
2. **Cissell, Manning & McCoy (2019), Scientific Reports 9:12693**,
   [DOI 10.1038/s41598-019-49126-9](https://www.nature.com/articles/s41598-019-49126-9).
   [PDF](https://www.nature.com/articles/s41598-019-49126-9.pdf) p. 2,
   Figura 1f, JPEG xref 33. A legenda identifica *A. coeruleus* em Bonaire,
   Caribe. Recorte [684,1446,1350,2038) sem redimensionar, letra do painel
   removida. Peixe vivo único oblíquo, corpo escuro azulado e espinho
   peduncular claro; cabeça pouco visível contra substrato. É referência
   **externa**, não observação brasileira nem teste independente. O trabalho
   registra observações não-*Scarus coeruleus* em janeiro de 2019 em duas
   localidades, mas não vincula o painel a indivíduo/localidade/dia exatos.
   PDF p. 7 declara CC BY 4.0, incluindo figuras sem ressalva individual;
   nenhuma ressalva ou fotógrafo individual na legenda. O painel d é rotulado
   *A. bahianus* no Caribe: segregado, não adquirido como classe-alvo nem
   relabelado para *A. tractus* sem verificação de identidade individual.
   O painel e é *Scarus coeruleus*, não *Acanthurus*.

Os dois recortes passaram intake real com `source_photo_registry`; dois
registros `dev_visual_reviewed`, ambos sem grupo de captura ou evento
certificado. Foram comparados contra 84/85 originais restaurados do banco
16 (o registro sob bloqueio de direitos foi excluído antes de pixels, sem
alias digital transitivo encontrado). Por painel, 224 pares de vistas
(orientação original/espelho do recorte, originais e caixas já revisadas
quando existentes), SHA-256, dHash e pHash. Nenhum SHA exato, dHash ou pHash
com distância <=8; menores distâncias 14/16 (Thompson) e 18/22 (Cissell).
Entre os dois novos recortes, distâncias mínimas dHash/pHash 30/30. Isso
só indica que não houve candidato por esse filtro, não certifica ausência
absoluta de duplicatas, derivações ou indivíduos repetidos.

**Banco operacional inalterado:** 85 originais históricos, bloqueio de direitos
preservado, 14 referências na galeria filtrada. Dois painéis adicionais em
registro-satélite privado de desenvolvimento (87 itens de custódia total,
não 87 exemplos elegíveis). Não combinar modalidades, não alterar cache ou
reusar galeria com novo pin; antes de qualquer integração, revalidar os
bloqueios e identidade/grupos. Não incluir esses exemplos na meta de 80%.

## Decisões sobre outras legendas

- 20/29 legendas se referem a gráficos, árvores/quadros, citogenética ou outros
  resultados sem fotografia diagnóstica explícita; classificação por legenda,
  não afirmação de que toda a figura foi inspecionada.
- Williams et al. 2010 (Saba Bank, DOI 10.1371/journal.pone.0010676), figs.
  182–184: as duas imagens *A. chirurgus* e *A. coeruleus* já pertencem ao
  banco; o rótulo histórico caribenho *A. bahianus* não deve ser usado como
  classe-alvo sem revalidação, especialmente após restauração de *A. tractus*.
- [Fernandes et al. 2021](https://www.frontiersin.org/journals/genetics/articles/10.3389/fgene.2021.760244/full)
  e [corrigendum de 2024](https://www.frontiersin.org/journals/genetics/articles/10.3389/fgene.2024.1390546/full),
  Figura 5: inspecionadas as imagens publicadas. Prancha esquemática com
  miniaturas (menos de 100 pixels de largura na visualização de 1000 px),
  sem vínculo individual, miniaturas B/T visualmente muito semelhantes;
  correção documenta inversão geográfica, não valida identidade das fotos.
  Não adquirir como exemplo diagnóstico. Não afirmar duplicata exata sem hash.
- [Affonso et al. 2014](https://onlinelibrary.wiley.com/doi/10.1155/2014/825703),
  Figura 1: legenda de mapa com três espécies. HTML da editora consultado,
  pacote de imagens Europe PMC retornou 500; figura não inspecionada. Não
  contabilizar como foto ou concluir ausência. Não repetir acesso bloqueado.
- DOI 10.1371/journal.pone.0083259, fig. 1N: *A. coeruleus* larval em
  fluorescência, modalidade diferente do piloto; referência documental apenas.
- [Catálogo fotográfico Sint Eustatius](https://zookeys.pensoft.net/article/58515/),
  DOI 10.3897/zookeys.1007.58515: XML Europe PMC indisponível (500); XML
  original da editora acessível. Três figuras principais sem os binômios-alvo
  nas legendas; tabela 1 documenta que *A. chirurgus*, *A. coeruleus* e
  *A. tractus* foram fotografados pelos autores indicados, e 13 suplementos
  contêm imagens de 280 espécies. Artigo CC0 no XML, suplementos com ODbL
  explícita, inclusive fotos de terceiros; licença de base de dados não
  comprova autorização por foto. Referência promissora para localizar
  imagens e créditos individuais, sem adquirir ou contar fotos até resolver.

Conclusão: a busca sistemática encontrou dois painéis novos reais de fontes
científicas, inclusive um de estudo brasileiro; mais útil que uma nova
comparação de encoder sem ampliar a evidência. Não houve treino, validação
científica, grupo independente certificado, alteração de limiar ou avaliação
prospectiva de espécies. Próxima onda: ampliar busca a legendas e suplementos
sem binômio (e a catálogos/diagnósticos fora da Europe PMC), com preferência
por fonte brasileira, mantendo a pesquisa por ativo e direito explícito.
