# Controles reais para a etapa de localização de peixes

31/12/2026 UTC. Uma proposta de caixa não equivale à presença de um
peixe. Precisamos de cenas reais sem peixe, cenas com vários indivíduos e
oclusão, separadas das imagens de reconhecimento de espécie. Não
pretendemos usar uma base australiana para interpretação taxonômica
brasileira.

## Três alternativas

- **Controles sintéticos:** fundos uniformes e texturas produzidos pelo
  Finder permitem verificar o comportamento determinista de uma proposta
  sem limiar. Não representam água real nem permitem inferir taxa de
  falsos positivos em mergulhos.
- **DeepFish, Saleh et al., 2020:** [artigo](https://doi.org/10.1038/s41598-020-71639-x),
  [registro JCU](https://doi.org/10.25903/5f617fb6d6e0e),
  [mirror oficial](https://huggingface.co/datasets/Alzayats/DeepFish/tree/6a1b1ade8b3afc5db828bcebb277fbd211972a5c).
  Licença declarada CC BY 4.0. A [página dos autores](https://alzayats.github.io/DeepFish/)
  informa 39.766 frames de 20 habitats costeiros australianos, 17.409
  com peixe e, por diferença, 22.357 sem peixe; 3.200 com pontos,
  620 com máscaras. A classificação publicada é presença genérica, sem
  nomes de espécies. O artigo descreve divisão por habitat e seleção
  aleatória de frames por classe, não por instalação ou vídeo; a
  independência por evento precisa ser reconstruída. As contagens não
  equivalem a indivíduos, vídeos ou eventos independentes.
- **FathomNet:** [registro de dados](https://registry.opendata.aws/fathomnet/)
  possui licenças por imagem e anotação. Uma imagem sem caixa de peixe
  não prova ausência; anotações podem ser incompletas. Melhor fonte para
  controles positivos com peixes explícitos, desde que verifique licença,
  anotação, origem e evento. Não assumir que todo acervo seja CC BY.

**Escolha**: DeepFish para controles genéricos reais, somente após
verificação da mídia e da estrutura de grupos. O arquivo oficial
`DeepFish.tar` tem 7.621.627.392 bytes, SHA-256
`8acabb8a314fa8eb45fa9cc6829c84bdc127b1f8f605f2e152304e98b6dbb46c`.
Preflight HTTP Range na revisão fixada respondeu 206, com intervalos
exatos de 65.536 bytes e 8 MiB. Os primeiros 8 MiB contêm 76 cabeçalhos
JPEG cujo prefixo, antes do número de frame, é o mesmo
(`Classification/7117/empty/7117_no_fish_2`); isso evidencia uma
possível série temporal, não 76 controles independentes. Não
decodificamos imagens, não verificamos o hash do tar integral, não
selecionamos amostras nem produzimos pontuação. Evitar baixar 7,1 GiB
repetidamente; verificar espaço livre e o SHA integral quando se fizer
a aquisição, indexar cabeçalhos sem extrair tudo e separar por
proveniência antes de uma seleção cega. Um prefixo de nome de arquivo
não basta para certificar evento biológico.

## Comparadores de detector menores

- [FathomNet MegaFishDetector](https://huggingface.co/FathomNet/megafishdetector/tree/f10558d4d95f770b06b9bbe0d2c8157401270e76):
  cartão MIT e artefato YOLOv5s de 14.378.493 bytes, mas arquivo PT de
  serialização Python. Não carregar pickle irrestrito, e confirmar
  termos da linhagem e artefato seguro antes de integrar.
- [D-FINE Small Objects365](https://huggingface.co/ustc-community/dfine-small-obj365/tree/2f6da2b7f591abc61a55beda9debd67aca3ef4d3):
  42.966.548 bytes safetensors, classe Other Fish (104). Contudo,
  [termos de Objects365](https://www.objects365.org/download.html) limitam
  o dataset a propósito acadêmico e o [README oficial D-FINE](https://github.com/Peterande/D-FINE)
  alerta que os checkpoints derivados não estão automaticamente
  liberados comercialmente. Não selecionar para o motor distribuível.
- [RT-DETR R18 tilápia](https://huggingface.co/silvaamayaisaias/acuivision-rtdetr-r18-tilapia/tree/f61e4e43525e864b8cc634be33c7a0ac3883cbff):
  cartão Apache-2.0, safetensors de 80.498.392 bytes e uma classe
  genérica de peixe; relata apenas 16 frames de um vídeo de teste
  em tanque, precisão 0,0955 e AP50 0,2886. O estudo
  [TilapiaVision](https://doi.org/10.1016/j.dib.2026.113182)
  confirma a modalidade de canal experimental de aquicultura, não recife.
  Não justifica substituição do detector atual.

Nenhum comparador foi carregado neste preflight. Nenhum novo dado de
espécie, nenhum treino, resultado de acurácia ou conjunto independente
do Brasil. Prioridade do Finder continua identificação de Acanthurus,
com validação científica separada da etapa de localizar o peixe.
