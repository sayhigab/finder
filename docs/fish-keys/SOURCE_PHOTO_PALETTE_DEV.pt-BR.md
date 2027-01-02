# Paleta de cor em corpo focal e regiões: ensaio de desenvolvimento

Hipótese fixa: distribuição de cor por pixel no corpo focal ou nas duas
regiões anatômicas previamente revistas pode ajudar na recuperação nominal
de referências. Compara quatro alternativas, **sem treino, fitting,
pesos/modelos, aparência de classe inferida, ou confirmação de cor
biológica**. É uma comparação de descritores de imagens já vistas e não
independentes. Não ajustar bins, pesos, seleção ou métodos após resultados.

## Protocolo de cor fixo (v1)

`rgb8_hsv12x4x4_chroma12x12_zero_l1_bhattacharyya_v1`

Os mesmos pixels RGB opacos de cada recorte já fixado são computados em
blocos de 128 linhas, sem redimensionamento/interpolação adicional,
correção de balanço de branco, fundo removido, pixel escolhido, máscara
ou normalização de brilho adaptativa. Cada pixel entra exatamente uma vez.

- **HSV:** conversão de 8 bits do Pillow; histograma conjunto com H=12, S=4,
  V=4 bins (192 células). Índice de cada canal = floor(valor × bins/256).
  O brilho V está incluído. A convenção H=0 do Pillow para saturação zero
  não é observação de matiz; não se interpreta esse bin biologicamente.
  A descontinuidade circular do matiz na fronteira 0/255 é uma limitação.
- **Cromaticidade RGB relativa:** nos valores RGB codificados de 8 bits,
  soma T=R+G+B. Para T>0, histograma conjunto 12×12 de R/T e G/T,
  bins floor(12 × razão), limitados a 11 no extremo 1. B/T é implícito,
  e magnitude T não é usada. T=0 tem um bin adicional separado
  (145 células no total), pois a cromaticidade é indefinida. Não atribuir
  artificialmente uma cor a pixel preto.
- Ambos são histogramas de contagens normalizados por L1 (cada histograma
  soma 1). Similaridade de Bhattacharyya, produto interno de suas
  raízes quadradas, sem qualquer treinamento ou ajuste.

A multiplicação escalar uniforme de R,G,B preserva as razões apenas quando
não há clipping/arredondamento relevante e os valores não zeram.
O teste sintético verifica essa propriedade em um intervalo inteiro sem
clipping, não prova invariância a iluminação real. Ganho diferente por canal,
turbidez, profundidade, absorção espectral da água, flash, exposição,
compressão e fundo podem alterar ambos os descritores. RGB codificado
não é cromaticidade física em luz linear. A região manual não contém
necessariamente somente tecido, e uma distribuição de pixels não
estabelece uma cor ou característica taxonômica observada.

## Quatro alternativas, mesma população

1. HSV no recorte focal;
2. HSV em caudal posterior e margem dorsal, média igual dos coeficientes
   das duas regiões do **mesmo** vizinho;
3. cromaticidade no recorte focal;
4. cromaticidade nas duas regiões, média igual dos coeficientes do mesmo
   vizinho.

Não misturar regiões de vizinhos diferentes nem ponderar uma região pelo
seu número de pixels. Desempate determinístico por SHA, conforme comparador
anatômico. Nenhuma seleção por resultado.

## Execução offline

Reutiliza exatamente os manifestos privados de
[SOURCE_PHOTO_PARTS_DEV.pt-BR.md](SOURCE_PHOTO_PARTS_DEV.pt-BR.md): registro
original, caixas focais e caixas das duas regiões acordadas por dois leitores
antes dos resultados. Mantém regras owner-only POSIX, fora Git, sem links,
basenames distintos e hashes independentes de todos os manifestos e originais.
Mantém IoU, área e pisos de pixels (focal 160×90; cada região 50×30).
Ausência, desacordo, marca e região abaixo de piso excluem a foto de **todas**
as alternativas, sem imputação. Reusa a seleção/crop e o filtro de
SHA/evento/crédito do comparador anatômico (incluindo ausência de proveniência
e componentes transitivas no registro completo, mesmo fora do subconjunto
com regiões, `leave_declared_provenance_component_out_v2`).

Exemplo (variáveis com pins dos seus manifestos, nenhum peso necessário):

```sh
PYTHONPATH=src python -m finder_audit.source_photo_palette \
  --private-root /caminho/privado \
  --usage development_only_not_independent \
  --registry registry.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes boxes.json --boxes-sha256 "$BOXES_SHA256" \
  --holds current-holds.json --holds-sha256 "$HOLD_SHA256" \
  --regions regions.json --regions-sha256 "$REGIONS_SHA256"
```

O manifesto atual de retenções por direitos é obrigatório, mesmo quando a lista está vazia.
Deve corresponder ao registro pinado; use caixas e regiões filtradas se houver retenções.
O recibo contém `rights_hold_manifest_sha256`. Resultados antigos continuam históricos,
não constituem revisão atual dos direitos. Veja [o protocolo de retenção](SOURCE_PHOTO_RIGHTS_HOLD_DEV.pt-BR.md).

A consulta-alvo precisa de vizinho nominal da mesma espécie e contraclasse
após os mesmos filtros. *A. tractus* é só distrator. Menos de dois táxons-alvo
com consulta suportada retorna status abstain e comparações vazias.
Mesmo com suporte operacional, a saída não representa avaliação científica.

Usa somente NumPy e Pillow existentes, sem serviços externos, rede,
download, instalação, model weights ou gravação de descritores/imagens.
A resposta JSON contém pins, contagens comuns, exclusões, acertos nominais
e denominador comum por método, confiança null e flags explicitamente
negativas de treino, validação, independência, elegibilidade e confirmação
de cor biológica. Não imprime nomes/IDs individuais, caminhos, imagens,
histogramas privados, escores individuais ou percentuais.
