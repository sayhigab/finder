# Cobertura de máscaras reais de peixe por propostas de recorte

31/12/2026 UTC. Ensaio de desenvolvimento, não independente, separado
de identificação de espécies. O [ensaio de presença](ACANTHURUS_BR_DEEPFISH_PRESENCE_DEV_20261231.pt-BR.md)
mostrou que a proposta de caixa, sem limiar, aparece em todas as 19
cenas rotuladas como vazias; escores positivos e negativos se sobrepõem.

## Comparação e escolha prévia

- Máscaras de segmentação do acervo DeepFish: permitem medir pixels
  de peixe preservados por uma caixa e a interseção com a caixa que
  envolve a união das máscaras. Não comprovam cobertura de uma única
  espécie ou estrutura diagnóstica.
- Pontos de localização: maior suporte (3.200 frames), mas ponto
  interno não garante que nadadeiras, cauda ou contorno permaneçam.
- Outro detector genérico: sem pesos seguros e linhagem de licença
  equivalente verificados, seria prematuro substituir o comparador
  atual. Pixels de referência são a prioridade.

Escolha: máscaras, mantendo os mesmos pesos OWLv2, prompt fish, CPU,
pós-processamento e proposta top-1 sem limiar. Fonte [Saleh et al.
2020](https://doi.org/10.1038/s41598-020-71639-x), [arquivo pinado](https://huggingface.co/datasets/Alzayats/DeepFish/tree/6a1b1ade8b3afc5db828bcebb277fbd211972a5c), CC BY 4.0.
O [loader de segmentação](https://github.com/alzayats/DeepFish/blob/1ddd7a62e9a6157992e5ecf7198210933e9fc855/DeepFish/datasets/fish_seg.py)
associa ID ao JPEG e PNG de máscara e usa canal de intensidade
dividido por 255. O [loader de pontos](https://github.com/alzayats/DeepFish/blob/1ddd7a62e9a6157992e5ecf7198210933e9fc855/DeepFish/datasets/fish_loc.py)
usa pontos e contagem; não confundir as duas modalidades.

## Seleção fixa, antes de qualquer inferência ou leitura das máscaras

1. Verificar arquivo integral, SHA-256 e total 7.621.627.392 bytes;
   reconciliar inventário de imagens/máscaras e as 620 linhas do CSV
   mestre com splits 310/124/186, 310 positivas e 310 vazias, 19 habitats.
2. Recriar a seleção anterior por hash, 38 frames. Excluir em bloco
   qualquer prefixo literal antes de `_f[0-9]+` combinado com habitat
   que coincida com uma dessas imagens. O preflight de metadados
   identificou 57 grupos de prefixo em segmentação, 27 em comum
   com seleção anterior; após exclusão, 139 positivos em 16 grupos
   e 140 vazios em 14 grupos. Isto não prova evento independente.
3. Selecionar exatamente um frame por cada grupo remanescente pelo
   menor SHA-256 da semente UTF-8
   `finder-deepfish-mask-prefix-disjoint-v1\\0` (byte nulo final)
   concatenada com ID normalizado; desempate pelo próprio ID.
   Nenhuma seleção com base em aparência, máscara ou escore.
4. Conferir tamanho/digest das imagens anteriores e atuais, recusar
   duplicata exata, verificar decodificação RGB e máscara binária
   sem orientação incompatível, dimensões iguais, foreground
   consistente com rótulo. Falha explícita, sem substituição de frame.
5. Comparar imagem integral, recorte central de 80% e OWLv2. Nas
   positivas, cobertura é a fração de centros de pixels foreground
   contida na caixa; IoU mede sobreposição com caixa que envolve
   todos os pixels positivos, não IoU de segmentação de peixe único.
   Registrar média de área, média/mediana IoU, número com IoU >=0,5,
   média de cobertura e número com cobertura >=0,9. Nas vazias,
   registrar caixas não vazias e faixas de escore. Não escolher limiar.
6. Somente resultados agregados, sem republicar imagens, nomes de
   arquivos, máscaras, vetores, pesos ou resultados individualizados.
   Snapshot local privado com atribuição e hashes permite continuidade.

Como a fonte já foi usada para desenvolvimento e a separação por
prefixo é apenas proxy, este ensaio não é independente. Rótulos e
máscaras não possuem segunda revisão visual independente. São dados
australianos genéricos, sem identificação taxonômica de Acanthurus.
Nenhuma calibração, treino, validação de espécie ou aprovação
automática.

```sh
PYTHONPATH=src:. python -m experiments.deepfish_mask_dev \\
  --archive /caminho/privado/DeepFish.tar \\
  --model-dir /caminho/modelo/owlv2 \\
  --snapshot /caminho/privado/controle-mascaras.zip \\
  --usage development_only_not_independent --threads 4
```

Resultados somente após execução real.

## Executado: 30 cenas reais, 16 máscaras positivas

O arquivo integral foi readquirido após perda do workspace e conferido
pelo SHA-256 dos autores. A seleção fixa aprovou todos os 30 pares
imagem/máscara, 16 positivos e 14 vazios, nenhuma duplicata exata de
imagem entre selecionadas e anteriores e nenhum prefixo literal
anterior reutilizado. Máscaras binárias e dimensões compatíveis; não
houve substituição. Snapshot privado de 4.775.100 bytes foi
verificado e preservado, sem publicar mídia nem IDs.

[Resultados agregados](ACANTHURUS_BR_DEEPFISH_MASK_DEV_AGGREGATE.json),
PyTorch 2.6.0+cpu / Transformers 4.51.3, quatro threads,
mediana 8,26 s por imagem (apenas inferência).

| Método | IoU média caixa da união | IoU >=0,5 (16) | Cobertura média foreground | Cobertura >=90% (16) | Área média |
|---|---:|---:|---:|---:|---:|
| Integral | 0,0476 | 0 | 100% | 16 | 100% |
| Centro 80% | 0,0638 | 0 | 89,80% | 12 | 64% |
| OWLv2 | 0,7743 | 14 | 90,14% | 12 | 4,54% |

O detector conseguiu uma caixa muito mais focal nessas cenas
positivas, preservando em média 90,14% dos pixels anotados. Quatro de
16 ficaram abaixo de 90% de cobertura, portanto não podemos
presumir que estruturas taxonômicas importantes permaneçam. Área
pequena e IoU alta não certificam retenção individual de nadadeira,
cauda ou espécie. A máscara pode ser união de vários indivíduos.

Nas vazias, **14/14 receberam caixas não vazias** novamente.
Escores vazios 0,0504–0,3992 (mediana 0,1396); positivos
0,2437–0,5862 (mediana 0,4632). Faixas sobrepostas, sem limiar
selecionado. Não existe garantia de presença ao retornar uma caixa.
Assim, o caminho promissor é usar propostas como auxílio opcional
para localizar e comparar características, sem cortar de modo
irreversível nem aceitar espécie ou presença automaticamente.
Manter imagem inteira e possibilidade de abstenção. A etapa seguinte
de identificação deve priorizar fontes e diagnóstico de Acanthurus
em vez de acumular novos testes genéricos semelhantes.

Nenhum resultado é acurácia de espécie. Rótulos/máscaras da fonte
não tiveram uma segunda revisão visual independente; prefixos
não são eventos comprovados, e sobreposição com pré-treino
não pode ser excluída.
