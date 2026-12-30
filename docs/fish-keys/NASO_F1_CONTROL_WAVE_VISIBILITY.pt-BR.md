# Naso F1 — triagem independente dos controles (30/12/2026)

**Controles provisórios, fotografia real, não benchmark.** Seleção predefinida sem métricas: 24/24 imagens adquiridas de observações recentes com licenças individuais CC BY/CC0, oito de cada categoria de metadados (outro *Naso*, outro peixe, potencial não peixe); quatro por categoria em cada banco de testemunha de validação/teste. Nenhuma partição é final. Os 24 proxies de observador não se repetem nos 40 da onda anterior; isso não confirma a identidade de fotógrafo/captura. Um carimbo de data/hora foi coberto por retângulo neutro na cópia usada pelos leitores, fora dos organismos; original preservado.

Dois leitores automatizados independentes, sem rótulos ou proveniência, avaliaram os 24 arquivos visuais. Resultados por rótulo de metadados somente após encerrarem ambas as leituras:

- Outro *Naso*: oito quadros com peixe; cada leitor propôs três hipóteses *Naso*, uma outro peixe e quatro indeterminadas. Não sustenta automaticamente espécie desconhecida.
- Outro peixe: oito quadros com peixe, cada leitor propôs outro peixe em sete e indeterminado em um. Em seis quadros A não excluiu *Naso*; B ficou incerto em quatro. **Foco de outra espécie não prova ausência do alvo no quadro.**
- Potencial não peixe: oito focos aparentemente não peixe para ambos, mas sete quadros com ausência visual aparente de peixe para ambos. Apenas **quatro** satisfazem conjuntamente domínio subaquático e ausência aparente de peixe; um fora d'água, outras incertezas de domínio ou conteúdo. Nem esses quatro estão confirmados como controles negativos por revisão especializada.

| Caráter | A: O | B: O | O/O | Igual O/N/I |
|---|---:|---:|---:|---:|
| whole_lateral | 3/24 | 3/24 | 3/24 | 19/24 |
| head_profile | 9/24 | 10/24 | 7/24 | 19/24 |
| flank_pattern | 10/24 | 14/24 | 10/24 | 20/24 |
| peduncle_plates | 1/24 | 2/24 | 1/24 | 23/24 |
| caudal_shape | 11/24 | 14/24 | 11/24 | 21/24 |
| dorsal_pigment | 10/24 | 11/24 | 9/24 | 21/24 |
| anal_pigment | 8/24 | 7/24 | 7/24 | 23/24 |

O=caráter observável; N=região oculta/fora de quadro (não ausência anatômica); I=indeterminado. A ausência aparente é limitada à imagem, não garantia de inexistência. Nos oito casos com foco não peixe, os campos morfológicos de peixe foram indeterminados. Discordâncias entre leitores não foram solucionadas por escolha da hipótese mais conveniente.

Triagem de duplicatas dentro da onda de 24 (276 pares) e cruzada com 40 candidatos anteriores (960 pares), usando os PNGs sem carimbo mascarado, dHash64/pHash64, limiar seis bits: nenhum candidato. São 64 originais com hashes distintos e 64 observadores proxy distintos. A comparação com material controlado ainda não foi feita; imagens transformadas podem escapar à triagem.

Proveniência: oito controles de outros *Naso* foram revalidados por seis consultas oficiais iNaturalist, tokens HMAC e IDs de foto exatos, concordância comunitária igual a um e zero desacordos em todos os oito. Os 16 outros peixes/potenciais não peixes foram conferidos **offline** quanto à origem dos campos do manifesto conjunto, não por nova consulta: cinco com uma, nove com duas e dois com três concordâncias, zero desacordos registrados no snapshot. Os tipos de evidência permanecem separados; URLs de observação foram recuperadas/confirmadas estruturalmente para todos os 24, mas isso não valida rótulo ou ausência no quadro.

Zero controles/modelos promovidos, zero treino e zero acurácia. Próximo requisito: revisão explícita de proveniência, direito, negativos e captura, com o mesmo protocolo para todos os exemplos. [Agregados](NASO_F1_CONTROL_WAVE_VISIBILITY_AGGREGATE.json).
