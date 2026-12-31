# Diodon: grade global e equilíbrio de classes sem escolher partição

31/12/2026, 22h49 UTC. Nos [lugares previamente nomeados](DIODON_COOCCURRENCE_PREFLIGHT_20261231.pt-BR.md) faltou suporte, mas globalmente havia margem. A abordagem de grade fixa amplia a cobertura sem escolher lugares após olhar imagens ou scores. Comparamos duas escalas pré-definidas, longitude×latitude 60°×30° e 30°×15°, com mesmo balanceamento exato por espécie, região e papel. A grade controla parcialmente representatividade espacial, não mede transferência entre localidades, não diagnostica taxonomia nem é um conjunto brasileiro.

Usamos o mesmo filtro de metadados 2024–2026, CC BY/CC0 por foto declarado, ≥800 px, pesquisa/selvagem, concordância e identificador comunitário atual independente, e as mesmas exclusões de exposição conhecida. Campos de geometria pública foram projetados na memória para células inteiras, não exportados nem armazenados; sem uso de coordenada privada/obscurecida. Excluímos geoprivacidade não aberta, geometria ausente/inválida, incerteza posicional explicitamente acima de 10 km e pontos perto de fronteiras da grade (margem mínima de 0,1°, maior quando precisão declarada exige; ausência de precisão não equivale a confirmação). Não exportamos IDs das células, observações, observadores ou localização. Os mesmos 42 observadores conhecidos foram excluídos do par, mais cinco observadores adicionais retidos por vínculo à Austrália para a cautela *bocagei*. As duas ordens da consulta global concordaram na projeção e não houve colisões de foto/observação. Nenhum pixel acessado.

| Grade | Células ocupadas holo/hystrix | Células compartilhadas | Observadores nos compartilhados holo/hystrix | Distintos no pool |
|---|---:|---:|---:|---:|
| 60×30 | 12/11 | 9 | 96/97 | 165 |
| 30×15 | 19/18 | 13 | 84/95 | 152 |

Os observadores podem ocorrer em ambas as classes/células e a capacidade usa uma única vaga por pessoa. Mesmo programa inteiro da etapa anterior, condição de ótimo certificado e checagem de todas as restrições. Cada papel tem limites 10/20 por espécie; total alvo 60; contagens iguais de ambas espécies dentro de cada célula/papel.

| Grade | Pool equilibrado | ≥2 células em ambos papéis | ≥3 células em ambos papéis |
|---|---:|---:|---:|
| 60×30 | 60/60 | 60/60 | 60/60 |
| 30×15 | 60/60 | 60/60 | 60/60 |

**Escolha condicional:** a grade 30×15 e mínimo três células em ambos papéis é a alternativa mais controlada entre as que sustentam a capacidade. É um passo real de viabilidade estrutural, não prova de independência de captura, identidade taxonômica, direitos revisados da mídia individual, focalidade, condição de campo, cobertura dentro das células, independência de sítios, exposição anterior completa ou acurácia. A geometria grosseira não resolve o confusor de habitat e câmera, nem conflitos taxonômicos modernos globais. Não congelamos partições, não escolhemos indivíduos, não promovemos rótulos nem treinamos. Os próximos passos são referências de desenvolvimento com direitos e revisão independente, exame de imagens prospectivo sem tocar na reserva de teste, verificação de unknowns e eventos, manutenção da capacidade após qualidade/exposição. Preservar Acanthurus como piloto aprovado; Diodon continua alternativa de viabilidade parcial.

Reprodução: `PYTHONPATH=src:. python -m experiments.diodon_coarse_grid_preflight --archives <diretório-privado>`, SciPy MILP opcional para esta experiência e nenhuma dependência de produção nova. [Agregado](DIODON_COARSE_GRID_PREFLIGHT_AGGREGATE.json).
