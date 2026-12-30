# Triagem de disponibilidade iNaturalist Brasil (metadados somente)

O scout aceita uma lista prospectiva privada de pares exatos nome científico + ID de
taxon iNaturalist verificados previamente. Não escolhe classes, não acessa fotos,
não altera o piloto e não promove elegibilidade. O resultado stdout é agregado.
O programa não escreve snapshots, nem imprime IDs de ativos/observadores, URLs,
coordenadas ou atribuições. Não redirecione o resultado para um manifesto de treino.

Exemplo de estrutura (nomes/IDs fictícios, não usar em consulta real):

```json
[{"scientific_name":"Genus alpha","taxon_id":123}]
```

Consulta explícita (até 50 espécies, no máximo 10 páginas de 200 por espécie,
pausa de 1,25 s entre páginas/espécies; exceder limite ou resultado inconsistente
aborta o relatório inteiro, sem contagem parcial):

```sh
python tools/fish_open_data_scout.py --targets /private/targets.json --fetch-public-metadata
```

Modo offline determinístico, usando snapshot privado de metadados previamente
obtido e validado:

```sh
python tools/fish_open_data_scout.py --targets /private/targets.json --snapshot /private/snapshot.json
```

Snapshot v1 contém exatamente schema_version=1, query (constante PARAMS do
programa), pages_by_taxon (objeto com chaves dos IDs solicitados em string e lista
de respostas API completas, com page, per_page, total_results e results).
Nenhuma foto incorporada é necessária. Limite 32 MiB por leitura JSON.
A API oficial é consultada por espécie exata com place_id=6878, d1=2024-01-01,
research-grade, captive=false, photo_license=cc0,cc-by, ordem ID crescente.
Verificações locais exigem nome+ID+rank+ativo e community ID exatos, ausência
explícita de discordância, data observada válida, observador, place_id, geografia
pública com precisão máxima 5 km e pelo menos uma foto com ID, licença individual
permissiva e crédito. Quando um ID de foto/observação aparece em registros
distintos, todas as associações ficam excluídas conservadoramente, inclusive
se um dos registros já seria rejeitado. Nomes/IDs devem ser verificados antes do
scout: não resolve sinonímias nem homônimos pelo nome sozinho.

As contagens são observações, fotos distintas, observador-dia, observador-dia-célula,
observadores, células de 0,25 grau e strings de crédito. Nenhuma é individual
biológico, fotógrafo certificado, sítio de mergulho ou coorte independente.
Os créditos podem variar por formatação. A data observada e o place_id não são
prova independente do evento original. Nenhuma licença, rótulo ou visibilidade foi
verificada visualmente. Suficiência depende do gate original, não destes totais.

## Execução real de pré-triagem

Em 30/12/2026, o comando consultou os três alvos fixados de *Acanthurus* (IDs iNaturalist verificados, três consultas delimitadas) e retornou 9/32/24 observações recentes. Após filtros conservadores de localização pública e demais requisitos, restaram 8/27/23 observações estritas, 11/35/30 IDs de fotos, 6/15/13 proxies observador-dia-célula, 3/7/6 observadores e 3/6/4 células, respectivamente. Zero colisões de identidade de foto/observação entre alvos declarados. Nenhum dos três alcançou o piso externo de 20 grupos nem foi marcado elegível. Não confundir esta população filtrada (células 0,25° e precisão pública ≤5 km) com a pré-triagem anterior, menos restritiva. O resultado demonstra execução do programa com metadados reais, não identificação visual ou independência científica.

As contagens da triagem ajudam a priorizar dados, não a escolher classes por desempenho. A [bancada de recuperação visual](FISH_DEV_RETRIEVAL.pt-BR.md) fornece uma comparação técnica em acervo previamente exposto, separada de teste e treino científico.
