# Triagem de três prévias reais: condição desconhecida e marcador

01/01/2027 UTC. A etapa anterior recuperou duas vistas limpas de
Acanthurus (mesma campanha externa, já no banco de desenvolvimento)
e uma imagem documental de congênere em bandeja,
[Malta, 2016](ACANTHURUS_MONROVIAE_MALTA_PHOTO_20270101.pt-BR.md).
Aqui comparamos **admissão técnica**, não segmentação ou identificação.
Não são novas fotos independentes nem uma estimativa de acurácia.

Três rotas existentes e sem alteração de limiar: V1 focal/pose/marcador,
V2 natural com modalidade e condição, e o gate específico controlado
com condição e localização espacial de marcadores. As três prévias
(pinadas: duas de 960 px já recuperadas, painel de Malta 606 × 473)
foram lidas de forma separada, sem rótulo de espécie. Os leitores
concordaram que as duas vistas de fundo branco parecem íntegras,
laterais e sem marca visível. Para a bandeja, ambos marcaram a condição
como desconhecida (cauda irregular/dobrada), pose lateral, texto e
paquímetro localizados. Nenhum afirmou estado biológico de conservação,
medição ou identidade. Não se presume cegamento em relação a imagens
que os leitores possam ter visto antes.

| Regra executada | Prévia(s) | Admitidas | Motivo das recusas |
|---|---:|---:|---|
| V1 legado, declarações reais | 3 | 2 | marcador: 1 |
| V2 campo, declarações reais | 3 | 0 | cenário: 3 |
| Controlada, declarações reais | 3 | 2 | condição: 1 |

Teste adicional de sensibilidade a uma falha de declaração (somente
cópias contrafactuais do painel de Malta, nunca novos registros):
- Omitindo os marcadores declarados por ambos, V1 admite 1/1,
  enquanto a controlada continua rejeitando 1/1 pela condição incerta.
- Assumindo condição íntegra mas conservando os marcadores reais,
  a controlada recusa 1/1 por proximidade/sobreposição ao retângulo
  focal protegido. Não significa contato físico com o animal.
- Não alteramos as declarações originais nem fizemos ambas as
  suposições simultaneamente. Este é um teste determinístico do
  mecanismo de admissão, não uma simulação de frequência humana.

**Decisão:** manter o gate específico por modalidade; a checagem
independente de condição e localização fornece proteção adicional
contra uma omissão isolada. Não ampliar limiar, nem readmitir o painel
com condição incerta. As flags de todos os seis resultados negam
elegibilidade de modelo, treino, validação e independência.
As duas vistas limpas já pertenciam à mesma campanha, e o controle
documental não entra na galeria. Zero novas imagens elegíveis.

Os manifestos, hashes, leituras e resultados exatos permanecem
privados; o [agregado](ACANTHURUS_CONTROLLED_DOCUMENTARY_ADMISSION_DEV_AGGREGATE.json)
não contém fotos, coordenadas individuais nem identificação de leitores.
Para reproduzir, colocar os manifestos e as três prévias pinadas
em diretório privado 0700 fora de Git, arquivos 0600:

```bash
for case in controlled legacy natural controlled-marker-omitted legacy-marker-omitted controlled-condition-assumed; do
  module=source_photo_preview_gate
  case "$case" in controlled*) module=source_photo_controlled_gate;; esac
  PIN=$(sha256sum "$PRIVATE/$case.json" | cut -d' ' -f1)
  PYTHONPATH=src python -m "finder_audit.$module" --private-root "$PRIVATE" \
    --manifest "$case.json" --manifest-sha256 "$PIN" --usage development_only_not_independent
done
```

## Próxima fonte de foto de espécie-alvo

A comparação de rotas encontrou um candidato não brasileiro com
melhor vínculo de evento: de Carvalho-Souza et al. (2025),
[DOI 10.1017/S0025315425100143](https://doi.org/10.1017/S0025315425100143),
Fig.3b. Artigo CC BY 4.0 sem exclusão explícita da figura;
um A. coeruleus capturado por pescador artesanal no Golfo de
Cádiz, outubro 2021. Método exige dados do exemplar, foto e
verificação por ictiólogos; não identifica fotógrafo, voucher ou
DNA individual. A legenda menciona escala de 10 cm, não comprimento
do indivíduo; foto de animal capturado, não campo subaquático.
Dois leitores revisaram a fonte; a requisição ao arquivo da figura
do publicador retornou HTTP 403. Não baixamos nem contornamos o
bloqueio; o suplemento não foi confirmado. Candidato documental
apenas, zero pixels novos. Comparado a registros de aquário sem
proveniência e fotos de artigos com direitos incertos, a evidência
de evento é superior, mas ainda não prova a cadeia da foto original.
