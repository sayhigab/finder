# Triagem de quase duplicatas nos bancos de desenvolvimento

Em 30/12/2026, verificamos byte e SHA-256 dos 51 arquivos catalogados
na base Acanthurus (incluindo um candidato Mugil) e dos 32 originais de
Naso controlados FDA/RSSL anteriormente examinados. O decodificador
estrito RGB opaco JPEG/PNG do modelo não aceita dois originais
(TIFF RGB e JPEG CMYK). Não contornamos nem convertemos os arquivos.
A triagem abrange, portanto, 81 de 83 arquivos.

O protocolo diagnóstico foi fixado antes dos resultados: dHash64 e
pHash64, distância Hamming ≤6, todos os pares brutos e cada imagem
bruta comparada com uma única transformação da contraparte nos dois
sentidos (espelhamento horizontal, rotação 90°/180°/270°, recorte
central de 80%). Não alteramos os limiares, nem armazenamos imagens
transformadas para o modelo.

| Pares de arquivos | Contagem |
|---|---:|
| No banco Acanthurus | 1.176 |
| No acervo controlado Naso | 496 |
| Entre os dois bancos | 1.568 |
| Total | 3.240 |

71.280 comparações de hash; nenhum sinal pelo limiar no banco
Acanthurus nem entre bancos. Os três candidatos brutos são do Naso
controlado, reproduzindo a triagem anterior; as transformações não
acrescentaram candidatos. Duas leituras visuais independentes encontraram
diferenças claras entre os arquivos de cada par (perfil, borda da
nadadeira, pigmentação e marcas). Um leitor notou a repetição de uma
foto em duas relações; o SHA e ID do único registro confirmaram que
era o mesmo arquivo comparado a duas outras referências, não um novo
ativo. Nenhum dos três pares foi confirmado como mesma foto digital.

O [agregado](SOURCE_BANKS_TRANSFORMED_QC_DEV_AGGREGATE.json) não prova
ausência de duplicatas, separação de indivíduos ou independência de
captura; dois formatos não examinados, transformações complexas,
padrão de fundo e sequências de um mesmo peixe continuam problemas.
Não houve autorização de treino, modificação do gate científico,
score por indivíduo nem publicação de imagens. Este relatório foi
reconstituído da execução e dos resultados privados verificados após
a reinicialização do ambiente, sem repetir o teste.
