# Acanthurus: admissão de contexto sem identidade individual (01/01/2027)

A aquisição NOAA anterior mostrou dois riscos distintos: uma legenda de uma espécie numa escola sem indivíduo focal e a foto de um peixe visivelmente focal com legenda contendo duas espécies, sem indicação de qual nome corresponde ao peixe. O bom recorte visual não soluciona a identidade científica.

Três opções foram consideradas: escolher uma espécie da legenda pela aparência (rótulo circular, rejeitada); manter as imagens apenas em relatório avulso (preserva a dúvida, mas não protege o fluxo operacional); ou registrar a mídia como contexto explícito sem vínculo individual, com bloqueio operacional de galeria e consulta, mantendo a legenda real e direitos por ativo. A terceira preserva o banco incremental sem fabricar exemplos, e foi implementada. O histórico de escolas com revisão focal permanece distinto, sem alteração retroativa no banco16.

## Resultado do replay real

* Duas imagens previamente adquiridas da NOAA Photo Library, licença individual CC BY 2.0, referenciadas em [ACANTHURUS_NOAA_FLICKR_CONTEXT_20270101.pt-BR.md](ACANTHURUS_NOAA_FLICKR_CONTEXT_20270101.pt-BR.md). Não se presume que a legenda seja uma identificação do indivíduo. P: nome nominal de cena A. coeruleus; Q: apenas o gênero Acanthurus na legenda compartilhada, com os dois binômios históricos preservados nas observações; não se reatribui espécie por distribuição. Evento, voucher e grupo focal nulos.
* Banco privado suplementar: 85 → 87 registros; dois novos `contextual_visual_reviewed`. Os 85 registros anteriores e suas disposições continuam idênticos. As 14 caixas da galeria filtrada permanecem idênticas, com os novos vínculos por hash. O ativo em retenção de direitos foi verificado por hash e inspeção histórica, sem decodificação. O cache antigo não foi remontado nem declarado compatível com os novos pins.
* Teste de consulta com declarações favoráveis: 2/2 uploads exatos se abstiveram antes do decoder, 4/4 consultas diretas de DINOv2 e dual foram recusadas antes do formato/decoder, e 1/1 recorte nativo vinculado ao original Q se absteve. Zero chamadas de encoder. O caso do recorte confirma que a boa geometria não substitui o vínculo.
* Novo tipo `natural_underwater_unlinked_context` conserva a fonte, nome nominal e leitura sem permitir caixa de galeria, incluindo aliases digitais conhecidos. Não se trata de detector automático de legendas, nem de autenticação do rótulo. A garantia vale para identidades registradas e vínculos conhecidos; transformações desconhecidas ou fontes não catalogadas não são certificadas.
* O replay é de desenvolvimento, não avaliação prospectiva. Não há aumento de classes independentes nem alegação de precisão de espécie. Nenhuma imagem foi publicada.

## Reproduzir

Com as três parcelas privadas originais do banco16, os dois JPEGs NOAA de exibição e respectivos arquivos de revisão/atribuição pinados e uma pasta temporária privada fora de Git:

```sh
PYTHONPATH=src:. python experiments/acanthurus_noaa_context_admission.py \
  PRIVATE_BANK16 PRIVATE_NOAA PRIVATE_TEMP NEW_PRIVATE_METADATA
```

A saída é agregada em [ACANTHURUS_NOAA_CONTEXT_ADMISSION_DEV_AGGREGATE.json](ACANTHURUS_NOAA_CONTEXT_ADMISSION_DEV_AGGREGATE.json). O diretório de saída precisa ser novo; não sobrescreve o estado anterior. Dois replays byte-idênticos conferiram os três novos metadados e o agregado. O banco17 contém somente extensão documental; ainda não é um conjunto de treino/teste.
