# Revisão humana cega F1 (ferramenta privada de apoio)

Este gerador offline não é a interface de produto, classificador, auditor de direitos
ou verificador de competência de revisor. A anotação humana é uma **hipótese
visual provisória**; concordância entre revisores não demonstra acurácia. Nem a
abertura do pacote nem a exportação de seu rascunho tornam uma imagem elegível
para treinamento, benchmark ou publicação.

## Contrato de entrada

O responsável pela revisão prepara, fora de qualquer árvore Git, um conjunto já
cego de PNGs privados. Cada arquivo terá exatamente o nome `<id>.png`, sendo o
ID 16 dígitos hexadecimais minúsculos aleatórios e sem significado semântico.
O índice JSONL independente deve possuir **somente** dois campos por linha:
`id` e `sha256` (64 caracteres hexadecimais minúsculos). A ordenação explícita
é mantida. Não o gere de um manifesto taxonômico automaticamente e não inclua
nome de espécie, fonte, rótulo, fotógrafo, URLs, observador, recorte, localização,
split ou proveniência. O responsável verifica, antes de executar, autorizações
de acesso, direitos, escopo, o cegamento visual do conteúdo e os hashes.
O programa não abre arquivos originais, não procura imagens no diretório, não
consulta metadados taxonômicos, não usa rede e não aceita outro tipo de arquivo.

Exemplo exclusivamente esquemático (o hash precisa corresponder aos bytes reais
do PNG cego; não utilizar o hash abaixo para imagens reais):

```json
{"id":"0123456789abcdef","sha256":"0000000000000000000000000000000000000000000000000000000000000000"}
```

## Execução local privada (POSIX)

Instale as dependências do projeto previamente; execute em uma máquina sob
controle do responsável e com a rede desabilitada, se desejado. O destino deve
ser novo, em um diretório pai existente e exclusivo do usuário (0700, do próprio usuário), separado da pasta de imagens, fora de Git e de sincronizadores.
Exemplo de caminho **ilustrativo**, não referente a acervo real:

```sh
umask 077
python tools/naso_blind_review.py \
  --index /private/blind-index.jsonl \
  --images /private/blind-pngs \
  --output /private/review-package
```

O verificador confere o SHA-256 dos PNGs cegos antes de copiá-los; só carrega
o conjunto explicitamente indexado. Rejeita links simbólicos, hardlinks de
entrada, duplicatas de ID/hash, entradas não regulares, caminhos com travessia,
imagens inválidas, PNG animado e diretórios Git. O pacote novo usa diretórios
0700 e arquivos 0600, sem links. Se ocorrer erro, o pacote incompleto é removido.
Não guarda o índice-fonte nem seus hashes e não copia arquivos não listados.
Reproduz os chunks essenciais de pixels do PNG em um arquivo independente,
descartando os chunks opcionais, sem interpretar seus conteúdos. Portanto o
hash do derivado pode mudar; o hash de entrada não é uma evidência biológica.
A cor não é calibrada (perfis e gama são descartados). Texto presente nos
**pixels** não é removido automaticamente: o revisor deve sinalizar possível
quebra do cegamento, sem interpretar nem reconstituir tarjas.

## Como revisar

Abra `index.html` do pacote autorizado no navegador local, diretamente via
`file:`. Não é necessário abrir servidor HTTP, criar conta ou instalar
extensão. A página só usa imagens locais e JavaScript embutido para navegação,
edição em memória e download local; não possui upload, telemetria, rede,
armazenamento persistente, rótulos de referência ou identificação do observador.
Use a imagem como um todo e marque O (observável), N (não visível) ou I
(ambíguo) para cada um dos sete campos. Se não houver peixe reconhecível, todos
os sete campos são I. Se um atributo é N/I, não adivinhe seu estado. A ausência
visual aparente de peixe não equivale a ausência ecológica; não confunda
incerteza com ausência. Registre possíveis Naso secundários separadamente,
sem juntar características de indivíduos diferentes. Hipótese de espécie
é opcional e deve reconhecer alternativas e limitação.

O pacote contém um `review-draft.jsonl` em branco (editável em editor de texto)
e a interface exporta um segundo JSONL com o rascunho atual, inclusive linhas
não preenchidas. Fechar/recarregar perde entradas em memória; exporte antes.
O contador é apenas uma ajuda de preenchimento, não validação científica.
Não há retomada/importação de rascunhos na interface; mantenha a sessão aberta
ou continue o JSONL em editor privado. A pasta de downloads do navegador pode
não ter permissões privadas nem estar livre de sincronização: configure-a para
diretório owner-only ou mova imediatamente o arquivo para área privada e
verifique permissões. Nunca envie, exporte para uma terceira pessoa, publique
ou anexe o pacote/rascunho (mesmo privado) sem autorização separada do responsável.
O script não entrega nada a terceiros.

Após exportar dois rascunhos independentes, o [validador privado de rascunhos](NASO_F1_BLIND_DRAFTS.pt-BR.md) verifica o índice pinado, a cobertura e a coerência estrutural, e produz uma fila privada para revisão humana ainda pendente. Não promove rótulos nem elegibilidade.

Os testes usam exclusivamente imagens sintéticas e não leem acervos, resultados
de revisores, fontes ou rótulos reais.

A suíte inclui teste opcional em Node.js com um DOM mínimo simulado, verificando
navegação, preservação de entradas durante a sessão, recusa de download sem
confirmação e serialização JSONL. Isso não substitui uma execução em navegador
real: o smoke test de Chromium não pôde iniciar porque o binário de execução
estava ausente no ambiente de teste. Não houve tentativa de instalação,
download ou acesso externo. Renderização, aplicação de CSP pelo navegador e
permissões reais do arquivo baixado precisam ser verificadas localmente pelo
responsável antes do uso com imagens privadas.
