# Terços geométricos não equivalem a regiões anatômicas

02/01/2027 UTC — ensaio de geometria **com coordenadas anotadas por terceiros**, não detecção de pontos em imagens, nem reconhecimento taxonômico. O problema é decidir se basta dividir uma caixa de peixe em regiões de cabeça, tronco e cauda para o motor selecionar caracteres. A comparação é otimista: mesmo a extensão é obtida dos pontos anotados, e a orientação anterior/posterior é fornecida pelo par cabeça–forquilha. Nenhum método recebe pixels.

## Fonte e independência

- Biderman et al. (2024), [Nature Methods 21:1316–1328](https://doi.org/10.1038/s41592-024-02319-1), experimento com *Gnathonemus petersii*. Um peixe mormirídeo no tanque é registrado simultaneamente em vista direta e nos reflexos superior e lateral. São 17 pontos por vista. Os autores descrevem inferência de coordenadas ocultas por PPCA **somente** na parte InD; não a utilizamos para pontuar.
- [Whiteway et al., Lightning Pose dataset: mirror-fish](https://doi.org/10.6084/m9.figshare.24993363.v1), depósito original: [API Figshare](https://api.figshare.com/v2/articles/24993363), consultada HTTP 200. O campo `license` retornou nulo; não inferimos licença pelo acesso público. O repositório publicado pelo próprio grupo do projeto [Paninski Lab, revisão fe92b48dfcab5a2e6a6ef48a4bbd9e09b6444e36](https://huggingface.co/datasets/paninski-lab/mirror-fish/tree/fe92b48dfcab5a2e6a6ef48a4bbd9e09b6444e36) declara CC BY 4.0 no cartão, confirmado nos metadados da API e README pinado. Usamos somente metadados tabulares deste publicador, não o ZIP original, as fotos ou vídeos. O campo nulo não confirma uma licença no Figshare nem demonstra uma restrição contrária.
- SHA-256 dos arquivos usados: `CollectedData_test.csv` (99.858 B) `3bfcddcba2ac5bde934128cfcc53bca43202c5275da7a0f854f490d699418178`; `CollectedData.csv` (314.082 B) `23b92493a50a42a40da65aca08b67052c4ad85d35536b118f218a6cb384000ce`. `project.yaml` (865 B, SHA `dac769ddb48f2cb4860fe96ea14e99d0ff57836c701ada369ad9dc97e2cca3d0`) confirma a ordem dos 51 pontos. A configuração distribuída menciona dimensões e caminho divergentes do README; não a executamos nem usamos para pressupor uma escala em pixels. Não redistribuímos coordenadas ou identificadores privados dos quadros.
- Conferência estrutural: 373 linhas InD / 28 pastas de sessão; 94 OOD / 10 pastas de sessão; zero pastas comuns entre os dois arquivos. A primeira tabela foi usada exclusivamente para esta checagem. Os autores declaram separação de sessões/animais, mas os nomes de pastas não fornecem uma associação independente inequívoca de indivíduos. Não convertemos 94 quadros (nem 282 vistas) em indivíduos independentes. As métricas macro são por pasta de sessão, não por peixe, espécie ou expedição brasileira.

## Protocolo e resultado

[Plano congelado antes da avaliação](MIRROR_FISH_AXIS_PLAN.txt). Comparação de três métodos sem treino, seleção por desempenho ou ajuste dos limites: A, maior dimensão horizontal ou vertical da extensão dos pontos; B, eixo principal da nuvem de pontos, obtido por covariância; C, eixo que liga cabeça e forquilha, uma referência privilegiada. Todos usam a projeção do mínimo/máximo dos pontos observados para dividir o intervalo em terços. A/B recebem a direção verdadeira de C. A exigência é que cabeça esteja no primeiro terço, o ponto médio no segundo, e o pedúnculo e a forquilha no último. O método não tenta adivinhar pontos faltantes ou usar a anotação como se fosse saída do Finder. O teste não avalia o detector nem a segmentação, e não comprova que a orientação possa ser encontrada automaticamente.

Foram elegíveis 224 de 282 vistas possíveis (82 diretas, 68 superiores, 74 laterais); nas 58 demais faltava ao menos uma das quatro coordenadas requeridas. Houve 4 quadros sem vista elegível, 10 com uma, 26 com duas e 54 com três. Faltava a forquilha em 10/22/17 vistas, respectivamente, sem imputação dos valores. Nenhum caso completo produziu eixo degenerado/abstenção algorítmica; as falhas abaixo são violações reais da regra de terços nos pontos anotados.

| Método | Todas as 4 condições (224 vistas) | Macro por sessão (10) | Cabeça | Meio | Pedúnculo | Forquilha |
|---|---:|---:|---:|---:|---:|---:|
| A imagem | 140/224 | 64,20% | 195 | 175 | 173 | 222 |
| B PCA | 149/224 | 68,20% | 206 | 171 | 179 | 224 |
| C eixo anotado | 149/224 | 68,04% | 213 | 165 | 173 | 224 |

Considerar as três perspectivas separadamente não resolve o problema. Nos 80 quadros com duas ou três vistas elegíveis, a qualificação discordou entre as vistas em 45/80, 56/80 e 55/80 para A/B/C. Resultados diretos, superiores e laterais por método, além de denominadores de visibilidade, estão no [JSON agregado](MIRROR_FISH_AXIS_SCREEN_AGGREGATE.json). Nenhuma dessas discordâncias é uma contagem de erros de espécie. A comparação original e a reexecução produziram o mesmo SHA `db4455bee80043b33931ab1e9b64f88b933f91b40024cb5a4304a8eab84e7960`; uma segunda implementação vetorial independente com SVD/NumPy reproduziu as contagens de cada vista/âncora e as três médias macro por sessão.

## Decisão de engenharia

Não basta rotacionar a caixa pela orientação mais longa, nem pela PCA: o ganho sobre A é pequeno, e mesmo C (que sabe a direção usando rótulos humanos) falha em 75 vistas elegíveis. Para *Acanthurus*, ainda precisamos verificar separadamente se cabeça, flanco, margens de nadadeiras e região do espinho caudal estão visíveis e ligados ao indivíduo focal. Um recorte aproximado pode ser oferecido como hipótese, jamais como prova de que contém a estrutura. Na ausência de localização confirmada, não converter o recorte vazio em caráter ausente. O animal deste ensaio é de outra família, em ambiente experimental com espelhos, e a anatomia/pose não reproduz o recife brasileiro. As porcentagens **não estimam localização de pontos do Finder, transferência a Acanthurus, ou acurácia de espécie**, nem justificam alterar limiares de produção.

Próxima etapa útil: obter anotação prospectiva efetiva dos caracteres visíveis do próprio gênero em fotos elegíveis. Um detector de pontos precisa ser medido contra referências independentes. Não usar coordenadas deste laboratório para treino de peixe brasileiro. Não foram adquiridas fotos, nem trocado o piloto.

```sh
PYTHONPATH=src:. python -m experiments.mirror_fish_axis_screen \
  /privado/CollectedData.csv /privado/CollectedData_test.csv
PYTHONPATH=src:. python -m unittest discover -s tests -p test_mirror_fish_axis_screen.py
```
