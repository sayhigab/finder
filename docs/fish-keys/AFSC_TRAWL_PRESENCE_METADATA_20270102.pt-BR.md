# AFSC NOAA: metadados de controle externo de presença

O [baseline NOAA costeiro](NOAA_PRESENCE_V2_RESULT_20270102.pt-BR.md)
não generalizou; o [ensaio de tiles](NOAA_PRESENCE_TILED_DEV_20270102.pt-BR.md)
melhorou apenas a calibração, com fraca evidência localizada. Procuramos
outro controle para testar mecanismos sem promover um método.

- [SFISHTRACK](https://pmc.ncbi.nlm.nih.gov/articles/PMC13469126/):
  54 vídeos de Mallorca, 24.084 frames com máscaras, CC BY 4.0.
  Seleção favorece presença de peixe, negativos suficientes não
  demonstrados; acesso de metadados Zenodo 403, sem contorno.
- [autoUC](https://datadryad.org/dataset/doi:10.5061/dryad.f7m0cfz6f):
  mergulhadores em oito locais franceses, mais próximo da modalidade
  fotográfica, mas arquivo 121,66 GB e página exige login. Não contornar.
- [NOAA AFSC 69412](https://www.fisheries.noaa.gov/inport/item/69412):
  CC0 explícito, 184 clips em arrasto de pesca Alaska, metadados
  públicos independentes dos experimentos anteriores, classe vazia
  explícita potencial e imagens individualmente acessíveis. Escolhido
  para pré-auditoria, não como substituição do piloto brasileiro.

Auditoria real **sem acessar pixels**, 17.184 objetos listados em 18
páginas. 184 JSONs versionados verificados por geração, tamanho e MD5
(60.003.275 bytes). Primeira tentativa por clip encontrou paginação e
um JSON de 5.242.925 bytes; lista paginada completa e cache revalidado
resolveram, sem relaxar critérios biológicos.

16.998 frames; 85.134 anotações, zero imagens não associadas a objetos
e zero caixas inválidas/fora das dimensões. 15.827 frames com caixas de
peixe válidas sem ambiguidade Other/No Fish; 1.058 vazios **explicitamente
tagueados No Fish** sem caixas e sem tag de densidade contraditória;
113 excluídos como incertos. Ausência de anotação isolada não conta.

| Proxy de agrupamento | Grupos | Mistos peixe/vazio explícito |
|---|---:|---:|
| Clip | 184 | 27 |
| Vídeo | 57 | 22 |
| Arrasto | 7 | 6 |

Os seis arrastos mistos têm suporte pareado agregado por arrasto
(ordenado, sem nomes): 16,21,43,251,307,420. Não são pares independentes
ainda: frames consecutivos e arrastos são correlacionados. Um teste
prospectivo exigirá desenho fixo por grupo, deduplicação de imagens,
seleção espaçada e controle de domínio. O arrasto/aluminação não
representa foto natural de biodiversidade; no máximo constitui
estresse externo de presença, não identificação de espécie nem
validação brasileira.

[Agregado](AFSC_TRAWL_PRESENCE_METADATA_DEV_AGGREGATE.json).
Manifesto de metadados privado SHA
1bbd7c7d51e0d4ea873312b29242cc8200aeecd86a14b8e9e9f8d1ea3596631f.
Sem imagens, pesos, IDs ou coordenadas publicados; nenhum treino.
