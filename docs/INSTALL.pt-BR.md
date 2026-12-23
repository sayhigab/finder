# Instale o Finder sem clonar o repositório

O Finder é um projeto de pesquisa em versão alfa. O nome do pacote
Python é `finder-vision-audit`, o módulo é `finder_audit` e o
comando de terminal é `finder-audit`. O projeto ainda não é
distribuído pelo PyPI.

## Instale diretamente do GitHub

É necessário Python 3.10+ e internet para instalar. **Não precisa de
Git, GPU ou chave de API.** Crie uma pasta nova e abra o terminal nela.
Após a instalação, a demonstração roda localmente.

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install "finder-vision-audit[demo] @ https://github.com/sayhigab/finder/archive/refs/heads/main.zip"
.\.venv\Scripts\python.exe -m finder_audit --version
.\.venv\Scripts\python.exe -m finder_audit demo --output demo
Start-Process .\demo\report.html
```

Linux/macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install "finder-vision-audit[demo] @ https://github.com/sayhigab/finder/archive/refs/heads/main.zip"
.venv/bin/python -m finder_audit --version
.venv/bin/python -m finder_audit demo --output demo
```

Abra `demo/report.html` no navegador. Para repetir, escolha uma nova
pasta de saída. A demonstração treina dois pequenos modelos com
imagens sintéticas, não fotos reais de animais. Veja o
[benchmark explicado](SYNTHETIC_BENCHMARK.pt-BR.md).
O adaptador de demonstração `finder_audit.demo_adapter:predict`
está incluído no pacote, mesmo sem o código-fonte clonado.
Use `python -m finder_audit --help` (com o mesmo Python do ambiente)
para listar os comandos.

A URL `main.zip` acompanha a versão em desenvolvimento. Para
instalação reproduzível, substitua `refs/heads/main` pelo SHA completo
de um commit do GitHub e guarde a URL ou o checksum do arquivo
baixado junto dos resultados. O número da versão alfa isolado não
identifica um commit. Para instalar com outra URL, use um ambiente
novo ou reinstale explicitamente.

## Funcionalidades opcionais

- Sem `[demo]`, o pacote básico só exige NumPy e Pillow e permite
  varredura sem modelo, revisão visual, pré-verificação de metadados
  e preditores locais fornecidos pelo usuário.
- `[demo]`: Scikit-learn para a demonstração.
- `[geometry]`: OpenCV headless para busca geométrica.
- `[onnx]`, `[torch-export]`, `[torch]`: adaptadores de modelos,
  com faixas de compatibilidade declaradas. Veja
  [modelos locais](LOCAL_MODELS.pt-BR.md).
- `[mlflow]`: acompanhamento local de experimentos.

Combine extras entre colchetes, por exemplo `[demo,geometry]`.
Não precisa instalar todos. Dependências variam por sistema e
versão do Python; confira as instruções dos modelos opcionais.

## Gere e valide o pacote de distribuição

Para desenvolvedores: use um **checkout limpo do Git**. Não empacote
uma pasta com arquivos privados de pesquisa ou conjuntos de dados
fora das pastas ignoradas.

```sh
python -m pip install build twine
python -m build --outdir dist/package-check
python -m twine check dist/package-check/*
python tools/check_distribution.py --dist dist/package-check
```

Esses comandos geram um arquivo compactado do código-fonte e um
wheel de Python puro, verificam metadados e inspecionam os arquivos
para evitar incluir dados indesejados. O wheel é instalado em um
ambiente novo e isolado para testar a entrada do terminal, caminhos
com espaços e acentos, varredura sem modelo, revisão visual privada,
CSV, demonstração, adaptador e nova renderização de relatório.
O pacote básico é testado sem dependências opcionais pesadas.
Não publica nada em um índice de pacotes. A matriz de CI cobre
Linux Python 3.10/3.12, Windows Python 3.12 e macOS Python 3.12
nesse fluxo. Confira os resultados atuais em
[Actions](https://github.com/sayhigab/finder/actions); os adaptadores
opcionais têm testes separados.
