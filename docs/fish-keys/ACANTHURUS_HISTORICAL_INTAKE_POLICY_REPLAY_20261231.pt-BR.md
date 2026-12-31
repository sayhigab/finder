# Pré-triagem de fotos históricas de Acanthurus: diversidade e tamanho declarado

31/12/2026 UTC. O banco histórico já mostrou que uma foto sem duplicata pode
ter foco/visibilidade inadequados. Para limitar trabalho repetitivo em novas
ondas, comparamos três abordagens antes de alterar a seleção: manter a fila
por ID e observador (v1, favorece cobertura documental), baixar todas as
vistas e pontuar pixels (maior custo e exposição, risco de inflar eventos),
ou escolher uma foto por observação e depois uma por observador/espécie,
priorizando área declarada (v2, menos downloads, ainda sem decisão biológica).
Escolhemos implementar a terceira como opção explícita **de desenvolvimento**,
sem substituir a v1 para inventários. Nenhuma imagem foi baixada nesse ciclo.

## Correção de exposição anterior

Detectamos uma divergência entre o comentário do adaptador e o comportamento:
se a observação continha uma foto previamente conhecida e uma outra nova, o
filtro antigo omitia somente a primeira foto. Isso podia reintroduzir o evento
já exposto por outra vista. Agora toda observação com vínculo a qualquer ID de
foto prévio (inclusive apenas de um espelho ou mídia inapropriada) é recusada.
Testes sintéticos cobrem essa regressão e as duas origens do vínculo. A
correção vale nas duas políticas; não se afirma que a versão anterior tenha
contaminado um teste independente (nenhum foi executado neste piloto).

## Replay real, retrospectivo e sem download

Fixamos as respostas iNat BR anteriores a 2024 já vistas (10 *bahianus*, 14
*chirurgus*, 15 *coeruleus*) e novas páginas de metadados do espelho público
[GBIF](https://techdocs.gbif.org/en/openapi/v1/occurrence) do mesmo período.
Consulta exata por espécie, país BR, ano 1900–2023, dataset iNaturalist
50c9509d-22c7-4a22-a47d-8c48425ef4a7, mídia StillImage, limit 300; as três
respostas indicaram fim da paginação: 32, 47, 76 ocorrências, respectivamente.
As chaves GBIF 5209181, 5209174 e 5209188 foram confirmadas via species/match
(exact, accepted). Não confundimos as 155 ocorrências GBIF com as 39
observações já filtradas iNat por licença/research/wild. A falta de uma
correspondência iNat não significa ausência de imagem no mundo, mas fora
ou insuficiente para o recorte. Nenhuma consulta recente foi aberta.

Os dois planos usaram os mesmos IDs de exposição conhecidos pelo banco 16
antes das ondas históricas, seis vínculos Commons→iNat expressos e contagens
parciais de observadores das ocorrências reconhecidas nesses snapshots.
A v2 retorna apenas metadados de foto declarada, creditada em ambas fontes,
com situação de ocultação/sinalização explícita e ao menos 400 px por eixo,
como [documentado no adaptador](API_PHOTO_INTAKE.pt-BR.md). Isto é replay,
não seleção nova genuinamente prospectiva, porque as fotos de referência já
foram examinadas em ondas anteriores.

| Critério | V1 corrigida | V2 |
|---|---:|---:|
| Observações cruzadas antes da priorização | 27 | 27 |
| Candidatas nominais selecionadas | 27 | 9 |
| *A. bahianus* / *A. chirurgus* / *A. coeruleus* | 4 / 11 / 12 | 2 / 4 / 3 |
| Observadores declarados distintos | 6 | 6 |
| Observadores novos frente ao histórico parcial | 0 | 0 |
| Proxies observador-dia | 15 | 8 |
| Máximo de fotos por par observador/espécie | 7 | 1 |
| Mediana de área original declarada (px²) | 2.795.520 | 2.797.568 |

Os nove selecionados por v2 já estavam nas seleções históricas (13 URLs
previamente congeladas, uma depois reconhecida como alias de banco anterior).
Nas mesmas nove observações, frente à primeira foto válida v1, v2 escolheu
uma vista maior e oito de área igual; nenhuma menor. A redução de 27 para 9
(18 não selecionadas pelo cap) preserva os seis observadores presentes,
mas exclui sete proxies de dia. Não representa ganho de acurácia,
independência nem melhor qualidade visual: tamanho não corrige oclusão,
refração ou identificação ambígua. O cap é por onda, não impede que o mesmo
observador apareça noutra espécie ou futuramente. A escolha pode ser útil
para reduzir redundância de aquisição, não para preencher artificialmente
as lacunas de *bahianus* ou para montar/testar um classificador.

Executamos os dois CLIs sobre respostas originais fixadas e sobre uma cópia
minimizada (somente campos necessários aos gates, sem coordenadas e apenas
polígono nacional). Os candidatos privados e contagens foram idênticos
em ambas as versões, embora os digests dos manifestos reflitam os novos
pins. Arquivo privado minimizado íntegro foi restaurado e conferido.
Não publicar objetos de mídia, IDs pessoais ou links individuais.
[Resultados agregados](ACANTHURUS_HISTORICAL_INTAKE_POLICY_REPLAY_DEV_AGGREGATE.json).

**Decisão:** usar v2 como ferramenta opcional de planejamento para ondas
limitadas, mais revisão focal e verificação de origem/bytes antes de
qualquer promoção. Para observar cobertura de metadados, usar v1. O banco
operacional (85 originais, 14 referências) e os satélites históricos
permanecem intactos. Zero novos pixels, zero novo treino ou teste
independente; meta 80% ainda não demonstrada.
