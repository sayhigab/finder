# Sinais públicos de identificação: avaliar antes de pedir a pesquisadores

31/12/2026 UTC. Buscar a etiqueta de uma foto não basta; pedir revisão
externa a cada gênero não escala. Comparamos três caminhos de triagem
de rótulo no conjunto de *Acanthurus* costeiro brasileiro já aprovado:

1. Contar votos nominais de identificação na comunidade.
2. Medir concentração: quanto suporte resta se retirarmos os
   identificadores mais frequentes do conjunto, sem rejeitar seus votos
   reais nem alegar que identificaram incorretamente.
3. Verificar sinais públicos de experiência pré-existente, sem contato,
   usando perfis autodeclarados e evidência bibliográfica/institucional
   pública; manter associação apenas por nome como categoria mais fraca.

A decisão será priorizar candidatos por sinais de procedência e
diversidade de identificações, **não** converter votação, profissão ou
publicação em rótulo validado. Isso pode escalar para outros gêneros
sem impor pesquisa individual de todos os colaboradores.
Não confundir as contas que identificam a foto com quem a produziu,
nem indivíduos biológicos com votos.

## Dados consultados

[API iNaturalist v1](https://api.inaturalist.org/v1/docs/), endpoint
`observations`, três consultas exatas por `taxon_id`
1032318, 121195 e 121196; `place_id=6878` (Brasil),
`quality_grade=research`, `captive=false`,
`photo_license=cc-by,cc0`, página 1, limite 200. Foram admitidos
apenas registros com táxon de observação e comunitário exatamente
iguais ao alvo, zero desacordo declarado e pelo menos uma foto com
licença declarada BY/CC0. Contagem de identidades de identificação
distintas, atuais, no táxon exato, feitas por uma conta diferente
da do observador. A consulta repetida em ordem inversa, limite 100,
retornou exatamente o mesmo conjunto de registros, número de fotos
abertas e conjunto de identificações atuais/ categorias por registro.
Ambas concluídas sem abrir fotos na auditoria de rótulos.

A [documentação de identificação](https://help.inaturalist.org/en/support/solutions/articles/151000170241-what-is-an-identification-)
distingue o voto que refina a identificação do voto que apoia o
táxon comunitário. A [regra do táxon comunitário](https://help.inaturalist.org/en/support/solutions/articles/151000173076)
e as [condições Research Grade](https://help.inaturalist.org/en/support/solutions/articles/151000169936)
não exigem título profissional nem verificações cegas. A
[orientação de concordância](https://help.inaturalist.org/en/support/solutions/articles/151000170242-when-should-i-agree-with-someone-else-s-identification-)
alerta que votos não fundamentados podem levar a registros incorretos.
No conjunto atual, 186 identificações exatas não feitas pelo
observador têm categoria supporting e 17 improving. Isto não
estabelece que seus autores leram ou deixaram de ler os caracteres.

| Táxon | Obs. / fotos declaradas abertas | ≥2 contas externas ao observador | ≥3 contas | ≥2 após remover a mais frequente global | ≥2 após remover as 3 mais frequentes globais | Zero após retirar as 3 |
|---|---:|---:|---:|---:|---:|---:|
| *A. bahianus* | 19 / 36 | 12 | 4 | 7 | 2 | 8 |
| *A. chirurgus* | 46 / 65 | 31 | 12 | 16 | 8 | 23 |
| *A. coeruleus* | 39 / 60 | 26 | 9 | 13 | 9 | 18 |

São **42 contas distintas** somadas sem duplicidade entre táxons;
127 dos 203 votos exatos não próprios são das três contas mais
frequentes (62,6%). O cenário de retirada é uma análise de
sensibilidade, não uma nova classificação da comunidade. Não se
interpreta maior volume de votos como independência entre pessoas
ou prova de acerto.

## Procedência profissional existente — alcance delimitado

A seleção inicial, antes de investigar credenciais, foi as cinco
contas de maior cobertura em *bahianus* e as três de maior cobertura
nos outros dois alvos combinados (união de cinco). Depois ampliamos
explicitamente a todas as 13 contas externas que identificaram
*bahianus*, por ser a classe escassa. Não auditamos as outras
29 contas que só aparecem em *chirurgus/coeruleus*.

Encontramos dois perfis públicos com experiência declarada em ciência
de peixes/biologia marinha e trabalho externo corroborável, dois
nomes públicos que coincidem com autores de publicações sobre peixes
recifais brasileiros, mas sem comprovação independente do vínculo
da conta ao autor, e um perfil de autor de guia de peixes marinhos
com autoria corroborada. Os demais não foram classificados por
inferência de login, volume de votos, país ou fotografia. Evidência
de atividade profissional e experiência de campo não significa
especialização em *Acanthurus*, nem identificação desse exemplar
usando caracteres específicos.

| Sinal (observações; categorias podem se sobrepor) | *bahianus* | *chirurgus* | *coeruleus* |
|---|---:|---:|---:|
| Perfil de ciência de peixes + fonte externa | 3 (2 recentes) | 2 | 3 |
| Nome público corresponde a publicação, vínculo não verificado | 2 | 0 | 0 |
| Autoria documentada de guia marinho | 7 | 21 | 17 |

Fontes de corroboração: páginas institucionais de pesquisa de
[peixes teleósteos](https://isyeb.mnhn.fr/fr/annuaire/donald-davesne-9553)
e [biologia marinha](https://www.ecopdecade.org/remm-latam/);
[pesquisa primária sobre peixe marinho](https://pubmed.ncbi.nlm.nih.gov/39702739/),
[artigo sobre peixes recifais brasileiros](https://pubmed.ncbi.nlm.nih.gov/33962257/),
[projeto editorial de guias de identificação](https://www.naia.com.fj/uploads/pages/naia-pre-trip-information-2025.pdf).
Nenhum nome, login, ID de conta ou registro de observação é ligado
a votos individuais neste relatório. As contagens de experiência
não são inventário de todos os especialistas potenciais.

Como continuidade prática, verificamos os quatro registros de
*bahianus* com algum dos sinais científicos (inclusive
correspondência fraca de nome): cinco fotos declaradas abertas.
Um registro tem dois sinais em contas diferentes, mas uma das
associações é apenas por nome e nenhuma das identificações com sinal
científico apresentou comentário diagnóstico explícito.
Três fotos já estavam ligadas ao banco de 85 originais por ID de
mídia; as outras duas tinham o mesmo crédito e dia de captura de
registros já existentes, uma de resolução 587×340 e outra
2048×1365. Não baixar mais fotos do mesmo evento proxy para inflar
suporte independente. Não há nova coorte ou amostra de validação.
O mesmo crédito/dia é exclusão conservadora, não prova de que
os animais sejam o mesmo indivíduo.

## Resultado operacional

[Comparador offline](../../experiments/inat_label_support_compare.py)
executado sobre manifesto privado pseudonimizado (SHA-256
`f106a18f78af6c3dc44b20bd98175969ca8eeeff69096a9c16b4f3a9668a53aa`),
sem nomes/IDs brutos, fotos, coordenadas ou credenciais.
O [agregado](ACANTHURUS_BR_LABEL_SUPPORT_DEV_AGGREGATE.json) inclui
apenas contagens e indicadores negativos de validação. O comparador
recusa observações e identificações repetidas ou categorias inválidas.
Pode-se reutilizar em outro gênero, mas os sinais de experiência devem
ser localmente verificáveis e jamais tratados como autorização de
uso de imagens ou condição suficiente de treino.

**Decisão:** aproveitar identificações públicas já existentes como
pistas de prioridade de triagem, sem contatar terceiros. A alternativa
encontrou candidatos com suporte profissional declarado, mas não
resolveu a escassez de fontes independentes em *bahianus*. Não
descartar boas contribuições por falta de credencial, nem liberar
a meta de 80% com base neste teste de metadados. Não houve download,
nova galeria, classificação, confiança, treino ou validação.
