# Acanthurus: cópias transformadas de contexto documental sem identidade

O novo banco documental contém duas fotos sem vínculo entre peixe focal e espécie. A proteção anterior reconhecia byte exato e aliases conhecidos, mas a comparação de cópias pesquisava apenas a galeria nominal. Uma versão recortada ou recomprimida da foto contextual podia escapar da pesquisa de cópias.

## Ensaio real pré-declarado

A escolha foi entre apenas hash exato, hash perceptual transformado e SIFT com geometria (limiares fixos do Finder). Foram congeladas seis transformações por foto (JPEG65, resize75, espelho, giro90, centro80, centro40) e uma sétima para a foto Q, o recorte focal já revisado [523,145,771,428]. Plano [congelado](ACANTHURUS_NOAA_CONTEXT_COPY_PLAN.txt) SHA256 `54f3845e5c46f6ec4f9ffa2f60d424cabb0844ae3abf0472eedaa4091fa64e46`. Duas fotos NOAA CC BY 2.0 (ver [fontes e direitos](ACANTHURUS_NOAA_FLICKR_CONTEXT_20270101.pt-BR.md)), 14 referências da galeria existente; uma mídia em retenção não decodificada.

| Método | Variantes reconhecidas contra a própria origem (13) |
|---|---:|
| Hash exato | 0 |
| dHash/pHash com transformações | 10 |
| Geometria SIFT | 13 |
| União hash + geometria | 13 |
| União contra apenas a galeria nominal | 0 |

Os três casos que exigiram geometria foram os dois recortes centrais de 40% e o recorte focal Q. As 28 comparações entre galeria original e os dois contextos não produziram candidatos, assim como as 13 comparações contra o outro contexto. Este conjunto não é amostra independente de desconhecidos; nenhum resultado certifica exclusão de toda cópia ou identificação taxonômica. Nada de ajuste por resultado.

Implementado rastreio separado de contexto documental na consulta DINOv2 e dual, exigindo geometria e manifesto de retenção corrente quando o registro tem contexto sem vínculo individual; somente representantes contextuais de direitos declarados e formatos JPEG/PNG, sem decodificar alias em retenção. Não inclui tais referências na galeria nem no encoder. A resposta mantém abstinência e um recibo separado `context_copy_screen`; uma candidatura em qualquer um dos dois rastreios impede listas nominais. O leitor documental valida a nova extensão sem aceitar uma lista contraditória. Banco16 e respostas legadas sem contexto permanecem compatíveis.

## Reproduzir

Com os arquivos privados autorizados (três parcelas banco16, duas fotos NOAA, plano e metadados banco17; nenhum pixel foi publicado), versões de execução OpenCV 4.12.0 (wheel 4.12.0.88), NumPy 2.2.6 e Pillow 13.0.0:

```sh
cp docs/fish-keys/ACANTHURUS_NOAA_CONTEXT_COPY_PLAN.txt PRIVATE_NOAA/context-copy-plan.txt
PYTHONPATH=src:. python experiments/acanthurus_noaa_context_copy_replay.py PRIVATE_NOAA PRIVATE_BANK16
PYTHONPATH=src:. python experiments/acanthurus_noaa_context_copy_dispatch.py PRIVATE_BANK16 PRIVATE_NOAA PRIVATE_TEMP docs/fish-keys/knowledge
```

Resultados: [comparação de 13 transformações](ACANTHURUS_NOAA_CONTEXT_COPY_DEV_AGGREGATE.json). O segundo script isola somente pré-condições dos arquivos de pesos (não usa pesos fictícios como predição), testa os rastreios reais e exige zero chamadas aos encoders. Não é teste de precisão de espécie, não é treino e não autoriza promoção de fotos.

### Verificação operacional

Três variantes reais (P centro40, Q espelho, Q recorte focal) passaram pelas implementações DINO e dual, seis recusas antes do encoder; cada uma obteve zero candidatos da galeria e um candidato geométrico do contexto. Para Q recorte focal, o upload completo também se absteve e o leitor documental não emitiu nenhum candidato. A validação dos arquivos de pesos foi isolada explicitamente no ensaio; o rastreio e a consulta ao corpus foram reais. O ativo em retenção não foi inspecionado. Os outros dois uploads não foram executados.

O primeiro teste completo de upload recusou o pin do exemplo de 31/12 por mudança no corpus. Foi conferido o corpus atual: 935 arquivos, 45.595 fatos, SHA `e90ec351c83b1639290dedfb42b0610433a6131a154edbbb1e986e691f33a1f0`, ledger original `d7da1c47df8441a1d2bfa32c9b74db440af3a4d9070d797f8a73f930694c92a4`; consulta de A. bahianus (159578) com dois registros em uma página. Esses pins foram fixados antes de repetir o ensaio (não alterados pelo resultado). Os 13 resultados do primeiro replay foram reproduzidos byte a byte. Ver [despacho agregado](ACANTHURUS_NOAA_CONTEXT_COPY_DISPATCH_DEV_AGGREGATE.json).
