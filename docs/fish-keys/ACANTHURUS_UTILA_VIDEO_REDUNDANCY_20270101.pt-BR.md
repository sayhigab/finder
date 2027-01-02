# Acanthurus — redundância temporal em um vídeo de Utila (01/01/2027)

**Desenvolvimento documental, não corpus independente.** Uma nova mídia de campo, com licença por ativo e procedência temporal, oferece algumas vistas utilizáveis de um peixe nominalmente *A. coeruleus*. Testamos se deduplicar quadros é suficiente para construir amostras independentes. A resposta nesta mídia é não.

## Escolha da fonte

Três caminhos concretos foram comparados, sem pedir colaboração externa:

- [Relatório de plataformas petrolíferas no Golfo do México](https://www.govinfo.gov/content/pkg/GOVPUB-I-a9678a9926fec170c95a0a302cb24db2/pdf/GOVPUB-I-a9678a9926fec170c95a0a302cb24db2.pdf#page=80), placa 8j: registro nominal de D e outro táxon com referência HI-A595-D, porém créditos na abertura incluem fotógrafos não governamentais; sem titularidade ou licença específica confirmada para essa foto.
- [SharkCam Fishes, 3ª edição de 2018](https://files.explore.org/files/SharkCam%20Fishes_3e_version_2018-01-26.pdf): guia com perfis e vídeos de D/C/T, mas indicação textual CC BY-NC 4.0 e ícones BY-ND em conflito. As autorizações individuais dos vídeos não estão estabelecidas pelo guia. Não usamos pixels. Os registros Smithsonian consultados retornaram HTTP 403 e não foram buscados por rotas alternativas.
- [Vídeo de Utila](https://commons.wikimedia.org/w/index.php?title=File:Atlantic_blue_tang_(Acanthurus_coeruleus).webm&oldid=1179449483): cópia editada publicada em Commons com licença de mídia **CC BY 3.0** explicitamente verificada por revisor em 14/08/2017. Preferimos esta fonte por licença individual, data aproximada, local e possibilidade de ver quadros reais, embora não tenha identificação por especialista demonstrada. É externa ao Brasil e não substitui a coleta brasileira.

Duas leituras documentais concordaram sobre origem e limites. Crédito **fenderstyler**, [fonte original indicada](https://vimeo.com/226627913), editor/upload The Nature Box. A descrição afirma Utila, Honduras, fevereiro de 2017, e edição com retirada de áudio e partes, velocidade reduzida a 1/3. Não acessamos o Vimeo original, não presumimos data exata de captura, nem medimos movimento/tempo biológico. A revisão de licença confirma a licença original à época, não identifica indivíduo, especialista, voucher ou todas as espécies por quadro. A licença dos dados estruturados não é a licença do vídeo.

O [arquivo editado específico](https://upload.wikimedia.org/wikipedia/commons/5/53/Atlantic_blue_tang_%28Acanthurus_coeruleus%29.webm) baixado diretamente da publicação Commons teve 3.541.636 bytes e SHA-1 `cc635544ad4c29a8b20f94bb34d095a407439cc9`, exatamente a ficha. SHA-256 `b2cbb0de9998f9ddd65542099d089783914b73c41e7587911789c571b24bd44a`. FFprobe: 1920×1080, VP8, 29,817 s, timebase observado 100/2997. Há stream Vorbis listado apesar da descrição de áudio retirado; selecionamos apenas vídeo, jamais reproduzimos áudio nem o utilizamos em análise. Nenhum vídeo ou quadro é distribuído no repositório.

## Comparação operacional

Fixamos três estratégias de amostragem e distância Hamming <= 6 (mesmo limiar de triagem prévio do Finder). O SHA-256 de cada imagem **decodificada nativamente** mede igualdade exata de conteúdo bruto de vídeo, não de arquivos PNG. As duas impressões perceptuais são calculadas em RGB reduzido a 320×180 e transformadas pelo pHash/dHash do Finder. Valores iguais ou próximos são candidatos à revisão, não duplicatas confirmadas.

| Estratégia | Quadros | Hashes decodificados distintos | Pares possíveis | Candidatos pHash OU dHash | Grupos de fonte verificados |
|---|---:|---:|---:|---:|---:|
| Todos os quadros decodificados | 713 | 713 | 253.828 | 8.742 | 1 clipe |
| Primeiro quadro em/após cada segundo | 30 | 30 | 435 | 2 | 1 clipe |
| Instantes 2, 7, 12, 17, 22, 27 s | 6 | 6 | 15 | 0 | 1 clipe |

A decodificação preservou a sequência temporal (534 intervalos de 1 tick e 178 de 2 ticks). Em 710/712 pares adjacentes pelo menos um hash dispara, e em 703 ambos disparam, mesmo sem repetição exata de pixels. A amostragem mais esparsa não apresenta candidatos de similaridade no limiar vigente, embora os leitores vejam recorrência forte de cenário e peixe. Portanto não é possível concluir independência por ausência de pares próximos; a unidade mínima aqui continua sendo o clipe, não o quadro. O grupo de clipe ainda não comprova captura/indivíduo independente. Não há razão para aumentar artificialmente sample size com frames ou executar split por linha. Não alteramos limiar pelos resultados.

## Revisão visual dupla dos seis quadros

Extração pré-fixada pelos seis instantes, sem áudio. Verificamos que os seis PNG de busca temporal coincidem pixel a pixel com os quadros selecionados pelos PTS do comparador (primeiro em/após cada instante). As duas pessoas/agentes de revisão receberam a mesma folha A–F sem rótulos de espécie, origem ou informações temporais; não viram a análise do outro. Nenhum texto ou marcador interno detectado, há dominante ciano e variação de contraste.

| Quadro | Leitura A | Leitura B | Decisão conservadora |
|---|---|---|---|
| A (2 s) | Foco incerto, distante, cauda pouco distinta | Foco provável, distância e cauda indistinta | Não utilizável |
| B (7 s) | Foco principal lateral, corpo/cauda visíveis | Foco lateral, melhor perfil e contorno | Candidato visual documental, não rótulo verificado |
| C (12 s) | Corpo/cauda, pose oblíqua, limitação | Oblíquo, projeção estreita, não lateral | Manter fora de perfil lateral |
| D (17 s) | Corpo/cauda, oblíquo/encurtado | Oblíquo, cabeça parcialmente oculta | Manter fora de perfil lateral |
| E (22 s) | Aproximação lateral, contraste reduzido | Aproximação lateral, sombra, marginal | Documentar limitação, não promover |
| F (27 s) | Peixe/formas concorrentes, bordas incertas | Sobreposição/contraste, cauda incerta | Não utilizável |

Ambos apontam recife e peixe azul de aspecto semelhante, com outros peixes escuros recorrentes; não são seis observações biologicamente independentes. B é o exemplo documental mais claro, não imagem elegível para treino, galeria ou desafio. E é marginal. As duas revisões são visualmente cegas e não são confirmação taxonômica especializada. Não examinamos todos os 713 quadros quanto à visibilidade. O rótulo nominal D pertence à fonte e não necessariamente a todo peixe na imagem.

**Escolha:** obter vídeo de proveniência quando possível, mas utilizar poucos quadros para revisão e preservar uma ligação explícita ao mesmo clipe/campanha, independentemente de deduplicação. Não promover imagens pela quantidade ou pela repetição de um mesmo indivíduo. O banco atual continua sem novos ativos elegíveis ou teste de espécie independente; nenhuma confiança ou acerto foi calculado.

## Reproduzir

Implementação própria em `src/finder_audit/video_frame_preflight.py`. FFmpeg 7.1.6, biblioteca de hash existente do Finder. Sem chamadas de rede, dados brutos, caminhos individuais ou hashes individuais no JSON. Apenas a mídia pública pinada é a entrada.

```sh
PYTHONPATH=src python -m finder_audit.video_frame_preflight \
  --video /caminho/Atlantic_blue_tang.webm \
  --sha256 b2cbb0de9998f9ddd65542099d089783914b73c41e7587911789c571b24bd44a
PYTHONPATH=src:. python -m unittest discover -s tests -p test_video_frame_preflight.py
```

Dois replays produziram o mesmo [JSON agregado](ACANTHURUS_UTILA_VIDEO_REDUNDANCY_DEV_AGGREGATE.json), SHA-256 `aa504ec5c478b3d9e95be0df8b2b8188c3b70f68e5daa779a168baef5cfebf76`.

**Compatibilidade de leitura (02/01/2027):** a [experiência com suplemento MP4 do Havaí](ACANTHURUS_HAWAII_VIDEO_20270102.pt-BR.md) detectou `moov` ao final, que impede leitura por pipe comum. A implementação atual usa descritor seekable para cópia temporária dos bytes pinados, com FFmpeg que suporte protocolo `fd`, sem alterar a definição de redundância ou independência.
