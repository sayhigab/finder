# A caixa aponta um peixe, mas a máscara ainda não o garante

02/01/2027 UTC. [Ensaio geométrico anterior](AUTOFISH_CROP_CONTAMINATION_20270102.pt-BR.md) demonstrou perda de anatomia ao eliminar caixas concorrentes. Aqui passamos de coordenadas a **fotografias reais**, sem treinar espécies. O problema específico é separar o peixe focal de outros peixes e do fundo antes de tentar medir caracteres.

## Fonte e protocolo prospectivo

[Bengtson et al., AutoFish, WACV 2025](https://openaccess.thecvf.com/content/WACV2025W/MaCVi/papers/Bengtson_AutoFish_Dataset_and_Benchmark_for_Fine-grained_Analysis_of_Fish_WACVW_2025_paper.pdf), [acervo dos autores](https://doi.org/10.57967/hf/3990), CC BY 4.0. O [plano](AUTOFISH_PIXEL_SEGMENTATION_PLAN.json) foi congelado antes de baixar as imagens: pelo menor SHA256 lexicográfico do prefixo e caminho, uma cena de cada estrato (quadros 1–40 e 41–60) em cada grupo de teste autoral 10, 14, 20 e 21, sem reposição nem escolha por desempenho. Grupos 5 e 22 permanecem em quarentena devido ao conflito de identificador relatado antes. Todos os oito PNG originais foram adquiridos e verificados na revisão do autor, sem baixar os demais 1.492. O [recibo](AUTOFISH_PIXEL_SEGMENTATION_RECEIPT.json) contém os oito caminhos, tamanhos, SHA256 e URLs exatos. São 2464 × 2056 pixels. Os arquivos e atribuição são mantidos privados; não há imagens nem pesos no GitHub.

O recorte é prospectivo, mas não é um teste de classificação nem de detecção independente: as **caixas de entrada são fornecidas pelos autores**, e os polígonos de referência foram produzidos com apoio do SAM e revisão manual. Os peixes estão mortos em uma esteira na Dinamarca; a modalidade não representa cardumes subaquáticos brasileiros. São 37 aparições separadas e 77 em contato/sobreposição, quatro grupos; os 37 identificadores nominais do primeiro estrato reaparecem no segundo, portanto 77 identificadores distintos, não 114 indivíduos independentes. Uma imagem por grupo/estrato não permite generalizar a desempenho em campo.

## Cinco comparadores

A: caixa anotada integral. C: caixa menos caixas de outros peixes (geometria). G: GrabCut, três iterações, contexto acolchoado em 12% ao redor da caixa, resolução nativa, sem modelo treinado. H: GrabCut com a mesma caixa e contexto, sementes definitivas de primeiro plano nos 20% centrais de largura/altura sem caixas concorrentes; se não houver centro exclusivamente atribuído, abstenção, sem inventar semente. O centro pode ainda ser fundo, e uma sobreposição de caixas não equivale a sobreposição de pixels de peixes. D: máscara de referência (oráculo, não implementável como predição).

Os métodos G/H recebem pixels e caixas, nunca polígonos nem categoria. Os polígonos só são rasterizados para pontuar o resultado depois de gerar todas as máscaras da cena. Qualificação ilustrativa: retenção >=80%, concorrência exclusiva e compartilhamento <=5% cada, e alvo não vazio. Não é limiar operacional de confiança; a medida não certifica nadadeiras nem espécie. O fundo é medido em relação à área retida, e IoU em relação à máscara de referência. Cada indivíduo tem peso igual dentro de cada estrato.

| Estrato/método | Retenção | Concorrência exclusiva | Fundo | IoU | Qualificação |
|---|---:|---:|---:|---:|---:|
| Separado A | 99,98% | 6,17% | 58,09% | 39,72% | 24/37 |
| Separado C | 90,45% | 0,00% | 57,27% | 40,56% | 29/37 |
| Separado G | 83,45% | 0,26% | 20,56% | 74,05% | 29/37 |
| Separado H | 88,61% | 0,26% | 15,03% | 76,36% | 31/37 |
| Separado D | 100% | 0% | 0% | 100% | 37/37 |
| Contato A | 99,98% | 39,88% | 37,68% | 36,39% | 3/77 |
| Contato C | 40,55% | 0,02% | 50,70% | 23,81% | 10/77 |
| Contato G | 49,47% | 25,52% | 20,15% | 36,68% | 12/77 |
| Contato H | 43,10% | 5,89% | 9,39% | 33,59% | 12/77 |
| Contato D | 100% | 0% | 0% | 100% | 77/77 |

O modelo de cor por GrabCut melhora a interseção em fotos separadas, porém **não resolve a associação em peixes sobrepostos**. H se abstém 1/37 e 34/77; G devolve 9 máscaras vazias em contato, 12 sem nenhum pixel do peixe focal. H tem 34 sem alvo em contato. C deixa sete vazias, ainda com perda média de 59,45% do alvo. A fração média compartilhada em contato foi 0,17% (A/D), 0,00% (C, arredondada), 0,74% (G), 0,03% (H). A média de H inclui as abstenções como retenção zero; não são casos bem-sucedidos. Em contato, G e H qualificam somente 12/77 cada, sem afirmar que são os mesmos indivíduos. A redução de fundo ou a produção de uma máscara não certifica a identidade do peixe.

CPU no computador cloud, OpenCV 4.13.0. Uma thread configurada, execução única, custo por chamada GrabCut (não incluindo decode, máscaras de referência ou agregação), com outros testes locais parcialmente concorrentes:

| Estrato | G mediana / P90 | H mediana / P90 |
|---|---:|---:|
| Separado | 3,28 / 10,44 s | 2,56 / 11,50 s |
| Contato | 2,98 / 9,22 s | 1,18 / 9,63 s |

H pode terminar rapidamente ao se abster; não significa segmentação correta mais veloz. Não é benchmark no PC de Gabriel, nem latência total do Finder. Não repetimos a execução nativa longa; congelamos o resultado e o código para replay sem retocar os limiares.

## Decisão

Não adotar G ou H como solução de identificação ou de associação anatômica em cardumes. H é uma linha de base útil para cenas isoladas e para explicitar abstenção geométrica, mas não uma autorização para usar uma cabeça ou cauda específica. C continua somente como sinal de risco. Três caminhos para o próximo teste: (1) continuar ajustando cor/GrabCut, barato em dependências porém frágil e lento aqui; (2) apostar em [MobileSAM](https://github.com/ChaoningZhang/MobileSAM), pesos pequenos e Apache 2.0, mas pede integração de código/pesos PyTorch externos; (3) experimentar [SAM2.1 Hiera Tiny](https://huggingface.co/facebook/sam2.1-hiera-tiny), Apache 2.0, 156 MB safetensors com [hash publicado](https://huggingface.co/facebook/sam2.1-hiera-tiny/blob/da4f09582a0488fcc80d5ec7c828062f6abc0d52/model.safetensors) e [API nativa de caixas e múltiplos objetos](https://huggingface.co/docs/transformers/v4.57.3/en/model_doc/sam2). O terceiro caminho oferece mais controle de integridade e potencial de reutilizar o encoder por cena, a medir, não presumir. Não baixamos nem executamos esse modelo nesta etapa. Se for avaliado com AutoFish, a origem SAM das máscaras limita independência. Um ensaio posterior com anotações independentes de imagem subaquática e peixe focal explicitamente identificado é necessário antes de uso em campo.

O piloto brasileiro continua Acanthurus; nenhum exemplar AutoFish compõe treino ou validação de espécies. [Resultado agregado](AUTOFISH_PIXEL_SEGMENTATION_DEV_AGGREGATE.json), [tempos](AUTOFISH_PIXEL_SEGMENTATION_CPU_TIMING.json), [código](../../experiments/autofish_pixel_segmentation.py). Reprodução com fonte exata e pacote OpenCV:

```sh
PYTHONPATH=src:. python -m experiments.autofish_pixel_segmentation \
  /privado/annotations.json docs/fish-keys/AUTOFISH_PIXEL_SEGMENTATION_PLAN.json \
  docs/fish-keys/AUTOFISH_PIXEL_SEGMENTATION_RECEIPT.json /privado/pixels \
  /privado/timing.json > /privado/aggregate.json
```

O resultado único foi produzido com os mesmos algoritmos do commit publicado (o pino explícito do recibo foi acrescido ao código durante a longa execução, sem mudança de método); o SHA do recibo real coincide. Seis testes sintéticos passaram, e 977 dos 989 testes da suíte completa passaram (12 pulados); CI do código verde em 10/10 jobs. A verificação confirma execução e integridade, não a transferência para Acanthurus.
