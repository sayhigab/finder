# Busca local de fontes já estudadas

01/01/2027. Em ciclos longos de pesquisa científica, um mesmo artigo ou
acervo reaparece com URL, idioma, âncora, DOI ou apresentação diferente.
No caso FishEye, a busca trouxe exatamente sete vídeos que já existiam
no histórico. A nova revisão temporal produziu evidência real, mas
a redescoberta não era nova aquisição. Evitar repetições libera tempo para
novas fontes de indivíduos verificáveis.

## Alternativas e decisão

1. Busca textual literal (`git grep -F`): simples e rápida; perde variações
   de DOI e âncoras, e pode achar um sufixo de suplemento pelo prefixo do
   DOI de artigo.
2. **Busca local normalizada de menções científicas**: mantém o caminho e
   os parâmetros da URL e usa DOI completo, ignorando maiúsculas no DOI
   e âncoras de documento. Dá o caminho e a linha do relatório para ler.
   Não obtém imagens ou informações externas. Escolhida como pré-triagem.
3. API de busca semântica, serviço externo ou nova pesquisa web: úteis para
   encontrar fontes novas ou nomes alternativos, mas não substituem o
   histórico versionado; mais custo, latência e risco de reabrir uma fonte
   já negada. Utilizar somente após conferir o histórico.

O [localizador offline](../../experiments/fish_source_research_index.py)
examina os relatórios de Acanthurus/Naso e suplementos/revisões com
prefixos correspondentes em `docs/fish-keys`. A versão v2 acrescenta
somente `BR_COASTAL*.md` e `SOURCE_PHOTO*.md` na raiz documental,
para localizar também triagens costeiras e históricas de fotos.
Retorna menções públicas por arquivo
e número de linha, sem reproduzir textos, abrir sites ou materializar
mídia. Não normaliza o domínio inteiro, não remove parâmetros e não
conflui o DOI de um suplemento com o do artigo. Não acessa iNaturalist
ou qualquer outro sistema. Um resultado significa **ler a menção no
relatório**, nunca concluir automaticamente que um ativo foi auditado,
baixado, licenciado ou que constitui a mesma captura. A ausência de
resultado tampouco prova ausência de uma revisão, especialmente fora
dos prefixos ou com títulos sem DOI.

## Ensaio de desenvolvimento

Antes da execução, congelamos [18 consultas](SOURCE_RESEARCH_LOOKUP_PLAN.json)
(SHA-256 `0a374a0c5855aba4e733491278c8bca2a9c5b03fc0b16ebde14ac68f864eaa97`)
em cima da árvore publicada do Finder em
`ebf7880e18a88dbf395249c6901b5d829de838db`. São 12 referências com menções
conhecidas e seis controles distintos, dos quais dois são pistas do
novo artigo Capitani/repositório ainda não documentado naquele snapshot.
Não é amostra aleatória de fontes, teste de classificação ou medida de
recall geral.

| Consulta | Literal | Normalizada |
|---|---:|---:|
| Referências conhecidas localizadas | 5/12 | 12/12 |
| Controles distintos sinalizados | 0/6 | 0/6 |

No escopo v1 do ensaio histórico: 168 documentos, 737 chaves de fonte. Foram produzidas duas saídas
idênticas pela CLI e conferidos os caminhos e números de linha.
O DOI de Pinheiro 2015, por exemplo, não incorporou a linha dedicada
exclusivamente ao suplemento `.s001`, que a busca de substring havia
encontrado. A [saída agregada](SOURCE_RESEARCH_LOOKUP_DEV_AGGREGATE.json)
é apenas um teste da recuperação de menções. SHA-256
`9af5f9d14ff2b6554dd1fef50556ef8b28f5010d1ed9f1b8eb453581e214b8af`.

## Uso

```bash
PYTHONPATH=src:. python experiments/fish_source_research_index.py \
  --docs-root docs/fish-keys \
  --query 'doi:10.1111/2041-210X.70149' \
  --query 'https://www.fisheyecollaborative.org/fish-sounds/acanthurus-coeruleus#videos'
```

Opcionalmente, a versão v2 aceita **todas** as seguintes três opções
em conjunto: `--private-root` (diretório absoluto, exclusivo do dono e fora
do Git), `--registry` (nome simples do manifesto existente) e
`--registry-sha256` (SHA-256 independente do manifesto). A consulta local
usa o parser e as proteções de leitura privadas já existentes; precisa
das dependências do registro e de POSIX. Sem essas opções, a CLI pública
continua funcionando apenas com a biblioteca padrão.

Apenas os campos `source_page`, `document_url`, `asset_url` e
`taxon.reference` entram na comparação exata de fontes. Para cada
consulta, `private_registry_records` conta linhas distintas do manifesto,
mesmo se vários campos coincidirem, e `private_registry_review_lead`
indica presença. A flag geral `review_lead` inclui as pistas privadas
quando a consulta opcional estiver ativa. A saída privada não contém
caminhos, identificadores de registros, links adicionais nem conteúdo
de campos privados. Erros da leitura privada não expõem seus detalhes.
O nome do arquivo, o hash e o conteúdo privado não devem entrar no Git.
As contagens são pistas de pesquisa, não certificados de direitos,
identidade, capturas independentes ou ausência de duplicatas; também não
significam que a mídia foi lida. Nenhuma imagem é aberta pela consulta.
Sem o manifesto, ambos os novos campos ficam ausentes, não zerados.
Os resultados públicos permanecem no mesmo formato, mas a identificação
do esquema passa de v1 para v2 devido às mudanças de escopo e saída.

Em cada novo ciclo, ao localizar uma fonte potencial, primeiro consultar
seus identificadores exatos no índice, ler o registro encontrado e
só então decidir se há evidência nova, se os direitos já foram recusados,
ou se a fonte realmente ainda não foi investigada. Não tratar um
resultado de menções como bloqueio automático a uma pergunta realmente
nova. Para reproduzir as contagens históricas, use a documentação
do commit pré-especificado; documentos posteriores podem acrescentar
menções legitimamente, inclusive às duas pistas de Capitani.

Nenhuma nova imagem elegível ou grupo independente foi criado pelo
ensaio. A meta de 80% e o piloto brasileiro permanecem inalterados.

### Verificação real da v2

Em um novo ciclo, a v1 não encontrou a tese Mazzei (fora dos prefixos)
nem o artigo Daros et al. 2012 (DOI 10.15560/8.3.349, já presente no
banco privado). A v2 recuperou a primeira no relatório costeiro
referenciado e **uma linha privada** para o DOI e a URL correspondente
do segundo, sem imprimir a linha. Antes de documentar a nova fonte
Butler 2024, o DOI 10.3389/fmars.2024.1329028 e o controle de sufixo
10.15560/8.3.349.s1 deram zero menções e zero linhas privadas.
Foram examinados 193 documentos e 782 chaves públicas nessa revisão.
O registro privado de comparação tinha 85 ativos, conferido pelo pin
v16 existente. São exemplos de busca dirigidos, não amostra geral
ou certificação da fonte. O manifesto não foi alterado.

### Correção de delimitadores Markdown

Uma nova procura pela página BaMBa mostrou falha real: a menção
`[BaMBa](https://marinebiodiversity.lncc.br/):` aparecia na busca
literal, mas a chave normalizada incluía incorretamente o fechamento
do link e os dois-pontos. Remover todos os dois-pontos no fim de
uma URL modificaria caminhos/parâmetros válidos; aceitar menções
literais por prefixo confundiria fontes distintas. Em vez disso,
o localizador identifica a fronteira da URL quando imediatamente
precedida por `](`, respeitando parênteses equilibrados dentro
do destino. Dois links consecutivos permanecem separados. URLs
avulsas mantêm seus dois-pontos, caminho e parâmetros literais.
Para URLs de resolvedor DOI, usa exclusivamente o caminho DOI
completo decodificado, sem indexar por engano um prefixo antes
de parênteses percent-encoded. Não trata um DOI com parâmetros
adicionais como o resolvedor exato de artigo.

Antes da correção, fixamos na árvore publicada
`1b839b99beb8c29f9a563689206208a21ec9f4d0` os 42 destinos únicos
após `](` e seguidos por `):` nos documentos abrangidos
(regex `\]\((https?://[^\s()]+)\):`, uma consulta por primeira
menção e a linha correspondente). Para cada destino, um controle
distinto acrescentava `-finder-distinct-suffix` ao caminho,
preservando query e fragmento. Plano SHA-256
`236623c3ff61726bd7d82c1193918eed5e3b1c562b6c2aae057629dd070b54ae`.
Não é uma estimativa de recuperação de toda a literatura.

| Resultado dirigido | Antes | Depois |
|---|---:|---:|
| Destinos recuperados na linha exata | 4/42 | 42/42 |
| Controles distintos sinalizados | 0/42 | 0/42 |

194 documentos no snapshot. Saídas SHA-256
`394e91892f9ef0bb596868528127b3056dba979b40d97770d676aaaa0744f0c9`
e `791313e6e48a6019190afd2a8404d6404f23e82ea065e06609e2212c25cdbe96`.
A CLI confirmou a menção BaMBa original e não retornou a URL
espúria. Nenhum acesso de rede, imagem, mudança de fonte ou
certificação científica ocorreu neste replay.
