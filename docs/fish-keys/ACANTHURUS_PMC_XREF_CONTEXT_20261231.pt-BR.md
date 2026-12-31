# Figuras que a legenda não identifica: recuperação pelo texto científico

31/12/2026 UTC, desenvolvimento, sem avaliação independente. Complemento à
[onda 1 de legendas](ACANTHURUS_BR_PMC_SOURCE_WAVE1_20261231.pt-BR.md).

Compararam-se três caminhos para achar fotos raras: (1) repetir consultas
Google por espécie, útil fora de bases indexadas, porém resultados restritos
ou duplicados; (2) procurar outra API de imagens, com maior escala mas sem
novas ocorrências de qualidade na consulta atual; (3) aproveitar os XML já
obtidos e examinar referências de figura no texto do artigo, evitando novos
requests e capturando omissões das legendas. Escolhemos o terceiro para esta
rodada. O método aceita um gênero e até 50 epítetos, para outros pilotos.

```sh
PYTHONPATH=src:. python -m experiments.pmc_figure_xref_screen \
  --metadata /private/meta.json --xml-dir /private/xml \
  --genus Acanthurus --epithet bahianus --epithet chirurgus \
  --epithet coeruleus --output /private/xref-results.json
```

O scanner usa apenas artigos com licença declarada CC BY/CC0 no manifesto,
procura nomes completos ou abreviados e `xref ref-type="fig"` na mesma
passagem do corpo JATS, resolve IDs existentes, exclui IDs ambíguos,
legendas com hit direto, tabelas, referências bibliográficas e parágrafos com
figuras embutidas. Retorna IDs e hashes do texto, não copia texto nem baixa
os arquivos. Pontos de coocorrência **não são rótulos**; uma passagem que
menciona três espécies não implica que as três estejam na figura.

Dos mesmos 101 artigos, 87 XML processados, oito excluídos por metadados de
licença e seis indisponíveis. O método retornou 45 figuras adicionais em 27
artigos (disjuntas das 29 legendas da onda 1). Examinaram-se as descrições:
a maioria são gráficos estatísticos, mapas ou figuras não diagnósticas.
Duas referências destacadas pertencem ao mesmo evento em um artigo abaixo.
Nenhuma nova amostra elegível; não contar URLs, quadros ou peixes em cardume
como indivíduos independentes. O filtro não mede o recall da literatura.

## Novo contexto real, não membro da galeria

Delgado-Pech, Almazán-Becerril, Peniche-Pérez e Caballero-Vázquez (2020),
*Biodiversity Data Journal* 8:e53712,
[DOI 10.3897/BDJ.8.e53712](https://doi.org/10.3897/BDJ.8.e53712),
[texto/JATS PMC7398945](https://pmc.ncbi.nlm.nih.gov/articles/PMC7398945/).
O relato documenta um grupo identificado pelos autores como *A. chirurgus*
no Caribe mexicano, em novembro de 2019, observado em mergulho durante
monitoramento de comunidades bentônicas. A figura 1 e o vídeo figura 2
referem-se ao mesmo registro oportunístico, não a várias coletas.
A passagem também inclui *A. bahianus* e *A. coeruleus* como discussão geral;
não são identificações de animais fotografados nesse evento. A figura não
fornece rótulo, idade ou voucher por peixe.

A figura 1 tem DOI `10.3897/BDJ.8.e53712.figure1`; o JATS referencia o
[arquivo original de Pensoft](https://binary.pensoft.net/fig/403087).
O artigo explicita CC BY 4.0; o texto identifica a captação como dos autores,
sem crédito de terceiro ou restrição de figura no XML. O JPEG original
2938×1022, 647.724 bytes, SHA-256
`12f01d12da65dc288cafabbd605fce1393e9c17739b52d497c82da258a8decaf`, foi
conferido visualmente. Painel A mostra vários peixes em poses sobrepostas e
oblíquas, com dominante azul e sem focal inequívoco; B mostra restos de
peixe, sem indivíduo vivo inequivocamente identificável. A legenda do
arquivo descreve a atividade e os restos, não localiza um indivíduo.
A figura 2 aponta para vídeo externo; não baixar a mídia externa nem inferir
que possui os mesmos direitos da figura científica. Arquivo original da
figura preservado separadamente como contexto de abstenção; não foi feita
comparação geométrica, confirmação de identidade, treino ou teste visual
formal. Não há correspondência SHA exata da figura na registry16; isso não
prova ausência de duplicata recortada ou independência. **Zero novas fotos
para galeria, zero grupos brasileiros elegíveis.** Galeria 14, banco 85,
dois painéis de desenvolvimento da primeira onda e seis contextos NOAA/MDPI
inalterados. Este novo arquivo de contexto não altera esses números.

Nota: esta rodada confirmou a utilidade do processamento adicional (uma
figura real cuja legenda não contém binômio). Não substitui a triagem de
figura por direitos, identidade, focal, modalidade e independência.
