# Preparação reprodutível privada de vistas pareadas F1

**Engenharia prospectiva, sem dados reais ou modelo neste desenvolvimento.** O módulo `finder_audit.naso_field_views` gera três vistas do mesmo peixe de teste a partir de uma máscara manual já anotada/revisada e aprovação externa. Não estima contorno automaticamente, não segmenta por IA, não usa inpainting, restauração, blur, preenchimento generativo ou manipulação anatômica. Não promove o ativo a elegível, não treina e não executa inferência. A transferência quantitativa controlado→campo continua em protocolo separado.

## Regra congelada

1. Fonte opaca RGB, JPEG ou PNG de quadro único, dentro dos limites do encoder F1 (32 MiB e 40 milhões de pixels). Rejeitar transparência, CMYK, paleta, animação e orientação EXIF inválida; não converter esses formatos silenciosamente. Aplicar a orientação EXIF exatamente à fonte, como no encoder offline. Preservar resolução e proporção originais após essa orientação (largura/altura podem trocar em rotação EXIF). Nenhum redimensionamento. A noção de pixel original é o RGB decodificado e orientado, não o valor antes da compressão JPEG; metadados de cor não são transformados.
2. Máscara PNG binária manual, quadro único, mode L (somente 0 e 255) ou mode 1, sem EXIF, na dimensão e sistema de coordenadas da imagem **já orientada**. Branco=peixe, preto=fundo. Exigir ambos; sem tolerância a valores intermediários, sem suavização, transposição ou ajuste de máscara. Igualdade de dimensão e valores não demonstra alinhamento anatômico: revisar manualmente o conteúdo.
3. Gerar os três PNG RGB lossless sem metadados (`compress_level=6`, `optimize=False`). Quadro inteiro: todos os pixels RGB orientados originais. Peixe isolado: pixels exatos onde a máscara vale 255, restante cor fixa RGB (124,116,104). Fundo isolado: pixels exatos onde vale 0, restante a mesma cor fixa. A cor é a mesma da borda neutra pré-fixada do encoder, não derivada da imagem. Exigir três hashes distintos e cada arquivo dentro do limite de bytes do encoder. Se imagem já contém cor neutra e operações degeneram numa vista idêntica, bloquear em vez de inventar evidência.
4. Constante `RULE` fixa as decisões e versões instaladas de Pillow, NumPy, codec JPEG/zlib do Pillow e zlib local. A aprovação independente deve fixar a regra exata antes dos pixels e do modelo. Arquivos de saída são determinísticos para bytes de entrada, regra e codecs correspondentes; não prometer identidade de bytes em outro ambiente.

## Gate privado

Preparação apenas de peixe `test` (alvo, congener não alvo ou outro peixe), previamente selecionado para vistas pareadas. `nonfish` usa somente quadro inteiro, não fabricar máscara/peixe onde não existe. O responsável externo revisa direitos/rótulo/seleção e máscara com a fonte orientada, antes de score. A evidência real de seleção e revisão deve ser arquivo privado (opaco para o módulo), com hash fixado. O documento de aprovação JSON deve ter exatamente os campos:

- `schema` = `finder-naso-field-views-private-approval-v1`; `rule` = constante RULE exata;
- `asset_id` = token HMAC privado de ativo já pré-selecionado; `split` = `test`; `label_kind` = `target`, `unseen_congener` ou `other_fish`;
- `original_sha256`, `mask_sha256`, `selection_review_evidence_sha256`: SHA-256 dos bytes dos três arquivos; fixar a aprovação por hash independente, não gerado pelo comando;
- `manual_binary_mask_reviewed`, `selected_test_fish_before_model_output`, `approval_effective`: booleanos verdadeiros somente após revisão/seleção/aprovação efetivas documentadas.

O hash da aprovação e da evidência é verificado antes de abrir a fonte ou máscara; ambos têm hashes pinados antes de decodificar. O software não prova autoria, cronologia, direitos, qualidade do contorno, identidade do peixe ou veracidade da seleção. Não construir registros fictícios para liberar preparação. O arquivo opaco deve identificar a seleção e revisão do ativo exato, incluindo fonte/máscara e regra, sob custódia externa.

## Invocação futura (somente POSIX local privado)

```bash
python -m finder_audit.naso_field_views \
  --private-root /CAMINHO/ABSOLUTO/PRIVADO \
  --approval PRIVATE_APPROVAL.json --approval-sha256 PIN_INDEPENDENTE \
  --approval-evidence PRIVATE_REVIEW_EVIDENCE \
  --original PRIVATE_ORIGINAL.jpg --mask PRIVATE_MASK.png \
  --private-output NEW_VIEWS
```

Raiz absoluta existente, fora de Git (inclusive worktrees e repositórios bare padrão), propriedade do usuário e sem permissão de grupo/outros; sem symlinks em qualquer componente. Nomes de entrada/saída são basenames distintos sob essa raiz, sem subpastas/traversal. Entradas regulares owner-only, sem hardlinks, limites de bytes, sem symlinks ou FIFOs. A saída é **nova** pasta local owner-only, jamais sobrescrita, arquivos exclusivos modo 0600. O módulo bloqueia Windows: não assume que chmod substitui ACL; use executor POSIX com permissões adequadas. Não envia ou publica nada. Em caso de erro durante gravação, uma pasta privada parcial pode permanecer; sem recibo completo não é resultado e jamais reutilizar sobrescrevendo. Controle externo de custódia continua necessário (ex.: concorrência de processos do mesmo usuário e cópias posteriores não são autenticáveis por esse módulo).

## Saída e revisão posterior obrigatória

- `full_frame.png`, `fish_only.png`, `background_only.png` sob a nova pasta; saída RGB sem EXIF/ICC/texto, dimensões correspondentes à fonte orientada.
- `receipt.json` privado: versão/regra, HMAC de ativo (não publicar), split/espécie de rótulo categórico, hashes da aprovação, evidência, fonte, máscara e dos três PNG (`full_frame_sha256`, `fish_only_sha256`, `background_only_sha256`), dimensões orientadas, contagens de pixels, revisão externa da máscara declarada. **output_view_review_completed=false, model_eligible=false, scientific_validation=false, release_authorized=false**. A saída padrão não contém HMAC, caminho, imagem, rótulo ou hash.
- Antes da integração com extrator/split test, revisar visualmente as três vistas geradas em conjunto, confirmar retenção/remoção anatômica, alinhamento e qualidade. Atualizar manualmente o registro privado de revisão F1, incluindo exatamente os hashes de origem e de cada vista. O recibo não é atestação final do treino/avaliação, não muda o manifesto e não gera automaticamente mapa do extrator. Os hashes originais permanecem ligados ao ativo; quadros orientados e máscaras são derivados, não novos indivíduos ou novas unidades de suporte.
- Máscara manual não prova contorno perfeito e uma região neutra altera contexto/área de imagem; comparação pareada com pesos fixos é diagnóstico de sensibilidade/contexto e não equivale a prova causal do mecanismo visual. Relatar limitações, incompletude, alertas e incerteza. Sem revisão posterior, direitos, grupos, suporte e demais gates reais, manter bloqueado. Testes de software são sintéticos, não métricas ou evidência empírica.
