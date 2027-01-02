# Acanthurus: pedúnculo discernível não significa espinho legível

02/01/2027 UTC — revisão **de desenvolvimento, um único leitor sequencial**, com os rótulos e origens ocultos nas prévias. Nenhum estado anatômico foi validado, nenhuma foto de teste foi examinada, não houve modelo, treino ou identificação de espécie. O estudo pergunta se vale a pena procurar um detalhe pequeno no recorte global, aumentar a resolução ou voltar aos pixels nativos para uma futura anotação.

O espinho lateral é móvel e pode permanecer acomodado em um sulco do pedúnculo, como descrito para *Acanthurus* no [guia FAO, família Acanthuridae, p. 3 do PDF](https://www.fao.org/4/y4162e/y4162e48.pdf#page=3). O estudo experimental [Anatomy and use of the caudal spines in the aggressive behaviour of a surgeonfish, DOI 10.1080/10236249209378831](https://doi.org/10.1080/10236249209378831) documenta a mobilidade em *A. leucosternon*, não nos exemplares brasileiros desta revisão. Um ponto colorido no pedúnculo, ou o contorno do corpo nessa região, não basta: procuramos aparência de estrutura estreita ou fenda identificável, com limites e orientação, sem converter a aparência em medida de presença, tamanho ou pigmento do espinho. Não extraímos a chave FAO nem fizemos exame histológico.

## Procedimento pré-fixado

[Plano congelado](ACANTHURUS_PEDUNCLE_VISIBILITY_PLAN.txt), SHA-256 `8adaa48fc3ec043dfd93db0555d28a10c745ceac6a16acc5c8f437160e13621e`, antes da exibição. Recuperamos os 85 originais e os manifestos exatos do bank16 com a [CLI de recuperação](SOURCE_PHOTO_ARCHIVE_RESTORE_DEV.pt-BR.md), conferindo CRC, bytes, pins, registro, auditoria e os bloqueios antes da revisão. A aquisição anterior não se altera: 14 referências com caixa previamente revisada, todas incluídas sem substituição; uma identidade retida e seus aliases não são elegíveis. Não abrimos os ativos em hold como imagens. O índice privado registrou 14 componentes declarados distintos, não 14 indivíduos independentes comprovados. Oito referências são `natural_underwater` e seis `natural_underwater_school_context`; não confundir um foco visualmente declarado com voucher de captura independente.

A preparação `experiments.acanthurus_peduncle_review` gera identificadores opacos diferentes por condição, ordem determinada por SHA, e prévias com EXIF e metadados da fonte excluídos. O mapeamento fica privado. Três alternativas: 224 × 224 letterbox bicúbico com preenchimento RGB (124,116,104), 448 × 448 com mesmo procedimento, e inspeção do recorte focal nativo. O leitor examinou as condições nesta ordem, congelando cada declaração antes da próxima, sem exibir nomes, espécie ou mapeamento entre vistas. As imagens já eram conhecidas do desenvolvimento e podem ser reconhecíveis; o mesmo leitor recebeu todas as condições. Assim, a leitura sequencial é exploratória e **não** assegura independência, cegamento ao conteúdo, concordância entre leitores ou supervisão especializada. Não foram necessários recortes adicionais além do foco nativo. O lado longo original dos 14 focos variava entre 339 e 1.764 px; nenhum abaixo de 224, dois abaixo de 448 (ampliação, não informação adicional). Ambos os dois menores ficaram indeterminados no modo 448 e nativo.

Para cada vista, declaramos separadamente `peduncle_region` e `spine` (no segundo, `resolved` significa uma aparência de lâmina/fenda estreita bem localizada; não confirmação anatômica independente). `indeterminate` não é ausência. O código não permite `resolved` quando a região não foi declarada visível, recusa entradas duplicadas/incompletas e vínculos de identificadores adulterados; o índice e as declarações são lidos da raiz privada por bytes pinados. Não há classificação, score, inferência ou cálculo de confiança.

## Resultado real do leitor

| Apresentação | Pedúnculo declarado visível | Aparência de espinho/fenda declarada resolvida | Região visível, estrutura indeterminada |
|---|---:|---:|---:|
| Foco 224 | 13/14 | 3/14 | 10 |
| Foco 448 | 14/14 | 6/14 | 8 |
| Foco nativo | 14/14 | 7/14 | 7 |

Dos 8 focos naturais estritos, 3, 5 e 5 tiveram a declaração `resolved`; nos 6 contextuais, 0, 1 e 2. Ocorreu discordância em uma vista que mudou de `resolved` em 224 para `indeterminate` tanto em 448 como no nativo. Isso mostra que a leitura pequena pode aparentar uma estrutura que não fica sustentada numa apresentação mais detalhada. De 448 para nativo houve uma mudança em sentido favorável e nenhuma inversão. Esses são pareamentos de declarações do mesmo leitor, não acertos ou erros medidos contra verdade independente. Nenhuma inferência de ausência anatômica foi feita. Não escolhemos uma classe nominal após ver os resultados.

[Agregado](ACANTHURUS_PEDUNCLE_VISIBILITY_DEV_AGGREGATE.json), SHA-256 `e378cab78f7adc192c9f86471c0e1a084a5a6bd76304254a73d28d38cc44b853`. Duas execuções do agregador reproduziram o mesmo JSON. Declarações congeladas: 224 SHA `c6594ef3c547635e5413922749e494976d7f3984f56fff21fdc3970c99fb777d`; 448 SHA `14b1838eed601d2a71ce9ec9e524fa4d428ab03df166fec7918d8fd09d0b394a`; nativo SHA `ab7d65f55e4ecb162c437cc7ce1f6dab62ba4a6aad749fc099df2382cbaa2ac8`. Antes da consolidação, uma única transcrição de tag opaca no 448 foi corrigida (um caractere, correspondência inequívoca com o painel); não alteramos a declaração. Índice privado SHA `7743f35f00052090c4bf64b3aec30cb260d7d515ee79ea9c6ac038b6f95c38b9`, consolidação SHA `d7ad5e6ba4a56ce00fef6c714a67a1e54a9a1aceb86c87e9b68f90ff2c2a40b7`. Os arquivos privados foram preservados sem redistribuir pixels, IDs, coordenadas ou mapeamento.

## Decisão

Não aumentar a resolução padrão de todas as consultas: o [teste prévio de recuperação DINOv2](ACANTHURUS_DINO_RESOLUTION_20270102.pt-BR.md) indicou custo maior sem melhora de correspondência nominal. A maior resolução parece útil **somente para exame de detalhe quando a região e a estrutura podem ser sustentadas**, e mesmo o nativo deixou 7 de 14 vistas indeterminadas. O caminho mais defensável é preservar o original, solicitar ou selecionar uma vista de detalhe quando existir, localizar a região focal e exigir confirmação específica da estrutura, mantendo a espécie indeterminada se não houver evidência. Um recorte geométrico não preenche estado anatômico nem substitui dupla revisão. Para uso futuro como atributo, ainda são necessárias duas leituras independentes de materiais elegíveis com a estrutura resolvida, associação ao indivíduo, escopo taxonômico e validação prospectiva; as declarações deste leitor são apenas triagem. Não modificar o gate de produção ou a meta de 80%, não promover os sete a rótulos de treino.

```sh
PYTHONPATH=src:. python -m experiments.acanthurus_peduncle_review prepare \
  /privado/bank16 /privado/review-vazio
PYTHONPATH=src:. python -m experiments.acanthurus_peduncle_review aggregate \
  /privado/review --index private-index.json --index-sha256 "$INDEX_PIN" \
  --declarations declarations.json --declarations-sha256 "$DECL_PIN"
PYTHONPATH=src:. python -m unittest discover -s tests -p test_acanthurus_peduncle_review.py
```
