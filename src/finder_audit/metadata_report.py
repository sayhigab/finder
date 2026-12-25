"""Offline, bilingual human-readable metadata preflight reports.

Only explicitly allowlisted numeric aggregates and constant labels are rendered.
The JSON remains authoritative; unknown fields and raw text are never echoed.
"""
import hashlib
from html import escape
import json
import math
from pathlib import Path
import uuid

from .provenance import stable_digest
from .report import CSS

FORMATS = {"position-audit": ("Controlled position audit", "position_audit.json"),
           "paired-sequence-scores": ("Paired sequence scores", "paired_sequence_scores.json"),
           "paired-event-predictions": ("Paired event predictions", "paired_event_predictions.json"),
           "event-chronology": ("Fixed-test chronology", "event_chronology.json"),
           "candidate-support": ("Candidate event support", "candidate_support.json"),
           "coco-camtrap": ("COCO Camera Traps", "coco_camtrap.json"),
           "camtrap-dp": ("Camtrap DP", "camtrap_dp.json"),
           "iwildcam": ("WILDS iWildCam", "iwildcam.json"),
           "event-temporal-components": ("Temporal components", "temporal_components.json"),
           "event-temporal": ("Event temporal proximity", "event_temporal.json"),
           "sequence-scores": ("Sequence prediction scores", "sequence_scores.json"),
           "microscopy-wells": ("Microscopy wells", "microscopy_wells.json"),
           "microscopy-acquisition": ("Microscopy acquisition order", "microscopy_acquisition.json"),
           "microscopy-sites": ("Microscopy sites", "microscopy_sites.json"),
           "microscopy-tiffs": ("Microscopy TIFFs", "microscopy_tiffs.json"),
           "microscopy-tensors": ("Microscopy tensors", "microscopy_tensors.json"),
           "microscopy-onnx": ("Microscopy ONNX", "microscopy_onnx.json"),
           "microscopy-ablation": ("Microscopy channel ablation", "microscopy_ablation.json")}

# Fixed English / Brazilian Portuguese labels; no user-supplied headings.
T = {
    "position_title": ("Controlled position audit","Auditoria controlada de posição"),
    "position_intro": ("Move identical decoded RGB content on a fixed canvas and compare complete event predictions against the centered condition.","Desloque o mesmo conteúdo RGB decodificado em uma tela fixa e compare as previsões dos eventos completos com a condição centralizada."),
    "position_limit": ("Padding and model preprocessing can introduce artificial cues. Results describe positional sensitivity under this protocol, not proof of a shortcut or causes of errors. Event labels are not verified frame labels. Review small counts before sharing.","As bordas e o pré-processamento do modelo podem introduzir pistas artificiais. Os resultados descrevem a sensibilidade à posição neste protocolo, não comprovam atalhos nem causas de erros. Rótulos de eventos não são rótulos verificados de cada quadro. Revise contagens pequenas antes de compartilhar."),
    "position_metrics": ("Paired event results","Resultados pareados por evento"),
    "position_scope_note": ("Mean frame probabilities are pooled per event; each event has equal weight. Known/new groups are defined by declared training membership. Empty or unsupported scopes have no result. Differences are shifted minus centered; ties use lexical class order.","As probabilidades médias dos quadros são agregadas por evento, com o mesmo peso por evento. Grupos conhecidos/novos dependem do treino declarado. Escopos vazios ou sem suporte não têm resultado. Diferenças são deslocado menos centralizado; empates seguem a ordem lexicográfica das classes."),
    "position_all": ("All test events","Todos os eventos de teste"),
    "position_frames": ("Test frames","Quadros de teste"),
    "position_groups": ("Declared groups","Grupos declarados"),
    "position_inferences": ("Inferences (including repeated controls)","Inferências (incluindo repetição de controle)"),
    "position_canvas_width": ("Canvas width (px)","Largura da tela (px)"),
    "position_canvas_height": ("Canvas height (px)","Altura da tela (px)"),
    "position_shift_x": ("Horizontal shift (px)","Deslocamento horizontal (px)"),
    "position_shift_y": ("Vertical shift (px)","Deslocamento vertical (px)"),
    "position_fill": ("Gray fill (0–255)","Preenchimento cinza (0–255)"),
    "position_repeat": ("Maximum repeated-center probability difference","Diferença máxima de probabilidade na repetição central"),
    "position_tolerance": ("Repeated-center tolerance","Tolerância da repetição central"),
    "position_direction": ("Position","Posição"),
    "position_center": ("Center","Centro"),
    "position_left": ("Left","Esquerda"),
    "position_right": ("Right","Direita"),
    "position_up": ("Up","Acima"),
    "position_down": ("Down","Abaixo"),
    "position_change": ("Prediction changes","Mudanças de previsão"),
    "position_accuracy_delta": ("Accuracy difference (pp)","Diferença de acurácia (p.p.)"),
    "position_true_delta": ("Mean true-label score difference (pp)","Diferença média do escore da classe verdadeira (p.p.)"),
    "position_abs_delta": ("Mean absolute true-label difference (pp)","Diferença absoluta média da classe verdadeira (p.p.)"),

    "paired_sequence_title": ("Paired whole-event predictions","Previsões pareadas por sequência"),
    "paired_sequence_intro": ("Pool complete frame probabilities for both models and compare identical declared test events.","Agregue probabilidades completas por quadro para os dois modelos e compare os mesmos eventos declarados de teste."),
    "paired_sequence_limit": ("Known/new groups are relative to the declared train membership. No frame ground truth, inference, independence, causal leakage or significance is established. Empty scopes have no measured accuracy.","Grupos conhecidos/novos dependem do treino declarado. Não se estabelece verdade por quadro, inferência, independência, vazamento causal ou significância. Escopos vazios não têm acurácia medida."),
    "paired_sequence_support": ("Paired sequence support","Suporte das sequências pareadas"),
    "paired_sequence_metrics": ("Paired correctness and accuracy by scope","Acertos pareados e acurácia por escopo"),
    "paired_sequence_first_ties": ("First top-score ties","Empates no primeiro"),
    "paired_sequence_second_ties": ("Second top-score ties","Empates no segundo"),
    "paired_sequence_disagree": ("Prediction disagreements","Previsões divergentes"),
    "paired_sequence_group_note": ("Equal-group accuracy assigns the same weight to each declared group. The anonymous group table is for the complete test scope; no source group IDs appear.","A acurácia com peso igual por grupo atribui o mesmo peso a cada grupo declarado. A tabela anônima de grupos usa o teste completo; não exibe IDs de origem."),

    "paired_event_title": ("Paired event predictions","Previsões pareadas por evento"),
    "paired_event_intro": ("Compare two complete sets of predictions against the same declared test events.","Compare dois conjuntos completos de previsões nos mesmos eventos declarados de teste."),
    "paired_event_limit": ("Supplied labels and predictions only. No training, inference or filtering; equal-stratum weighting is descriptive, not evidence of independence, leakage, causality or significance.","Apenas classes e previsões fornecidas. Sem treino, inferência ou filtragem; o peso igual por estrato é descritivo, não comprova independência, vazamento, causalidade ou significância."),
    "paired_event_summary": ("Accuracy on identical test events","Acurácia nos mesmos eventos de teste"),
    "paired_event_strata": ("Anonymous stratum breakdown","Detalhamento por estrato anônimo"),
    "paired_event_stratum_note": ("Each row is an anonymous stratum in sorted input-stratum order. Macro accuracy weights all declared strata equally, regardless of their event counts. A small stratum can strongly affect the macro result.","Cada linha representa um estrato anônimo na ordem dos identificadores de entrada. A acurácia macro dá peso igual a todos os estratos, independentemente da quantidade de eventos. Um estrato pequeno pode influenciar muito esse resultado."),
    "paired_event_count": ("Paired events","Eventos pareados"),
    "paired_strata_count": ("Declared strata","Estratos declarados"),
    "paired_first_correct": ("First correct","Primeiro correto"),
    "paired_second_correct": ("Second correct","Segundo correto"),
    "paired_both_correct": ("Both correct","Ambos corretos"),
    "paired_first_only_correct": ("First only correct","Só o primeiro correto"),
    "paired_second_only_correct": ("Second only correct","Só o segundo correto"),
    "paired_both_incorrect": ("Both incorrect","Ambos incorretos"),
    "paired_first_accuracy": ("First accuracy","Acurácia do primeiro"),
    "paired_second_accuracy": ("Second accuracy","Acurácia do segundo"),
    "paired_accuracy_difference": ("Second minus first (pp)","Segundo menos primeiro (p.p.)"),
    "paired_first_macro": ("First equal-stratum accuracy","Acurácia do primeiro com peso igual por estrato"),
    "paired_second_macro": ("Second equal-stratum accuracy","Acurácia do segundo com peso igual por estrato"),
    "paired_macro_difference": ("Macro difference (pp)","Diferença macro (p.p.)"),
    "paired_ordinal": ("Stratum number","Número do estrato"),
    "calibration_title": ("Event probability quality and calibration diagnostics","Qualidade das probabilidades e diagnóstico de calibração por evento"),
    "calibration_note": ("Each complete pooled event has equal weight; probabilities are normalized within the accepted sum tolerance. Brier is the sum of squared errors over all classes (0–2); log loss uses natural logarithms, with no clipping. Any zero true-class mass yields infinite log loss, shown as unavailable in this finite report. Top-label ECE uses ten fixed bins [lower, upper), last inclusive. Small or dependent samples and bin choice limit calibration interpretation; no calibrator was fitted. Review small counts before sharing.","Cada evento completo tem peso igual; as probabilidades são normalizadas dentro da tolerância de soma aceita. Brier é a soma dos erros quadráticos em todas as classes (0–2); a perda logarítmica usa log natural, sem recorte. Qualquer probabilidade zero da classe verdadeira gera perda logarítmica infinita, exibida como indisponível neste relatório finito. ECE da classe prevista usa dez faixas fixas [inferior, superior), a última inclusiva. Amostras pequenas ou dependentes e as faixas limitam a interpretação; nenhum calibrador foi ajustado. Revise contagens pequenas antes de compartilhar."),
    "calibration_mean_confidence": ("Mean top-label confidence","Confiança média da classe prevista"),
    "calibration_accuracy": ("Event accuracy","Acurácia por evento"),
    "calibration_confidence_minus_accuracy": ("Confidence minus accuracy (pp)","Confiança menos acurácia (p.p.)"),
    "calibration_multiclass_brier": ("Multiclass Brier score (lower is better)","Escore de Brier multiclasse (menor é melhor)"),
    "calibration_mean_negative_log_likelihood": ("Mean log loss (lower is better)","Perda logarítmica média (menor é melhor)"),
    "calibration_zero_true_probability_events": ("Events with zero true-class probability","Eventos com probabilidade zero da classe verdadeira"),
    "calibration_top_label_ece": ("Top-label ECE","ECE da classe prevista"),
    "calibration_bin": ("Confidence interval","Faixa de confiança"),
    "calibration_delta": ("Second minus first","Segundo menos primeiro"),
    "calibration_delta_ece": ("Top-label ECE difference (pp)","Diferença de ECE (p.p.)"),
    "calibration_no_events": ("No declared events in this scope.","Nenhum evento declarado neste escopo."),
    "class_scope_note": ("Class ordinals are local to each scope in shared class order; do not align ordinals or compare balanced accuracy across scopes with different truth classes.", "Os índices anônimos são locais a cada escopo, na ordem de classes compartilhada; não alinhe índices nem compare acurácia balanceada entre escopos com classes verdadeiras diferentes."),
    "class_empty_scope": ("No declared test events in this scope.", "Nenhum evento de teste declarado neste escopo."),
    "class_support_title": ("Class support and balanced accuracy","Suporte por classe e acurácia balanceada"),
    "class_support_note": ("Balanced accuracy is mean recall over classes present in the declared truth. Predictions outside truth count as errors. A single prediction on multi-class truth is an observed concentration warning, not proof of a model defect. Anonymous classes are sorted by input label; review small counts before sharing.","A acurácia balanceada é a média da revocação das classes presentes na verdade declarada. Previsões fora dessas classes contam como erros. Uma única previsão em teste multiclasse sinaliza concentração observada, não comprova defeito do modelo. Classes anônimas seguem a ordem dos rótulos de entrada; revise contagens pequenas antes de compartilhar."),
    "class_ordinal": ("Class number","Número da classe"),
    "class_truth_count": ("Truth classes","Classes na verdade"),
    "class_majority_baseline": ("Majority-class baseline","Referência da classe majoritária"),
    "class_balanced_accuracy": ("Balanced accuracy","Acurácia balanceada"),
    "class_balanced_difference": ("Balanced accuracy difference (pp)","Diferença de acurácia balanceada (p.p.)"),
    "class_distinct_predictions": ("Distinct predicted classes","Classes distintas previstas"),
    "class_unpredicted_truth_classes": ("Truth classes never predicted","Classes da verdade nunca previstas"),
    "class_outside_truth_events": ("Events predicted outside truth classes","Eventos previstos fora das classes da verdade"),
    "class_largest_share": ("Largest prediction share","Maior proporção de previsões"),
    "class_single_prediction": ("Single prediction on multi-class truth","Uma só classe prevista em teste multiclasse"),
    "class_first_predicted": ("First predicted count","Quantidade prevista pelo primeiro"),
    "class_second_predicted": ("Second predicted count","Quantidade prevista pelo segundo"),
    "class_first_recall": ("First recall","Revocação do primeiro"),
    "class_second_recall": ("Second recall","Revocação do segundo"),
    "class_first_model": ("First model","Primeiro modelo"),
    "class_second_model": ("Second model","Segundo modelo"),
    "class_yes": ("Yes","Sim"),
    "class_no": ("No","Não"),


    "chronology_labels": ("Declared label support","Suporte das classes declaradas"),
    "chronology_label_note": ("Known test labels without retained training are counted separately from unknown labels. Same-domain support requires an identical group and known clock. Loss is relative to the zero-second gap; not model accuracy or evidence of independence.","Classes conhecidas sem treino mantido são contadas separadamente das desconhecidas. Suporte no mesmo domínio exige grupo e relógio conhecido idênticos. A perda é relativa ao intervalo de zero segundos; não mede acurácia nem independência."),
    "known_test_events": ("Test events with known label","Eventos de teste com classe conhecida"),
    "unknown_test_events": ("Test events with unknown label","Eventos de teste com classe desconhecida"),
    "known_test_events_unknown_clock": ("Known-label test events with unknown clock","Teste com classe conhecida e relógio desconhecido"),
    "known_test_labels": ("Distinct known test labels","Classes distintas conhecidas no teste"),
    "known_retained_train_events": ("Retained training with known label","Treino mantido com classe conhecida"),
    "unknown_retained_train_events": ("Retained training with unknown label","Treino mantido com classe desconhecida"),
    "known_retained_train_labels": ("Distinct retained training labels","Classes distintas no treino mantido"),
    "known_test_labels_absent_globally": ("Test labels absent globally","Classes de teste ausentes globalmente"),
    "known_test_events_without_label_globally": ("Known test events without global label support","Teste conhecido sem suporte global da classe"),
    "known_test_events_without_label_same_domain": ("Known test events without same-domain label support","Teste conhecido sem suporte da classe no domínio"),
    "known_test_events_losing_label_globally": ("Known test events losing global support","Teste conhecido que perde suporte global"),
    "known_test_events_losing_label_same_domain": ("Known test events losing same-domain support","Teste conhecido que perde suporte no domínio"),
    "chronology_title": ("Fixed-test chronology","Cronologia de teste fixo"),
    "chronology_intro": ("Compare hypothetical training support before a fixed future test set at different declared elapsed-time gaps.","Compare o suporte hipotético de treino antes de um teste futuro fixo para diferentes intervalos de tempo declarados."),
    "chronology_limit": ("No assignment, training or inference. Unknown and incomparable clocks are unsupported, not evidence of separation. Retaining training events is not a recommendation or proof of independence.","Sem reatribuição, treinamento ou inferência. Relógios desconhecidos ou incompatíveis não comprovam separação. Manter eventos de treino não é recomendação nem prova de independência."),
    "chronology_groups": ("Declared groups","Grupos declarados"),
    "train_events": ("Training events","Eventos de treino"),
    "test_events": ("Fixed test events","Eventos fixos de teste"),
    "validation_events": ("Validation events (unused)","Eventos de validação (não usados)"),
    "train_unknown_clock": ("Training events with unknown clock","Eventos de treino com relógio desconhecido"),
    "test_unknown_clock": ("Test events with unknown clock","Eventos de teste com relógio desconhecido"),
    "validation_unknown_clock": ("Validation events with unknown clock","Eventos de validação com relógio desconhecido"),
    "train_without_comparable_test": ("Training without comparable test","Treino sem teste comparável"),
    "test_without_comparable_train": ("Test without comparable training","Teste sem treino comparável"),
    "train_later_or_at_cutoff": ("Training starting at or after test boundary","Treino começando a partir do limite de teste"),
    "train_straddle_or_touch": ("Training straddling or touching test boundary","Treino atravessando ou tocando o limite de teste"),
    "train_strictly_before": ("Training strictly before test boundary","Treino estritamente anterior ao limite"),
    "test_clock_domains": ("Test clock domains","Domínios de relógio no teste"),
    "test_domains_with_comparable_train": ("Test domains with comparable training","Domínios de teste com treino comparável"),
    "test_domains_with_strict_train": ("Test domains with strictly earlier training","Domínios de teste com treino estritamente anterior"),
    "test_events_with_strict_train": ("Test events with strictly earlier training","Eventos de teste com treino estritamente anterior"),
    "test_groups_with_strict_train": ("Test groups with strictly earlier training","Grupos de teste com treino estritamente anterior"),
    "retained_train_events": ("Retained training events","Eventos de treino mantidos"),
    "strict_train_events_excluded_by_gap": ("Earlier training excluded by gap","Treino anterior excluído pelo intervalo"),
    "fixed_test_events": ("Unchanged test events","Eventos de teste inalterados"),
    "test_events_with_retained_train": ("Test events with retained training","Eventos de teste com treino mantido"),
    "test_events_without_retained_train": ("Test events without retained training","Eventos de teste sem treino mantido"),
    "test_domains_with_retained_train": ("Test domains with retained training","Domínios de teste com treino mantido"),
    "test_domains_losing_strict_train": ("Test domains losing all earlier training","Domínios de teste que perderam todo o treino anterior"),
    "test_groups_with_retained_train": ("Test groups with retained training","Grupos de teste com treino mantido"),
    "chronology_gap_summary": ("Elapsed-time gap comparison","Comparação por intervalo de tempo"),

    "candidate_event_title": ("Candidate support by event","Suporte de candidatos por evento"),
    "candidate_event_intro": ("Count similar-image candidates without treating repeated frames as separate events.","Conte pares de imagens semelhantes sem tratar quadros repetidos como eventos separados."),
    "candidate_event_limit": ("Returned candidates only. Review decisions are supplied annotations; event identity and recorded clocks are not independently verified. No changes or removals.","Somente candidatos retornados. As decisões são anotações fornecidas; identidade dos eventos e relógios não foram verificados independentemente. Nenhuma alteração ou exclusão."),
    "candidate_event_complete": ("Search completed within its configured scope.","Busca concluída dentro do escopo configurado."),
    "candidate_event_incomplete": ("Incomplete search: additional matches may remain.","Busca incompleta: podem existir outros pares."),
    "candidate_frame_pairs": ("Frame pairs","Pares de imagens"),
    "candidate_distinct_event_pairs": ("Distinct event pairs","Pares de eventos distintos"),
    "candidate_decisions": ("Supplied review decisions","Decisões de revisão fornecidas"),
    "candidate_event_clock": ("Declared clock support","Suporte de relógio declarado"),
    "candidate_event_gaps": ("Cumulative event interval gaps","Intervalos acumulados entre eventos"),
    "candidate_same_event": ("Same declared event","Mesmo evento declarado"),
    "candidate_different_group": ("Different group","Grupo diferente"),
    "candidate_clock_not_supplied": ("Clock not supplied","Relógio não fornecido"),
    "candidate_unknown_clock": ("Unknown clock","Relógio desconhecido"),
    "candidate_different_clock": ("Different clock","Relógio diferente"),
    "candidate_comparable": ("Comparable recorded intervals","Intervalos registrados comparáveis"),
    "candidate_duplicate": ("Duplicate (review annotation)","Duplicata (anotação de revisão)"),
    "candidate_distinct": ("Distinct (review annotation)","Distinta (anotação de revisão)"),
    "candidate_uncertain": ("Uncertain","Incerta"),
    "candidate_unreviewed": ("Unreviewed","Não revisada"),
    "candidate_mixed": ("Mixed decisions within event pair","Decisões mistas no par de eventos"),
    "manifest_samples": ("Manifest samples","Amostras do manifesto"),
    "declared_events": ("Declared events","Eventos declarados"),
    "participating_events": ("Events with candidates","Eventos com candidatos"),
    "same_event_frame_pairs": ("Frame pairs in same event","Pares de imagens no mesmo evento"),
    "same_events_with_candidates": ("Events with within-event candidates","Eventos com candidatos internos"),

    "temporal_component_title": ("Temporal components for review","Componentes temporais para revisão"),
    "temporal_component_intro": ("Group events through chains of nearby intervals in explicitly declared group/clock domains.",
                                 "Agrupe eventos por cadeias de intervalos próximos em domínios de grupo/relógio declarados."),
    "temporal_component_limit": ("No partition was changed and no record was removed. Unknown-clock events remain ungrouped. Components flag possible dependence, not duplicate images, physical identities or independence.",
                                 "Nenhuma partição foi alterada e nenhum registro foi removido. Eventos sem relógio permanecem sem grupo temporal. Componentes sinalizam possível dependência, não duplicatas, identidades físicas ou independência."),
    "gap_seconds": ("Explicit inclusive gap (seconds)","Intervalo inclusivo declarado (segundos)"),
    "groups_with_cross_split_components": ("Groups with crossing components","Grupos com componentes compartilhados"),
    "multi_event_components": ("Components with multiple events","Componentes com vários eventos"),
    "singleton_components": ("Single-event components","Componentes de um evento"),
    "largest_component_events": ("Events in largest component","Eventos no maior componente"),
    "components_with_pairs_beyond_gap": ("Components with pairs farther apart than gap","Componentes com pares mais distantes que o limite"),
    "events_in_cross_split_components": ("Events in crossing components","Eventos em componentes compartilhados"),
    "events_with_direct_cross_split_neighbor": ("Events with direct cross-partition neighbor","Eventos com vizinho direto em outra partição"),
    "transitive_only_events": ("Events connected only transitively across partitions","Eventos ligados a outra partição apenas por cadeia"),
    "cross_split_components_with_pairs_beyond_gap": ("Crossing components with pairs farther than gap","Componentes compartilhados com pares mais distantes que o limite"),
    "minimum_events_not_retained_in_current_split": ("Lower bound: events not kept in current partition","Limite inferior: eventos não mantidos na partição atual"),
    "events_in_one_partition_components": ("Events in single-partition components","Eventos em componentes de uma só partição"),
    "temporal_component_groups": ("Transitive component diagnostics","Diagnóstico de componentes transitivos"),
    "temporal_component_note": ("A chain can link events whose pairwise gaps exceed the declared threshold. Counts of direct neighbors and transitively linked events are separate. The lower bound is arithmetic only, ignoring class balance, missing clocks and other constraints; it is not a recommended reassignment or deletion.",
                                "Uma cadeia pode ligar eventos cuja distância entre si supera o limite declarado. Vizinhos diretos e eventos ligados apenas por cadeia são contados separadamente. O limite inferior é somente aritmético, sem balanceamento de classes, relógios ausentes ou outras restrições; não recomenda reatribuição nem exclusão."),

    "temporal_title": ("Cross-partition temporal proximity","Proximidade temporal entre partições"),
    "temporal_intro": ("Check whether selected events are close in recorded time within a declared group and clock domain.",
                       "Verifique se eventos selecionados estão próximos no tempo registrado dentro de um grupo e domínio de relógio declarados."),
    "temporal_limit": ("No images or model were opened. Comparable times use only explicitly declared clock domains; unverified clock alignment and repeated visits can affect the result. Proximity is not duplicate detection or causal proof.",
                       "Nenhuma imagem ou modelo foi aberto. Os tempos comparáveis usam apenas domínios de relógio declarados; alinhamento não verificado e visitas repetidas podem influenciar o resultado. Proximidade não comprova duplicatas nem causalidade."),
    "clock_domains": ("Group/clock domains","Domínios grupo/relógio"),
    "events_with_declared_clock": ("Events with declared time bounds","Eventos com limites temporais declarados"),
    "events_without_declared_clock": ("Events without declared time bounds","Eventos sem limites temporais declarados"),
    "groups_with_multiple_clock_domains": ("Groups with multiple clock domains","Grupos com vários domínios de relógio"),
    "same_group_pairs": ("Pairs in the same group","Pares no mesmo grupo"),
    "comparable_pairs": ("Pairs with comparable clock domain","Pares com domínio de relógio comparável"),
    "uncomparable_same_group_pairs": ("Same-group pairs not comparable","Pares do mesmo grupo não comparáveis"),
    "shared_groups": ("Shared groups","Grupos compartilhados"),
    "comparable_groups": ("Comparable groups","Grupos comparáveis"),
    "comparable_clock_domains": ("Comparable clock domains","Domínios de relógio comparáveis"),
    "first_events_with_comparable": ("First partition: comparable events","Primeira partição: eventos comparáveis"),
    "second_events_with_comparable": ("Second partition: comparable events","Segunda partição: eventos comparáveis"),
    "threshold_seconds": ("Gap at most (seconds)","Intervalo de até (segundos)"),
    "pairs_within_threshold": ("Pairs","Pares"),
    "first_events_within_threshold": ("First partition: events","Primeira partição: eventos"),
    "second_events_within_threshold": ("Second partition: events","Segunda partição: eventos"),
    "groups_within_threshold": ("Groups","Grupos"),
    "temporal_pairs": ("Temporal pairs by partition","Pares temporais por partição"),
    "temporal_note": ("Thresholds are cumulative. A zero gap includes overlapping or touching closed intervals. No time comparison is made between different declared clocks. Zero comparable pairs means no support, not measured separation.",
                      "Os limiares são cumulativos. Intervalo zero inclui intervalos fechados sobrepostos ou encostados. Relógios declarados diferentes não são comparados. Zero pares comparáveis indica ausência de suporte, não separação medida."),

    "sequence_title": ("Whole-event prediction evaluation","Avaliação de previsões por evento"),
    "sequence_intro": ("Evaluate one label per event using all declared frame probability vectors.","Avalie um rótulo por evento usando os vetores de probabilidade de todos os quadros declarados."),
    "sequence_limit": ("No model or image was opened. The scores and event labels are supplied by you. They do not establish frame-level accuracy, real camera identity, generalization beyond this cohort or causal effects.",
                       "Nenhum modelo ou imagem foi aberto. Os escores e rótulos por evento foram fornecidos. Eles não comprovam acurácia por quadro, identidade física da câmera, generalização além da coorte ou causalidade."),
    "sequence_scope_note": ("Known/new groups are relative to declared train groups only. Every event receives equal weight in event accuracy; every group receives equal weight in group accuracy. Intervals are descriptive resampling, not independence.",
                            "Grupos conhecidos/novos são relativos apenas aos grupos declarados de treino. A acurácia por evento dá peso igual aos eventos; a acurácia por grupo dá peso igual aos grupos. Os intervalos são reamostragens descritivas, não independência."),
    "event_records": ("Events","Eventos"), "frame_records": ("Frames","Quadros"),
    "camera_groups": ("Declared groups","Grupos declarados"),
    "multi_frame_events": ("Events with multiple frames","Eventos com vários quadros"),
    "cross_split_groups": ("Groups crossing partitions","Grupos compartilhados entre partições"),
    "train_validation_groups": ("Train / validation groups","Grupos treino / validação"),
    "train_test_groups": ("Train / test groups","Grupos treino / teste"),
    "validation_test_groups": ("Validation / test groups","Grupos validação / teste"),
    "event_accuracy": ("Event accuracy","Acurácia por evento"),
    "macro_f1": ("Macro-F1","Macro-F1"),
    "equal_camera_event_accuracy": ("Equal-group accuracy","Acurácia média por grupo"),
    "correct_events": ("Correct events","Eventos corretos"),
    "event_interval": ("95% descriptive interval","Intervalo descritivo de 95%"),
    "classes_in_truth": ("Classes in ground truth","Classes na referência"),
    "top_score_ties": ("Exact top-score ties","Empates exatos no escore máximo"),
    "validation_known_groups": ("Validation · known groups","Validação · grupos conhecidos"),
    "validation_new_groups": ("Validation · new groups","Validação · grupos novos"),
    "test_known_groups": ("Test · known groups","Teste · grupos conhecidos"),
    "test_new_groups": ("Test · new groups","Teste · grupos novos"),
    "sequence_metrics": ("Event-level metrics by partition","Métricas por evento e partição"),
    "sequence_support": ("Class and group coverage","Cobertura de classes e grupos"),
    "sequence_interval_note": ("An empty scope has no measured accuracy. Intervals are unavailable with fewer than five groups or insufficient resampling budget; see the JSON for the reason.",
                               "Sem registros não há acurácia medida. O intervalo não é calculado com menos de cinco grupos ou orçamento de reamostragem insuficiente; consulte o JSON para o motivo."),
    "sequence_confusion_note": ("Sparse confusion counts are in the JSON; zero-valued cells are omitted. Numeric class indices refer to the hashed class-order contract.",
                               "As contagens esparsas de confusão estão no JSON; células com zero são omitidas. Os índices numéricos correspondem ao contrato de ordem de classes registrado pelo hash."),

    "acquisition_records": ("Acquisition records","Registros de aquisição"),
    "sessions": ("Declared sessions","Sessões declaradas"),
    "labels": ("Declared labels","Rótulos declarados"),
    "plates_with_repeat_acquisitions": ("Plates with repeat acquisitions","Placas com aquisições repetidas"),
    "labels_in_one_session": ("Labels in only one session","Rótulos presentes em apenas uma sessão"),
    "cross_split_plates": ("Plates shared across partitions","Placas compartilhadas entre partições"),
    "cross_split_sessions": ("Sessions shared across partitions","Sessões compartilhadas entre partições"),
    "single_label_sessions": ("Single-label sessions","Sessões com um único rótulo"),
    "multi_label_sessions": ("Multi-label sessions","Sessões com vários rótulos"),
    "multi_label_sessions_with_all_disjoint_spans": ("Multi-label sessions with all label spans disjoint","Sessões multirrótulo com todos os intervalos separados"),
    "multi_label_sessions_with_any_disjoint_spans": ("Multi-label sessions with at least one separated pair","Sessões multirrótulo com pelo menos um par separado"),
    "within_session_label_pairs": ("Within-session label pairs","Pares de rótulos dentro da sessão"),
    "disjoint_label_span_pairs": ("Pairs with disjoint order spans","Pares com intervalos de ordem separados"),
    "consecutive_selected_pairs": ("Consecutive selected pairs","Pares consecutivos selecionados"),
    "consecutive_label_changes": ("Label transitions between selected records","Mudanças de rótulo entre registros selecionados"),
    "labels_absent_from_train": ("Labels absent from training","Rótulos ausentes do treino"),
    "acq_order": ("Acquisition order diagnostics","Diagnóstico da ordem de aquisição"),
    "acq_note": ("Sessions and order are explicitly declared. Single-label sessions are not comparable by label pair. A separated span suggests possible order confounding, not a causal finding. Consecutive selected records need not be consecutive instrument acquisitions.",
                 "Sessões e ordem são declaradas explicitamente. Sessões com um rótulo não permitem comparar pares de rótulos. Intervalos separados sugerem possível confusão com a ordem, sem comprovar causalidade. Registros consecutivos selecionados não precisam ser aquisições consecutivas no instrumento."),

    "title": ("Dataset metadata preflight", "Pré-verificação de metadados"),
    "intro": ("Check the dataset records, annotations and train/test splits before evaluating a model.",
              "Confira os registros da base, as anotações e as divisões de treino e teste antes de avaliar um modelo."),
    "limit": ("This report uses metadata only. No images were opened and no classifier was run. These counts cannot establish independence, accuracy, image availability or permission to use the images.",
              "Este relatório analisa apenas metadados. Nenhuma foto foi aberta e nenhum classificador foi executado. As contagens não comprovam independência, acurácia, disponibilidade das imagens ou autorização de uso."),
    "overview": ("Dataset overview", "Visão geral da base"),
    "split": ("Declared split plan", "Divisão declarada"),
    "split_note": ("Overlap counts refer to declared keys, not verified duplicate images. Zero overlap does not establish independence.",
                   "O relatório conta IDs compartilhados entre as partições, não duplicatas comprovadas. Mesmo sem sobreposição, os dados podem não ser independentes."),
    "no_plan": ("No split plan supplied; overlap not evaluated.", "Nenhum plano informado; sobreposição não avaliada."),
    "empty": ("One or more partitions contain zero records.", "Uma ou mais partições não contêm registros."),
    "overlap": ("Cross-partition indicators", "Sobreposição entre partições"),
    "groups": ("Joint location/device components", "Grupos conjuntos de local e dispositivo"),
    "groups_note": ("Transitive components must stay together if both recorded identity types are to remain disjoint. Missing identities and other dependencies are not resolved by this graph.",
                    "Se o objetivo é separar tanto os locais quanto os dispositivos, cada grupo deve ficar inteiro em uma partição. Essa análise não resolve IDs ausentes nem outras dependências."),
    "support": ("Declared category support", "Registros por categoria"),
    "support_note": ("Repeated frames can describe one event. Sequence-level labels are not independently verified frame-level labels. Empty scope means no declared support, not measured zero accuracy.",
                     "Várias fotos podem pertencer ao mesmo evento. Um rótulo atribuído à sequência não confirma o conteúdo de cada foto. Se um tipo de anotação não tem registros, isso significa ausência de dados, não acurácia zero."),
    "coverage": ("Coverage in train and held-out data", "Categorias no treino, validação e teste"),
    "coverage_note": ("Absent categories are counted against train in the same annotation scope. Coverage does not guarantee balance or model competence.",
                      "O relatório conta as categorias presentes na validação ou no teste, mas ausentes do treino, dentro do mesmo tipo de anotação. Isso não garante equilíbrio de classes nem qualidade do modelo."),
    "details": ("Detailed metadata counts", "Contagens detalhadas"),
    "box_geometry": ("Declared box geometry", "Geometria das caixas declaradas"),
    "box_geometry_note": ("Bounds are checked against declared dimensions or normalized coordinates, not image pixels. A valid box does not verify the animal, label, or permission to use the image.",
                          "Os limites são verificados pelas dimensões declaradas ou coordenadas normalizadas, não pelos pixels. Uma caixa válida não confirma o animal, o rótulo nem a autorização de uso."),
    "valid_absolute": ("Absolute boxes within declared dimensions", "Caixas absolutas dentro das dimensões declaradas"),
    "valid_relative": ("Normalized boxes with declared dimensions", "Caixas normalizadas com dimensões declaradas"),
    "relative_without_dimensions": ("Normalized bounds valid; dimensions missing", "Limites normalizados válidos; faltam dimensões"),
    "missing_dimensions": ("Absolute bounds not fully checkable", "Limites absolutos sem verificação completa"),
    "invalid_dimensions": ("Boxes with invalid declared dimensions", "Caixas com dimensões declaradas inválidas"),
    "out_of_bounds": ("Boxes outside bounds", "Caixas fora dos limites"),
    "missing": ("Missing box", "Caixa ausente"),
    "partial": ("Incomplete box", "Caixa incompleta"),
    "invalid_numeric": ("Invalid numeric coordinates", "Coordenadas numéricas inválidas"),
    "unsupported_precision": ("Outside supported decimal precision", "Fora da precisão decimal suportada"),
    "nonpositive_extent": ("Nonpositive box extent", "Largura ou altura não positiva"),
    "valid": ("Valid exact normalized box", "Caixa normalizada exata válida"),
    "invalid_coordinates": ("Invalid box coordinates", "Coordenadas de caixa inválidas"),
    "conflicting_fields": ("Conflicting box fields", "Campos de caixa conflitantes"),
    "absent": ("Annotations without a box", "Anotações sem caixa"),
    "images_with_bounded_boxes": ("Image records with bounded boxes", "Registros de imagem com caixas dentro dos limites"),
    "images_with_explicit_image_level_bounded_boxes": ("Image records with bounded boxes and explicit image scope", "Registros com caixas dentro dos limites e escopo explícito por imagem"),
    "ordinal_note": ("The CCT convention starts at zero. A complete one-based convention is reported separately; no ordinals are rewritten.",
                     "O padrão CCT numera os quadros a partir de zero. Se uma sequência completa começa em um, o relatório informa isso separadamente. Nenhum índice é alterado."),
    "footer": ("Finder · Local report. Consult the accompanying aggregate JSON for complete diagnostics and input fingerprints. Review the summary before sharing it.",
               "Finder · Relatório local. Consulte o JSON agregado correspondente para todos os diagnósticos e hashes de entrada. Confira o resumo antes de compartilhar."),
    "scroll_hint": ("Swipe or scroll the table to see all columns.", "Deslize a tabela para ver todas as colunas."),
    "indicator": ("Indicator", "Indicador"), "count": ("Count", "Contagem"),
    "partition": ("Partition", "Partição"), "share": ("Share of records", "Fração dos registros"),
    "scope": ("Annotation scope", "Escopo da anotação"),
    "train": ("Train", "Treino"), "validation": ("Validation", "Validação"),
    "test": ("Test", "Teste"), "val": ("OOD validation", "Validação fora do domínio"),
    "id_val": ("ID validation", "Validação no domínio"), "id_test": ("ID test", "Teste no domínio"),
    "all_declared": ("All declared", "Todos declarados"), "image": ("Explicit image-level label", "Rótulo por imagem"),
    "sequence": ("Sequence level", "Por sequência"), "unspecified": ("Unspecified", "Não especificado"),
    "images": ("Image records", "Registros de imagem"), "image_records": ("Image records", "Registros de imagem"),
    "media": ("Media records", "Registros de mídia"), "observation_records": ("Observation records", "Registros de observação"),
    "deployments": ("Deployments", "Instalações"), "observations": ("Observations", "Observações"),
    "annotation_records": ("Annotations", "Anotações"), "category_records": ("Category records", "Registros de categoria"),
    "locations": ("Declared locations", "Locais declarados"), "location_ids": ("Location IDs", "IDs de local"),
    "camera_device_ids": ("Camera device IDs", "IDs de dispositivo"), "sequences": ("Declared sequences", "Sequências declaradas"),
    "event_ids": ("Event IDs", "IDs de evento"), "cameras": ("Camera groups", "Grupos de câmeras"),
    "classes": ("Classes", "Classes"), "categories": ("Categories", "Categorias"),
    "images_without_location": ("Image records without location", "Imagens registradas sem local"),
    "images_without_sequence": ("Image records without sequence", "Imagens registradas sem sequência"),
    "deployments_without_location_id": ("Deployments without location", "Instalações sem local"),
    "deployments_without_camera_id": ("Deployments without device", "Instalações sem dispositivo"),
    "observations_without_event_id": ("Observations without event", "Observações sem evento"),
    "repeated_file_references": ("Repeated file references", "Referências de arquivo repetidas"),
    "repeated_media_references": ("Repeated media references", "Referências de mídia repetidas"),
    "images_without_annotations": ("Image records without annotations", "Registros de imagem sem anotações"),
    "images_with_multiple_category_ids": ("Records with multiple categories", "Registros com várias categorias"),
    "images_with_sequence_level_annotations": ("Records with sequence annotations", "Registros com anotação por sequência"),
    "images_with_unspecified_annotation_scope": ("Records with unspecified annotation type", "Registros sem tipo de anotação definido"),
    "declared_public": ("Declared public", "Declaradas públicas"), "declared_nonpublic": ("Declared nonpublic", "Declaradas não públicas"),
    "public_single_animal_box_event_candidates": ("Conservative public box/event candidates", "Candidatas públicas com caixa e evento"),
    "media_outside_deployment": ("Media outside deployment period", "Mídia fora do período da instalação"),
    "media_observations_outside_event": ("Media observations outside event", "Observações de mídia fora do evento"),
    "cross_split_location_ids": ("Location IDs", "IDs de local"), "cross_split_camera_device_ids": ("Device IDs", "IDs de dispositivo"),
    "cross_split_sequence_ids": ("Sequence IDs", "IDs de sequência"), "cross_split_reused_event_ids": ("Reused event IDs", "IDs de evento reutilizados"),
    "cross_split_exact_file_references": ("Exact file references", "Referências idênticas de arquivo"),
    "cross_split_exact_media_references": ("Exact media references", "Referências idênticas de mídia"),
    "image_records_in_cross_split_sequences": ("Records belonging to crossing sequences", "Registros pertencentes a sequências repartidas"),
    "component_count": ("Connected groups", "Grupos conexos"), "components_with_images": ("Groups with images", "Grupos com imagens"),
    "largest_component_deployments": ("Largest group, deployments", "Maior grupo, instalações"),
    "largest_component_images": ("Largest group, image records", "Maior grupo, registros de imagem"),
    "largest_component_image_fraction": ("Largest group, share of images", "Maior grupo, fração de imagens"),
    "deployments_missing_location_or_device_id": ("Deployments missing either ID", "Instalações sem um dos IDs"),
    "components_with_incomplete_identity": ("Groups with incomplete identity", "Grupos com identidade incompleta"),
    "cross_split_components": ("Crossing groups", "Grupos repartidos"),
    "images_in_cross_split_components": ("Image records in crossing groups", "Registros de imagem em grupos repartidos"),
    "image_record_support": ("Category / image pairs", "Pares categoria / imagem"),
    "declared_sequence_support": ("Category / sequence pairs", "Pares categoria / sequência"),
    "declared_location_support": ("Category / location pairs", "Pares categoria / local"),
    "single_location": ("Categories at one location", "Categorias em um local"),
    "single_sequence": ("Categories in one sequence", "Categorias em uma sequência"),
    "categories_absent_from_train_in_same_scope": ("Absent from train", "Ausentes do treino"),
    "records_with_sequence_labels_but_no_sequence_id": ("Sequence-labeled records without sequence ID", "Registros rotulados por sequência sem ID"),
    "sequences_with_explicit_sequence_labels": ("Sequences with explicit sequence labels", "Sequências com rótulos explícitos por sequência"),
    "sequences_with_different_sequence_label_sets_across_labeled_records": ("Sequences with differing declared label sets", "Sequências com conjuntos declarados de rótulos distintos"),
    "complete_zero_based": ("Complete zero-based", "Completas iniciadas em zero"), "complete_one_based": ("Complete one-based", "Completas iniciadas em um"),
    "complete_neither": ("Complete other convention", "Completas em outra convenção"), "not_comparable": ("Not comparable", "Não comparáveis"),
    "multiple_locations": ("Sequences spanning locations", "Sequências em vários locais"),
    "duplicate_frame_ordinals": ("Sequences with duplicate frame indices", "Sequências com índices de quadro repetidos"),
    "declared_count_differs_from_records": ("Declared frame count differs", "Total declarado de quadros diverge"),
    "out_of_range_ordinals": ("Sequences with zero-based range flags", "Sequências fora do intervalo iniciado em zero"),
    "camera_overlap_train_ood_val": ("Train / OOD validation cameras", "Câmeras treino / validação fora do domínio"),
    "camera_overlap_train_ood_test": ("Train / OOD test cameras", "Câmeras treino / teste fora do domínio"),
    "camera_overlap_train_id_val": ("Train / ID validation cameras", "Câmeras treino / validação no domínio"),
    "camera_overlap_train_id_test": ("Train / ID test cameras", "Câmeras treino / teste no domínio"),
    "camera_overlap_ood_val_test": ("OOD validation / test cameras", "Câmeras validação / teste fora do domínio"),
    "cross_split_filename_count": ("Crossing file names", "Nomes de arquivo repartidos"),
    "cross_split_sequence_count": ("Crossing sequences", "Sequências repartidas"),
    "tiff_width": ("Width (pixels)","Largura (pixels)"),
    "tiff_height": ("Height (pixels)","Altura (pixels)"),
    "tiff_bit_depth": ("Bit depth","Profundidade de bits"),
    'ablation_title': ('Paired channel replacement sensitivity', 'Sensibilidade à substituição pareada de canais'),
    'ablation_intro': ('Compare the same original top-class probability after replacing one channel at a time.', 'Compare a probabilidade da mesma classe originalmente prevista após substituir um canal por vez.'),
    'ablation_limit': ('No ground-truth labels are supplied. Replacement may move inputs outside the model training distribution. These are descriptive score changes, not accuracy, causal attribution or biological importance.', 'Não há rótulos de referência. A substituição pode deslocar entradas para fora da distribuição de treino. São mudanças descritivas de pontuação, não acurácia, atribuição causal ou importância biológica.'),
    'ablation_note': ('Positive drop means the fixed original-class probability decreased, negative means it increased. Effects are averaged by site and by physical well; neither establishes statistical independence. Unchanged repeats must pass the tolerance and top-class check.', 'Queda positiva indica redução da probabilidade da classe original fixa; negativa indica aumento. As médias são por sítio e por poço físico, sem comprovar independência estatística. A repetição sem mudanças deve respeitar a tolerância e a classe prevista.'),
    'ablation_channels': ('One-channel replacement outcomes', 'Resultados da substituição de um canal'),
    'ablation_all': ('All selected sites', 'Todos os sítios selecionados'),
    'inference_calls': ('Model calls', 'Chamadas ao modelo'),
    'max_inferences': ('Maximum calls', 'Máximo de chamadas'),
    'calls_per_site': ('Calls per site', 'Chamadas por sítio'),
    'repeat_abs_tolerance_fraction': ('Repeat probability tolerance', 'Tolerância da probabilidade na repetição'),
    'max_repeat_drift_fraction': ('Largest unchanged-repeat drift', 'Maior variação sem mudança na entrada'),
    'channel_index': ('Contract channel index', 'Índice de canal no contrato'),
    'baseline_raw_value': ('Raw replacement count', 'Valor bruto de substituição'),
    'paired_sites': ('Paired sites', 'Sítios pareados'),
    'paired_wells': ('Paired physical wells', 'Poços físicos pareados'),
    'site_mean_drop_fraction': ('Mean site drop (pp)', 'Queda média por sítio (pp)'),
    'well_mean_drop_fraction': ('Mean well drop (pp)', 'Queda média por poço (pp)'),
    'site_mean_absolute_drop_fraction': ('Mean absolute change (pp)', 'Mudança absoluta média (pp)'),
    'sites_drop_beyond_tolerance': ('Sites with drop beyond tolerance', 'Sítios com queda além da tolerância'),
    'sites_gain_beyond_tolerance': ('Sites with gain beyond tolerance', 'Sítios com aumento além da tolerância'),
    'top_class_changes': ('Top class changes', 'Mudanças na classe de maior pontuação'),
    'unchanged_input_sites': ('Unchanged inputs', 'Entradas sem alteração'),
    'onnx_title': ('Local ONNX classifier compatibility check', 'Verificação de compatibilidade do classificador ONNX local'),
    'onnx_intro': ('Check explicitly prepared multichannel inputs and valid classifier distributions.', 'Confira entradas multicanais preparadas explicitamente e distribuições válidas do classificador.'),
    'onnx_limit': ('A trusted local classifier was run on selected sites with no ground-truth labels. No accuracy, calibration, registration or biological generalization is established.', 'Um classificador local confiável foi executado nos sítios selecionados, sem rótulos de referência. Não se comprovam acurácia, calibração, alinhamento nem generalização biológica.'),
    'onnx_note': ('Counts describe compatible model outputs. Class diversity or exact ties do not establish predictive quality. No individual predictions or class names are displayed.', 'As contagens descrevem saídas compatíveis do modelo. Diversidade de classes ou empates exatos não comprovam qualidade preditiva. Não são exibidos nomes de classes nem previsões individuais.'),
    'checked_sites': ('Sites with valid class distributions', 'Sítios com distribuições de classes válidas'),
    'configured_class_count': ('Configured output classes', 'Classes de saída declaradas'),
    'predicted_class_count': ('Distinct predicted classes', 'Classes previstas distintas'),
    'exact_top_ties': ('Sites with exact top-score ties', 'Sítios com empate exato na maior pontuação'),
    'tensor_title': ('Local multichannel tensor preflight', 'Pré-verificação de tensores multicanais locais'),
    'tensor_intro': ('Validate explicit channel order, dimensions and fixed scaling before model evaluation.', 'Confira ordem dos canais, dimensões e escala fixa antes de avaliar um modelo.'),
    'tensor_limit': ('Selected local TIFF channels were decoded and prepared as float32 NCHW tensors. No model ran. Contract agreement does not prove model compatibility, registration or biological independence.', 'Os canais TIFF locais selecionados foram decodificados e preparados como tensores float32 NCHW. Nenhum modelo foi executado. O contrato não prova compatibilidade com um modelo, alinhamento ou independência biológica.'),
    'tensor_note': ('Raw counts are cast exactly to float32. Full-range scaling divides by the declared unsigned maximum, never by measured extrema. No missing-channel fill, resize or RGB conversion.', 'Valores brutos são convertidos exatamente para float32. A escala de faixa completa divide pelo máximo sem sinal declarado, nunca pelos extremos observados. Não há preenchimento de canais ausentes, redimensionamento ou conversão RGB.'),
    'prepared_sites': ('Prepared site tensors', 'Tensores de sítios preparados'),
    'tensor_values': ('Tensor values', 'Valores nos tensores'),
    'total_tensor_bytes': ('Total tensor bytes', 'Total de bytes dos tensores'),
    'eight_bit_channels': ('8-bit contract channels', 'Canais de 8 bits do contrato'),
    'sixteen_bit_channels': ('16-bit contract channels', 'Canais de 16 bits do contrato'),
    'raw_count_channels': ('Raw-count channels', 'Canais com valores brutos'),
    'full_range_channels': ('Full-range scaled channels', 'Canais com escala de faixa completa'),
    'repeated_tensor_groups': ('Exact tensor duplicate groups', 'Grupos de tensores idênticos'),
    'cross_split_tensor_groups': ('Exact tensor groups across splits', 'Grupos de tensores idênticos entre partições'),
    'tensor_height': ('Tensor height', 'Altura do tensor'),
    'tensor_width': ('Tensor width', 'Largura do tensor'),
    'tiff_title': ('Local TIFF channel preflight', 'Pré-verificação de canais TIFF locais'),
    'tiff_intro': ('Check explicitly selected grayscale channel files before model evaluation.', 'Confira os arquivos de canais em escala de cinza selecionados antes de avaliar um modelo.'),
    'tiff_limit': ('Selected local TIFF pixels were decoded without RGB conversion. No classifier ran. Equal dimensions do not prove registration, biological independence or image rights.', 'Os pixels dos TIFFs locais selecionados foram decodificados sem conversão RGB. Nenhum classificador foi executado. Dimensões iguais não comprovam alinhamento, independência biológica ou direitos de uso.'),
    'tiff_note': ('Complete geometry requires the expected channels, identical dimensions and bit depth. Exact decoded duplicates compare shape, bit depth and every pixel; they do not establish biological identity.', 'A geometria completa exige os canais esperados, dimensões e profundidade de bits iguais. Duplicatas exatas de pixels comparam forma, profundidade e cada pixel, sem comprovar identidade biológica.'),
    'decoded_tiffs': ('Decoded TIFF channels', 'Canais TIFF decodificados'),
    'complete_geometry_sites': ('Sites with complete channel geometry', 'Sítios com geometria completa dos canais'),
    'eight_bit_tiffs': ('8-bit TIFF channels', 'Canais TIFF de 8 bits'),
    'sixteen_bit_tiffs': ('16-bit TIFF channels', 'Canais TIFF de 16 bits'),
    'total_file_bytes': ('Total file bytes', 'Total de bytes dos arquivos'),
    'decoded_pixels': ('Decoded pixel values', 'Valores de pixel decodificados'),
    'sites_with_shape_mismatch': ('Sites with different channel shapes', 'Sítios com dimensões de canal divergentes'),
    'sites_with_mixed_bit_depth': ('Sites with mixed bit depth', 'Sítios com profundidades de bits distintas'),
    'repeated_byte_groups': ('Exact file-byte duplicate groups', 'Grupos de arquivos com bytes idênticos'),
    'cross_split_byte_groups': ('Exact file-byte groups across splits', 'Grupos de bytes idênticos entre partições'),
    'repeated_pixel_groups': ('Exact decoded-pixel duplicate groups', 'Grupos de pixels decodificados idênticos'),
    'cross_split_pixel_groups': ('Exact decoded-pixel groups across splits', 'Grupos de pixels idênticos entre partições'),
    'sites_note': ('Completeness means one reference per expected channel at an observed site, without unexpected, duplicate or reused references. Missing entire sites cannot be inferred. Unbound files do not count toward declared wells.', 'Completude significa uma referência por canal esperado em um sítio observado, sem referências inesperadas, duplicadas ou reutilizadas. Não é possível inferir sítios inteiros ausentes. Arquivos sem poço declarado não contam para a cobertura.'),
    'observed_sites': ('Observed acquisition sites', 'Sítios observados por aquisição'),
    'complete_observed_sites': ('Complete observed sites', 'Sítios observados completos'),
    'expected_channel_count': ('Expected channels', 'Canais esperados'),
    'total_inventory_rows': ('Total file inventory rows', 'Registros totais do inventário'),
    'inventory_rows': ('Bound inventory rows', 'Registros vinculados a poços'),
    'wells_with_inventory': ('Wells with listed files', 'Poços com arquivos listados'),
    'wells_without_inventory': ('Wells without listed files', 'Poços sem arquivos listados'),
    'wells_with_multiple_acquisitions': ('Wells with multiple acquisitions', 'Poços com múltiplas aquisições'),
    'missing_expected_channel_slots': ('Missing expected channel slots', 'Canais esperados ausentes'),
    'sites_missing_expected_channels': ('Sites missing expected channels', 'Sítios com canais esperados ausentes'),
    'unexpected_channel_rows': ('Unexpected channel records', 'Registros de canais inesperados'),
    'sites_with_unexpected_channels': ('Sites with unexpected channels', 'Sítios com canais inesperados'),
    'duplicate_channel_slot_rows': ('Extra records of same site/channel', 'Registros extras do mesmo sítio/canal'),
    'sites_with_duplicate_channel_slots': ('Sites with repeated channel slots', 'Sítios com canais repetidos'),
    'sites_with_reused_references': ('Sites with reused references', 'Sítios com referências reutilizadas'),
    'unbound_inventory_rows': ('Inventory rows without declared well', 'Registros sem poço declarado'),
    'unbound_unexpected_channel_rows': ('Unexpected channels without declared well', 'Canais inesperados sem poço declarado'),
    'reused_file_references': ('Reused file references', 'Referências de arquivo reutilizadas'),
    'cross_split_file_references': ('File references across splits', 'Referências de arquivo entre partições'),
    'declared_acquisition_plate_pairs': ('Observed acquisition/plate pairs', 'Pares aquisição/placa observados'),
    "observed_acquisition_well_pairs": ("Observed acquisition/well pairs","Pares aquisição/poço observados"),
    "min_sites_per_observed_acquisition_well": ("Minimum sites per observed acquisition/well","Mínimo de sítios por aquisição/poço observado"),
    "max_sites_per_observed_acquisition_well": ("Maximum sites per observed acquisition/well","Máximo de sítios por aquisição/poço observado"),
    "acquisition_well_pairs": ("Acquisition/well pairs","Pares aquisição/poço"),
    "microscopy_note": ("These are declared wells, not individual images or cells. Unknown or ambiguous batches do not participate in known-batch overlap. Perturbation and target reuse may be intentional.", "São poços declarados, não imagens ou células individuais. Lotes desconhecidos ou ambíguos não entram na sobreposição de lotes conhecidos. Reutilização de perturbações e alvos pode ser intencional."),
    "well_records": ("Well records", "Registros de poços"),
    "plates": ("Plates", "Placas"),
    "known_batches": ("Known batches", "Lotes conhecidos"),
    "cell_lines": ("Cell lines", "Linhagens celulares"),
    "modalities": ("Modalities", "Modalidades"),
    "perturbations": ("Perturbation IDs by modality", "IDs de perturbação por modalidade"),
    "declared_targets": ("Declared target IDs", "IDs de alvo declarados"),
    "contexts": ("Perturbation contexts", "Contextos de perturbação"),
    "wells_with_unknown_batch": ("Wells with unknown batch", "Poços com lote desconhecido"),
    "wells_with_ambiguous_batch": ("Wells with ambiguous batch", "Poços com lote ambíguo"),
    "wells_without_declared_target": ("Wells without declared target", "Poços sem alvo declarado"),
    "plates_with_unknown_batch": ("Plates with unknown batch", "Placas com lote desconhecido"),
    "plates_with_ambiguous_batch": ("Plates with ambiguous batch", "Placas com lote ambíguo"),
    "shared_units": ("Shared units", "Unidades compartilhadas"),
    "well_records_in_shared_units": ("Wells in shared units", "Poços em unidades compartilhadas"),
    "train_validation": ("Train / validation", "Treino / validação"),
    "train_test": ("Train / test", "Treino / teste"),
    "validation_test": ("Validation / test", "Validação / teste"),
    "perturbations_absent_from_train": ("Perturbations absent from train", "Perturbações ausentes do treino"),
    "declared_targets_absent_from_train": ("Declared targets absent from train", "Alvos declarados ausentes do treino"),
    "wilds_note": ("WILDS ID camera overlap can be intentional; OOD overlap requires review. The report is not an official evaluation.",
                   "A sobreposição de câmeras no domínio do WILDS pode ser intencional; fora dele exige revisão. O relatório não é uma avaliação oficial."),
    "candidate_support": ("Support within eligible candidates", "Suporte dentro das candidatas elegíveis"),
    "candidate_support_note": ("These counts describe only the conservative candidate subset, not verified observations or independent samples. Many frames can belong to one event or location.", "Estas contagens descrevem apenas as candidatas conservadoras, não observações verificadas nem amostras independentes. Várias fotos podem pertencer a um evento ou local."),
    "candidate_images": ("Candidate images", "Imagens candidatas"),
    "images_without_device": ("Images without device ID", "Imagens sem ID de dispositivo"),
    "largest_event_images": ("Images in largest event", "Imagens no maior evento"),
    "categories_with_one_event": ("Categories in one event", "Categorias em um evento"),
    "categories_with_zero_known_locations": ("Categories without known locations", "Categorias sem locais conhecidos"),
    "categories_with_one_known_location": ("Categories in one known location", "Categorias em um local conhecido"),
    "categories_absent_from_train": ("Categories absent from candidate train split", "Categorias ausentes das candidatas de treino"),
    "readiness_note": ("Public flag and box/event eligibility do not verify use rights or label/box accuracy.",
                       "Marca pública e elegibilidade de caixa/evento não comprovam direitos de uso nem precisão de rótulos e caixas."),
}


def _numeric(value, locale, fraction=False):
    if value is None:
        return "—"
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("Invalid numeric metadata aggregate")
    if fraction:
        if value > 1:
            raise ValueError("Invalid metadata fraction")
        result = f"{value*100:.1f}%"
        return result.replace(".",",") if locale=="pt-BR" else result
    if type(value) is not int:
        raise ValueError("Expected integer metadata count")
    result = f"{value:,}"
    return result.replace(",",".") if locale=="pt-BR" else result


def render_metadata_report(report, command, locale="en"):
    if command not in FORMATS or locale not in ("en","pt-BR") or report.get("schema_version")!=1:
        raise ValueError("Unsupported metadata report format or locale")
    if report.get("dataset_format",report.get("dataset")) != FORMATS[command][0]:
        raise ValueError("Metadata report type mismatch")
    t=lambda key: escape(T[key][locale=="pt-BR"])
    n=lambda value, fraction=False: _numeric(value,locale,fraction)
    def signed_pp(value, signed=True):
        if value is None: return "—"
        if type(value) not in (int,float) or not math.isfinite(value) or not (-1 if signed else 0)<=value<=1:
            raise ValueError("Invalid ablation probability change")
        result=f"{100*value:+.4f}" if signed else f"{100*value:.4f}"
        return result.replace(".",",") if locale=="pt-BR" else result
    def small_probability(value):
        if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=1:
            raise ValueError("Invalid ablation probability tolerance")
        result=f"{value:.6g}"
        return result.replace(".",",") if locale=="pt-BR" else result
    def cards(mapping, fields):
        return '<dl class="cards">'+''.join(
            f'<div class="card"><dt>{t(k)}</dt><dd>{n(mapping[k],k.endswith("_fraction"))}</dd></div>'
            for k in fields if k in mapping)+'</dl>'
    def table(headers, rows):
        if not rows:
            return ""
        wide=len(headers)>4
        hint=f'<p class="mobile-hint">{t("scroll_hint")}</p>' if wide else ""
        cls="table-wrap wide-table" if wide else "table-wrap"
        return (hint+f'<div class="{cls}" tabindex="0" role="region" aria-label="{t(headers[0])}"><table><thead><tr>'+
                ''.join('<th scope="col">'+t(x)+'</th>' for x in headers)+
                '</tr></thead><tbody>'+''.join('<tr><th scope="row">'+row[0]+'</th>'+
                ''.join('<td>'+value+'</td>' for value in row[1:])+'</tr>' for row in rows)+
                '</tbody></table></div>')
    def indicators(mapping,fields):
        return table(("indicator","count"),[(t(k),n(mapping[k],k.endswith("_fraction"))) for k in fields if k in mapping])
    def calibration_decimal(value, *, signed=False):
        if value is None: return "—"
        if type(value) not in (int,float) or not math.isfinite(value) or (not signed and value<0):
            raise ValueError("Invalid probability quality aggregate")
        result=f"{value:+.6f}" if signed else f"{value:.6f}"
        return result.replace(".",",") if locale=="pt-BR" else result
    def calibration_values(c,event_count):
        if c["events"]!=event_count or not event_count or not 0<=c["zero_true_probability_events"]<=event_count:
            raise ValueError("Invalid event probability support")
        if (c["mean_negative_log_likelihood"] is None)!=(c["zero_true_probability_events"]>0):
            raise ValueError("Inconsistent zero probability log loss")
        if not 0<=c["multiclass_brier"]<=2+1e-12:
            raise ValueError("Invalid multiclass Brier score")
        return (n(c["mean_confidence"],True),n(c["accuracy"],True),signed_pp(c["confidence_minus_accuracy"]),
                calibration_decimal(c["multiclass_brier"]),calibration_decimal(c["mean_negative_log_likelihood"]),
                n(c["zero_true_probability_events"]),n(c["top_label_ece"],True))
    calibration_fields=("mean_confidence","accuracy","confidence_minus_accuracy","multiclass_brier",
                        "mean_negative_log_likelihood","zero_true_probability_events","top_label_ece")
    def calibration_bins(c,event_count):
        from .calibration import BIN_EDGES
        bins=c["confidence_bins"]
        if len(bins)!=10 or sum(b["events"] for b in bins)!=event_count:
            raise ValueError("Invalid calibration bin support")
        rows=[]
        for i,b in enumerate(bins):
            if (b["lower"],b["upper"])!=(BIN_EDGES[i],BIN_EDGES[i+1]):
                raise ValueError("Invalid calibration bin boundaries")
            if b["events"]==0:
                if b["mean_confidence"] is not None or b["accuracy"] is not None:
                    raise ValueError("Empty calibration bin has measured metrics")
            elif b["mean_confidence"] is None or b["accuracy"] is None:
                raise ValueError("Nonempty calibration bin lacks metrics")
            label=f'[{n(b["lower"],True)}, {n(b["upper"],True)}'+("]" if i==9 else ")")
            rows.append((label,n(b["events"]),n(b["mean_confidence"],True),n(b["accuracy"],True)))
        return table(("calibration_bin","event_records","calibration_mean_confidence","calibration_accuracy"),rows)
    def calibration_single_body(c,event_count):
        if c is None:
            if event_count: raise ValueError("Nonempty scope lacks calibration diagnostics")
            return f'<p>{t("calibration_no_events")}</p>'
        values=calibration_values(c,event_count)
        return table(("indicator","count"),[(t("calibration_"+k),v) for k,v in zip(calibration_fields,values)])+calibration_bins(c,event_count)
    def calibration_paired_body(c,event_count):
        if c is None:
            if event_count: raise ValueError("Nonempty scope lacks calibration diagnostics")
            return f'<p>{t("calibration_no_events")}</p>'
        a,b=c["first"],c["second"]
        av,bv=calibration_values(a,event_count),calibration_values(b,event_count)
        result=table(("indicator","class_first_model","class_second_model"),[(t("calibration_"+k),x,y) for k,x,y in zip(calibration_fields,av,bv)])
        delta=c["second_minus_first"]
        result+=table(("indicator","calibration_delta"),[
            (t("calibration_multiclass_brier"),calibration_decimal(delta["multiclass_brier"],signed=True)),
            (t("calibration_mean_negative_log_likelihood"),calibration_decimal(delta["mean_negative_log_likelihood"],signed=True)),
            (t("calibration_delta_ece"),signed_pp(delta["top_label_ece"]))])
        for k,model in (("class_first_model",a),("class_second_model",b)):
            result+=f'<h4>{t(k)}</h4>'+calibration_bins(model,event_count)
        return result
    def class_support_body(c,event_count):
        classes=c["class_results"]
        if c["events"]!=event_count or len(classes)!=c["truth_classes"] or not 1<=len(classes)<=1000:
            raise ValueError("Invalid paired class support")
        body=f'<p>{t("class_support_note")}</p>'
        body+=table(("indicator","count"),[
            (t("class_truth_count"),n(c["truth_classes"])),
            (t("class_majority_baseline"),n(c["majority_baseline_accuracy"],True)),
            (t("class_balanced_difference"),signed_pp(c["balanced_accuracy_difference"]))])
        rows=[]
        for label,key,percent in (
            ("class_balanced_accuracy","balanced_accuracy",True),
            ("class_distinct_predictions","distinct_predictions",False),
            ("class_unpredicted_truth_classes","unpredicted_truth_classes",False),
            ("class_outside_truth_events","outside_truth_events",False),
            ("class_largest_share","largest_prediction_share",True)):
            rows.append((t(label),n(c["first_"+key],percent),n(c["second_"+key],percent)))
        rows.append((t("class_single_prediction"),*(t("class_yes" if c[k+"_single_prediction_on_multiclass_truth"] else "class_no") for k in ("first","second"))))
        body+=table(("indicator","class_first_model","class_second_model"),rows)
        body+=table(("class_ordinal","paired_event_count","class_first_predicted","class_second_predicted",
                     "paired_both_correct","paired_first_only_correct","paired_second_only_correct","paired_both_incorrect",
                     "class_first_recall","class_second_recall","paired_accuracy_difference"),
                    [(n(row["ordinal"]),n(row["events"]),n(row["first_predicted"]),n(row["second_predicted"]),
                      *(n(row[k]) for k in ("both_correct","first_only_correct","second_only_correct","both_incorrect")),
                      n(row["first_recall"],True),n(row["second_recall"],True),signed_pp(row["recall_difference"]))
                     for row in classes])
        return body
    anchors=[]
    def section(key, body):
        anchors.append(key)
        return f'<section class="model" id="{key}"><h2>{t(key)}</h2>{body}</section>'
    counts=report.get("counts",{})
    sections=[]
    if command=="position-audit":
        from .position_audit import DIRECTIONS
        if report["inferences"] != 6 * report["test_frames"]:
            raise ValueError("Invalid position support")
        values = [("position_"+key,n(report[key])) for key in ("canvas_width","canvas_height","shift_x","shift_y","fill")]
        values += [("position_frames",n(report["test_frames"])),("test_events",n(report["test_events"])),
                   ("position_inferences",n(report["inferences"])),
                   ("position_repeat",small_probability(report["repeat_center_max_probability_difference"])),
                   ("position_tolerance",small_probability(report["repeat_center_tolerance"]))]
        sections.append(section("overview",table(("indicator","count"),[(t(key),value) for key,value in values])))
        body=f'<p>{t("position_scope_note")}</p>'
        for scope,key in (("all_test","position_all"),("test_known_groups","test_known_groups"),("test_new_groups","test_new_groups")):
            body+=f'<h3>{t(key)}</h3>'
            data=report["metrics_by_scope"][scope]
            if data is None:
                body+=f'<p>{t("calibration_no_events")}</p>'
                continue
            body+=table(("test_events","position_groups"),[(n(data["events"]),n(data["groups"]))])
            rows=[]
            for direction in DIRECTIONS:
                v=data["variants"][direction]
                rows.append((t("position_"+direction),n(v["event_accuracy"],True),signed_pp(v["accuracy_difference"]),
                             n(v["prediction_change_rate"],True),signed_pp(v["mean_true_score_difference"]),
                             signed_pp(v["mean_absolute_true_score_difference"],signed=False)))
            body+=table(("position_direction","event_accuracy","position_accuracy_delta","position_change","position_true_delta","position_abs_delta"),rows)
        sections.append(section("position_metrics",body))
    elif command=="coco-camtrap":
        sections.append(section("overview",cards(counts,("image_records","annotation_records","locations","sequences","category_records"))))
    elif command=="microscopy-ablation":
        body=f'<p>{t("ablation_note")}</p>'+cards(counts,("well_records","checked_sites","expected_channel_count","configured_class_count","inference_calls"))
        body+=indicators(counts,("max_inferences","calls_per_site","exact_top_ties"))
        body+=table(("indicator","count"),[(t(k),small_probability(counts[k])) for k in
                                           ("repeat_abs_tolerance_fraction","max_repeat_drift_fraction")])
        sections.append(section("overview",body))
        body=""
        fields=("channel_index","baseline_raw_value","paired_sites","paired_wells","site_mean_drop_fraction",
                "well_mean_drop_fraction","site_mean_absolute_drop_fraction","sites_drop_beyond_tolerance",
                "sites_gain_beyond_tolerance","top_class_changes","unchanged_input_sites")
        for split in ("all","train","validation","test"):
            body+=f'<h3>{t("ablation_all" if split=="all" else split)}</h3>'
            body+=table(fields,[tuple(signed_pp(row[k],signed=k!="site_mean_absolute_drop_fraction") if k.endswith("_fraction") else n(row[k])
                                      for k in fields) for row in report["channel_summary"][split]])
        sections.append(section("ablation_channels",body))
    elif command=="microscopy-onnx":
        body=f'<p>{t("onnx_note")}</p>'+cards(counts,("well_records","checked_sites","decoded_tiffs","expected_channel_count","configured_class_count","predicted_class_count"))
        body+=indicators(counts,("exact_top_ties",))
        sections.append(section("overview",body))
    elif command=="microscopy-tensors":
        body=f'<p>{t("tensor_note")}</p>'+cards(counts,("well_records","prepared_sites","decoded_tiffs","expected_channel_count","tensor_height","tensor_width"))
        body+=indicators(counts,("eight_bit_channels","sixteen_bit_channels","raw_count_channels","full_range_channels",
                                "tensor_values","total_file_bytes","total_tensor_bytes","repeated_tensor_groups","cross_split_tensor_groups"))
        sections.append(section("overview",body))
    elif command=="microscopy-tiffs":
        body=f'<p>{t("tiff_note")}</p>'+cards(counts,("well_records","decoded_tiffs","observed_sites","complete_geometry_sites","eight_bit_tiffs","sixteen_bit_tiffs"))
        body+=indicators(counts,("expected_channel_count","total_file_bytes","decoded_pixels",
                                "missing_expected_channel_slots","unexpected_channel_rows","sites_with_shape_mismatch","sites_with_mixed_bit_depth",
                                "repeated_byte_groups","repeated_pixel_groups","cross_split_byte_groups","cross_split_pixel_groups"))
        body+=table(("tiff_width","tiff_height","tiff_bit_depth","decoded_tiffs"),[
            tuple(n(row[k]) for k in ("width","height","bit_depth","decoded_tiffs"))
            for row in report["shape_histogram"]])
        sections.append(section("overview",body))
    elif command=="paired-sequence-scores":
        sections.append(section("overview",cards(counts,("event_records","frame_records","configured_class_count","train_events","test_events","multi_frame_events"))))
        keys=("test","test_known_groups","test_new_groups")
        scopes=report["metrics_by_scope"]
        body=table(("partition","event_records","frame_records","camera_groups","labels_absent_from_train","paired_sequence_first_ties","paired_sequence_second_ties","paired_sequence_disagree"),[
            (t(key),*(n(scopes[key][field]) for field in ("event_records","frame_records","camera_groups","labels_absent_from_train","first_top_ties","second_top_ties","prediction_disagreements"))) for key in keys])
        sections.append(section("paired_sequence_support",body))
        counts_fields=("both_correct","first_only_correct","second_only_correct","both_incorrect")
        headers=("partition",*("paired_"+k for k in counts_fields),"paired_first_accuracy","paired_second_accuracy",
                 "paired_accuracy_difference","paired_first_macro","paired_second_macro","paired_macro_difference")
        rows=[]
        for key in keys:
            r=scopes[key]["paired_test"]
            if r is None:
                if scopes[key]["event_records"]!=0:
                    raise ValueError("Nonempty paired sequence scope lacks metrics")
                rows.append((t(key),*("—",)*10))
            else:
                rows.append((t(key),*(n(r[k]) for k in counts_fields),n(r["first_accuracy"],True),n(r["second_accuracy"],True),
                    signed_pp(r["accuracy_difference"]),n(r["first_macro_stratum_accuracy"],True),
                    n(r["second_macro_stratum_accuracy"],True),signed_pp(r["macro_stratum_accuracy_difference"])))
        sections.append(section("paired_sequence_metrics",table(headers,rows)))
        r=scopes["test"]["paired_test"]
        if r is not None:
            rows=r["stratum_results"]
            if len(rows)!=r["strata"] or not 1<=len(rows)<=1000:
                raise ValueError("Invalid paired sequence group support")
            body=f'<p>{t("paired_sequence_group_note")}</p>'+table(
                ("paired_ordinal","paired_event_count",*("paired_"+k for k in counts_fields),"paired_first_accuracy","paired_second_accuracy","paired_accuracy_difference"),
                [(n(row["ordinal"]),n(row["events"]),*(n(row[k]) for k in counts_fields),n(row["first_accuracy"],True),
                  n(row["second_accuracy"],True),signed_pp(row["accuracy_difference"])) for row in rows])
            sections.append(section("paired_event_strata",body))
        if any("class_support" in scopes[key] for key in keys):
            body=f'<p>{t("class_scope_note")}</p>'
            for key in keys:
                c=scopes[key]["class_support"]
                body+=f'<h3>{t(key)}</h3>'
                if c is None:
                    if scopes[key]["event_records"]:
                        raise ValueError("Nonempty sequence scope lacks class support")
                    body+=f'<p>{t("class_empty_scope")}</p>'
                else:
                    body+=class_support_body(c,scopes[key]["event_records"])
            sections.append(section("class_support_title",body))
        if any("calibration" in scopes[key] for key in keys):
            body=f'<p>{t("calibration_note")}</p>'
            for key in keys:
                body+=f'<h3>{t(key)}</h3>'+calibration_paired_body(scopes[key]["calibration"],scopes[key]["event_records"])
            sections.append(section("calibration_title",body))
    elif command=="paired-event-predictions":
        r=report["paired_test"]
        body=cards({"paired_event_count":r["events"],"paired_strata_count":r["strata"]},("paired_event_count","paired_strata_count"))
        fields=("first_correct","second_correct","both_correct","first_only_correct","second_only_correct","both_incorrect")
        body+=indicators({"paired_"+k:r[k] for k in fields},tuple("paired_"+k for k in fields))
        sections.append(section("overview",body))
        body=table(("indicator","count"),[
            (t("paired_first_accuracy"),n(r["first_accuracy"],True)),
            (t("paired_second_accuracy"),n(r["second_accuracy"],True)),
            (t("paired_accuracy_difference"),signed_pp(r["accuracy_difference"])),
            (t("paired_first_macro"),n(r["first_macro_stratum_accuracy"],True)),
            (t("paired_second_macro"),n(r["second_macro_stratum_accuracy"],True)),
            (t("paired_macro_difference"),signed_pp(r["macro_stratum_accuracy_difference"]))])
        sections.append(section("paired_event_summary",body))
        fields=("first_correct","second_correct","both_correct","first_only_correct","second_only_correct","both_incorrect")
        headers=("paired_ordinal","paired_event_count",*("paired_"+k for k in fields),
                 "paired_first_accuracy","paired_second_accuracy","paired_accuracy_difference")
        rows=r["stratum_results"]
        if len(rows)!=r["strata"] or not 1<=len(rows)<=1000:
            raise ValueError("Invalid paired stratum support")
        body=f'<p>{t("paired_event_stratum_note")}</p>'
        body+=table(headers,[(n(row["ordinal"]),n(row["events"]),*(n(row[k]) for k in fields),
              n(row["first_accuracy"],True),n(row["second_accuracy"],True),signed_pp(row["accuracy_difference"]))
              for row in rows])
        sections.append(section("paired_event_strata",body))
        if "class_support" in report:
            c=report["class_support"]
            body=class_support_body(c,r["events"])
            sections.append(section("class_support_title",body))
    elif command=="event-chronology":
        body=cards(counts,("event_records","train_events","test_events","validation_events","train_strictly_before","test_events_with_strict_train"))
        body+=indicators({"chronology_groups":counts["groups"],**counts},("chronology_groups","clock_domains","train_unknown_clock","test_unknown_clock","validation_unknown_clock","train_without_comparable_test","test_without_comparable_train","train_later_or_at_cutoff","train_straddle_or_touch","test_clock_domains","test_domains_with_comparable_train","test_domains_with_strict_train","test_groups_with_strict_train"))
        sections.append(section("overview",body))
        fields=("gap_seconds","retained_train_events","strict_train_events_excluded_by_gap","fixed_test_events","test_events_with_retained_train","test_events_without_retained_train","test_domains_with_retained_train","test_domains_losing_strict_train","test_groups_with_retained_train")
        sections.append(section("chronology_gap_summary",table(fields,[tuple(n(row[k]) for k in fields) for row in report["gap_summary"]])))
        if "label_support" in report:
            support=report["label_support"]
            body=f'<p>{t("chronology_label_note")}</p>'
            body+=cards(support,("known_test_events","unknown_test_events","known_test_events_unknown_clock","known_test_labels"))
            fields=("gap_seconds","known_retained_train_events","unknown_retained_train_events","known_retained_train_labels","known_test_labels_absent_globally","known_test_events_without_label_globally","known_test_events_without_label_same_domain","known_test_events_losing_label_globally","known_test_events_losing_label_same_domain")
            body+=table(fields,[tuple(n(row[k]) for k in fields) for row in support["gap_summary"]])
            sections.append(section("chronology_labels",body))
    elif command=="candidate-support":
        body=f'<p>{t("candidate_event_complete" if report["search_complete"] else "candidate_event_incomplete")}</p>'
        body+=cards(report,("manifest_samples","declared_events","participating_events","same_event_frame_pairs","same_events_with_candidates"))
        f,e=report["frame_pairs"],report["distinct_event_pairs"]
        body+=table(("indicator","candidate_frame_pairs","candidate_distinct_event_pairs"),[(t("count"),n(f["pairs"]),n(e["pairs"]))])
        sections.append(section("overview",body))
        decisions=("duplicate","distinct","uncertain","unreviewed","mixed")
        body=table(("indicator","candidate_frame_pairs","candidate_distinct_event_pairs"),[(t("candidate_"+k),n(f["decisions"].get(k,0)),n(e["decisions"].get(k,0))) for k in decisions])
        sections.append(section("candidate_decisions",body))
        states=("same_event","different_group","clock_not_supplied","unknown_clock","different_clock","comparable")
        body=table(("indicator","candidate_frame_pairs","candidate_distinct_event_pairs"),[(t("candidate_"+k),n(f["clock_support"].get(k,0)),n(e["clock_support"].get(k,0))) for k in states])
        sections.append(section("candidate_event_clock",body))
        body=table(("threshold_seconds","candidate_frame_pairs","candidate_distinct_event_pairs"),[(n(x["threshold_seconds"]),n(x["pairs"]),n(y["pairs"])) for x,y in zip(f["within_threshold"],e["within_threshold"],strict=True)])
        sections.append(section("candidate_event_gaps",body))
    elif command=="event-temporal-components":
        body=cards(counts,("event_records","events_with_declared_clock","events_without_declared_clock","component_count"))
        body+=indicators({"gap_seconds":report["gap_seconds"],**counts},("gap_seconds","camera_groups","clock_domains",
               "multi_event_components","singleton_components","largest_component_events","components_with_pairs_beyond_gap"))
        sections.append(section("overview",body))
        body=f'<p>{t("temporal_component_note")}</p>'
        body+=indicators(counts,("cross_split_components","groups_with_cross_split_components","events_in_cross_split_components",
               "events_with_direct_cross_split_neighbor","transitive_only_events","cross_split_components_with_pairs_beyond_gap",
               "minimum_events_not_retained_in_current_split"))
        body+=table(("partition","cross_split_components"),[(t(a)+" / "+t(b),n(report["pairwise_crossing_components"][a+"_"+b]))
               for a,b in (("train","validation"),("train","test"),("validation","test"))])
        body+=table(("event_records","component_count","cross_split_components"),[(n(row["events"]),n(row["components"]),n(row["cross_split_components"])) for row in report["component_size_histogram"]])
        sections.append(section("temporal_component_groups",body))
    elif command=="event-temporal":
        body=cards(counts,("event_records","camera_groups","clock_domains","events_with_declared_clock"))
        body+=indicators(counts,("events_without_declared_clock","groups_with_multiple_clock_domains","cross_split_groups"))
        sections.append(section("overview",body))
        body=f'<p>{t("temporal_note")}</p>'
        fields=("same_group_pairs","comparable_pairs","uncomparable_same_group_pairs","shared_groups","comparable_groups",
                "comparable_clock_domains","first_events_with_comparable","second_events_with_comparable")
        cols=("threshold_seconds","pairs_within_threshold","first_events_within_threshold","second_events_within_threshold","groups_within_threshold")
        for a,b in (("train","validation"),("train","test"),("validation","test")):
            r=report["temporal_pairs"][a+"_"+b]
            body+=f'<h3>{t(a)} / {t(b)}</h3>'+indicators(r,fields)
            body+=table(cols,[tuple(n(row[k]) for k in cols) for row in r["thresholds"]])
        sections.append(section("temporal_pairs",body))
    elif command=="sequence-scores":
        body=cards(counts,("event_records","frame_records","camera_groups","configured_class_count"))
        body+=indicators(counts,("multi_frame_events","cross_split_groups","train_validation_groups","train_test_groups","validation_test_groups"))
        body+=table(("frame_records","event_records"),[(n(row["frames"]),n(row["events"])) for row in report["frames_per_event_histogram"]])
        sections.append(section("overview",body))
        scopes=("train","validation","test","validation_known_groups","validation_new_groups","test_known_groups","test_new_groups")
        metrics=report["metrics_by_scope"]
        def interval(value):
            if value is None:return "—"
            if not isinstance(value,list) or len(value)!=2 or value[0]>value[1]:
                raise ValueError("Invalid event interval")
            return n(value[0],True)+" – "+n(value[1],True)
        fields=("event_records","correct_events","event_accuracy","macro_f1","equal_camera_event_accuracy","event_interval")
        body=f'<p>{t("sequence_scope_note")}</p>'
        body+=table(("partition",*fields),[(t(key),n(metrics[key]["event_records"]),n(metrics[key]["correct_events"]),
                *(n(metrics[key][field],True) for field in ("event_accuracy","macro_f1","equal_camera_event_accuracy")),
                interval(metrics[key]["hierarchical_bootstrap_95"])) for key in scopes])
        body+=f'<p>{t("sequence_interval_note")}</p><p>{t("sequence_confusion_note")}</p>'
        sections.append(section("sequence_metrics",body))
        cov=("frame_records","camera_groups","classes_in_truth","labels_absent_from_train","top_score_ties")
        sections.append(section("sequence_support",table(("partition",*cov),[(t(key),*(n(metrics[key][field]) for field in cov)) for key in scopes])))
        if any("calibration" in metrics[key] for key in scopes):
            body=f'<p>{t("calibration_note")}</p>'
            for key in scopes:
                body+=f'<h3>{t(key)}</h3>'+calibration_single_body(metrics[key]["calibration"],metrics[key]["event_records"])
            sections.append(section("calibration_title",body))
    elif command=="microscopy-acquisition":
        body=cards(counts,("acquisition_records","plates","sessions","labels"))
        body+=indicators(counts,("plates_with_repeat_acquisitions","labels_in_one_session","cross_split_plates","cross_split_sessions"))
        sections.append(section("overview",body))
        fields=("sessions","single_label_sessions","multi_label_sessions","multi_label_sessions_with_all_disjoint_spans",
                "multi_label_sessions_with_any_disjoint_spans","within_session_label_pairs","disjoint_label_span_pairs",
                "consecutive_selected_pairs","consecutive_label_changes")
        body=f'<p>{t("acq_note")}</p>'
        for split in ("all","train","validation","test"):
            body+=f'<h3>{t("all_declared" if split=="all" else split)}</h3>'+indicators(report["order_diagnostics"][split],fields)
        sections.append(section("acq_order",body))
    elif command=="microscopy-sites":
        body=f'<p>{t("sites_note")}</p>'+cards(counts,("well_records","wells_with_inventory","observed_sites","complete_observed_sites","expected_channel_count","total_inventory_rows"))
        body+=indicators(counts,("wells_without_inventory","wells_with_multiple_acquisitions","declared_acquisition_plate_pairs",
                                "missing_expected_channel_slots","sites_missing_expected_channels","unexpected_channel_rows","sites_with_unexpected_channels",
                                "duplicate_channel_slot_rows","sites_with_duplicate_channel_slots","sites_with_reused_references",
                                "unbound_inventory_rows","unbound_unexpected_channel_rows","reused_file_references","cross_split_file_references",
                                "observed_acquisition_well_pairs","min_sites_per_observed_acquisition_well","max_sites_per_observed_acquisition_well"))
        body+=table(("observed_sites","acquisition_well_pairs"),[
            (n(row["observed_sites"]),n(row["acquisition_well_pairs"]))
            for row in report["observed_sites_per_acquisition_well_histogram"]])
        sections.append(section("overview",body))
    elif command=="microscopy-wells":
        body=f'<p>{t("microscopy_note")}</p>'+cards(counts,("well_records","plates","known_batches","cell_lines","modalities","perturbations","declared_targets","contexts"))
        body+=indicators(counts,("wells_with_unknown_batch","wells_with_ambiguous_batch","plates_with_unknown_batch","plates_with_ambiguous_batch","wells_without_declared_target"))
        sections.append(section("overview",body))
    elif command=="camtrap-dp":
        ready=report.get("image_readiness",{})
        sections.append(section("overview",cards(counts,("media","deployments","location_ids","camera_device_ids","event_ids"))+
            f'<p class="muted">{t("readiness_note")}</p>'+cards(ready,("declared_public","declared_nonpublic","public_single_animal_box_event_candidates"))))
    else:
        sections.append(section("overview",f'<p>{t("wilds_note")}</p>'))

    if command == "camtrap-dp" and report.get("candidate_support") is not None:
        support=report["candidate_support"]
        fields=("candidate_images","deployments","location_ids","camera_device_ids","event_ids","categories")
        body=f'<p>{t("candidate_support_note")}</p>'+cards(support,fields)
        body+=indicators(support,("images_without_location","images_without_device","largest_event_images",
                                 "categories_with_one_event","categories_with_zero_known_locations",
                                 "categories_with_one_known_location"))
        if support.get("by_split") is not None:
            columns=("candidate_images","location_ids","event_ids","categories","categories_absent_from_train")
            rows=[(t(split),*(n(support["by_split"][split][k]) for k in columns))
                  for split in ("train","validation","test")]
            body+=table(("partition",*columns),rows)
        sections.append(section("candidate_support",body))

    if command == "camtrap-dp" and report.get("box_validation_details") is not None:
        sections.append(section("box_geometry",f'<p>{t("box_geometry_note")}</p>'+
            indicators(report["box_validation_details"],("missing","partial","invalid_numeric",
                "unsupported_precision","nonpositive_extent","out_of_bounds","valid"))))

    if command == "coco-camtrap" and report.get("box_geometry") is not None:
        geometry=report["box_geometry"]
        states=("valid_absolute","valid_relative","relative_without_dimensions",
                "missing_dimensions","invalid_dimensions","out_of_bounds",
                "invalid_coordinates","conflicting_fields","absent")
        sections.append(section("box_geometry",f'<p>{t("box_geometry_note")}</p>'+
            cards(geometry,("images_with_bounded_boxes","images_with_explicit_image_level_bounded_boxes"))+
            indicators(geometry["annotation_states"],states)))

    plan=report.get("split_plan") if command!="iwildcam" else report
    if command in ("sequence-scores","candidate-support","event-chronology","paired-event-predictions","paired-sequence-scores"):
        pass # Separate event scopes are rendered above.
    elif plan is None:
        sections.append(section("split",f'<p class="notice">{t("no_plan")}</p>'))
    else:
        summary=plan["split_summary"]
        keys=("train","val","test","id_val","id_test") if command=="iwildcam" else ("train","validation","test")
        record_key="event_records" if command in ("event-temporal","event-temporal-components") else "acquisition_records" if command=="microscopy-acquisition" else "well_records" if command in ("microscopy-wells","microscopy-sites","microscopy-tiffs","microscopy-tensors","microscopy-onnx","microscopy-ablation") else ("image_records" if command=="coco-camtrap" else "images")
        values=[summary.get(k,{}).get(record_key,0) for k in keys]
        for v in values: n(v)
        total=sum(values)
        rows=[]
        for key,value in zip(keys,values):
            share=value/total if total else None
            bar=f'<meter min="0" max="1" value="{share:.8f}" aria-label="{t(key)}: {n(share,True)}"></meter>' if share is not None else ""
            rows.append((t(key),n(value),n(share,True)+bar))
        content=table(("partition",record_key,"share"),rows)
        if any(v==0 for v in values): content+=f'<p class="notice">{t("empty")}</p>'
        fields=("cross_split_location_ids","cross_split_camera_device_ids","cross_split_sequence_ids",
                "cross_split_reused_event_ids","cross_split_exact_file_references","cross_split_exact_media_references",
                "image_records_in_cross_split_sequences") if command!="iwildcam" else (
                "camera_overlap_train_ood_val","camera_overlap_train_ood_test","camera_overlap_train_id_val",
                "camera_overlap_train_id_test","camera_overlap_ood_val_test","cross_split_filename_count","cross_split_sequence_count")
        if command=="microscopy-ablation":
            cov=("checked_sites","inference_calls","exact_top_ties")
            content+=table(("partition",*cov),[(t(s),*(n(summary[s][col]) for col in cov)) for s in ("train","validation","test")])
        elif command=="microscopy-onnx":
            cov=("checked_sites","decoded_tiffs","predicted_class_count","exact_top_ties")
            content+=f'<h3>{t("coverage")}</h3><p>{t("onnx_note")}</p>'+table(("partition",*cov),[
                (t(s),*(n(summary[s][col]) for col in cov)) for s in ("train","validation","test")])
        elif command=="microscopy-tensors":
            cov=("prepared_sites","decoded_tiffs","tensor_values","total_file_bytes","total_tensor_bytes")
            content+=f'<h3>{t("coverage")}</h3><p>{t("tensor_note")}</p>'+table(("partition",*cov),[
                (t(s),*(n(summary[s][col]) for col in cov)) for s in ("train","validation","test")])
        elif command=="microscopy-tiffs":
            cov=("decoded_tiffs","observed_sites","complete_geometry_sites","missing_expected_channel_slots",
                 "unexpected_channel_rows","sites_with_shape_mismatch","sites_with_mixed_bit_depth")
            content+=f'<h3>{t("coverage")}</h3><p>{t("tiff_note")}</p>'+table(("partition",*cov),[
                (t(s),*(n(summary[s][col]) for col in cov)) for s in ("train","validation","test")])
        elif command=="event-temporal-components":
            cov=("events_with_declared_clock","events_without_declared_clock","events_in_cross_split_components",
                 "events_with_direct_cross_split_neighbor","transitive_only_events","events_in_one_partition_components")
            content+=table(("partition",*cov),[(t(s),*(n(summary[s][col]) for col in cov)) for s in ("train","validation","test")])
        elif command=="event-temporal":
            cov=("camera_groups","events_with_declared_clock","events_without_declared_clock")
            content+=table(("partition",*cov),[(t(s),*(n(summary[s][col]) for col in cov)) for s in ("train","validation","test")])
        elif command=="microscopy-acquisition":
            cov=("plates","sessions","labels","labels_absent_from_train")
            content+=table(("partition",*cov),[(t(s),*(n(summary[s][col]) for col in cov)) for s in ("train","validation","test")])
        elif command=="microscopy-sites":
            cov=("wells_with_inventory","wells_without_inventory","inventory_rows","observed_sites","complete_observed_sites",
                 "sites_missing_expected_channels","sites_with_duplicate_channel_slots","sites_with_reused_references")
            content+=f'<h3>{t("coverage")}</h3><p>{t("sites_note")}</p>'+table(("partition",*cov),[
                (t(s),*(n(summary[s][col]) for col in cov)) for s in ("train","validation","test")])
        elif command=="microscopy-wells":
            cols=("shared_units","well_records_in_shared_units","train_validation","train_test","validation_test")
            content+=f'<h3>{t("overlap")}</h3><p>{t("microscopy_note")}</p>'+table(("indicator",*cols),[
                (t(k),*(n(plan["overlap_by_unit"][k][col]) for col in cols))
                for k in ("plates","known_batches","cell_lines","modalities","perturbations","declared_targets","contexts")])
            cov=("plates","known_batches","wells_with_unknown_batch","wells_with_ambiguous_batch",
                 "perturbations_absent_from_train","declared_targets_absent_from_train")
            content+=f'<h3>{t("coverage")}</h3>'+table(("partition",*cov),[
                (t(s),*(n(summary[s][col]) for col in cov)) for s in ("train","validation","test")])
        else:
            content+=f'<h3>{t("overlap")}</h3><p class="muted">{t("split_note")}</p>'+indicators(plan,fields)
        sections.append(section("split",content))
    groups=report.get("location_device_components")
    if groups is not None:
        body=f'<p>{t("groups_note")}</p>'+cards(groups,("component_count","components_with_images","largest_component_images","largest_component_image_fraction"))
        body+=indicators(groups,("largest_component_deployments","deployments_missing_location_or_device_id","components_with_incomplete_identity"))
        if groups.get("split_plan") is not None:
            body+=indicators(groups["split_plan"],("cross_split_components","images_in_cross_split_components"))
        sections.append(section("groups",body))
    support=report.get("annotation_support")
    if support is not None:
        scopes=("all_declared","image","sequence","unspecified")
        rows=[]
        for scope in scopes:
            s=support["support_by_annotation_scope"][scope]
            rows.append((t(scope),n(s["categories"]),n(s["image_record_support"]["category_unit_pairs"]),
                         n(s["declared_sequence_support"]["category_unit_pairs"]),n(s["declared_location_support"]["category_unit_pairs"]),
                         n(s["declared_sequence_support"]["categories_with_one_unit"]),n(s["declared_location_support"]["categories_with_one_unit"])))
        body=f'<p>{t("support_note")}</p>'+table(("scope","categories","image_record_support","declared_sequence_support","declared_location_support","single_sequence","single_location"),rows)
        body+=indicators(support,("records_with_sequence_labels_but_no_sequence_id","sequences_with_explicit_sequence_labels","sequences_with_different_sequence_label_sets_across_labeled_records"))
        sections.append(section("support",body))
        if support.get("split_coverage") is not None:
            rows=[]
            for scope in scopes:
                for split in ("train","validation","test"):
                    s=support["split_coverage"][scope][split]
                    rows.append((t(scope)+" · "+t(split),n(s["categories"]),n(s["categories_absent_from_train_in_same_scope"])))
            sections.append(section("coverage",f'<p>{t("coverage_note")}</p>'+table(("scope","categories","categories_absent_from_train_in_same_scope"),rows)))
    detail=indicators(counts,("images_without_location","images_without_sequence","deployments_without_location_id",
        "deployments_without_camera_id","observations_without_event_id","repeated_file_references","repeated_media_references",
        "images_without_annotations","images_with_multiple_category_ids","images_with_sequence_level_annotations",
        "images_with_unspecified_annotation_scope","media_outside_deployment","media_observations_outside_event"))
    if report.get("sequence_diagnostics") is not None:
        detail+=indicators(report["sequence_diagnostics"],("multiple_locations","duplicate_frame_ordinals","declared_count_differs_from_records","out_of_range_ordinals"))
    if report.get("complete_sequence_ordinal_conventions") is not None:
        detail+=f'<p>{t("ordinal_note")}</p>'+indicators(report["complete_sequence_ordinal_conventions"],("complete_zero_based","complete_one_based","complete_neither","not_comparable"))
    if detail: sections.append(section("details",detail))
    # Static HTML, no external resources, untrusted arbitrary strings never rendered.
    extra="table{min-width:0;table-layout:auto}th,td{white-space:normal;overflow-wrap:anywhere}tbody th{min-width:0;max-width:none}td{font-variant-numeric:tabular-nums}meter{display:block;width:100%;min-width:55px;max-width:220px;height:13px;accent-color:#145e50}.wide-table table{min-width:920px}.wide-table th{min-width:88px}.table-wrap:not(.wide-table) th:last-child,.table-wrap:not(.wide-table) td:last-child{min-width:76px}header .brand{color:#c5e5da}@media(max-width:560px){th,td{padding:9px 7px}.table-wrap{max-width:100%}}"
    nav="<nav>"+"".join(f'<a href="#{key}">{t(key)}</a>' for key in anchors)+"</nav>"
    prefix={"position-audit":"position_","paired-sequence-scores":"paired_sequence_","paired-event-predictions":"paired_event_","event-chronology":"chronology_","candidate-support":"candidate_event_","event-temporal-components":"temporal_component_","event-temporal":"temporal_","sequence-scores":"sequence_","microscopy-ablation":"ablation_","microscopy-onnx":"onnx_","microscopy-tensors":"tensor_","microscopy-tiffs":"tiff_"}.get(command,"")
    return ('<!doctype html><html lang="'+locale+'"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
            '<title>Finder · '+t(prefix+"title")+'</title><style>'+CSS+extra+'</style></head><body><main>'
            '<header><div class="brand">FINDER · '+FORMATS[command][0]+'</div><h1>'+t(prefix+"title")+'</h1><p>'+t(prefix+"intro")+'</p></header>'
            '<aside class="notice" role="note">'+t(prefix+"limit")+'</aside>'+nav+''.join(sections)+'<footer>'+t("footer")+'</footer></main></body></html>\n')


def write_metadata_report(report, command, output, locale="en"):
    path=Path(output)/"report.html"
    path.write_text(render_metadata_report(report,command,locale),encoding="utf-8")
    return path


def load_completed_metadata(directory):
    """Verify a completed run before re-rendering; only fixed artifact names."""
    directory=Path(directory)
    def bounded(name):
        path=directory/name
        if path.is_symlink():
            raise ValueError("Symlinked run artifact is not supported")
        with path.open("rb") as handle:
            raw=handle.read(16*1024**2+1)
        if len(raw)>16*1024**2:
            raise ValueError("Metadata report artifact too large")
        return raw
    record=json.loads(bounded("run.json"))
    config=record.get("config")
    if record.get("schema_version")!=1 or record.get("status")!="FINISHED" or not isinstance(config,dict) or config.get("command") not in FORMATS:
        raise ValueError("A FINISHED supported metadata run is required")
    if stable_digest(config)!=record.get("config_sha256"):
        raise ValueError("Metadata config integrity check failed")
    uuid.UUID(record["run_id"])
    command=config["command"]
    name=FORMATS[command][1]
    raw=bounded(name)
    expected=record.get("artifacts",{}).get(name,{})
    if len(raw)!=expected.get("size_bytes") or hashlib.sha256(raw).hexdigest()!=expected.get("sha256"):
        raise ValueError("Metadata report integrity check failed")
    report=json.loads(raw)
    if command!="iwildcam" and report.get("source_sha256")!=record.get("metadata_source_sha256"):
        raise ValueError("Metadata source digest record mismatch")
    if command in ("microscopy-onnx","microscopy-ablation") and record.get("model_artifact_sha256")!=report["source_sha256"].get("model"):
        raise ValueError("ONNX model digest record mismatch")
    return record,report
