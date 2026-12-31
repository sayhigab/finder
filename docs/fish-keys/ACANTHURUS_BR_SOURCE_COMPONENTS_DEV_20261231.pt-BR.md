# Custódia transitiva e a lacuna real do banco Acanthurus

31/12/2026 UTC. Comparação de metadados privados do snapshot 16
(reconstruído e auditado anteriormente), sem pixels, treino ou score novo.

## Três formas de contar suporte

1. Igualdade de bytes, localizador exato e duplicata declarada: elimina
   cópias digitais conhecidas, mas não reúne fotos do mesmo encontro.
2. Acrescentar evento declarado, voucher e grupo de captura: impede
   contar vários ângulos de um encontro como novas capturas.
3. Acrescentar crédito normalizado (somente maiúsculas/minúsculas e
   espaços, sem inferir homônimos) e o mesmo documento pinado: procura
   componentes transitivos conservadores em toda a coleção, inclusive
   registros fora da galeria e bloqueados. Um registro excluído pode ser
   a ponte entre duas fontes. Não equivale a identidade biológica:
   fotógrafos podem ter encontros distintos, e documentos podem reunir
   diferentes campanhas.

Preferimos a terceira para prevenir vazamento entre partições e para o
filtro de consulta nominal, sem transformar a componente em certificado
de independência. No mesmo snapshot de 85 registros (um hold), o CLI
metadata-only produziu:

| População | Ativos | Componentes digitais | + evento | + autoria/documento |
|---|---:|---:|---:|---:|
| Banco sem ativo suspenso | 84 | 84 | 63 | 55 |
| Galeria de desenvolvimento | 14 | 14 | 14 | 14 |

A maior componente tem 16 registros; nove componentes do banco agregam
nomes nominais distintos. Isso pode refletir encontro/fonte ou crédito
compartilhado, não prova que nomes estejam errados. **Nos 84 registros
não suspensos, o campo de identidade de captura e o voucher estão
ausentes em todos.** A galeria tem B3/C4/D5/T2 (contagem diretamente dos
IDs pinados); a anotação anterior B3/C5/D4/T2 transpunha C e D.
Nenhuma fotografia ou rótulo foi mudado.

| Táxon nominal | Ativos sem hold | Componentes de proveniência (qualquer modalidade) | Subaquáticos naturais (ativos/componentes) | Controlados frescos (ativos/componentes) |
|---|---:|---:|---:|---:|
| *A. bahianus* | 15 | 11 | 9/7 | 0/0 |
| *A. chirurgus* | 16 | 16 | 6/6 | 1/1 |
| *A. coeruleus* | 20 | 20 | 8/8 | 1/1 |
| *A. tractus* (controle) | 12 | 12 | 9/9 | 0/0 |

Não somar componentes por modalidade como se fossem disjuntas:
um componente pode atravessar modalidades e espécies. Cenas de cardume,
registros de modalidade desconhecida e direitos suspensos não contam como
focal de campo independente. Mesmo estes números são proxies
**otimistas**, não fotos de exemplares certificados. A prioridade de
aquisição é clara: exemplares controlados de B (zero), depois de C/D
(apenas um candidato nominal de cada), e fotos focais com origem de
captura verificável. O piso científico aprovado (50 controlados mais
20 grupos de campo por espécie) permanece, não redefinido por esses números.

## Proteção implementada

As consultas DINOv2, duplas e regionais já excluíam ligações digitais
transitivas e créditos/eventos diretamente relacionados. A nova função
propaga também as relações por evento, crédito e publicação em toda a
coleção, antes de selecionar a galeria. O requisito de duas referências
nominais por espécie na consulta comum/dupla agora exige componentes
distintas, além das regras de crédito/evento. Um registro intermediário
pode excluir uma referência que parecia independente quando visto
isoladamente; informação ausente numa componente conhecida bloqueia
a consulta em vez de inventar origem.

Testes sintéticos cobrem ponte crédito→evento→documento, registro fora
da galeria, suporte nominal enganoso e ausência de campos. Reproduzimos
o filtro antigo e novo para **85 consultas de metadados por digest**:
zero nova exclusão de galeria e zero mudança no conjunto de referências
suportadas deste snapshot. Portanto não precisamos repetir deduções
ou scores anteriores. O ganho é defensivo para crescimento do banco,
não aumento alegado de acurácia; o motor continua `abstain`.

[Agregado](ACANTHURUS_BR_SOURCE_COMPONENTS_DEV_AGGREGATE.json) não expõe
IDs/nomes de autores, eventos, arquivos ou dados de localização.
O [CLI](../../experiments/source_photo_component_audit.py) verifica pins
do registro, suspensão e caixas previamente revisados, sem abrir
originais. Ele não certifica novamente a integridade dos pixels
nem muda partições. Reproduzir com o mesmo registro, caixas e hold
pinados e `--usage development_only_not_independent`.


### Fechamento da mesma lacuna nos ensaios retrospectivos

A comparação retrospectiva de vizinhos ainda aplicava apenas a exclusão
direta por SHA/evento/crédito, mesmo depois da correção das consultas.
Agora recuperação DINOv2, BioCLIP, BioCAP (vizinho e centroide),
comparação regional e paletas compartilham
`leave_declared_provenance_component_out_v1`. A componente é calculada antes
da seleção das caixas focais/regiões, no registro completo.
Ponte fora do subconjunto e componente de consulta com origem incompleta
não podem criar suporte nominal artificial. Os modelos, descritores e
limiares não foram modificados.

Restauramos os 85 originais com pins verificados e abrimos os recortes
previstos. Comparamos os conjuntos ordenados de vizinhos permitidos pela
regra anterior e pela nova:

| Conjunto | Fotos | Consultas-alvo suportadas, antes/depois | Pares permitidos para consultas suportadas, antes/depois |
|---|---:|---:|---:|
| Focal | 14 | 12/12 | 156/156 |
| Regiões visíveis | 6 | 3/3 | 15/15 |

Os conjuntos e sua ordem são idênticos neste snapshot, não apenas as
contagens. Releitura dos vetores float32 existentes, vinculados a originais
e caixas pinadas (sem executar novamente os encoders), confirma a
recuperação nominal focal: DINOv2 inteiro 10/12, recorte 9/12; BioCLIP
inteiro 10/12, recorte 7/12. Isso é desenvolvimento previamente visto;
não é acurácia independente nem razão para escolher um encoder. O novo
teste de regressão sintético demonstra a mudança concreta quando um
registro fora das caixas/regiões une duas referências antes admitidas.
