# Painéis documentais de Butler et al. (2024): mesmo epíteto, famílias distintas

01/01/2027 UTC. A prioridade é a costa brasileira. Comparamos três
caminhos: reabrir fotos brasileiras que a busca textual reencontrou,
investigar acervo com voucher e licença explícitos, ou adquirir uma
figura nova de coautor com direitos claros e uma comparação de
visibilidade útil. As fotos de Daros 2012 já estavam no banco16;
Mazzei já tinha triagem documental sem direitos claros. Não vale
adquirir cópias desses dois. A figura nova permite ampliar o contexto
visual documentado, embora não resolva a falta de eventos independentes.
É um complemento, não substitui aquisição prospectiva brasileira.

## Fonte e duas leituras

[Butler et al., 2024, Frontiers in Marine Science 11:1329028](https://doi.org/10.3389/fmars.2024.1329028),
[Fig. 1 publicada](https://www.frontiersin.org/files/Articles/1329028/xml-images/fmars-11-1329028-g001.webp).
Revisão ecológica sobre recuperação da herbivoria em recifes
caribenhos, não estudo de taxonomia dos peixes. A legenda nomeia
A = *Acanthurus coeruleus* (Acanthuridae); C = *Scarus coeruleus*
(Scaridae). Ambos os painéis têm crédito explícito a Alain Duran,
coautor. Copyright dos autores com CC BY 4.0; nenhuma exceção da
legenda para esses painéis. A licença é da imagem publicada, não
uma declaração de acesso aos originais das câmeras. O
[corrigendum](https://doi.org/10.3389/fmars.2025.1579858)
corrige apenas a grafia do nome de Alwin Hylkema, não os peixes.

Duas leituras diretamente do artigo e figura concordaram sobre
rótulos, créditos, licença e limites de visibilidade. A segunda não
recebeu os resultados da primeira, nem o banco. Em A, um peixe
inteiro lateral, olho, cauda e pedúnculo visíveis, marca clara no
pedúnculo e dominante azul-ciano; detalhes finos limitados pelo
painel. C tem focinho, olho e peitoral visíveis, dorso/tronco seguem
além da borda; não permite exame da cauda/pedúnculo. O azul e o
epíteto *coeruleus* são compartilhados por dois nomes pertencentes a
famílias diferentes; não são evidência de identidade. Não inferimos
local de captura a partir do escopo caribenho, autor ou data de
publicação. Não há voucher, sítio, data da foto, evento ou indivíduo
verificável ligados a esses painéis. São um único crédito de fonte,
zero grupos independentes comprovados; não são fotos brasileiras
confirmadas. Nenhum rótulo foi reidentificado pelo motor.

## Custódia e triagem

A figura composta possui 2074×2102 pixels, WebP publicado, SHA-256
`6704534b7e228803abe64110efdcc5971984274b4451634d461a03793a7ffd8c`.
Recortamos somente A (942×548) e C (942×757) sem bordas brancas,
além de um recorte de A para busca de cópias, 726×386, sem a letra
A. O plano de recortes/triagem foi fixado antes dos resultados
(SHA `1928d146bb8271e65c0c6ac94ea7c80b7d84efa9ccf3c8bd0c632e1aa76f3e27`);
as leituras reconciliadas estão separadas (SHA
`1eae42de35399ee2bc285e6710c605e0b6f0fc65bdd84269db35be480f402535`).
Não há recorte focal completo em C; não forçamos um segundo
exemplo lateral. A e C ficam somente como novos painéis de
documentação, respectivamente candidato de referência visual e
controle parcial fora do gênero. Não são imagens de treino.

O [replay](../../experiments/acanthurus_duran_documentary.py)
comparou zero coincidências exatas de SHA no banco16, e zero
candidatos por hash transformado ou SIFT com espelho em ambos contra
82 originais decodificáveis e entre eles. Zero pares sem descritores;
um ativo em hold de direitos não foi decodificado e dois originais
sem suporte continuaram fora. Escopo explícito: triagem contra banco16
e entre os painéis; não cobre todas as coleções posteriores ou
pré-treino, nem prova independência de captura.

```bash
PYTHONPATH=src:.:/privado/opencv/deps \
  python -m experiments.acanthurus_duran_documentary \
  /privado/duran /privado/bank16
```

OpenCV 4.13.0, biblioteca existente de hash/geométrica, sem inferência
ou novo limiar. [Agregado](ACANTHURUS_DURAN_DOCUMENTARY_DEV_AGGREGATE.json)
SHA `fec03ec26d20b4088b77e2882fb142a8378c9e98e83fa2ede689ab4adb3b605d`.
Galeria congelada intacta. Não pontuamos os painéis contra o modelo:
faltam evento/procedência específicos e o controle é parcial. Não
relatamos acurácia, rejeição independente ou nova espécie identificada.
