# Triagem lateral controlada: marcadores, campo e condição separados

31/12/2026 UTC. **Desenvolvimento funcional, não identificação de espécie.** A etapa controlada foi aprovada antes da etapa subaquática. O gate natural V2 corretamente exclui cenário controlado; seu uso indiscriminado não serviria para exemplar com régua ou etiqueta. O novo módulo independente `finder_audit.source_photo_controlled_gate` valida declarações de dois leitores, exige cenário controlado, condição aparentemente íntegra, sem manuseio observado, focal inequívoco e lateral (não oblíquo). Condição aparente não estabelece vida, conservação, estágio ontogenético ou identidade. Nenhuma alteração nos schemas V1/V2 de campo, na aquisição de originais ou na galeria operacional.

## Três alternativas

1. **Faixa fixa** como no [ensaio Naso FDA](NASO_STAGE1_BIOCLIP_COMPARATOR.pt-BR.md): baixo custo e remove textos em posições previsíveis. Não garante peixe inteiro, em especial nadadeiras/cauda; não generaliza para réguas e etiquetas em outras posições.
2. **Retângulo focal inteiro + zonas declaradas de marcadores**: conserva toda a caixa de ambos os leitores, não redimensiona/mutila o exemplar. É deliberadamente conservador: se etiqueta/escala/cartela puder ficar no recorte, não libera. É o método implementado e testado neste ciclo.
3. **Segmentação focal explícita + máscara de marcadores não sobrepostos ao peixe**: pode recuperar exemplos em que o marcador cruza o *retângulo* mas não a silhueta. Requer duas segmentações independentes verificáveis, checagem de união e distância de todas as marcas e comparação de artefatos da máscara; se marcador tocar região do animal ou houver incerteza da silhueta, abster. Não pintar nadadeiras ou inferir pixels ausentes. Preferível investigar esse método na próxima bancada, sem ajustar os critérios atuais após o resultado e sem promover os exemplos a teste independente.

## Protocolo executável

Manifesto privado `finder-source-photo-controlled-preview-v1`, mesmos limites de linhas/bytes, identidade/digest únicos e duas declarações. Cada leitor informa caixa normalizada 0–1000, `marker_status` (`none_visible`, `localized_complete`, `unknown_or_unlocalized`) e todos os retângulos de marcadores. Desconhecimento ou discordância de status impede. A união focal precisa atingir o piso existente de IoU 70% e área 5%; recorte mínimo 160 × 90 px. Toda região marcada por qualquer leitor é considerada; o retângulo focal com margem fixa de 10/1000 em cada direção e cada marcador são arredondados para fora em pixels; interseção **ou contato** bloqueia. Não cortar o retângulo para encaixar os marcadores. A saída privada, schema `finder-source-photo-controlled-selection-v1`, tem finalidade exclusivamente de desenvolvimento; o gate natural e o coletor V2 não reconhecem esse schema como autorização de aquisição.

```bash
PYTHONPATH=src python -m finder_audit.source_photo_controlled_gate \
  --private-root /absolute/private --manifest manifest.private.json \
  --manifest-sha256 "$PIN" --usage development_only_not_independent \
  --output selection.private.json
```

Manifesto e imagens precisam estar fora de Git, arquivos 0600, diretório 0700, SHA/bytes exatos e saída ausente; somente agregados são emitidos em stdout. As flags deixam explícito que a inspeção não certifica modalidade, direitos, qualidade do original, ausência de marcadores, independência, identidade, preservação ou etapa de vida.

## Replay de fotos reais já vistas

Após reinicialização, os dois arquivos privados BOLD e o replay natural V2 foram restaurados e verificados por tamanho/SHA. Três JPEGs BOLD de 1024 px (duas imagens cubanas e uma mexicana) foram reabertos como prévias PNG anônimas, sem ampliação nem metadados; origem e direitos documentados no [relatório BOLD](ACANTHURUS_BOLD_CONTROLLED_20261231.pt-BR.md). Uma quarta prévia (Naso FDA) foi recuperada da mesma [ficha RSSL LUZ-201](https://hfpappexternal.fda.gov/scripts/fdcc/?set=RSSL_seafood_barcode_data&id=LUZ-201) previamente usada, [objeto FDA/Flickr](https://www.flickr.com/photos/fdaphotos/53252005300) com renúncia autoral explícita, crédito Jeff Williams e colaboração BFAR-NFRDI/NMNH/FDA. JPEG atual 28.538 bytes, 500 × 242, SHA-256 `db0373d8670a5f711753f23a85c3cd60af08991a149fdb7dc2eb05d44ce89640`; não alegamos correspondência byte a byte com a cópia anterior individual sem seu pin. Duas leituras separadas dessas quatro prévias, sem rótulos de origem ou relatórios anteriores, produziram caixas e declarações próprias. As etiquetas impressas permaneceram nos pixels para localização espacial; não foi cegamento garantido em relação ao conteúdo da etiqueta ou exposição anterior. Treze contrastes já revisados do [replay natural V2](SOURCE_PHOTO_PREVIEW_MODALITY_V2_DEV_AGGREGATE.json) foram reaproveitados com suas declarações fixadas (8 emersos/alterados/manuseados, 5 subaquáticos naturais); não houve nova aquisição de iNaturalist nem revisão de teste.

| Conjunto | Fotos | Passaram | Motivo primário |
|---|---:|---:|---|
| Controladas BOLD Acanthurus | 3 | 0 | 2 condição incerta; 1 marca próxima ou sobreposta ao retângulo |
| Controlada FDA Naso | 1 | 0 | texto próximo/sobreposto ao retângulo |
| Contrastes naturais Acanthurus/Naso e não naturais Diodon | 13 | 0 | cenário não controlado |

O segundo motivo não prova que a etiqueta toca o peixe: retângulos são conservadores. Os dois exemplares aparentemente íntegros seriam candidatos a uma futura análise de silhueta, sem relaxar a regra vigente. Não existe controle positivo real admitido por este replay; somente fixtures sintéticas demonstraram a aceitação de caixa sem marcador ou com marcadores afastados. Zero de 17 **não é** sensibilidade, especificidade ou acurácia de modelo; foi execução funcional em prévias de desenvolvimento conhecidas. Nenhum artefato de treinamento, rótulo, imagem ou coordenada individual é publicado. Acanthurus permanece o piloto brasileiro; Naso é ensaio técnico separado. Resultado em `SOURCE_PHOTO_CONTROLLED_LATERAL_DEV_AGGREGATE.json`.
