# Finder — piloto Naso, ponto de entrada

**Estado atual: encoder real executando; identificador não validado.** Este é um caminho experimental do Finder, não um serviço que já identifica uma foto. A meta do projeto é ≥80% top-1 de espécie em teste independente, contando abstenções como erro para a meta, e produzir identificação parcial somente com evidência suficiente do rank. Rótulo comunitário, hipótese visual e fato de literatura não são rótulos de treinamento confirmados.

## Onde estamos

| Parte | Estado |
|---|---|
| Base de conhecimento | 45.557 fatos específicos documentais (7.746 contextuais não elegíveis à inferência individual); [catálogo](README.pt-BR.md), [hierarquia](TAXONOMIC_HIERARCHY.pt-BR.md). Não são fotos. [Consulta documental offline](TAXONOMIC_CONTEXT_OFFLINE.pt-BR.md) recupera fatos nominais exatos com fonte e contexto, sem transformar em identificação. O [comparador de observação manual](TAXONOMIC_COMPARE_OFFLINE.pt-BR.md) distingue valor dentro/fora do valor publicado ou não comparável, nunca elimina espécies ou fornece confiança. |
| Etapa 1 — lateral controlada | 32 fotografias verificadas de uma única colaboração, até quatro por espécie; triagem [de visibilidade](NASO_STAGE1_BLIND_VISIBILITY.pt-BR.md), [fonte adicional](NASO_STAGE1_CONTROL_SOURCE_ADDENDUM.pt-BR.md). Treino/transferência bloqueados. |
| Etapa 2 — campo | 40 fotos recentes, 24 controles e 32 candidatas de desenvolvimento em dupla revisão, [alvos](NASO_F1_WAVE1_VISIBILITY.pt-BR.md), [controles](NASO_F1_CONTROL_WAVE_VISIBILITY.pt-BR.md), [desenvolvimento](NASO_F1_DEVELOPMENT_WAVE_VISIBILITY.pt-BR.md). Nenhuma das 96 aprovada como verdade de referência. [Auditoria de proveniência profissional e acervos científicos de vídeo](NASO_F1_EXPERT_PROVENANCE_AND_VIDEO_SOURCES.pt-BR.md): 72 observações consultadas quanto a uma lista pré-verificada estreita de três contas profissionais, nenhum sinal; direitos/independência ainda pendentes. |
| Dados e divisão | [1.803 proxies, 1.492 retidos](NASO_F1_JOINT_TEMPORAL_WITNESS.pt-BR.md), não uma divisão real. [Sítios compartilhados](NASO_F1_SHARED_SITE_EXTERNAL_METADATA.pt-BR.md) insuficientes até antes do corte. |
| Encoder | DINOv2-S/14 oficial [verificado em CPU](NASO_F1_DINOV2_REAL_SMOKE.pt-BR.md), só geometria sintética, 384 valores finitos. |
| Cabeça própria, calibração e teste | Código preparado e testado com fixtures; nenhum peso especializado treinado ou resultado de espécie. |

## O que qualquer desenvolvedor pode testar agora

Em um checkout da branch experimental, instalar o pacote local e rodar testes de software. Dependências de modelo são extras opcionais. Não use APIs pagas nem forneça fotos de pesquisa neste teste.

```bash
python -m pip install -e .
python -m unittest discover -s tests -q
finder-audit --help
```

Os testes opcionais podem ser ignorados quando extras não estão disponíveis; um teste verde verifica contratos de software, não validade científica. A carga real do DINOv2 com checkpoint local de terceiro tem [procedência e hashes](NASO_F1_DINOV2_REAL_SMOKE.pt-BR.md) e [teste técnico opcional reproduzível](NASO_F1_DINOV2_OPTIONAL_SMOKE.pt-BR.md). Não há download automático pelo Finder.

## Fluxo cientificamente bloqueado para treino real

1. **Fixar classes, protocolo e plano.** [Protocolo de duas etapas](NASO_PILOT_PROTOCOL.pt-BR.md), [F1 separado de campo](NASO_FIELD_ONLY_PROTOCOL.pt-BR.md). Não chamar F1 de transferência controlada→campo. Verificar cada licença, identidade, direitos, rótulo e grupo; controles desconhecidos/sem peixe exigem revisão do quadro completo. A [ferramenta privada de revisão humana cega](../NASO_F1_PRIVATE_REVIEW.pt-BR.md) prepara rascunhos locais sem rótulos, sem marcar elegibilidade; interface ainda não testada em navegador real. O [validador de dois rascunhos](../NASO_F1_BLIND_DRAFTS.pt-BR.md) bloqueia formulários incompletos, produz fila privada de divergências e nunca promove elegibilidade.
2. **Conservar partições reais.** Manter conjuntos treino/validação/teste independentes; verificar captura, fotógrafo, local/evento, duplicatas e tempo, identidade e rótulos. A [triagem entre etapas](NASO_F1_CROSS_STAGE_DUPLICATE_QC.pt-BR.md) encontrou uma repetição exata entre 146 entradas (145 originais únicos), sem prova de grupos biologicamente independentes. O gate de metadados por si só não libera treino ou teste. Para controle de contexto, preparar [vistas pareadas com máscara revisada](NASO_F1_PRIVATE_VIEWS.pt-BR.md), sem inpainting e sem alterar pixels mantidos.
3. **Extrair features por partição.** [Contrato e sintaxe](../NASO_FIELD_PRIVATE_FEATURE_EXTRACTION.md) do módulo `finder_audit.naso_field_features`: train inicialmente, validation e test em invocações independentes com autorizações pinadas. Não fabricar atestados.
4. **Treinar só a cabeça do Finder.** [Contrato](NASO_F1_TRAIN_ONLY.pt-BR.md) do módulo `finder_audit.naso_field_fit` aprende o classificador supervisionado de espécies sobre o encoder genérico congelado. Não é treinamento inteiro do zero; não usar dados heldout.
5. **Calibrar e congelar.** [Avaliação](NASO_F1_EVALUATION.pt-BR.md), `finder_audit.naso_field_eval calibrate`, margem bruta, metas explícitas e quatro estratos desconhecidos. O extrator de teste exige calibração viável congelada e nova aprovação independente antes de abrir pixels. Se inviável, abster-se e não abrir teste.
6. **Teste independente.** Mesmo módulo `test` com pin de calibração e aprovação externa independente, top-1 e macro, cobertura, falsa aceitação, vistas pareadas, grupos e intervalos, baselines fechado uniforme esperado e majoritário de treino. Não alterar classe/limiar em resposta ao teste. Revisão científica externa antecede qualquer liberação.
7. **Inferência local futura.** [Cabeça offline](NASO_F1_OFFLINE_HEAD.pt-BR.md), `finder_audit.naso_field_head`. No contrato atual a saída necessariamente se abstém, mesmo com ranking de logits. A saída de espécie e a identificação hierárquica confiável não estão liberadas. O [reconciliador documental de ranks](TAXONOMIC_RECONCILE_OFFLINE.pt-BR.md) é uma ferramenta separada: só retorna hipótese tentativa com evidência externa revisada daquele rank, ou abstenção; logits por si sós não fornecem evidência.

Os manifestos, fotos e parâmetros privados de aprovação não fazem parte do repositório e não devem ser publicados. O dataset, os pesos de base e o código Finder têm direitos distintos. O próximo marco científico é resolver rótulos revisados e suporte agrupado independente, sem baixar os critérios para obter uma pontuação conveniente.
