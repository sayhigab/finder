# AFSC: controle externo de presença não sustenta promoção

[Protocolo congelado antes dos pixels](AFSC_TRAWL_PRESENCE_STRESS_PLAN.txt),
[coorte e pins](AFSC_TRAWL_PRESENCE_STRESS_PINNED_20270102.pt-BR.md),
[agregado da execução](AFSC_TRAWL_PRESENCE_STRESS_DEV_AGGREGATE.json).
Não é validação de espécie, nem uma estimativa de acurácia em fotos do
Brasil. O arrasto Alaska tem forte mudança de domínio.

44/44 PNGs, 97.025.678 bytes, verificados por geração, tamanho, MD5,
SHA-256, dimensões e decodificação. Correção técnica: PIL getexif pode
carregar PNG; validar estrutura em uma abertura separada de orientação,
sem substituir objetos nem alterar o plano. Triagem de possíveis cópias
com hash transformado fixo: zero duplicatas exatas, 118 candidatos
em 924 pares entre vídeos (22 em 744 pares entre arrastos). Não são
duplicatas confirmadas; repetição de cenário de arrasto é possível.
Conforme a regra prospectiva foram retirados 15 pares completos.
Restaram **7 pares (14 imagens), de quatro arrastos**, suporte por
arrasto 1,1,2,3. Sem remostração nem liberação de candidatos por
inspeção movida pelos escores.

Os cabeçalhos CLS e tiles 3×3 foram reproduzidos exclusivamente com
NOAA V2 desenvolvimento/calibração, sem embeddings held, e os limiares
e objetivos de ajuste coincidiram exatamente com os registros prévios.
A calibração do CLS continuou 57,5%, tiles 65%, inclusive o resultado
de localização. Limiar fixo anterior, sem treino ou ajuste em AFSC.

| Método | BA global | BA macro por arrasto | Peixe detectado | Vazio correto | Peixe com escore maior no par |
|---|---:|---:|---:|---:|---:|
| Sempre peixe/vazio | 50% | 50% | 7/7 ou 0/7 | 0/7 ou 7/7 | 0/7 (empate) |
| CLS DINOv2 | 50% | 52,08% | 5/7 | 2/7 | 5/7 |
| Tiles 3×3 | 50% | 52,08% | 6/7 | 1/7 | 3/7 |

O tile teve centro de algum patch positivo em 7/7 caixas, porém o
patch de maior escore caiu dentro da caixa em apenas 1/7 imagens.
Melhor cobertura geométrica não produziu melhor classificação.
Latência mediana na CPU da execução: 0,174 s CLS, 1,423 s tiles
(recorte/cálculo de patch; não benchmark em Windows do usuário).
Excluídos 68,2% dos pares, quatro arrastos desiguais, cenas correlatas,
sem IC inferencial. Nem a diferença de 2,08 pontos macro nem a ordem
pareada constituem demonstração de generalização.

**Decisão:** não promover nenhum dos cabeçalhos nem buscar novo
limiar nesse conjunto. Entre aumentar tiles/complexidade, usar
propostas pesadas já problemáticas em negativos e testar detector
supervisionado por caixas em uma nova coorte prospectiva, a terceira
é tecnicamente mais fundamentada se houver fonte independente e
adequada ao domínio, porém não é necessária para afirmar que o
classificador brasileiro ainda não está validado. O próximo esforço
prioritário deve retornar a evidências e fotos Acanthurus defensáveis
da costa brasileira; não transformar arrasto Alaska em substituto
do objetivo. Preservar cabeçalhos e fotos apenas no armazenamento
privado. Nada de treino em AFSC, espécie, promoção ou contato externo.
