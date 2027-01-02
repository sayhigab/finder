# NOAA: aquisição seletiva privada, retomada e controle de duplicatas

A [pré-auditoria](NOAA_PRESENCE_METADATA_20270102.pt-BR.md) confirma
341 imagens congeladas para presença genérica de peixe, não espécies.
A aquisição completa ainda está em andamento. O primeiro lote
de 32 originais foi recuperado da geração oficial fixada,
verificado e restaurado em um diretório privado separado. O arquivo
ZIP completo de 7,7 GB não foi baixado. Nenhum original ou identificador
de fonte foi adicionado a este repositório.

## Contratos implementados

- `experiments/noaa_presence_acquire.py`: intervalo HTTP estrito
  (206, Content-Range, geração, sem redirecionamento ou download integral);
  ZIP armazenado, cabeçalho local, CRC32, formato decodificável, dimensões
  e SHA por imagem. Lotes determinísticos contíguos de até 64 itens.
  Retomada exige verificação dos originais já guardados. Não repor
  exemplos por outros após inspecionar os dados.
- `experiments/noaa_presence_checkpoint.py`: pacote privado com
  aviso de fonte/licença e manifesto; arquivo exato verificado antes de
  restauração em pasta separada. Testado com 32/32 originais recuperados.
  Um novo processo pode retomar sem confiar em um download perdido.
- `experiments/noaa_presence_duplicates.py`: depois de recuperar
  todos os lotes de 32 (último incompleto), comparar pares entre
  localizações usando SHA e pHash/dHash transformados, retirar grupos
  candidatos sem substituições. Ausência de candidato não comprova
  independência; não é uma busca geométrica exaustiva. Ainda não
  executado no conjunto completo.
- `experiments/noaa_presence_probe.py`: implementação congelada de
  comparação de baselines e L2 logistic sobre DINOv2 FP32 unit CLS,
  apenas após verificar todos os originais e suporte por localização.
  [Plano](NOAA_PRESENCE_MODEL_PLAN.txt) SHA
  8aa7ee1c20dede1d31dc209bc6b47e3a7e73e4ae806f696e04104cd338014553,
  pré-fixado sem extrair características. O modelo ainda não foi
  ajustado ou avaliado. Se o filtro de duplicatas deixar qualquer
  localização abaixo de oito pares completos, abortar a avaliação.

Testes sintéticos cobrem limites de intervalo, rejeição CRC, dimensão,
segmentos, política de grupos candidatos, objetivo logístico,
calibração, métricas e metadados pareados. Nenhum teste substitui
a validação na distribuição de interesse.

## Limites

Dados públicos NOAA/LILA sob CDLA-Permissive-1.0, localização
intencionalmente anonimizada. Não publicar mídia, identificadores,
plano individual, vetores ou coeficientes. Não interpretar presença
genérica como identificação taxonômica. Não declarar independência
brasileira, acurácia de espécie ou aptidão para produção. Comparar
apenas resultados retidos depois de congelar ajuste e limiar.

## Transporte opcional com conexão persistente

A aquisição original por urllib abre uma nova conexão por intervalo.
Uma alternativa de juntar intervalos poderia ler bytes de originais
fora da seleção, por isso foi rejeitada. Testamos uma sessão persistente
explícita sobre os mesmos intervalos e as mesmas verificações.

Teste pequeno de quatro intervalos de 1.024 bytes **já presentes na cauda
ZIP64**, alternando urllib e requests.Session: oito respostas 206
tiveram conteúdo byte a byte igual ao local, geração e Content-Range
exatos. Tempos locais medidos (s): urllib 2,391 / 2,117 / 3,421 / 2,251
(mediana 2,321); sessão 2,511 / 0,153 / 0,150 / 0,152 (mediana 0,152).
A primeira conexão não acelera; amostra pequena, não é garantia de
latência para imagens ou outras máquinas.

A variante `--transport session` é opt-in (requests já existente no
ambiente de execução); não instala, não substitui automaticamente nem
remove urllib. Não muda a seleção, a licença, o tamanho dos intervalos,
as verificações de geração/CRC/dimensões/SHA ou os limites de lote.
Uma resposta inesperada ou conteúdo diferente é bloqueado.

O primeiro lote com a variante persistente retomou dois originais já
verificados e concluiu os 30 restantes (32/32), mesmo manifesto
privado e verificações sem alteração da seleção. O lote foi
empacotado e conferido; nenhum resultado biológico foi produzido.
