# Acanthurus — uma cena de cardume republicada em relatório técnico

01/01/2027 UTC. Investigação de uma falha concreta do rastreio de cópias,
não uma nova fotografia individual elegível ou uma avaliação de espécie.

## Fonte e duas leituras independentes

Clark, Taylor, Buckel e Kracker (eds.), 2014. *Fish and benthic communities
of the Flower Garden Banks National Marine Sanctuary: science to support
sanctuary management*. NOAA Technical Memorandum NOS NCCOS 179, p. 174
(página 196 do PDF), Figura 4.97. [Ficha oficial](https://repository.library.noaa.gov/view/noaa/10815),
[PDF original](https://repository.library.noaa.gov/view/noaa/10815/noaa_10815_DS1.pdf).
O catálogo marca o documento como domínio público. A
[política do repositório NOAA](https://repository.library.noaa.gov/Content%20and%20Copyright)
distingue obras federais abertas de conteúdo protegido de terceiros.
O crédito literal da figura é `G.P. Schmall (NOAA NOS/ONMS/FGBNMS)`;
os agradecimentos do mesmo documento grafam Schmahl. A legenda refere-se
a *A. coeruleus* em Flower Garden Banks. O crédito é institucional, mas
não existe declaração separada de direitos do fotógrafo na figura.
Conservamos a figura somente como contexto documental, sem publicar pixels,
certificar direitos da mídia individual ou admitir nova linha de aquisição.

As duas leituras independentes (a segunda começou pela ficha e política,
e depois leu a mesma fonte local fixada) confirmaram que a figura mostra
múltiplos peixes em grupo, em orientações e sobreposições distintas. Não há
data da fotografia, voucher, estação ou indivíduo focal vinculados à
imagem. As estatísticas de 2010–2012 e a frequência do táxon no capítulo
não qualificam a fotografia como registro amostral independente. O local
é Texas/Golfo do México, não Brasil. Correções de grafia ou inferências
taxonômicas não foram incorporadas ao banco.

O PDF recebido pelo endereço oficial (HTTP 200, 11.008.803 bytes) coincide
com o SHA-256 do catálogo:
`50e061d742d53b4999df501a5349a2c90d7f264cefe85c6fab0fdd00b44a9dbc`.
A imagem JPEG embutida (objeto 1098, 331×221 pixels, 17.601 bytes) foi
extraída sem redimensionamento, SHA-256
`cbf85d50bddd63cd18f2a5d970a345413e5d0beccf27e4f1ef8c1f154fb7ffeb`.
A consulta do índice e do banco histórico encontrou uma cena muito
semelhante, o [arquivo NOAA sanc1516 já revisado](ACANTHURUS_NOAA_SCHOOL_CROP_20270101.pt-BR.md),
2645×1759, SHA-256 `76125f2d22f98036df9560618abd3ad6a668d825a64de1ba0f9034264955d031`.
Os dois leitores compararam os rasters separadamente, observando a mesma
disposição particular de peixes, rochas e manchas de coral, com diferença
de enquadramento e de elementos nas bordas. É evidência forte de cena
compartilhada ou captura próxima, não prova da mesma exposição exata.
Tratar conservadoramente como dependência de origem; não contar como
observações distintas e não inferir identidade de cada peixe pela foto.

## Escolha de abordagem e reprodução da falha

Três opções: (1) cadastrar apenas a relação exata da nova figura,
insuficiente para futuras imagens reenquadradas; (2) ampliar o limiar dos
hashes globais, com risco de falsos candidatos e ajuste ao exemplo visto;
(3) conservar os critérios publicados, pesquisando também as referências
contextuais elegíveis que não seguiram para comparação nominal. Escolhemos
a terceira, sem mudar as caixas, rótulos, limiares, pesos ou splits.

Com a representação pré-existente, os hashes diretos diferiram em 13 e 14
bits; nem as transformações previstas produziram candidato pelo limiar 6.
SIFT com os limiares existentes retornou 50 correspondências recíprocas,
50 inliers, cobertura 57,4%/56,4% nos dois rasters. É uma candidatura de
geometria, não mecanismo de confirmação automática de duplicata. Antes
de editar o código, o replay do banco16 restaurado (85 ativos, 14 caixas,
1 hold) no commit `505fbf64cc2771eb4aef4f9d85cadb344f2b3d1e` mostrou:

| Rastreio da figura externa | Antes | Depois |
|---|---:|---:|
| Referências nominais comparadas | 14 | 14 |
| Candidaturas na galeria nominal | 0 | 0 |
| Referências contextuais comparadas separadamente | não executado | 22 |
| Candidaturas por hash no contexto | não executado | 0 |
| Candidaturas geométricas no contexto | não executado | 1 |
| Rótulos-alvo sustentados por referências nominais | 3 | 3 |
| Referências de controle | 2 | 2 |
| Caminho de ranking liberado pelo rastreio | sim | não |

O problema era de cobertura do rastreio: o modo geométrico verificava
contextos documentais sem vínculo individual, mas não todos os cardumes
históricos. O novo rastreio inclui os representantes de todos os contextos
e seus aliases digitais declarados, limitados a ativos verificáveis, sem
hold e não comparados na galeria. Se uma cena já foi comparada na seleção
nominal, não a computa de novo. O modo histórico `off`/`hash` de banco
somente com cardumes continua sem este rastreio; **o fluxo de upload
sempre usa `hash_geometry`**. Consultas de banco com contexto sem vínculo
individual continuam exigindo geometria. O limite de 128 por rastreio é
mantido sem truncamento silencioso. O custo adicional da cobertura é real:
22 comparações extras no banco fixo; não é uma otimização de velocidade.

## Verificação operacional

O [script de replay](../../experiments/acanthurus_fgb_school_copy_replay.py)
reproduz a guarda real de DINO, dual sem cache, dual com cache e upload
integrado. Os dois recibos dual são iguais. Os quatro caminhos abstêm-se
com `digital_copy_candidate_review_required`; nenhuma pista nominal,
nenhum candidato documental, nenhuma chamada aos encoders e nenhuma
inspeção/decodificação do ativo em hold. Apenas as pré-condições de arquivos
dos modelos e versões do runtime do cache são isoladas explicitamente
no teste de despacho; o cache original pinado, sua estrutura, a guarda,
o registro, as caixas, o hold e o corpus documental são de fato validados.
Não se reproduz inferência real dos encoders, porque a função testada
deve barrá-la. A declaração de focal favorável usada com a figura é um
contrafactual de teste do gate, não uma anotação real do cardume.

Para reproduzir, restaure o banco16 conforme o
[procedimento de arquivo](SOURCE_PHOTO_ARCHIVE_RESTORE_DEV.pt-BR.md).
Use somente o PDF oficial já identificado/pinado, extraia a figura em uma
pasta privada e restaure o cache atual pinado. Não publique imagens.

```sh
pdfimages -f 196 -l 196 -j PRIVATE_SOURCE/fgb.pdf PRIVATE_SOURCE/fig497
PYTHONPATH=src:. python -m experiments.acanthurus_fgb_school_copy_replay \
  PRIVATE_BANK16 PRIVATE_SOURCE PRIVATE_TEMP docs/fish-keys/knowledge
```

Runtime geométrico: OpenCV 4.13.0.92, NumPy 2.3.5, Pillow 13.0.0.
[Agregado](ACANTHURUS_FGB_SCHOOL_COPY_DEV_AGGREGATE.json) sem pixels,
escores de espécie ou IDs privados. Dois replays produziram bytes iguais,
SHA-256 `30245a60e742daf82b1393cb5e0289b24081dbb1d1aa3d6b0e840e9bafe76ba1`.
Não constitui estimativa de recall
de duplicatas, nem validação de espécie. Nenhum indivíduo, grupo brasileiro
independente, artefato de treino ou peso foi acrescentado.
