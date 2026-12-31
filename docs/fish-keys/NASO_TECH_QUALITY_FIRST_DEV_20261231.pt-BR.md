# Naso técnico: qualidade antes de baixar originais e de pontuar

31/12/2026 UTC. Ensaio técnico paralelo de *Naso* previamente autorizado,
sem substituir *Acanthurus* costeiro brasileiro, sem alterar suas referências
ou alegar resultado no Brasil. A modalidade é fotografia natural, não
exemplar controlado; não misturamos as duas etapas. Rótulos declarados pela
comunidade iNaturalist não são confirmação independente de espécie.

## Escolha anterior a qualquer pontuação

Três abordagens distintas:

1. Coletar por metadados, baixar todos os originais e então verificar
   qualidade. Escalável, mas uma observação identificada não garante uma
   imagem inteira nítida, focal ou no formato aceito.
2. Triar as prévias licenciadas por qualidade visual antes de adquirir
   originais e congelar os papéis, usando duas leituras cegas. Permite
   poupar downloads e evita treinar/modelar ruído; só concluir sobre o
   escopo focal resultante, não sobre todas as fotografias subaquáticas.
3. Buscar fotos manualmente em páginas de acervos e artigos, útil para
   espécies raras e direitos específicos, mas baixo rendimento quando
   a origem/permite reutilizar não é explícita. Continuamos a usar como
   complemento a fontes públicas e ao protocolo de evidência.

Usamos [API iNaturalist](https://www.inaturalist.org/api) para pré-validação
com nomes exatos de três congêneres, grau research, selvagem, licença de
foto CC BY/CC0 e data observada a partir de 01/01/2024. Em Hawaii (ID11),
resultados 42 *N. unicornis*, 98 *N. lituratus*, 4 *N. brevirostris*. Com
táxon comunitário idêntico, dois ou mais acordos e nenhum desacordo:
12/41/1 observações, 11/18/1 observadores. Outras quatro regiões consultadas
(Austrália, Indonésia, Filipinas, Nova Caledônia) não apresentaram três
classes adequadamente representadas com os critérios, sem usar scores.
Por cobertura documental, escolhemos um ensaio de apenas dois nomes
*N. lituratus* e *N. unicornis*, não um banco completo de Naso. WoRMS
consultado em 31/12/2026: IDs aceitos 219665 e 219668, Teleostei,
Acanthuriformes, Acanthuridae. [WoRMS REST](https://www.marinespecies.org/rest/),
[DOI 10.14284/170](https://doi.org/10.14284/170), dados CC BY 4.0;
WoRMS Editorial Board e FishBase (Froese & Pauly, eds. nos registros).

## Lote 1: aquisição a partir de metadados

Hawaii, seis originais CC BY 4.0 por espécie (12), um por crédito e
observador, sem repetição entre classes ou com o banco prévio. Data recency
e ordem de IDs fixas antes dos pixels. Papéis galeria/consulta alternados,
três por classe/papel antes da revisão, sem troca posterior. Dois leitores
cegos por foto: 4/12 focais inicialmente aceitos, um em cada classe/papel.
Um candidato consulta de *N. lituratus*, PNG RGBA, não passa decodificador
estrito nem triagem perceptual; preservado como fonte privada não elegível,
sem remover transparência para contornar o bloqueio. Total final três focais
estritamente decodificáveis. O mínimo de dois por classe/papel falhou, lote
**não pontuado**. Bytes de originais 22.415.853; não tratamos as outras
observações como indivíduos independentes.

## Lote 2: qualidade de prévia antes da aquisição

Nova coorte global (não reposição do lote 1). iNaturalist pós-2024:
211 observações *N. unicornis*, 206 *N. lituratus*, com taxa comunitária
exata ≥2 acordos/0 desacordo 70 e 53 (34 e 29 observadores). CC BY específico
por foto, dimensão mínima do original 800 px, crédito e observador distintos
dos anteriores e entre as classes. Escolher primeiro a classe de menor
suporte por observador, até 12 fontes recentes por classe, foto pelo maior
menor lado, área e ID. Seleção fixa: 11 *N. lituratus*, 12 *N. unicornis*,
23 prévias licenciadas de aproximadamente 1024 px. Nenhum score.

Seis revisores independentes em três pares: dez prévias passaram ambas as
leituras e geometria fixa, onze contexto por ambos e duas discordâncias
excluídas. Quatro *N. lituratus* e seis *N. unicornis* antes da aquisição.
Congelamos papéis por classe e hash do ID de foto + regra `Finder-Naso-QF-split-v1`,
alternando galeria/consulta, sem trocar ou repor. Só baixamos os dez
originais das prévias aceitas, 9.690.496 bytes (prévias 9.387.577 bytes).
Nova dupla leitura cega no original (1200 px de prévia), parâmetros de
geometria iguais. Um focal *N. lituratus* de galeria excluído por peixe
vizinho junto ao limite caudal; um *N. unicornis* de galeria discordante
por margem anal indistinta. Oito originais passam; galeria 1 L/2 U,
consulta 2 L/3 U. Lote 2 também **não pontuado isoladamente**, por falhar
o mínimo fixo de duas referências de galeria por classe.

A pré-triagem evitou 13 downloads de originais neste lote e rendeu 8/10
originais utilizáveis, comparado com 3/12 estritamente utilizáveis no
lote Hawaii. Isso é eficiência observada em lotes distintos, não um ensaio
pareado aleatório que prove vantagem universal; diferenças de região,
contribuidores e seleção por foto podem explicar parte do contraste.

Triagem digital antes de pontuações: lote 1, 11/12 decodificáveis contra
80/82 anteriores, 935 pares/1.870 hashes, sem candidatos dHash/pHash ≤6
ou duplicatas exatas; lote 2, dez originais contra os mesmos anteriores
mais 11 do lote 1, 955 pares/1.910 hashes, também sem pares candidatos.
Uma exclusão RGBA Naso e dois formatos anteriores permaneceram fora da
triagem. Não demonstram independência biológica nem ausência no pré-treino.

## Terceiro ensaio: contraste técnico combinado, papéis preservados

Os dois lotes falharam isoladamente e assim permanecem. Como experiência
exploratória distinta e pré-especificada antes de qualquer score,
juntamos apenas os focais que passaram em seus papéis já congelados.
Primeiro plano combinado continha por engano o PNG RGBA já bloqueado;
corrigido explicitamente **antes de executar qualquer encoder**, excluindo
esse original sem reposição, sem trocar seu papel ou diminuir o mínimo.
Plano final: galeria 2 L/3 U, consulta 2 L/4 U (11 originais, seis consultas).
Créditos/observadores exclusivos em galeria e consulta conforme seleção;
ambiente geográfico mista, nomes de fonte comunitários, sem confirmação
por especialista e sem desconhecidos. Não é teste científico independente.

Alternativas fixas: DINOv2 e BioCLIP congelados com vizinho mais próximo
(1-NN) versus protótipo médio L2 de galeria de cada nome, sem aprendizado
de pesos; BioCLIP contraste textual `a photo of` + binômio ou sequência
hierárquica WoRMS até espécie. Separar quadro inteiro e recorte manual,
sem combinar scores, sem usar consulta na referência, sem escolher
segundo score, sem probabilidade ou identificação. Executado local CPU,
rede bloqueada, modelos e fotos pinados, tokenizer local, originais privados.
Tempo de extração dos dois encoders nas 22 vistas: BioCLIP com texto 14,848s,
DINOv2 13,093s em cloud; não são valores de desempenho no PC do usuário.

| Método | Nominal coincidente com rótulo de fonte, inteiro (6) | Focal (6) |
|---|---:|---:|
| DINOv2 1-NN | 6 | 5 |
| DINOv2 protótipo médio | 6 | 5 |
| BioCLIP 1-NN | 6 | 6 |
| BioCLIP protótipo médio | 6 | 4 |
| BioCLIP texto binômio | 6 | 6 |
| BioCLIP texto linhagem | 6 | 6 |

Todas as seis consultas com dois nomes possíveis tiveram top nominal
coincidente no quadro inteiro, mas são apenas seis rótulos de fonte e
um contraste fechado de duas espécies; não existem classes ausentes ou
negativos para avaliar rejeição. No recorte, o centróide BioCLIP perdeu
as duas consultas L, e DINOv2 uma (em ambas as variantes). Nenhuma decisão
de método definitivo é sustentada. Toda saída abstém, sem espécie/rank
identificados, sem treino e sem confiança. Resultado diferente dos frames
BRUVS mostra que **qualidade/domínio pode importar**, não que o gênero
*Naso* esteja validado nem que a meta de 80% esteja atingida. A meta é
espécie no teste verdadeiramente independente; não é esta contagem.

**Decisão:** adotar triagem de qualidade/visibilidade antes de baixar
originais onde houver prévias licenciadas, mantendo dupla checagem e
papéis independentes. Para a região brasileira, continuar buscando novos
créditos, fotos focais, procedência, e fontes distintas, sem abandonar
*Acanthurus* nem recorrer a contatos de pesquisadores. Antes de qualquer
classificador treinado, precisamos de amostra suficiente, rótulo de
identificação verificado, desenho agrupado prospectivo e calibração com
rejeição dos desconhecidos. Não treinar ou promover informação com menos
suporte para fabricar um número.

### Contrato executável para repetir a triagem em outros gêneros

O [comando offline de triagem de prévias](SOURCE_PHOTO_PREVIEW_GATE_DEV.pt-BR.md)
permite reaplicar a regra, sem pesos ou rede, a um manifesto pinado de
prévia RGB e duas declarações de revisão. Retorna contagens e uma seleção
opcional privada, nunca rótulos ou autorização para usar o original. Rodado
com as 23 prévias anônimas do lote 2: 10 aceitas, 13 contextuais, exatamente
os mesmos dez IDs privados e caixas normalizadas da reconciliação anterior.
O arquivo privado foi criado em modo 0600. Nenhuma aquisição, inferência,
verificação de licença ou qualidade do original é declarada pela triagem;
esses gates continuam necessários após a seleção. Não usar as proporções
observadas como regra de validação de espécie.
