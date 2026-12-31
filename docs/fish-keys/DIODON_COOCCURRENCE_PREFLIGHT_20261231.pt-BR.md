# Diodon: balanceamento exato por lugar e papel, pré-validação

31/12/2026, 22h46 UTC. O [contraste atlântico](DIODON_ATLANTIC_EXPOSURE_20261231.pt-BR.md) não sustentou um conjunto completo. Antes de abrir novas fotos de campo para desenvolvimento, comparamos três estratégias de cobertura: pool global após as exclusões, lugares selecionados sem balanceamento, e igualdade exata da representação de cada espécie em cada lugar e papel. Não é um teste de transferência geográfica nem escolha de uma partição.

A mesma triagem iNaturalist 2024–2026, duas ordens de consulta, 800 px na dimensão menor original, um identificador comunitário atual concordante distinto, identidades, licenças declaradas, ausência de moderação e colisões. Excluímos os 42 observadores previamente conhecidos, e adicionalmente fizemos retenção conservadora de todo observador com foto qualificada na Austrália (cinco adicionais), devido à divergência WoRMS/CAS referente a *D. bocagei*; a retenção é de dados deste ensaio, não exclusão taxonômica. A consulta oficial de lugares confirmou Florida/Caribe/Brasil já definidos, Hawaii 11, Filipinas 6873, Indonésia 6966, Japão 6737, Polinésia Francesa 6748, Taiwan 7887 e 7888, Maldivas 8425, Austrália 6744 e NSW 6825. Não são todas as localidades possíveis.

| Lugar | holocanthus | hystrix |
|---|---:|---:|
| Hawaii | 3 | 5 |
| Indonésia | 4 | 9 |
| Japão | 1 | 1 |
| Filipinas | 0 | 1 |
| Polinésia Francesa | 0 | 2 |
| Taiwan | 9 | 0 |
| Maldivas | 0 | 2 |
| Lugares atlânticos anteriores (pool) | 10 | 10 |

A soma das células não é a quantidade de observadores independentes. Um mesmo observador ocupa no máximo uma vaga em todo o desenho. Comparamos com 10 vagas de calibração e 20 de teste por espécie, 60 no par. Para balanceamento exato, o programa usa programação inteira (SciPy MILP, execução local 1.17.0), um indicador binário por vínculo observador/espécie/lugar/papel e uma variável de lugar ativo. Restrições: observador único, teto por espécie/papel, igualdade de contagens entre as espécies para cada lugar/papel, e quando exigido um mínimo de lugares ativos com ambos papéis. O ótimo exige status certificado pelo solver e verificação inteira de todas as restrições; limite de tempo ou erro equivale a execução incompleta, não falha biológica. Só os totais são emitidos, nenhuma atribuição de observadores.

| Desenho | Máximo /60 |
|---|---:|
| Global após retenções | 60 (folga 75) |
| Lugares selecionados, sem igualdade | 48 |
| Lugares selecionados, igualdade exata | 30 |
| Igualdade, ≥2 lugares representados em ambos papéis | 28 |
| Igualdade, ≥3 lugares representados em ambos papéis | 28 |

O global ainda tem margem de disponibilidade, mas os lugares selecionados são insuficientes mesmo sem igualdade; balanceamento não deve ser relaxado para declarar um resultado. Como o limite de lugares arbitrários não cobre a distribuição global, a próxima comparação é uma grade geográfica global pré-definida, sem consultar coordenadas individuais na saída e sem usar localização como característica. Permanecem as lacunas de identidade, direito por ativo, modalidade, independência de eventos, exposição desconhecida e taxa de erro. Não houve treino, escolha de amostras ou aferição independente.

Reprodução: `PYTHONPATH=src:. python -m experiments.diodon_cooccurrence_preflight --archives <diretório-privado>` (SciPy com MILP disponível, dependência de experiência, não do motor). [Agregado](DIODON_COOCCURRENCE_PREFLIGHT_AGGREGATE.json).

**Atualização:** a [grade global fixa](DIODON_COARSE_GRID_PREFLIGHT_20261231.pt-BR.md) preservou 60/60 vagas mesmo com igualdade por célula/papel e mínimo de três células, sob os filtros de metadados. Não é divisão escolhida ou validação.
