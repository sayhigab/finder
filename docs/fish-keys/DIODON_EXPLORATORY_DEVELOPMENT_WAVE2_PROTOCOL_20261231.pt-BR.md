# Diodon — próxima onda de desenvolvimento: prévias primeiro, modalidade obrigatória

31/12/2026, antes de qualquer nova foto de campo. Este é um protocolo e implementação candidata para aquisição exploratória, **não uma onda adquirida**. A consulta de origem iniciada para o plano2 não completou: o executor bloqueou acesso à API iNaturalist; não houve manifesto de seleção, contagem parcial confiável nem pixels novos. Não tentar contornar a restrição. O piloto brasileiro Acanthurus segue independente e prioritário.

## Hipótese e decisão

A onda1 obteve oito originais licenciados e 0/8 fotos natural-subaquáticas verificáveis. A [comparação de proxies](DIODON_MODALITY_METADATA_PREFLIGHT_20261231.pt-BR.md) mostrou que excluir só registros explicitamente mortos manteria cinco dos oito casos inadequados; a regra positiva Alive **ou** texto de modalidade, sem sinais explicitamente negativos, barraria esses oito e oferece 12 vagas potenciais compartilhadas (não suficientes para teste). Ela é a melhor proxy entre os caminhos examinados para uma onda pequena de desenvolvimento, mas ainda não comprova ambiente ou condição da foto.

Três rotas para a execução seguinte:

1. Baixar originais por resolução, como na onda1: falhou concretamente na modalidade e consumiu 26,7 MB de arquivos inadequados a este alvo.
2. Baixar originais por indicador textual/Alive: tende a evitar exemplos explícitos, mas os sinais não confirmam os pixels individualmente.
3. Prévia individual autorizada, inspeção cega concordante e **só então** baixar original: reduz o custo e impede promoção automática de foto emersa, manipulada ou deteriorada. Escolhemos esta rota; a [implementação V2 reutilizável](SOURCE_PHOTO_PREVIEW_GATE_DEV.pt-BR.md) já reproduziu a rejeição dos oito da onda1 e a passagem de cinco controles previamente vistos de Acanthurus/Naso. Esse replay não mede acurácia de um classificador.

## Planejamento fixado, sem relaxar a reserva

Se a origem voltar a fornecer dados legitimamente, o plano2 consultará as mesmas espécies e universo recente, grade 30×15, qualidade e licença por ativo, exclusões anteriores inclusive os **oito** da onda1 (qualquer foto, mesmo rejeitada). Aplicar a união positiva definida antes da nova seleção. Fixar **seis** registros nominais, um de cada espécie em cada uma de três células compartilhadas, seis observadores distintos. O número é para desenvolvimento exploratório, não tamanho de uma avaliação. Células por capacidade mínima, desempate determinístico; foto por dimensão menor, área e ID, sem score. A capacidade global ampla de 60 vagas futuras com igualdade por célula/papel e mínimo três células tem que continuar possível depois de remover todos os seis observadores da nova onda. Se não houver desenho viável, falhar fechado; não reduzir a reserva, nem trocar candidatos depois de ver pixels.

O manifesto privado V2 vincula por SHA-256 o plano da onda1 e a regra positiva; revalidar que não há observador, observação ou foto em comum. Todo grupo planejado passa a ser exposição conservadora mesmo se a prévia falhar ou for rejeitada. Não se escolhem indivíduos de teste.

## Prévia, duas leituras e autorização técnica do original

1. Com o plano2 e pin exatos, verificar novamente a mídia individual na observação da fonte e a regra positiva contemporânea; se ela mudou, não adquirir nem substituir. Solicitar só a variante `large` do mesmo ID no domínio oficial de dados abertos, não o JPEG original. Verificar URL exata, MIME JPEG, HEAD/GET, limite de bytes, formato, dimensões coerentes e ausência de ampliação inesperada ou recorte incompatível. Guardar bytes e hashes da prévia privadamente.
2. Criar visualizações anônimas PNG sem aumentar resolução (até 1200 pixels), metadados removidos, ordem determinística pelo pin do plano e digest da derivada. Fixar manifesto de aquisição de prévias e mapa antes das leituras. As duas leituras independentes devem preencher o gate V2 de ambiente aparente natural subaquático, condição aparentemente íntegra, sem manuseio observável, foco, pose, marcação e caixa focal. Não inferir vida/morte, estado taxonômico, independência ou habitat selvagem verdadeiro por imagem.
3. Executar gate e fixar manifesto de revisão e seleção. O coletor do original V2 **exige** quatro pins: aquisição de prévias, mapa cego, manifesto de revisão e seleção. Ele revalida os bytes e a transformação, ordem, correspondência do mapa, completude de todas as prévias adquiridas, reexecuta o gate V2 e compara a seleção inteira. Não aceita rebaixamento para V1, omissão de prévias, troca de arquivo ou rótulo. Só solicita o original dos índices efetivamente selecionados; os demais ficam explícitos como não adquiridos. A licença e a regra positiva são reconfirmadas na fonte antes de cada original, sem substituir o rejeitado.
4. Revisão posterior dos originais (se houver) com os mesmos campos, comparação de cópia digital contra as oito fotos já vistas da onda1 e cinco documentárias, e custódia privada. Nenhum rótulo de espécie é promovido. Sem score, treinamento, calibração ou teste.

Comandos quando a fonte estiver disponível e os pins tiverem sido produzidos:

- `python -m experiments.diodon_development_wave2_plan --archives <privado> --wave1-plan <arquivo-privado> --wave1-plan-sha256 <pin> --private-output <privado>`
- `python -m experiments.diodon_development_preview_intake --plan <arquivo-privado> --sha256 <pin> --prior-plan <arquivo-privado>`
- executar gate V2 com os arquivos de revisão privada, gerar seleção independente e conferir os hashes;
- `python -m experiments.diodon_development_intake_acquire --plan <arquivo-privado> --sha256 <pin> --prior-plan <arquivo-privado> --preview-acquisition-sha256 <pin> --preview-map-sha256 <pin> --preview-manifest-sha256 <pin> --preview-selection-sha256 <pin>`

Prefixar `PYTHONPATH=src:.` no checkout. A aprovação do gate não é uma confirmação de modalidade por modelo, de rótulo especializado ou independência científica. O plano2 e a execução real de prévias/originais estão pendentes; a lógica foi testada apenas em fixtures sintéticos, e o gate V2 tem replay real separado. Sem dados de teste ou troca de escopo.
