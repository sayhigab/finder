# Finder — disponibilidade de metadados visuais para três possíveis grupos

Pré-triagem, 29/12/2026 UTC. Nenhuma imagem ou máscara baixada, nenhum treino, nenhum gasto e nenhuma escolha final. O objetivo é fundamentar a decisão biológica antes de adquirir dados ou testar um modelo. **Os números são metadados de fontes, não contagens de indivíduos independentes, rótulos visualmente conferidos ou uma estimativa de acurácia.**

## Comparação do material acessível

| Gênero | Referências científicas preliminares | iNaturalist: amostra recente de metadados CC BY/CC0 | Fish-Vista: linhas com licença original elegível |
| --- | --- | --- | --- |
| *Naso* (Acanthuridae) | 16/21 nomes aceitos com alguma referência lateral contextual; cinco lacunas e diferenças ontogenéticas. [Matriz](NASO_PHOTO_PREFLIGHT.pt-BR.md). | 57 fotos distintas em 50 observações, 8 rótulos de espécie, 20 observadores | 0 linhas das três partições de classificação |
| *Centropyge* (Pomacanthidae) | 59 fatos laterais categóricos preliminares em 14/16 rótulos internos do recorte inicial; cor/padrão, morfos, juvenis e híbridos. | 62 fotos distintas em 48 observações, 11 rótulos de espécie, 17 observadores | 0 de 75 linhas (quatro rótulos) |
| *Lethrinus* (Lethrinidae) | 52 fatos laterais categóricos preliminares em 12/12 rótulos internos daquele recorte; cor e forma podem sobrepor-se. | 71 fotos distintas em 50 observações, 14 rótulos de espécie, 24 observadores | 7 de 25 linhas, apenas dois rótulos com licença original permissiva |

Os denominadores internos de *Centropyge* e *Lethrinus* são do corpus C104, não espécies mundiais aceitas. A pré-triagem de *Naso* inclui informações contextuais explicitamente não elegíveis para inferência; não é recontagem do filtro inicial estrito. Consulte [pré-triagem de caracteres](PHOTO_PILOT_PREFLIGHT.pt-BR.md). Não comparar as três linhas como métricas de desempenho.

## Rechecagem independente de Fish-Vista — apenas CSVs

Metadados de classificação `classification_train.csv`, `classification_val.csv` e `classification_test.csv` na [revisão exata 2ad04be108c9d1c27aea5e9b0d98825836073afd](https://huggingface.co/datasets/imageomics/fish-vista/tree/2ad04be108c9d1c27aea5e9b0d98825836073afd), [card](https://huggingface.co/datasets/imageomics/fish-vista) e [suplemento CVPR](https://openaccess.thecvf.com/content/CVPR2025/supplemental/Mehrab_Fish-Vista_A_Multi-Purpose_CVPR_2025_supplemental.pdf). Seleção pelo nome composto de dois termos em `standardized_species`, normalizado apenas em caixa/espaços, e licença original individual em `license`. O compilado está sob CC BY-NC 4.0: não redistribuir ou usar seu processamento como corpus permissivo; os sete registros são **candidatos de metadados das fontes originais**, que ainda exigem confirmação de direitos, atribuição e obtenção independentes. Nenhum URL de imagem foi solicitado.

- *Naso*: zero linhas. Não implica que não haja fotos em outras fontes.
- *Centropyge*: 75 linhas em quatro nomes (bispinosa 23, fisheri 4, flavissima 23, loricula 25); 63 Usage Conditions Apply, dez CC BY-NC-SA 3.0, duas CC BY-NC-ND. Nenhuma linha com CC0 ou CC BY sem restrições adicionais no campo original.
- *Lethrinus*: 25 linhas em cinco nomes, 18 CC BY-NC-SA 3.0, cinco CC BY 4.0, duas CC0. Sete ARKs originais distintos e dois nomes: *haematopterus* (3/4 linhas originais elegíveis, treino 2/teste 1), *lentjan* (4/9, treino 1/validação 2/teste 1); *miniatus*, *rubrioperculatus*, *xanthochilus* zero/4 cada. ARK é identificador da fotografia de origem, não prova de espécime independente; fotos de museu diferem do domínio subaquático ou celular. Sem licença permissiva verificada das demais linhas, sem imagens ou anotações usadas para treino.

## iNaturalist — amostra pequena e reproduzível em metadados

[Documentação de desenvolvedor](https://www.inaturalist.org/pages/developers), [especificação da API v1](https://github.com/inaturalist/iNaturalistAPI/blob/main/lib/views/swagger_v1.yml.ejs), [direitos sobre contribuições](https://help.inaturalist.org/en/support/solutions/articles/151000175695). IDs ativos do gênero consultados: Naso 52453; Centropyge 87289; Lethrinus 55208. Consulta pública limitada de 50 observações mais recentes pelo ID decrescente, `quality_grade=research&photos=true&photo_license=cc0%2Ccc-by&per_page=50&order_by=id&order=desc`; exemplo [Naso](https://api.inaturalist.org/v1/observations?taxon_id=52453&quality_grade=research&photos=true&photo_license=cc0%2Ccc-by&per_page=50&order_by=id&order=desc). Contar foto apenas quando `photo.id` existe, `photo.license_code` é literalmente `cc0` ou `cc-by`, atribuição não vazia e o táxon da observação está em rank espécie do gênero exato. Deduplicar por ID de foto; nenhuma fotografia aberta. O segundo leitor repetiu a consulta e obteve os mesmos totais e contagens por espécie no mesmo dia. Não guardar IDs pessoais de observadores ou localizações.

| Gênero | Foto IDs BY/CC0 | Observações qualificadas / 50 retornadas | Observadores distintos | Pares observador-data | Rótulos de espécie | `total_results` (observações, não fotos) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Naso | 55 / 2 | 50 | 20 | 31 | 8 | 1.813 |
| Centropyge | 55 / 7 | 48 | 17 | 38 | 11 | 853 |
| Lethrinus | 54 / 17 | 50 | 24 | 36 | 14 | 625 |

Contagem de fotos/observações/observadores por rótulo da fonte (nomenclatura ainda não reconciliada; por exemplo *Centropyge loriculus* na plataforma versus *loricula* em Fish-Vista):

- **Naso:** brachycentron 6/6/5; brevirostris 11/9/6; elegans 6/3/3; hexacanthus 1/1/1; lituratus 19/17/10; tonganus 1/1/1; unicornis 6/6/5; vlamingii 7/7/4.
- **Centropyge:** acanthops 2/1/1; bicolor 19/14/9; bispinosa 2/2/2; cocosensis 1/1/1; deborae 3/2/1; flavissima 5/5/2; heraldi 1/1/1; joculator 3/3/1; loriculus 4/3/3; tibicen 3/3/2; vrolikii 19/13/5.
- **Lethrinus:** atkinsoni 11/6/4; borbonicus 2/2/1; erythracanthus 4/2/2; erythropterus 3/2/1; haematopterus 2/2/1; harak 14/12/10; lentjan 1/1/1; mahsena 5/3/3; nebulosus 10/6/3; obsoletus 1/1/1; olivaceus 5/4/2; ornatus 1/1/1; ravus 2/1/1; xanthochilus 10/7/4.

A amostra não é aleatória nem inventário completo; `research grade` não garante rótulo correto de todos os peixes presentes em todas as fotos. O mesmo indivíduo pode aparecer em várias observações. O identificador de observação e pares observador-data são apenas proxies de evento; não é possível testar independência individual ou qualidade da perspectiva por metadados. Os campos de licença da observação e da foto são distintos. A documentação [GBIF de mídia](https://techdocs.gbif.org/en/data-publishing/multimedia-publishing) e [API de imagens](https://techdocs.gbif.org/en/openapi/images) também distingue mídia e ocorrência; não contamos ocorrências GBIF como fotos. Para coleta futura autorizada, preferir exportação oficial com direitos por mídia, não raspagem massiva de API; parar por limites de acesso. Evitar duplicação iNaturalist/GBIF.

## Decisão biológica e próximos requisitos

*Naso* é candidato forte para aprofundar caracteres (chifres/projeção, pigmento, contorno, cauda) e tem mais observações filtradas na consulta, mas a amostra recente é desequilibrada e inclui poucos congêneres. *Lethrinus* apresentou mais rótulos de espécie na amostra limitada e sete candidatos de Fish-Vista, porém os caracteres podem ser menos discriminantes em fotos comuns e o domínio museu não substitui fotos de animais vivos. *Centropyge* tem padrões cromáticos promissores, mas risco de híbridos/morfos e poucos observadores para várias espécies. **Não há evidência suficiente para prometer 80% top-1 em qualquer gênero.** Minha recomendação preliminar de estudo é *Naso*, sujeita à escolha do responsável biológico; nenhum grupo foi aprovado nesta etapa.

Após delimitação de grupo, modalidade e escopo pelo responsável, especificar critérios antes de qualquer treino: inventário de nomes aceitos e sinônimos, metadados com direitos de cada imagem, evento/voucher/observador, dados de negativos próximos e desconhecidos; primeiro dividir por indivíduo/voucher/evento e origem/observador, reservar calibração/teste independente, deduplicar e verificar imagem/atributos por especialista. Medir top-1 de espécie (meta 80%, sem contar acerto de gênero), cobertura/abstenção, erros por classe e rank, e intervalos/incerteza com suporte independente. A decisão de grupo não implica licença de imagens, e a próxima decisão é a modalidade de foto. Nenhum resultado de treino existe.
