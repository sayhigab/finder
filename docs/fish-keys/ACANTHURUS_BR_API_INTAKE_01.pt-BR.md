# Acanthurus BR — prova de pré-triagem API, rodada 01

30/12/2026. **Metadados candidatos de desenvolvimento, nenhuma imagem nova baixada neste ensaio, sem validação, independência ou treino.** A busca direta em artigos/acervos continua complementar; esta rota automatiza a inspeção inicial de fontes comunitárias publicadas em infraestrutura de biodiversidade.

## Entrada fixada

- Três buscas de ocorrência GBIF, espécies exatas, país BR, mídia StillImage: 67 *A. bahianus*, 113 *A. chirurgus*, 163 *A. coeruleus* (343 registros). Sete registros de coleção continham imagens de páginas de accession register, não fotografias dos peixes.
- 186 mídias com licença individual BY4 ou CC0 em 113 observações iNaturalist distintas foram encontradas no filtro preliminar. Consultas oficiais de metadados a essas 113 observações com o place BR 6878 retornaram 104. Nem GBIF nem iNaturalist publicam, por esta contagem, rótulos independentemente confirmados.
- Prioridade conhecida antes do ensaio: 24 IDs de fotos e 21 de observações já vistos/catalogados; 19 identidades de observador cruzadas. Não se presume que o histórico conhecido cubra toda exposição anterior. O plano e snapshots ficam privados.

## Resultado do adaptador

A primeira execução, conservadora, recusou ocorrências por exigir o antigo valor `PRESENT`. A [mudança oficial de vocabulário GBIF em novembro de 2026](https://data-blog.gbif.org/post/sql-downloads-col-xr/) confirmou que `DETECTED` é seu equivalente atual. O código passou a aceitar apenas ambos os valores positivos exatos, com testes de rejeição dos demais. Nenhum outro critério foi relaxado.

| Resultado da triagem | Contagem |
|---|---:|
| Observações inéditas cruzadas e selecionadas como candidatas | 85 |
| *A. bahianus* | 10 |
| *A. chirurgus* | 42 |
| *A. coeruleus* | 33 |
| Observadores com candidatos | 14 |
| Observadores ainda não conhecidos no banco | 1 |
| Fotos adicionais da mesma observação, não contadas | 40 |
| Observações previamente conhecidas | 19 |

Os 232 registros sem snapshot correspondente ou com conflito incluem principalmente registros fora do filtro inicial de licença por foto, que deliberadamente não foram consultados. Sete registros não eram do dataset ou modalidade declarada. Esses motivos não constituem uma estimativa de prevalência populacional.

O [adaptador offline](API_PHOTO_INTAKE.pt-BR.md) foi executado duas vezes sobre o plano fixado, produzindo exatamente os mesmos bytes. SHA-256 do plano: `95a9954702dcd5e3b8d8b8cd8528cdc03d1e6b9dfb3fc13cfe86f29fb56f90b4`. SHA-256 do manifesto privado de candidatos: `3f70b48890fdfa278fa327bbf2c2d7e530546bf1421620aa6a3a53e756aac0d4`.

## Decisão prática

A automação torna a busca inicial escalável, mas o número de observadores novos (um) revela concentração. Não baixar todos os 85 indiscriminadamente: priorizar fontes distintas, exemplares focais, qualidade, fases/poses documentadas e evidência taxonômica. A triagem não atribui independência individual, não certifica fotos como elegíveis a modelos e não resolve o conjunto independente brasileiro. Manifestações individuais, localizações, identificadores e fotos não são publicados.
