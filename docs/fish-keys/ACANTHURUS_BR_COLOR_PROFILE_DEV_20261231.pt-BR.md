# A cor codificada não é a cor diagnóstica do peixe

31/12/2026 UTC. A interpretação de margens azuis ou amarelas caudais
pode mudar com o espaço de cor da fotografia, além da iluminação
subaquática e da câmera. O decodificador congelado do Finder orienta e
preserva as amostras RGB de 8 bits, mas remove metadados (inclusive o
perfil de cor) do objeto destinado a extração. Não assume que todo RGB
tenha o mesmo significado físico ou que o contraste nominal confirme
espécie.

## Comparação das alternativas

1. **RGB decodificado sem transformação**: é a regra histórica, simples,
   preserva os números, hashes e comparabilidade com a cache. Porém,
   espaços de cor diferentes podem produzir números distintos para uma
   aparência equivalente, ou a mesma tripla com aparências diferentes.
2. **Gerenciamento de perfil embutido para uma referência sRGB**: quando
   o arquivo declara um ICC RGB suportado, a transformação pode reduzir
   a variação de codificação. Requer versão e intenção de renderização
   prescritas; cores fora do gamut podem sofrer mudanças. Um arquivo sem
   perfil não adquire uma origem sRGB comprovada automaticamente.
3. **Descritores menos sensíveis à cor**: cromaticidade normalizada e
   geometria/encoders congelados complementam a cor. Não substituem a
   interpretação taxonômica de margens/cores nem garantem invariância a
   diferenças de gamut e condições de iluminação.

Escolha: acrescentar um diagnóstico reproduzível da alternativa 2 antes
de qualquer nova escolha de pré-processamento, sem modificar a regra
histórica ou a cache. [ICC: formato de perfil](https://www.color.org/iccprofile/)
e [API Pillow ImageCms](https://pillow.readthedocs.io/en/stable/reference/ImageCms.html)
fundamentam a operação. Usamos ICC RGB embutido, destino sRGB criado pela
biblioteca, intenção colorimétrica relativa e flags zero; perfil inválido,
incompatível ou maior que 1 MiB não gera conversão. Não fazemos balanço de
branco, correção de água, supressão de dominantes nem inferência de perfil
ausente. CMYK e transparência continuam rejeitados pelo decodificador.

## Resultado no acervo de desenvolvimento existente

Reexecução sobre originais restaurados e verificados pelo manifesto
do banco 16, sem abrir pixels de registros com suspensão de direitos ou
alias digital relacionado no CLI. Seleção pelo registro pinado, estados
ativos e declarações de licença; não certifica juridicamente a licença.
Pillow 13.0.0 e LittleCMS 2.19; um hold explicitamente excluído, 84
ativos. A mesma geometria de recorte focal é usada nos dois lados.
Medimos diferenças absolutas em RGB (escala 0–255), fração de pixels
alterados e a afinidade de Bhattacharyya entre histogramas do **mesmo**
arquivo, não entre espécies. São descritores existentes, não um novo
classificador.

| População | Fotos | ICC interpretável | Sem ICC lido | RGB não decodificável | ICC que muda pixels |
|---|---:|---:|---:|---:|---:|
| Banco ativo, inteira | 84 | 51 | 31 | 2 | 16 |
| Galeria, inteira | 14 | 10 | 4 | 0 | 4 |
| Galeria, focal | 14 | 10 | 4 | 0 | 4 |

No recorte focal, quatro dos dez arquivos com perfil tiveram mudança de
ao menos um canal; dois dos dez apresentaram diferença média absoluta
por canal maior que 5 níveis. A maior diferença média foi 6,04 níveis
no recorte, a maior diferença pontual 104 níveis e a menor afinidade HSV
0,8914 (cromaticidade normalizada 0,9267). No banco inteiro, a maior
diferença média por arquivo foi 13,79 níveis e a maior diferença pontual
115; a menor afinidade HSV 0,8652, cromaticidade 0,9232. Não somar os
recortes e inteiros como amostras distintas.

**Implicação prática:** a mesma fotografia pode mudar significativamente
em métricas de cor sem mudar sua identidade biológica; até o descritor
de cromaticidade não é invariável a essa transformação. Manter a
abstenção e a regra congelada dos encoders; tornar a presença/validade
de ICC uma informação explícita de qualidade para comparações futuras
de cor. Uma versão experimental com sRGB gerenciado merece confronto
pareado prospectivo somente quando houver suporte, sem substituir
originais, misturar caches, imputar perfil ou usar os resultados para
escolher um limiar de espécie. Este experimento não mede melhoria na
acurácia, não corrige iluminação subaquática, não confirma caracteres
morfológicos e não constitui treino ou validação.

## Reprodução

O comando abaixo lê os arquivos privados previamente pinados e imprime
apenas agregados; não grava fotos ou vetores, não abre rede e não publica
dados.

```sh
PYTHONPATH=src python -m experiments.source_photo_color_profile_audit \
  --private-root /caminho/privado \
  --usage development_only_not_independent \
  --registry registry16.json --registry-sha256 "$REGISTRY_SHA256" \
  --boxes boxes-rights-hold-registry16.json --boxes-sha256 "$BOXES_SHA256" \
  --holds rights-hold-registry16.json --holds-sha256 "$HOLDS_SHA256"
```

[Agregado real](ACANTHURUS_BR_COLOR_PROFILE_DEV_AGGREGATE.json).
Testes sintéticos incluem perfil sRGB, ausência de perfil, perfil
incorreto/compatibilidade, limite de tamanho, RGBA rejeitado, diferenças
em blocos de pixels, alteração de original e ausência dos arquivos de
uma componente digital suspensa (nenhum deles é lido).
