# Naso — comparação de duplicatas entre os estágios e ondas (30/12/2026)

Auditoria de engenharia e custódia, **não** verificação de identidade biológica ou desempenho de espécie. A restauração privada de 50 originais anteriormente adquiridos (32 controlados e 18 campo qualitativo) conferiu tamanho e SHA-256 previamente arquivados para 50/50, sem falha, sem buscar novas fotos. Comparação com as 96 entradas das ondas recentes, controles e desenvolvimento: 146 entradas de arquivo, **145 hashes originais únicos**.

## Método prospectivo e resultados

Usando os hashes do Finder dHash64 e pHash64 em EXIF orientado, Hamming ≤6 em cada detector. Além de original↔original, comparar original↔transformação única da contraparte nos dois sentidos: espelhamento horizontal, rotação 90/180/270 graus e recorte central fixo de 80% de largura/altura. Não modificar os originais e não usar as transformações como features para treinamento. Não reajustar limiar depois dos resultados.

- Triagem inicial: 144 entradas RGB/L opacas, 10.296 pares e 226.512 comparações de fingerprints (dois algoritmos × 11 comparações por par); dois PNG RGBA ficaram bloqueados pelo requisito de modo opaco.
- Auditoria exclusiva do canal alfa desses dois arquivos constatou todos os pixels com alfa=255. Conversão RGB apenas para **sensibilidade diagnóstica** dos hashes, não permissão do decoder de inferência ou elegibilidade: 289 pares e 6.358 comparações adicionais, zero novos candidatos.
- Total: 146 entradas, 10.585 pares, 232.870 comparações, quatro pares sinalizados. Um par exatamente igual e três pares perceptuais dentre as fotos controladas. Nenhum candidato adicional devido às transformações previstas. No primeiro recorte 3.584 pares cruzam etapa controlada/campo; auditar também os pares suplementares do modo RGBA (as duas fotos eram de campo).

### Achado confirmado

O par exato ligou uma imagem da amostra qualitativa de campo anterior e a onda de desenvolvimento atual. A igualdade de bytes e SHA-256, ID de foto original e rótulo comunitário coincidem. Registrado vínculo privado de duplicata confirmada; **uma imagem repetida nunca é duas capturas independentes**, jamais cruzar partições. Nenhum rótulo validado por esta igualdade. O conjunto de 96 entradas recentes continua com 96 hashes diferentes dentro das próprias ondas; a repetição está entre a amostra anterior e a atual.

Os três pares controlados sinalizados (distâncias brutas dHash/pHash 6/12, 14/6, 7/6) foram apresentados a dois leitores independentes em painéis cegos, com as máscaras de identificadores originais preservadas. Par 1 e 2: ambos observaram imagens distintas pelos contornos de nadadeiras, cauda e marcas corporais. No par 3 os dois inicialmente registraram incerteza por renderização truncada do painel; reapresentados os mesmos pixels em painéis separados, ambos reconheceram imagens diferentes pelas diferenças na geometria de cabeça, dorsal e cauda e nas marcas de flanco. Preservada a anotação de incerteza inicial, sem alterar ordem das observações. **Imagens distintas não demonstram indivíduos ou eventos distintos.**

O rastreio não inclui toda transformação arbitrária, vídeo, recorte extremo ou SIFT/homografia, tampouco confirma captura, espécime, observador, licenças, modalidade e independência real. As assinaturas, identificadores, agrupamentos e imagens ficam privados; somente estas contagens agregadas são publicadas. Não confundir zero candidatos adicionais com prova de ausência de duplicatas. Todas as imagens permanecem `model_eligible=false`, sem treino ou acurácia.
