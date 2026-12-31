# Acanthurus bahianus — novas fotos brasileiras históricas para desenvolvimento

31/12/2026 UTC. A prioridade é preencher a escassez de *A. bahianus*, sem
consumir potenciais observações recentes destinadas à validação independente.
Comparação das alternativas nesta rodada:

- Folheto fotográfico de [Alcatrazes, CEBIMar/USP (2022)](https://cebimar.usp.br/blog/acervo-e-comunicacao-folhetos-educativos/):
  mostra o alvo com crédito coletivo de três fotógrafos, mas não confirma
  direitos da foto individual. A política institucional anterior do banco
  [Cifonauta](https://www5.usp.br/noticias/novo-site-revela-milhares-de-imagens-de-organismos-oceanicos/)
  limita uso comercial. Nada foi copiado dessas fontes.
- Banco público de morfometria [Vignaud et al. (2025)](https://doi.org/10.6084/m9.figshare.26310469):
  registro DataCite CC BY 4.0, coordenadas TPS e estágios de desenvolvimento;
  não arquivos originais de câmera. API Figshare HTTP 403, não acessamos
  os arquivos. Não substitui fotografias nem rótulos-alvo brasileiros.
- iNaturalist BR, anterior a 2024, com conferência GBIF por mídia: fonte
  viável para complementar a coleção documental, sem afirmar independência.
  Escolhemos esta rota porque a busca já havia identificado observações
  antigas cuja mídia ainda não constava no registro operacional.

## Seleção anterior aos pixels

[Consulta exata iNaturalist](https://api.inaturalist.org/v1/observations?taxon_id=1032318&place_id=6878&quality_grade=research&captive=false&photo_license=cc0%2Ccc-by&per_page=100&d2=2023-12-31):
10 observações, 21 fotos com licença permissiva declarada, todas com
rótulo nominal *A. bahianus*. Exigimos rótulo do táxon e da comunidade
exatos, qualidade research, não cativa, zero desacordo, licença de mídia,
atribuição e dimensões mínimas de 400 pixels em cada eixo. Cruzamos IDs
com as mídias/observações reconhecíveis do banco 16, descartando quatro
observações já conhecidas. Para cada uma das seis restantes, escolhemos
uma fotografia de maior área original, com desempate pelo menor ID, sem
inspecionar pixels. A triagem selecionou 3 observadores e 4 observador-dias,
que são proxies, não grupos verificados. Nenhuma consulta recente foi
aberta nesta rodada.

Os seis downloads de mídia original retornaram JPEGs válidos, dimensões
originais compatíveis e digests verificados. Os seis objetos de mídia
foram reconferidos no [GBIF](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7),
individualmente pelo ID de foto dentro da ocorrência original: CC BY 4.0,
criador declarado, espécie nominal exata, país BR. O GBIF espelha iNat;
esta conferência apoia licenciamento e proveniência, não uma segunda
identificação biológica independente. Não publicamos IDs, geolocalização,
fotógrafos nem arquivos individuais.

## Resultado verificável e limitações

Uma imagem que parecia inédita pelos IDs era cópia exata de um arquivo
já arquivado de outra plataforma. A triagem SHA-256 e pHash/dHash do
banco 16 confirmou o alias (distância zero). Não a incluímos novamente.
Para cada uma das cinco restantes, dois enquadramentos (inteiro e espelho)
foram comparados com 84 originais e 14 recortes focais já congelados (uma
imagem sob restrição de direitos não foi decodificada), 196 pares de vistas
por candidato, limiar ≤8 para cada hash de 64 bits. Nenhum novo candidato
coincidiu, também não houve correspondência no novo filtro de registros
por digest/localizador, e nenhum par de vistas das seis fotos selecionadas
teve distância ≤8 entre candidatos. Isso **não** certifica ausência de
quase duplicata, independência, rótulo ou contaminação de pré-treino.

As cinco novas fotos nominais foram conservadas em banco de desenvolvimento
privado verificado, sem sobrepor o banco operacional de 85 originais e 14
referências da galeria. Inspeção AI-assisted, não cega quanto ao conjunto
nominal e não independente:

- 2 indivíduos focais em poses oblíquas ou parcialmente ocultas: uma
  foto próxima com região caudal fora do quadro e uma sob saliência
  recifal, com oclusão da parte inferior e contraste reduzido.
- 1 indivíduo aparente em visão oblíqua/de cima, com refração e desfoque;
  posição da câmera e cor das margens incertas.
- 2 imagens de múltiplos peixes sob reflexos da superfície, sem focal
  individual inequívoco. Não atribuir a todos os peixes o rótulo da
  observação; modalidade de captura não estabelecida visualmente.

Após retirar o alias, restam cinco registros, três observadores e três
observador-dias (um proxy compartilhado por três fotos). Nenhum grupo de
captura focal comprovado; os rótulos locais de evento não são comparáveis
a HMACs de outras coleções. Não inferir fase ontogenética ou espécie de
cada focal pelo metadado ou cor. Os cinco originais não entraram na galeria,
treino, calibração ou teste; zero novas amostras independentes. A coleta
prioriza documentação da variação de pose/visibilidade e evita contaminar
o conjunto recente. O banco satélite foi restaurado e teve os bytes
reverificados. [Resultados agregados](ACANTHURUS_BAHIANUS_PRE2024_DEV_AGGREGATE.json).

**Próximo passo:** procurar imagens laterais de alta qualidade e fontes
realmente distintas, sem baixar os outros quadros da mesma observação para
inflar a amostra. A meta de 80% de espécie em teste independente brasileiro
permanece não demonstrada.
