# SUP-ROA-LEE-2022 — perfis diagnósticos de oito espécies de Roa

**Base de conhecimento v1.0:** 105 afirmações com referência e escopo para oito espécies; três têm contagens/morfometria de amostras na Tabela 2 (uma delas de exemplar comparativo citado), cinco têm perfis iniciais de diagnóstico, ainda sem revisão completa de suas descrições originais. Não são 105 imagens ou exemplos independentes de treino. **Dupla leitura concluída:** [confronto independente e divergências](../reviews/SUP-ROA-LEE-2022.pt-BR.md). [JSONL](../knowledge/SUP-ROA-LEE-2022.jsonl) · [Esquema](../KNOWLEDGE_SCHEMA.pt-BR.md) · [Hierarquia](../TAXONOMIC_HIERARCHY.pt-BR.md).

**Fonte e atribuição:** Lee, S.-L., Chiu, Y.-C. & Chen, H.-M. (2022), *First record of butterflyfish, Roa haraguchiae (Actinopterygii: Perciformes: Chaetodontidae), from northeast Taiwan*, Acta Ichthyologica et Piscatoria 52:141–148, [DOI 10.3897/aiep.52.82342](https://doi.org/10.3897/aiep.52.82342). Dados/perfis adaptados da publicação sob [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), não relicenciados como MIT. Valores numéricos são fatos de espécimes ou diagnóstico publicado; organização por espécie, tradução e exigências de observabilidade são do Finder. Não reproduzimos fotografias ou sequência da chave.

## Diagnóstico por espécie

Gênero **Roa**, família **Chaetodontidae**, segundo o artigo. No gênero, o padrão de três faixas em flanco e faixa ocular fornece evidência visual inicial, não é suficiente para confirmar família/gênero sem confronto com desconhecidos. SL = comprimento padrão; HL = comprimento da cabeça. Proporções expressas em porcentagem no conjunto de dados (não confundir com número de vezes em SL/HL); medida exige marcos anatômicos e imagem adequada. Contagens de raios e espinhos são distintas. Fonte em p. 142 descreve método.

### *Roa australis*

Uma segunda faixa estreita, sem alcançar a base da peitoral, diferencia o perfil publicado de vários congêneres. O diagnóstico independente da população e amplitude de variação requer revisão da descrição original.

| Caráter | Estado/intervalo | Unidade | Requisito de observação | Fonte / escopo |
|---|---|---|---|---|
| largura da segunda faixa corporal | aproximadamente diâmetro ocular | categorical | lateral | Chave p. 147 e discussão p. 146; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |
| segunda faixa em relação à base peitoral | borda anterior não alcança a base peitoral | categorical | lateral | Chave p. 147 e discussão p. 146; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |

### *Roa excelsa*

Membranas dorsais claras, terceiro espinho dorsal mais longo e relação comprimento III/II ≥2 distinguem a hipótese de R. uejoi na chave publicada; exigem nadadeira aberta e medida confiável.

| Caráter | Estado/intervalo | Unidade | Requisito de observação | Fonte / escopo |
|---|---|---|---|---|
| pigmentação das membranas dos dois primeiros espinhos dorsais | claras (brancas/amareladas) | categorical | extended_lateral | Chave pp. 147–148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |
| posição do espinho dorsal mais longo | 3 | count | extended_lateral | Chave pp. 147–148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |
| razão do comprimento do terceiro pelo segundo espinho dorsal | ≥ 2 | ratio | calibrated_lateral | Chave pp. 147–148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |

### *Roa haraguchiae*

No material taiwanês, combinação de primeiro raio pélvico claro e demais escuros, segundo espinho anal relativamente comprido, base dorsal mole relativamente curta e focinho proporcionalmente longo ajuda a separar de R. modesta; cor e largura da faixa ocular variam. Quatro exemplares tiveram CO1 sequenciado. Não trate a largura da faixa como condição necessária: um voucher apresenta exceção.

| Caráter | Estado/intervalo | Unidade | Requisito de observação | Fonte / escopo |
|---|---|---|---|---|
| espinhos dorsais | 11 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| raios moles dorsais | 20–21 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| espinhos anais | 3 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| raios moles anais | 16–17 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| raios peitorais | 14 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| espinhos pélvicos | 1 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| raios moles pélvicos | 5 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| escamas porosas da linha lateral | 39–42 | count | macro_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| escamas não porosas da linha lateral | 4–6 | count | macro_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| fileiras acima da linha lateral | 11–13 | count | macro_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| fileiras abaixo da linha lateral | 20–23 | count | macro_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| rastros branquiais superiores | 3–4 | count | specimen_exam | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| rastros branquiais inferiores | 11–12 | count | specimen_exam | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| altura do corpo | 60.1–66.9 | percent_SL | calibrated_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| comprimento do focinho | 33.4–36.3 | percent_HL | calibrated_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| altura do pedúnculo caudal | 10–11.4 | percent_SL | calibrated_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| comprimento da base dorsal mole | 34.7–36.4 | percent_SL | calibrated_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| comprimento do segundo espinho anal | 25.2–27.1 | percent_SL | calibrated_lateral | Tabela 2, p. 145; Taiwan, n=6, SL 72.2–108.6 mm; estágio/sexo não especificados |
| largura da primeira faixa sob o olho | aproximadamente igual ao diâmetro ocular na maioria; exemplar TOU-AE8355 mais estreito | categorical | lateral | Descrição p. 144, discussão p. 146; Exemplares frescos taiwaneses; cor e largura variáveis |
| cor e borda das faixas | castanhas sem borda escura distinta; tom variável | categorical | lateral | Descrição p. 144, discussão p. 146; Exemplares frescos taiwaneses; cor e largura variáveis |
| cor do primeiro raio mole pélvico | esbranquiçado | categorical | extended_lateral | Descrição p. 144, discussão p. 146; Exemplares frescos taiwaneses; cor e largura variáveis |
| cor dos demais raios moles pélvicos | escuros/castanhos | categorical | extended_lateral | Descrição p. 144, discussão p. 146; Exemplares frescos taiwaneses; cor e largura variáveis |
| pigmentação das membranas dos dois primeiros espinhos dorsais | escurecidas; segunda membrana variável (distal ou completa) | categorical | extended_lateral | Descrição p. 144, discussão p. 146; Exemplares frescos taiwaneses; cor e largura variáveis |
| margem anterior da segunda faixa em relação à abertura branquial | atinge abertura branquial | categorical | lateral | Descrição p. 144, discussão p. 146; Exemplares frescos taiwaneses; cor e largura variáveis |
| margem anterior da segunda faixa em relação à base do espinho pélvico | não atinge margem anteroventral da base | categorical | lateral | Descrição p. 144, discussão p. 146; Exemplares frescos taiwaneses; cor e largura variáveis |
| posição do espinho dorsal mais longo | 4 | count | extended_lateral | Descrição p. 144, discussão p. 146; Exemplares frescos taiwaneses; cor e largura variáveis |
| intervalo de espinhos dorsais na origem da segunda faixa | base dos espinhos II–VII | categorical | extended_lateral | Descrição p. 144, discussão p. 146; Exemplares frescos taiwaneses; cor e largura variáveis |

### *Roa jayakari*

Na hipótese de faixa ocular relativamente estreita, o conjunto faixa corporal larga e apenas 3–5 escamas porosas no espaço claro subsequente separa de R. semilunaris. Macro ou exame é necessário para contagem confiável.

| Caráter | Estado/intervalo | Unidade | Requisito de observação | Fonte / escopo |
|---|---|---|---|---|
| largura da primeira faixa sob o olho | mais estreita que diâmetro ocular | categorical | lateral | Chave p. 148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |
| largura da segunda faixa corporal | larga | categorical | lateral | Chave p. 148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |
| escamas porosas na faixa clara entre segunda e terceira faixas, ao nível da linha lateral | 3–5 | count | macro_lateral | Chave p. 148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |

### *Roa modesta*

Faixas amareladas margeadas de escuro e raios pélvicos amarelos favorecem a hipótese frente a R. haraguchiae. A faixa operacional de 39–42 escamas porosas de R. haraguchiae sobrepõe 40–44 nesta amostra; a contagem isolada não resolve. O comprimento relativo do segundo espinho anal e da base dorsal mole é mais discriminativo na amostra publicada, sem garantia universal.

| Caráter | Estado/intervalo | Unidade | Requisito de observação | Fonte / escopo |
|---|---|---|---|---|
| espinhos dorsais | 11 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| raios moles dorsais | 21–23 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| espinhos anais | 3 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| raios moles anais | 16–18 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| raios peitorais | 14–15 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| espinhos pélvicos | 1 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| raios moles pélvicos | 5 | count | extended_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| escamas porosas da linha lateral | 40–44 | count | macro_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| escamas não porosas da linha lateral | 3–5 | count | macro_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| fileiras acima da linha lateral | 12–13 | count | macro_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| fileiras abaixo da linha lateral | 24–25 | count | macro_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| rastros branquiais superiores | 3–4 | count | specimen_exam | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| rastros branquiais inferiores | 9–10 | count | specimen_exam | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| altura do corpo | 64.1–70.6 | percent_SL | calibrated_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| comprimento do focinho | 25.3–33.4 | percent_HL | calibrated_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| altura do pedúnculo caudal | 11.1–13.9 | percent_SL | calibrated_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| comprimento da base dorsal mole | 36.8–40.1 | percent_SL | calibrated_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| comprimento do segundo espinho anal | 17.9–23.7 | percent_SL | calibrated_lateral | Tabela 2, p. 145; Taiwan, n=26, SL 43.9–98.7 mm; estágio/sexo não especificados |
| largura da primeira faixa sob o olho | mais estreita que diâmetro ocular | categorical | lateral | Discussão p. 146, Fig. 4; Comparação de exemplares taiwaneses; coloração como descrita |
| cor e borda das faixas | amareladas com margens escuras | categorical | lateral | Discussão p. 146, Fig. 4; Comparação de exemplares taiwaneses; coloração como descrita |
| cor do primeiro raio mole pélvico | amarelo | categorical | extended_lateral | Discussão p. 146, Fig. 4; Comparação de exemplares taiwaneses; coloração como descrita |
| cor dos demais raios moles pélvicos | amarelos | categorical | extended_lateral | Discussão p. 146, Fig. 4; Comparação de exemplares taiwaneses; coloração como descrita |
| margem anterior da segunda faixa em relação à abertura branquial | não atinge abertura branquial; passa pela quinta escama da linha lateral | categorical | lateral | Discussão p. 146, Fig. 4; Comparação de exemplares taiwaneses; coloração como descrita |
| intervalo de espinhos dorsais na origem da segunda faixa | base dos espinhos IV–VIII | categorical | extended_lateral | Discussão p. 146, Fig. 4; Comparação de exemplares taiwaneses; coloração como descrita |

### *Roa rumsfeldi*

Comparativamente à amostra de R. haraguchiae, menos escamas porosas e posição da segunda faixa em relação à pélvica dão evidências úteis. O valor de 32 escamas porosas na Tabela 2 refere-se a um único exemplar comparativo; o intervalo diagnóstico 26–32 vem da chave aberta. Não fundir as duas origens como novos indivíduos.

| Caráter | Estado/intervalo | Unidade | Requisito de observação | Fonte / escopo |
|---|---|---|---|---|
| espinhos dorsais | 11 | count | extended_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| raios moles dorsais | 20 | count | extended_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| espinhos anais | 3 | count | extended_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| raios moles anais | 17 | count | extended_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| raios peitorais | 15 | count | extended_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| espinhos pélvicos | 1 | count | extended_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| raios moles pélvicos | 5 | count | extended_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| escamas porosas da linha lateral | 32 | count | macro_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| escamas não porosas da linha lateral | 13 | count | macro_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| fileiras acima da linha lateral | 8 | count | macro_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| fileiras abaixo da linha lateral | 19 | count | macro_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| rastros branquiais superiores | 3 | count | specimen_exam | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| rastros branquiais inferiores | 9 | count | specimen_exam | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| altura do corpo | 60.2 | percent_SL | calibrated_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| comprimento do focinho | 32.3 | percent_HL | calibrated_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| altura do pedúnculo caudal | 10 | percent_SL | calibrated_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| comprimento da base dorsal mole | 28.5 | percent_SL | calibrated_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| comprimento do segundo espinho anal | 25.4 | percent_SL | calibrated_lateral | Tabela 2, p. 145; Exemplar comparativo ASIZP 68098, SL 51.2 mm; dados Uejo et al. (2020) como citados por Lee et al. |
| escamas porosas da linha lateral | 26–32 | count | macro_lateral | Chave p. 147 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |
| cor do espinho pélvico | castanho | categorical | extended_lateral | Chave p. 147 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |
| margem anterior da segunda faixa em relação à base do espinho pélvico | atinge base anteroventral | categorical | lateral | Chave p. 147 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |

### *Roa semilunaris*

Faixa corporal mais estreita e espaço claro com 9–10 escamas porosas são evidências opostas ao perfil de R. jayakari; posição de início da faixa nos espinhos III–VI é outra referência publicada.

| Caráter | Estado/intervalo | Unidade | Requisito de observação | Fonte / escopo |
|---|---|---|---|---|
| largura da primeira faixa sob o olho | mais estreita que diâmetro ocular | categorical | lateral | Chave p. 148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |
| largura da segunda faixa corporal | estreita | categorical | lateral | Chave p. 148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |
| escamas porosas na faixa clara entre segunda e terceira faixas, ao nível da linha lateral | 9–10 | count | macro_lateral | Chave p. 148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |
| intervalo de espinhos dorsais na origem da segunda faixa | base dos espinhos III–VI | categorical | extended_lateral | Chave p. 148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |

### *Roa uejoi*

Membranas dorsais claras e terceiro espinho dorsal mais longo se sobrepõem ao perfil de R. excelsa; razão inferior a dois é o critério discriminante publicado. Foto sem essa evidência não resolve o par.

| Caráter | Estado/intervalo | Unidade | Requisito de observação | Fonte / escopo |
|---|---|---|---|---|
| pigmentação das membranas dos dois primeiros espinhos dorsais | claras (brancas/amareladas) | categorical | extended_lateral | Chave pp. 147–148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |
| posição do espinho dorsal mais longo | 3 | count | extended_lateral | Chave pp. 147–148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |
| razão do comprimento do terceiro pelo segundo espinho dorsal | < 2 | ratio | calibrated_lateral | Chave pp. 147–148 e discussão p. 147; Diagnóstico comparativo da chave aberta de Lee et al.; sem revisão independente dos espécimes para este perfil; limites dependem do conjunto de congêneres |

## Amostra comparativa adicional de *Roa haraguchiae*

A Tabela 2 reproduz dados de Uejo et al. 2020 (n=7, SL 63,2–92,8 mm). Dezoito registros adicionais estão separados como `cited_sample` no JSONL, mantendo fonte secundária; destaques: escamas porosas 38–42, fileiras abaixo da linha lateral 22–28, focinho 33,2–38,7% HL; segundo espinho anal 26,8–30,1% SL; base dorsal mole 29,4–34,8% SL. Amostras não foram combinadas. Verificação independente sinalizou divergências entre diagnóstico e tabela, além de variação nos vouchers, documentadas no [registro de revisão](../reviews/SUP-ROA-LEE-2022.pt-BR.md).

## Aplicação ao modelo

Uma observação de três faixas e pélvica com raio inicial claro pode favorecer uma hipótese, mas o motor deve confrontar candidatos com outras evidências. Se distinguir apenas o gênero Roa, retornar esse rank com justificativa. Os intervalos da tabela são marginais, não um conjunto de dados por indivíduo; não fabricar vetores sintéticos de espécimes. O arquivo JSONL mantém estados de fonte, não rótulos de fotos. Nenhum atributo foi medido automaticamente em imagem.

## Auditoria complementar e limitações originais


**Estado:** chave original integralmente estudada, 7 pares e 8 terminais, em 26/12/2026. Este relatório é suplementar à [KEY-1734](KEY-1734.pt-BR.md), com fonte diferente, e não incrementa a contagem dos 1.687 códigos FishBase sem identificação de código próprio.

## Fonte

Lee, S.-L., Chiu, Y.-C. & Chen, H.-M. (2022). First record of butterflyfish, Roa haraguchiae (Actinopterygii: Perciformes: Chaetodontidae), from northeast Taiwan. *Acta Ichthyologica et Piscatoria* 52(2), 141–148. [DOI](https://doi.org/10.3897/aiep.52.82342), [texto integral](https://www.sciencedirect.com/org/science/article/pii/S0137159222000346), [PDF da edição, pp. impressas 147–148](https://pdfs.semanticscholar.org/32ba/956c5e2a528e002c3991b073d107d4403276.pdf#page=7). Publicado 7 julho 2022; o PDF declara CC BY 4.0. A chave na conclusão cobre o gênero reconhecido no artigo, não apenas os espécimes taiwaneses.

## Estrutura e evidências

Sete pares e 14 alternativas, oito terminais distintos, estruturamente alcançáveis: *R. australis*, *R. rumsfeldi*, *R. modesta*, *R. excelsa*, *R. uejoi*, *R. haraguchiae*, *R. jayakari*, *R. semilunaris*. Conferidos todos os pares da chave. A prova de integridade estrutural não representa exclusividade taxonômica de todos os valores. Os tipos diagnósticos centrais incluem largura e posição de faixa corporal em relação a marcos anatômicos (pares 1, 6, 7), escamas porosas e pigmentação da pélvica (2, 7), características da pigmentação dorsal (3, 4) e morfometria de espinhos dorsais (4, 5). A leitura de outra chave do mesmo gênero mostra que uma organização de atributos pode começar pela faixa ou pela merística sem que uma representação tenha necessariamente prioridade universal.

## Evidência empírica e conflito de intervalos

O estudo compara exemplares de *R. haraguchiae* e *R. modesta*, incluindo amostras de Taiwan (6 e 26, respectivamente, Tabela 2), e dados comparativos de literatura para *R. haraguchiae* e *R. rumsfeldi*. Quatro vouchers de *R. haraguchiae* possuem sequências CO1 (Tabela 1, Figura 2); as medidas foram realizadas com convenções anatômicas explícitas, incluindo espessura, distância entre pontos e comprimento padrão, e há radiografias. Dados obtidos de espécime e imagem especializada não são intercambiáveis com foto de campo.

A alternativa 2b da chave (p. 147) usa intervalo 36–41 de escamas porosas da linha lateral. A Tabela 2, porém, relata 39–42 para *R. haraguchiae* do levantamento e 40–44 para *R. modesta*. Parte dos valores documentados cai fora de ambas as decisões merísticas do par 2, apesar de os táxons existirem nos terminais. O resumo do estudo atribui parte das diferenças à variação individual. O motor futuro deve detectar valores fora do domínio, preservar a interpretação da fonte e registrar incompatibilidade antes de oferecer outras evidências, nunca inventar uma contagem que caiba na regra. A KEY-1734 digital contém intervalo mais amplo, mas não se deve usá-lo como substituição silenciosa: as obras têm arranjos próprios e a verificação da edição original de Matsunuma & Motomura segue pendente.

## Aplicabilidade

Para uma imagem de perfil, largura e posição da faixa exigem marcadores anatômicos válidos, as escamas porosas exigem macro detalhada, e espinhos dorsais devem estar estendidos e corretamente individualizados. A variação descrita em indivíduos e o contraste em preservados tornam a mera aparência uma evidência parcial. Uma foto subaquática em recife profundo pode ter resolução/iluminação diferente de uma foto de coleção. Não extrapolar precisão da identificação de vouchers com CO1 para modelo puramente visual.

Testar futuramente, após escopo aprovado: contagem acima/abaixo/ dentro dos intervalos, órgão não visível, outra espécie, marca pigmentária indeterminada. Guardar a fonte por caráter e usar esta diferença entre chaves como caso sintético de teste de completude dos intervalos (sem copiar árvore). Verificar dados reais/licenças antes de treinamento. A página WoRMS [Roa](https://www.marinespecies.org/aphia.php?p=taxlist&tName=Roa) confirma os oito binômios; futuros candidatos devem usar identificação versionada, não rótulos de aparência sem voucher.

**Conclusão:** a fonte aberta representa oportunidade de estudo taxonômico integrativo com uma chave integral acessível e caracteres comparáveis ao índice FishBase, porém expõe discrepância entre os próprios resultados merísticos e a regra de navegação. CC BY 4.0 do artigo exige atribuição; não incorporamos figuras ou alternativas inteiras. Nenhum benchmark foi executado.
