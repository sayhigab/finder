# Acanthurus: demonstração funcional e triagem de acervos (2026-12-30)

## Consulta real, ainda não científica

O comando de desenvolvimento documentado em [SOURCE_PHOTO_QUERY_DEV.pt-BR.md](SOURCE_PHOTO_QUERY_DEV.pt-BR.md)
recebeu três fotografias reais já vistas, com rótulos nominais de fontes identificadas.
A seleção foi feita antes de calcular os descritores; nenhuma dessas três
fotografias integrava a galeria congelada de oito referências. Usamos a
foto integral, sem escolha de recorte após o resultado. Os rótulos não
foram fornecidos ao encoder. A galeria e o manifesto de caixas não mudaram
em relação à prova de conceito anterior. Não houve treinamento.

| Identificação nominal da fonte | Pistas ordenadas pela consulta |
|---|---|
| A. bahianus | A. bahianus, A. chirurgus, A. coeruleus |
| A. coeruleus | A. bahianus, A. chirurgus, A. coeruleus |
| A. chirurgus | A. chirurgus, A. coeruleus, A. bahianus |

Na terceira consulta, uma referência da galeria foi excluída por crédito
fotográfico coincidente, restando sete. Nas demais, oito. As três espécies
passaram o piso operacional de suporte nominal, mas faltava referência
de controle de A. tractus. Todas as consultas emitiram `status: abstain`,
`reason: unknown_rejection_not_validated`, confiança nula e nenhuma
identificação final.

A diferença na segunda linha mostra um erro nominal importante: a primeira
pista NÃO correspondeu à identificação da fonte. Não devemos esconder isso
nem otimizar a seleção retrospectivamente. As fotos foram vistas antes
e a galeria não tem validação independente; este resultado demonstra somente
integração funcional do fluxo foto → descritor → pistas → abstenção.
Não é estimativa de acurácia, não permite afirmar que o modelo identifica
qualquer uma das três espécies de maneira confiável, nem estabelece
capacidade de rejeitar peixes desconhecidos. O próximo avanço prioritário
é aumentar referência de qualidade/diversidade, incluir distratores e
definir dados de avaliação genuinamente independentes.

## Levantamento global de exemplares preservados

Consulta GBIF occurrence/search por cada chave exata de táxon,
`basisOfRecord=PRESERVED_SPECIMEN`, `mediaType=StillImage`, sem filtro geográfico.
A paginação retornou todos os registros publicados na consulta: 103
A. bahianus, 54 A. chirurgus, 44 A. coeruleus. Direitos por arquivo de mídia
foram considerados separadamente dos direitos do registro.

* A. bahianus: 201 mídias CC0 em 36 registros Naturalis. Todas têm país
  interpretado como ZZ; os campos provinciais relatam Curaçao (27), Bonaire
  (5), St. Maarten (2) ou ausente (2). Os anos declarados antecedem a revisão
  de 2011 quando conhecidos. A revisão de Bernal & Rocha
  ([DOI 10.11646/zootaxa.2905.1.5](https://mapress.com/zt/article/view/zootaxa.2905.1.5))
  distingue a população noroeste atlântica de A. bahianus sul/centro-atlântica.
  Essas 201 mídias não foram baixadas nem admitidas como A. bahianus moderno;
  tampouco foram automaticamente reclassificadas como A. tractus. Número de
  arquivos não equivale a número de indivíduos.
* A. chirurgus: zero mídias CC0 no resultado.
* A. coeruleus: três CC0; duas fotografias Yale Peabody de exemplares
  YPM ICH 011857 e YPM ICH 011847, uma radiografia USNM 89678.
  A página de catálogo Yale não abriu (HTTP 403); os dois recursos IIIF
  públicos fornecidos pelo próprio GBIF responderam HTTP 200, com crédito
  Adam Z. Andis (2017) e Natalia D. Taylor (2018). A inspeção confirmou que
  são esqueletos preparados, não fotografias do corpo íntegro (ambos
  registros também declaram skeleton). Não são entradas de fotografia
  para o piloto e nenhuma radiografia foi baixada. Política institucional
  [Yale Peabody Information Science](https://peabody.yale.edu/explore/information-science)
  confirma CC0; a licença não resolve a incompatibilidade da modalidade.
  Registros [GBIF 1981035894](https://www.gbif.org/occurrence/1981035894) e
  [1981061730](https://www.gbif.org/occurrence/1981061730).
* iDigBio respondeu HTTP 410 nas consultas de mídia; não se tentou
  contornar a restrição.

A triagem não acrescentou nenhum exemplar controlado de corpo íntegro.
É importante não transformar resultados de buscas ou permissões de uso
em amostras válidas. A contagem permanece de 41 arquivos fotográficos
reais de desenvolvimento (39 alvos nominais, 1 controle, 1 Mugil candidato;
inclui contexto e não constitui galeria de classificação).
