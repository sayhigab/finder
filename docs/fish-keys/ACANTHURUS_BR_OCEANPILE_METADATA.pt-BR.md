# Acanthurus brasileiro — pré-triagem OceanPile (30/12/2026)

**Decisão:** somente auditoria de metadados. Não usar como fonte de treino, calibração ou teste do piloto sem recuperar a origem e os direitos de cada mídia. Nenhum ativo admitido, nenhuma imagem inspecionada, nenhum novo fato diagnóstico. A mera presença de nomes em arquivos não prova identidade do indivíduo nem validação visual.

## Fontes e escopo

- Xue et al., [OceanPile v3](https://arxiv.org/html/2605.00877v3), 29/12/2026, em particular Data Collection, Data Preprocessing, Data Records e Technical Validation; DOI arXiv 10.48550/arXiv.2605.00877. O trabalho agrega fontes de imagens de terceiros (WildFish 2018, WildFish++ 2021, SCoralDet e CoralVQA, referências 30–32 e 41), documentos e sonar, além de coletas AUV próprias na região chinesa de Zhoushan. A China não é evidência de aquisição brasileira.
- [OceanCorpus, revisão fecbddc5ce3900931c90a2bc87ac9f4964de7843](https://huggingface.co/datasets/zjunlp/OceanCorpus/tree/fecbddc5ce3900931c90a2bc87ac9f4964de7843).
- [OceanInstruction, revisão d31c5f2d15c5cd5781afc000cf6a58ea4d8fe616](https://huggingface.co/datasets/zjunlp/OceanInstruction/tree/d31c5f2d15c5cd5781afc000cf6a58ea4d8fe616).
- [OceanBenchmark, revisão 640b00c5f84c4bb42425ce8214762fd2e5745216](https://huggingface.co/datasets/zjunlp/OceanBenchmark/tree/640b00c5f84c4bb42425ce8214762fd2e5745216).
- [WildFish, página dos autores](https://peiqinzhuang.github.io/WildFish/), DOI [10.1145/3240508.3240616](https://doi.org/10.1145/3240508.3240616); WildFish++ DOI [10.1109/TMM.2020.3028482](https://doi.org/10.1109/TMM.2020.3028482). A página original oferece acesso ao conjunto, mas não apresenta liberação individual CC BY, CC0 ou domínio público. O rótulo MIT no agregador não prova que a cadeia de direitos de imagens derivadas autoriza o uso pretendido.

A revisão v3 descreve separação de fontes do benchmark, deduplicação e revisão humana amostral de instruções; não são equivalentes à certificação taxonômica de cada peixe, identidade, evento, fotógrafo ou independência do piloto. A tarefa Marine Organisms VQA inclui reconhecimento e conhecimento biológico; o resultado de 48,52% do Qwen3-VL-8B ajustado (9,96% antes) é julgamento de respostas multimodais, não top-1 de espécie na costa brasileira e não é resultado Finder.

## Inventário de nomes de arquivos

Consulta API pública `/api/datasets/zjunlp/OceanCorpus/revision/<sha>`: 38.962 entradas em siblings, 22.562 caminhos JPG em `Open-Dataset/FishData/`, nenhum manifesto não-imagem nesse diretório. A listagem paginada do subdiretório `WildFish_part1/WildFish_part1` passa por toda a faixa alfabética de Acanthurus nas páginas 2 e 3 de 1.000 entradas; o resultado concorda com a busca em todos os siblings. Nomes nominais de 19 espécies do gênero, sem confirmação de conceito aceito ou de qualidade.

| Táxon fixado no piloto | AphiaID | Caminhos JPG com nome literal |
|---|---:|---:|
| A. bahianus | 159578 | 42 |
| A. chirurgus | 159580 | 71 |
| A. coeruleus | 159581 | 129 |
| A. tractus (controle) | 301914 | 0 |
| A. monroviae (controle) | 126750 | 0 |

São 242 caminhos nominais, não 242 indivíduos, nem capturas independentes. Não reinterpretar bahianus antigo como tractus sem evidência taxonômica. Não há como separar fotografias naturais, aquário ou exemplares laterais controlados apenas pelo nome do arquivo. Sem original, fotógrafo, data, país, voucher ou evento, são zero ativos elegíveis; a agregação de WildFish não é nova origem independente.

## Metadados de instruções e benchmark

Para pesquisar os cinco binômios (separadores espaço/underscore/hífen) e AphiaIDs, foram lidos apenas JSON/CSV textuais:

| Arquivo na revisão fixada | Linhas | SHA-256 | Menções literais aos cinco |
|---|---:|---|---:|
| OceanCorpus `Open-Dataset/OceanVision/OceanVision_train_data.json` | 1.365 | `7f782e672826781f96da05a9c36093adf23a017e849a8db28e0fe6f0b1009c85` | 0 |
| OceanInstruction `Bio/data.csv` | 1.365 | `9b4a4c490672a698022eb0eb902e18b933dd406310d37d8e7d574d1dfbd11b85` | 0 |
| OceanBenchmark `Bio/OceanVision_test_data.json` | 472 | `22252764140611829d0fa567cf25998d90f1c58e2a59174f8c942925e14c81c6` | 0 |

Campos JSON: caminho, categoria e prompt; CSV: input, output, image_path, source (a mesma etiqueta de origem de treino em todas as linhas). Não há campos de direitos individuais, voucher, observação/evento, país e data. O benchmark também tem CSV/parquet maiores com possível representação de imagens; não foram auditados de forma integral para evitar acesso desnecessário a pixels. Os zeros acima são do escopo textual identificado, não ausência global dos táxons no OceanPile.

## Dupla leitura e reconciliação

Uma segunda leitura independente da revisão arXiv v3 e dos três repositórios reconfirmou as revisões, os três totais de linhas e a ausência literal dos cinco táxons/IDs nos arquivos textuais auditados. Também releu a variante JSON LlamaFactory de treino (1.365 linhas, sem menções) e verificou independentemente a faixa alfabética das páginas 1–3 do diretório WildFish: os mesmos 42/71/129/0/0 caminhos e 19 nomes de espécies. A primeira leitura adicional verificou a listagem completa do repositório. Não foram abertos JPGs.

A segunda leitura observou 1.365 basenames compartilhados entre os dois recursos de treino e 448 basenames coincidentes entre o treino e o benchmark. Nomes podem ser reutilizados a partir de uma numeração reiniciada; coincidência de basename não demonstra compartilhamento de pixels. Não contradiz por si só a afirmação metodológica de separação no artigo, mas tampouco permite validar independência para Finder sem origem e hashes individuais. Nenhuma inferência de identidade foi feita.

**Próximo passo:** somente se um acervo de origem fornecer vínculo verificável do indivíduo/captura e permissão explícita por imagem, reaplicar o [gate de aquisição](ACANTHURUS_BR_INTAKE_GATE.pt-BR.md). Não baixar o corpus de 22.562 imagens, reaproveitar o conjunto como teste, ajustar classes ou treinar head com estas referências. O motor compartilhado e os pisos prospectivos permanecem inalterados.
