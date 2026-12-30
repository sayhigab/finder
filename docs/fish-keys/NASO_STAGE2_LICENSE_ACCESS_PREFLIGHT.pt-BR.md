# Naso — verificação de metadados de licenças e acesso aos arquivos (etapa 2)

**30/12/2026 UTC.** Verificação de disponibilidade de fonte e documentação, sem aquisição de pixels, inspeção visual, treinamento, escolha final de espécies ou métrica. A etapa 1 controlada permanece uma fase distinta; este conjunto não certifica transferência controlada→subaquática. A lista privada de 18 registros é somente uma amostra exploratória para verificar domínio e qualidade quando autorizado.

## O que a fonte efetivamente informa

- [iNaturalist API v1 Swagger (1.3.0)](https://api.inaturalist.org/v1/swagger.json): o tipo Photo informa ID, attribution, license_code, URL. O filtro photo_license retorna observações que têm ao menos uma foto da licença pedida, não certifica todas as fotos vinculadas. O parâmetro license é separado e corresponde à licença da observação. Não há GET /v1/photos/{id} documentado; uma tentativa de metadados retornou 404. O caminho /photos nesta API é POST de criação, não foi usado.
- [FAQ de utilização de fotos](https://help.inaturalist.org/en/support/solutions/articles/151000169918-can-i-use-the-photos-and-sounds-that-are-posted-on-inaturalist-) e [FAQ de licenças](https://help.inaturalist.org/en/support/solutions/articles/151000175695-what-licenses-are-available-on-inaturalist-and-what-do-they-mean-): a licença é individual para foto/som e pode diferir da licença textual da observação. O uso depende dos termos e de autoria legítima; não assumir que todo conteúdo está livre.
- [Guia de download iNaturalist](https://help.inaturalist.org/en/support/solutions/articles/151000233085-how-to-download-a-photo-from-inaturalist): a página individual da foto mostra a licença, atribuição e links de tamanho. O tamanho denominado original pode ser uma versão redimensionada, com maior dimensão de até 2.048 px; não garante o arquivo original de câmera.
- Código oficial iNaturalist Rails, commit **34e593b6a6ea27d144cb0f6ef523e10c72077e63** (resolvido por git ls-remote e fontes lidas pela revisão): [Photo, linha 28](https://github.com/inaturalist/inaturalist/blob/34e593b6a6ea27d144cb0f6ef523e10c72077e63/app/models/photo.rb#L28) inclui Shared::LicenseModule. [License module, linhas 5–18](https://github.com/inaturalist/inaturalist/blob/34e593b6a6ea27d144cb0f6ef523e10c72077e63/app/models/shared/license_module.rb#L5-L18) explicita CC_VERSION=4.0, CC0_VERSION=1.0, com BY mapeado para [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) e CC0 para [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). A função [attribution_name](https://github.com/inaturalist/inaturalist/blob/34e593b6a6ea27d144cb0f6ef523e10c72077e63/app/models/shared/license_module.rb#L62-L75) prioriza nome/login nativo e depois nome/login da conta, não é verificação documental de autoria real.
- [iNaturalist Open Data oficial](https://github.com/inaturalist/inaturalist-open-data/blob/main/README.md) descreve armazenamento público S3, caminhos por photo_id/size.extension, tamanho original e licença/atribuição por foto. A correspondência entre o código retornado de cada foto e a URL de licença é portanto sustentada pelo código oficial publicado, não por uma inferência da licença da coleção inteira.

**Limite de confirmação:** o único teste GET HTML de página individual de foto pelo host www.inaturalist.org retornou HTTP 403 neste ambiente. Não se contornou a restrição, não se abriu navegador que carregasse imagens, nem se repetiu a consulta em outro host. Consequentemente, a confirmação renderizada de licença/versão/autor na página individual ficou indisponível; para os 18 registros, há metadado de código/atribuição do objeto individual da API + mapeamento oficial de código para versão, não uma dupla verificação independente na UI. Confirmar novamente direitos e atribuição quando for adquirir; sinalizar origem duvidosa ou inconsistência e excluir/quarentenar.

## Seleção da amostra de verificação

Execução 2026-12-30T00:28:12.601695Z–2026-12-30T00:30:01.840294Z. Para cada um dos seis nomes provisórios derivados da pretriagem documental (não classes fechadas), primeira página de até 80 observações em ordem crescente de ID. [Consulta reproduzível de exemplo](https://api.inaturalist.org/v1/observations?taxon_name=Naso+brachycentron&quality_grade=research&photo_license=cc-by%2Ccc0&captive=false&per_page=80&order_by=id&order=asc); substituir somente o nome científico pelo respectivo da tabela. Selecionar primeira CC BY, primeira CC0 e próxima CC BY, cada uma de observador, observação e foto globalmente distintos. A amostra é ordenada, estratificada por licença e não aleatória; não permite inferência de prevalência, representatividade nem quantidade de peixes independentes utilizáveis.

Critérios por observação: rank species e nome exato aceito WoRMS; research, captive false, community_taxon_id igual ao taxon.id, num_identification_disagreements=0, observador e data presentes. Por objeto de foto: código literal cc-by ou cc0, atribuição presente, ID presente, ausência de hidden, flags e moderator_actions, URL HTTPS do host oficial inaturalist-open-data.s3.amazonaws.com com caminho /photos/{id}/square.extension. Usar somente formato de tamanho documentado; preservar a extensão e sua caixa. Escolher uma foto por observação/observador. Os campos de identidade do observador e data foram usados em memória, sem registro bruto. Tokens sequenciais de grupo observador e observador–dia servem a este piloto e não substituem um HMAC local persistente para futuros lotes. Não armazenar coordenadas, geoprivacidade individual ou nomes de locais; URLs/IDs e atribuição pública estão apenas no manifesto privado.

| Espécie provisória | Total retornado | Primeira página | Fotos testadas | BY | CC0 | HEAD original 200 |
|---|---:|---:|---:|---:|---:|---:|
| *N. brachycentron* | 78 | 78 | 3 | 2 | 1 | 3 |
| *N. brevirostris* | 179 | 80 | 3 | 2 | 1 | 3 |
| *N. elegans* | 196 | 80 | 3 | 2 | 1 | 3 |
| *N. lituratus* | 512 | 80 | 3 | 2 | 1 | 3 |
| *N. unicornis* | 528 | 80 | 3 | 2 | 1 | 3 |
| *N. vlamingii* | 173 | 80 | 3 | 2 | 1 | 3 |
| **Total** | — | **478** | **18** | **12** | **6** | **18** |

Há 18 IDs de foto, 18 observações, 18 observadores globais distintos e 18 pares observador–dia; o agrupamento não prova que são espécimes físicos distintos ou que a autoria indicada coincide com a conta.

## Acesso e qualidade do metadado

Para cada foto, o caminho de tamanho original foi derivado do URL da API preservando host, ID e extensão, segundo o formato publicado pelo Open Data oficial. Requisição **HEAD** (sem GET de imagem) pública não autenticada para cada caminho: HTTP 200 em 18/18, Content-Type image/jpeg, Content-Length positivo e host final inaturalist-open-data.s3.amazonaws.com. Soma dos Content-Length declarados = 13.365.640 bytes; não são bytes de imagens baixadas. Nenhum pixel foi lido, salvo, exibido ou renderizado. Algumas dimensões declaradas pela API são pequenas (512 px de largura, 628 px, 749 × 825 px etc.); acesso não prova visibilidade de caracteres. O arquivo original hospedado não garante escala física, metadados de câmera, pose lateral ou domínio subaquático.

Dos 18:
- 12 objetos declaram cc-by; string de atribuição fornecida em todos os 12. Uma delas é pseudônimo numérico designado pela plataforma; preservar literalmente na documentação privada de direitos, não inferir pessoa nem procurar identidade. A atribuição fornecida não certifica autoria real; a página individual não foi confirmada.
- 6 declaram cc0; o campo retorna literalmente “no rights reserved”, sem nome de criador. CC0 não exige atribuição legal, mas conservar referência ao material/fonte e creditar cientificamente quando a fonte o sustentar. Não inventar nome nem copiar nome do observador como fotógrafo sem prova.
- 3 dos 18 têm num_identification_agreements=1 apesar de research e correspondência do taxon comunitário; marcar revisão explícita. Os demais também são rótulos comunitários e não diagnóstico por especialista. Não confundir concordância de metadados com validade científica.
- As 18 fotos permanecem com domínio desconhecido, label não verificado independentemente, e revisão de duplicata perceptual pendente. Sendo a amostra de conveniência ordenada, não calcular acurácia nem porcentagem de fotos subaquáticas utilizáveis a partir dela.

## Conflito de rótulo e quarentena

Uma foto com mesmo ID e associações a *N. lituratus* e *N. unicornis* foi encontrada na pretriagem integral anterior. Repetição exclusivamente de metadados para estes dois táxons (00:30:38.210393Z–00:31:10.135391Z): 512 observações/675 IDs de foto em *lituratus* e 528/752 em *unicornis*, três páginas por espécie, mesmos filtros, interseção de um ID. **Zero IDs dos seis registros-piloto respectivos coincidem com essa interseção.** Preservar a quarentena das duas associações em toda futura aquisição, sem votar rótulo; não publicar o ID bruto conflitante. A verificação de duplicatas exatas entre outros conjuntos, quase duplicatas, mesma fonte/fotógrafo e material reenviado continua necessária.

Manifesto de auditoria privado: contém os 18 IDs exatos, links individuais e observação, URL retornado e URL original documentado, códigos e links de licença, atribuição como retornada, dimensões, resultado HEAD, grupos temporários e indicadores de revisão. Não deve ser copiado ao repositório ou à resposta pública, pois seus links podem dar acesso a localizações e dados de observadores.

## Próximo passo permitido pelo escopo

A amostra pode orientar uma auditoria visual cega isolada após decisão e verificação contemporânea dos direitos; a execução visual, quando realizada, é relatada separadamente. Mostrar imagens aos revisores sem nomes, sites, IDs ou rótulos; revisar modalidade campo real (vivo, subaquático), visibilidade de caracteres, integridade, espécie/alternativas e abstenção de forma independente de ML. Rótulo fraco, arquivo sem diagnóstico, origem duvidosa ou conflito implica excluir ou segregar; nunca consertar manualmente dados de origem para encaixar classes. Desconhecidos e fundos sem peixe devem ter conjunto próprio independente; não foram coletados aqui. Nenhum dos 18 registros está marcado model_eligible, nenhum treino ou teste de eficácia é alegado.

**Conclusão:** viabilidade de acesso ao arquivo e metadados de licença comprovada para a amostra reduzida (18/18 HEAD e código individual + atribuição), não confirmação visual, taxonômica, representatividade ou acurácia. Página individual bloqueada pelo host deste ambiente; seguir por acesso público legítimo, sem contornar barreiras.
