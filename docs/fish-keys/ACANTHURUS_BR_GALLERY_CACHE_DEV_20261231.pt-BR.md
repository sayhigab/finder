# Consulta dupla com cache: verificação real de desenvolvimento

31/12/2026 UTC. O [cache local](SOURCE_PHOTO_GALLERY_CACHE_DEV.pt-BR.md)
foi executado com os encoders pinados e as 14 referências da galeria que já
havia sido revisada (não foram adicionadas as fotos do desafio). O arquivo
privado tem 531.889 bytes, modo 0600, um link, e foi lido de volta pelo
construtor. Não contém foto de consulta nem foi publicado. Nenhum treino,
validação ou inferência de táxon final foi realizado.

Repetimos as duas consultas previamente vistas do desafio, nas duas vistas
já fixadas (inteira; inteira + recorte), com o mesmo registro, caixas,
pesos/configurações, exclusões e top-k. Nas quatro execuções, **todo o JSON
resultante** foi exatamente igual ao da consulta correspondente sem cache,
incluindo sugestões, ordem, contagens, origem, abstenção e confiança nula.
Uma consulta com pin de cache intencionalmente incorreto retornou código 2
sem saída JSON, sem fallback. Os seis testes sintéticos adicionais cobrem
outras alterações e reuso incompatível; igualdade de saída não comprova
acerto da espécie nem a autenticidade científica dos dados.

## Tempo observado

Processos CPU separados, Linux x86_64 cloud (Python 3.12.16, Torch 2.6.0+cpu,
uma thread declarada). Medimos `time.monotonic()` ao redor da execução do CLI
e `os.wait4()` para tempo CPU e RSS do filho. As medições sem cache ocorreram
em rodadas anteriores, não em um ensaio de latência aleatorizado; carga da
máquina e cache de disco não controlados. A geração inicial do cache é uma
etapa adicional e não foi cronometrada de forma comparável.

| Consulta/vista | Sem cache | Com cache | Aceleração observada |
|---|---:|---:|---:|
| 1 inteira | 25,914 s | 9,499 s | 2,73× |
| 1 inteira + recorte | 37,853 s | 8,511 s | 4,45× |
| 2 inteira | 27,253 s | 7,659 s | 3,56× |
| 2 inteira + recorte | 37,441 s | 8,728 s | 4,29× |

RSS de cerca de 2.154–2.159 MiB, semelhante ao fluxo sem cache. Esta melhoria
reduz a repetição de extração das referências, não o tamanho dos modelos
carregados. O cache é opcional e local; alterações de original, caixa,
regra, versão ou encoder requerem reconstrução. Não interpretar as quatro
execuções como benchmark científico ou prometer latência em outro computador.

[Agregado de implementação](ACANTHURUS_BR_GALLERY_CACHE_DEV_AGGREGATE.json).
