# Controle Acanthurus monroviae: documento brasileiro e prévia aberta

31/12/2026 UTC. Controle já previsto, não alvo de treino ou novo piloto.
Comparamos acervo científico de fotos, artigos com evento documentado e
API pública por licença individual. Em buscas dos alvos B/C, a dissertação
NMBU 2025 tem uma foto controlada de B (Fig.2), mas a
[política do repositório](https://www.nmbu.no/en/library/publishing) informa
BY-NC-ND, sem permissão individual mais ampla encontrada. O
[inventário de Paraíba 2026](https://doi.org/10.1590/1982-0224-2025-0176)
não mostra Acanthurus na figura fotográfica. O novo controle M permite
progredir sem tratar essas pistas como dados adquiridos ou trocar B/C/D.

## Documento científico brasileiro

Luiz, Sazima, Waib & Ferreira (2010),
[DOI 10.1590/S1679-62252010000200016](https://doi.org/10.1590/S1679-62252010000200016),
pp.369–371. O [publicador](https://www.ni.bio.br/a-honeymoon-in-brazil-the-spawning-behavior-of-an-exotic-reef-fish-in-the-western-south-atlantic/)
declara CC BY 4.0 do artigo. Versão editorial aberta obtida no
[repositório universitário Macquarie](https://research-management.mq.edu.au/ws/portalfiles/portal/62465009/Publisher%20version%20%28open%20access%29.pdf),
167.738 bytes; copyright original SBI, figura sem atribuição separada
na legenda. A fonte relata o mesmo par em uma observação de 20/12/2008
na Laje de Santos, e não três capturas independentes. Figura 1,
página 370 (PDF página 2), três painéis reproduzidos como um único
objeto fotográfico de 502 × 1023, JPEG DeviceCMYK, 49.601 bytes.
Não há um original focal individual; é material de contexto
documental, separado do banco de fotos.

**Achado de engenharia:** a extração direta do JPEG CMYK e conversão
Pillow RGB simplificada produziu um quadro quase preto (média RGB
4,53/4,10/1,02). Extração PNG pelo Poppler (60,07/99,19/177,39) e
renderização do retângulo original na página PDF (42,84/103,11/172,48)
mantêm o fundo azul e marcas aparentes, mas também variam entre
renderizadores. As médias são apenas medição digital global, não
pigmentação do peixe. Isso comprova por que o decoder estrito rejeita
CMYK: não converter silenciosamente e depois inferir cor biológica.
Preservar PDF, bytes do objeto e render de referência, sem transformar
o render em original de treinamento. No documento visual ambos os
peixes aparentam marca quente na base da cauda e são reportados como
M no texto; não fazer diagnóstico universal nem validar indivíduo.

O artigo [espanhol de 2023](https://doi.org/10.12681/mms.35840) tem um
exemplar medido com foto, porém licença BY-NC. No artigo croata
[2025](https://doi.org/10.3391/bir.2025.14.2.12), Fig.2 é frame de
coautor, mas a requisição ao PDF do publicador retornou HTTP 503;
não insistimos nem inferimos direitos de vídeo de terceiros.

## Pré-triagem independente de busca manual

[iNaturalist API](https://www.inaturalist.org/api), taxon 187001,
global, observações 2024+, research grade, selvagem, licença fotográfica
BY ou CC0 por ativo. Retorno HTTP200, 13 registros/13 fotos (9 BY, 4 CC0).
Antes de abrir prévia: exigir nome comunitário e da observação exatos,
dois identificadores atuais distintos do observador concordantes,
nenhum desacordo, lado menor original ≥800, crédito claro e ainda não
presente no banco. Restaram duas linhas do mesmo observador/crédito:
selecionamos uma, por tamanho mínimo, área, data e ID em ordem
decrescente, sem pontuação visual. Excluídos nove por insuficiente
consenso, um crédito já usado, um tamanho abaixo do piso. A prévia
CC0 selecionada (500 × 375 JPEG) foi baixada; uma revisão preliminar
observou peixe focal oblíquo sobre substrato com aparente mancha
no pedúnculo. A outra leitura independente ainda não ocorreu.
Não adquirimos original, não pontuamos nem promovemos o registro,
não tratamos comunidade como identificação especialista e não
certificamos captura ou independência. A fonte é externa, não teste
brasileiro; não contamos a prévia, os três painéis ou a figura
como novas referências da galeria.

O material contextual, o PDF e a prévia licenciada permanecem em
custódia privada com pins/atribuição. Nenhum pixel, ID de observador
ou dado de localização privado foi publicado. Nenhum contato externo,
gasto ou afirmação de desempenho de espécie.
